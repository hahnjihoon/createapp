import hashlib
import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_5959'
for directory in ('audio', 'images', 'references', 'prompts', 'clips', 'exports', '.production'):
    (root / directory).mkdir(parents=True, exist_ok=True)
source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
sections = re.split(r'^## SCENE (\d{2})\. ', source, flags=re.M)[1:]
aliases = {'SCP-5959': '에스씨피 오, 구, 오, 구', '2001년': '이천일 년', '3년마다': '삼 년마다',
           '2021년 4월 24일': '이천이십일 년 사 월 이십사 일', '82킬로미터': '팔십이 킬로미터',
           '60퍼센트': '육십 퍼센트'}
scenes = []
for number, section in zip(sections[::2], sections[1::2]):
    text = section.split('**나레이션:**', 1)[1].split('---', 1)[0].strip()
    sentences = []
    for sentence in re.split(r'(?<=[.!?])\s+', ' '.join(text.split())):
        spoken = sentence
        for before, after in aliases.items():
            spoken = spoken.replace(before, after)
        sentences.append({'text': sentence, 'spoken': spoken})
    scenes.append({'id': int(number), 'title': section.splitlines()[0].split(' (')[0],
                   'sentences': sentences, 'start': 0, 'end': 0})
assert len(scenes) == 6 and sum(len(s['sentences']) for s in scenes) == 19
names = ['earth_asteroid', 'observatory', 'orbit_avoidance', 'night_launch', 'orpheus_orbit', 'freya_landing',
         'living_ground', 'sinking_hill', 'sinkhole', 'crevasse', 'deep_descent', 'prison_cavern',
         'contact', 'rock_attack', 'escape', 'reforming', 'destruction', 'last_signal']
shots = [{'id': index, 'scene': (index-1)//3+1, 'name': name, 'image': f'images/shot_{index:02d}_{name}_01.png',
          'clip': f'clips/shot_{index:02d}_{name}_01.mp4', 'frames': 0} for index, name in enumerate(names, 1)]
p = {'episode': '34', 'special_edition': False, 'regular_episode_number': 34, 'scp_number': '5959',
     'title': 'EP.34 SCP 기밀 다큐멘터리 | SCP-5959 항밈 소행성 Near-Earth Antimeme',
     'subtitle': '인류가 기억할 수 없는 우주의 감옥', 'source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
     'width': 1080, 'height': 1920, 'fps': 30, 'safe_rect': [100, 300, 880, 1220],
     'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'pitch': '-16Hz', 'rate': '+15%',
               'reason': '이번 제공 대본의 10~15% 빠른 낭독 지시 우선'},
     'sentence_gap_seconds': .13, 'comma_gap_seconds': .105, 'ending_seconds': 5,
     'target_duration_seconds': 118, 'maximum_duration_exclusive': 120,
     'timing_policy': '문장별 녹음과 지정 쉼표 호흡을 유지하고 실제 음성 길이에 맞춰 편집. 합성 후 속도 변경 및 목표 시간을 채우는 무음 추가 없음.',
     'scenes': scenes, 'shots': shots,
     'encoding': {'minimum_bytes': 45000000, 'maximum_bytes': 50000000, 'target_bytes': 47500000,
                  'nominal_video_kbps': 3100, 'audio_kbps': 128, 'mode': 'H.264 VBR 2-Pass'},
     'exports': {'video': 'scp_document_ep34_scp5959_01.mp4', 'thumbnail': 'thumbnail_ep34_scp5959_01.png'}}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join(' '.join(s['text'] for s in scene['sentences']) for scene in scenes)+'\n', encoding='utf-8')
(root / 'narration_delivery_01.txt').write_text('\n\n'.join('\n'.join(s['spoken'] for s in scene['sentences']) for scene in scenes)+'\n', encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
shutil.copy2(base / '.tools/production/field_files/common_01/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep185_audio_01.py').read_text(encoding='utf-8')
audio = audio.replace('scp_document/shorts/scp_3143', 'scp_document/shorts/scp_5959').replace('EP18.5', 'EP34')
audio = audio.replace("        items.append({**sentence", "        if scene['id'] == 1 and number == 2:\n            label += '_r04'\n        items.append({**sentence", 1)
audio = audio.replace("        assert len(display_parts) == len(part_bounds), item['label']", "        if item['scene'] == 1 and item['sentence'] == 2:\n            part_bounds = [(part_bounds[0][0], part_bounds[-1][1])]\n        assert len(display_parts) == len(part_bounds), item['label']", 1)
audio = audio.replace("mapping = {1: [1, 3], 2: [1, 3], 3: [1, 4], 4: [1, 3], 5: [1, 2, 3], 6: [2], 7: [2]}",
                      "mapping = {1: [1, 3], 2: [1, 2], 3: [1, 2], 4: [1, 2], 5: [1, 2], 6: [1, 2]}")
audio = audio.replace("    cuts.append(allocation['end_frame'])", "    cuts.append(allocation['end_frame'])\n    if scene['id'] in (5, 6):\n        cuts = [allocation['start_frame'], round(speech[0]['parts'][1]['start']*fps),\n                round((speech[0]['end']+speech[1]['start'])/2*fps), allocation['end_frame']]", 1)
(base / '.tools/production/ep5959_audio_01.py').write_text(audio, encoding='utf-8')
print('EP34 원문과 문장별 녹음을 준비하는 단계 :: ', len(scenes), len(shots), sum(len(s['sentences']) for s in scenes), flush=True)
