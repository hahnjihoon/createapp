import hashlib
import json
import re
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_18906_ep09'
source = Path(sys.argv[1]).read_bytes()
original = source.decode('utf-8-sig').replace('\r\n', '\n')
for directory in ('', 'audio', 'images', 'references', 'prompts', 'clips', 'exports', '.production'):
    (root / directory).mkdir(parents=True, exist_ok=True)
(root / 'source_script_01.txt').write_bytes(source)

body, ending = original.split('\n엔딩 화면.', 1)
headers = list(re.finditer(r'^SCENE (\d+)\. (.+)\.\n(\d\d):(\d\d)–(\d\d):(\d\d)\.$', body, re.MULTILINE))
phrases = {
    1: ['독일 남부의 역에 도착했을 때', '높은 바소프레신 조건에서'],
    2: ['두통이 줄었고', '하지만 일반 직원들에게'],
    3: ['이름은 마르틴이었고'],
    4: ['관찰실로 들어갔고'],
    5: ['벽을 짚는 모습이', '관자놀이를 누른 채'],
    6: ['장치에 이상이 있었고'],
    7: ['그동안 에단은'],
    8: ['환자를 다른 병실로 옮겼고'],
    9: ['이동 경로를 두 번 확인했고'],
    10: ['결제를 마친 뒤', '다툼이 벌어지기 전부터'],
    11: ['요나스의 상태를 확인하는 동안', '같은 물건을 반복해서 찾고'],
    12: ['안마당을 둘러싸고 있었고', '의료진은 안마당에서 기다렸고'],
    13: ['경찰이 접근을 통제하는 동안', '아내는 아직 다치지 않았지만'],
    14: ['아내를 복도로 안내하던 순간', '의자가 통로에 걸렸고', '경찰이 다시 접근을 막는 사이'],
    15: ['에단이 다치지 않았는지 확인한 뒤'],
    16: ['증상이 남아 있는 동안', '요나스가 진정된 뒤에도'],
    17: ['반응 조건이 유지되는 동안', '기능이 흔들리면', '조건이 약해져 압박이 풀려도'],
    18: ['다음 날'],
    19: ['그 모습을 본 뒤', '같은 현상을 겪고도'],
    20: ['심한 두통과 기억 공백을 보였고'],
    21: ['당시 그는 혼자였고', '의료 검체는 남아 있지 않았고'],
    22: ['친구와 같은 숙소에 묵었고'],
    23: ['수색대는 주변을 확인했지만'],
    24: ['출발할 때', '구조됐을 때는'],
    25: ['전날 아침 작은 배낭을 메고 나간 뒤'],
    26: ['승강장 쪽을 살핀 뒤'],
    27: ['기억하지 못하는 장소로 다시 들어갔고'],
    28: ['그날 펠릭스는'],
}
spelling = {'원인불명의': '원인 불명의'}
pronunciation = {'SCP-18906이': '에스씨피 일팔구공육이', 'SCP-18906': '에스씨피 일팔구공육', 'CT': '씨티'}
scenes = []
for index, heading in enumerate(headers):
    number, title, minute, second, end_minute, end_second = heading.groups()
    scene_id = int(number)
    section = body[heading.end():headers[index+1].start() if index+1 < len(headers) else len(body)]
    visuals, narration = section.split('\n나레이션.', 1)
    pictures = re.findall(r'^\d+\. (.+)$', visuals, re.MULTILINE)
    assert len(pictures) == (3 if scene_id == 28 else 4), (scene_id, len(pictures))
    visible = ' '.join(narration.split())
    for before, after in spelling.items():
        visible = visible.replace(before, after)
    spoken = visible
    for phrase in phrases[scene_id]:
        assert phrase in spoken, (scene_id, phrase)
        spoken = spoken.replace(f'{phrase} ', f'{phrase}, ', 1)
    for before, after in pronunciation.items():
        spoken = spoken.replace(before, after)
    sentences = re.split(r'(?<=[.!?])\s+', visible)
    spoken_sentences = re.split(r'(?<=[.!?])\s+', spoken)
    assert len(sentences) == len(spoken_sentences)
    scenes.append({'id': scene_id, 'title': title, 'start': int(minute)*60+int(second),
                   'end': int(end_minute)*60+int(end_second), 'pictures': pictures,
                   'narration': visible, 'spoken': spoken,
                   'sentences': [{'text': text, 'spoken': delivery}
                                 for text, delivery in zip(sentences, spoken_sentences)]})
assert len(scenes) == 28 and sum(len(scene['pictures']) for scene in scenes) == 111
assert all(before['end'] == after['start'] for before, after in zip(scenes, scenes[1:]))
project = {'title': 'SCP: FIELD FILES — EP.09 | SCP-18906 회복된 자들이 남긴 것',
           'episode': 9, 'source_sha256': hashlib.sha256(source).hexdigest(),
           'width': 3840, 'height': 2160, 'fps': 30, 'source_duration': 840,
           'source_body_end': 825, 'ending_seconds': 15,
           'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'pitch': '-16Hz', 'rate': '+19%'},
           'scenes': scenes,
           'exports': {'video': 'scp_field_files_ep09_scp18906_01.mp4',
                       'thumbnail': 'thumbnail_field_ep09_scp18906_01.png'}}
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join(scene['narration'] for scene in scenes) + '\n', encoding='utf-8')
(root / 'narration_delivery_01.txt').write_text('\n\n'.join(scene['spoken'] for scene in scenes) + '\n', encoding='utf-8')
print('FIELD FILES 9화 대본과 호흡을 정리하는 단계 :: ', len(scenes),
      sum(len(scene['sentences']) for scene in scenes), flush=True)

