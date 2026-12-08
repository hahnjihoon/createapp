import hashlib
import json
import re
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_18906_ep10'
source = Path(sys.argv[1]).read_bytes()
original = source.decode('utf-8-sig').replace('\r\n', '\n')
for directory in ('', 'audio', 'images', 'references', 'prompts', 'clips', 'exports', '.production'):
    (root / directory).mkdir(parents=True, exist_ok=True)
(root / 'source_script_01.txt').write_bytes(source)
body, ending = original.split('\nENDING.', 1)
headers = list(re.finditer(r'^SCENE (\d+)\. (\d\d):(\d\d)–(\d\d):(\d\d)\. (.+)\.$',
                           body, re.MULTILINE))
breaks = {
    1: ['문 쪽으로 빛을 비추자'], 2: ['구조에서 회복한 뒤', '계곡 건너편으로 접근하는 동안'],
    3: ['현장을 기록한 뒤'], 4: ['보온포를 덮은 뒤'], 5: ['구조됐을 때는'],
    6: [], 7: ['다음 날 아침'],
    8: ['건물 뒤로 돌아갔을 때'], 9: ['숙소는 비어 있었지만'],
    10: [], 11: ['산장 쪽으로 올려보낸 직후'],
    12: ['짧은 계단 하나를 통과할 때마다'], 13: ['난간을 돌아서는 순간', '다시 일어난 뒤에야'],
    14: ['인양 장비가 무게를 받는 동안'], 15: ['산에서의 구조는 끝났지만'],
    16: ['며칠 뒤'], 17: ['고해상도 분석에서', '유전자 변화라고 먼저 단정하는 대신'],
    18: ['다른 지역의 자료에서도'], 19: ['당시의 환경 변화를 반영하자'],
    20: ['높은 조건이 주어졌을 때'], 21: ['증상이 심할 때는', '회복 뒤에는'],
    22: ['환자의 증상이 사라진 뒤에도'], 23: ['사람들이 이상을 알아차렸을 때'],
    24: ['변형된 입자가 증가한 지역에서는'], 25: ['얼마 뒤', '보호 관찰로 옮겨질 때까지'],
    26: ['몸의 기능이 회복된 뒤에도'], 27: ['현장 조사팀의 임무는 마무리됐고'],
    28: ['열차가 산맥을 벗어날 무렵'],
}
pronunciation = {'SCP-18906이': '에스씨피 일팔구공육이', 'SCP-18906': '에스씨피 일팔구공육'}
scenes = []
for index, heading in enumerate(headers):
    number, minute, second, end_minute, end_second, title = heading.groups()
    sid = int(number)
    block = body[heading.end():headers[index+1].start() if index+1 < len(headers) else len(body)]
    pictures, narration = block.split('\n나레이션.', 1)
    shots = re.findall(r'^\d+\. (.+)$', pictures, re.MULTILINE)
    assert len(shots) == (3 if sid == 28 else 4), (sid,len(shots))
    visible = ' '.join(narration.split())
    spoken = visible
    for phrase in breaks[sid]:
        if phrase + ', ' not in spoken:
            assert phrase + ' ' in spoken, (sid,phrase)
            spoken = spoken.replace(phrase+' ',phrase+', ',1)
    for before,after in pronunciation.items():
        spoken = spoken.replace(before,after)
    text_sentences = re.split(r'(?<=[.!?])\s+',visible)
    spoken_sentences = re.split(r'(?<=[.!?])\s+',spoken)
    assert len(text_sentences)==len(spoken_sentences)
    scenes.append({'id':sid,'title':title,'start':int(minute)*60+int(second),
                   'end':int(end_minute)*60+int(end_second),'pictures':shots,
                   'narration':visible,'spoken':spoken,
                   'sentences':[{'text':t,'spoken':s} for t,s in zip(text_sentences,spoken_sentences)]})
assert len(scenes)==28 and sum(len(scene['pictures']) for scene in scenes)==111
assert scenes[0]['start']==0 and scenes[-1]['end']==825
assert all(before['end']==after['start'] for before,after in zip(scenes,scenes[1:]))
assert '13:45–14:00.' in ending and '기록 종료.' in ending
editorial_starts = [
    [2,3,5],[2,3,4],[2,3,5],[2,4,5],[2,3,5],[2,3,6],[2,3,5],
    [2,3,5],[2,3,4],[2,3,4],[2,3,5],[2,3,5],[2,3,4],[2,3,5],
    [2,3,4],[2,3,5],[2,3,4],[2,3,4],[2,3,5],[2,3,4],[2,3,4],
    [2,3,4],[2,3,4],[2,3,5],[2,3,4],[2,3,5],[2,3,4],[2,'after_narration'],
]
for scene, cuts in zip(scenes, editorial_starts):
    assert all(cut == 'after_narration' or 2 <= cut <= len(scene['sentences']) for cut in cuts), scene['id']
    assert len(cuts) + 1 == len(scene['pictures'])
    scene['cut_before_sentence'] = cuts
project = {'title':original.splitlines()[0],'episode':10,
           'source_sha256':hashlib.sha256(source).hexdigest(),
           'width':3840,'height':2160,'fps':30,'source_duration':840,'source_body_end':825,
           'ending_seconds':15,'ending_subtitle':'기록 종료.',
           'closing_picture_seconds':2.5,
           'thumbnail_title':['분노 바이러스','변이의 기원'],
           'push_shots':['s01_01','s01_04','s03_02','s04_03','s06_02','s09_01','s09_02','s10_03',
                         's11_02','s12_01','s13_01','s15_04','s16_02','s16_04','s17_01','s17_02',
                         's18_01','s19_02','s19_04','s20_02','s21_01','s21_02','s22_01','s23_03',
                         's23_04','s25_01','s26_01','s28_01'],
           'voice':{'name':'ko-KR-HyunsuMultilingualNeural','pitch':'-16Hz','rate':'+19%'},
           'scenes':scenes,
           'exports':{'video':'scp_field_files_ep10_scp18906_01.mp4',
                      'thumbnail':'thumbnail_field_ep10_scp18906_01.png'}}
(root/'project_01.json').write_text(json.dumps(project,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'narration_script_01.txt').write_text('\n\n'.join(s['narration'] for s in scenes)+'\n',encoding='utf-8')
(root/'narration_delivery_01.txt').write_text('\n\n'.join(s['spoken'] for s in scenes)+'\n',encoding='utf-8')
print('FIELD FILES 10화 대본과 호흡을 정리하는 단계 :: ',len(scenes),
      sum(len(s['sentences']) for s in scenes),flush=True)
