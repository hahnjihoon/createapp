import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_18904'
for directory in ['audio', 'images', 'references', 'prompts', 'exports', '.production']:
    (root / directory).mkdir(parents=True, exist_ok=True)
source = Path('C:/Users/ais_j/.codex/attachments/ca003101-4ff1-4c2e-b685-9ccd6219ebdb/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(source, encoding='utf-8')
profile = source[source.index('[PERMANENT CHARACTER PROFILE]'):source.index('3. SCP 객체 고정 설정')].strip()
(root / 'references/ETHAN_COLE_FA027_profile_01.txt').write_text(profile, encoding='utf-8')
parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
scenes = []
for index in range(1, len(parts), 3):
    number, title, body = int(parts[index]), parts[index + 1], parts[index + 2]
    if number == 15:
        continue
    blocks = re.findall('나레이션\\s*\\n+“(.*?)”', body, re.S)
    units = []
    line_number = 0
    for block_index, block in enumerate(blocks):
        if number == 8 and block_index == 1:
            units.append({'type': 'recording', 'duration': 30})
        for line in re.split(r'\n\s*\n', block.strip()):
            text = ' '.join(line.split())
            line_number += 1
            units.append({'type': 'narration', 'line': line_number, 'text': text})
            if number == 11 and text == '녹음기가 예고했던 시각이 도달했다.':
                units.append({'type': 'pause', 'duration': 1.05})
    scenes.append({'id': number, 'title': title, 'units': units})
assert len(scenes) == 14 and all(s['units'] for s in scenes)
p = {'series': 'SCP: FIELD FILES', 'episode': '01', 'scp_number': '18904', 'revision': '01', 'title': 'SCP: FIELD FILES EP.01 — SCP-18904', 'subtitle': '8분 뒤의 목소리', 'english_title': 'EIGHT MINUTES AHEAD', 'tagline': '아직 일어나지 않은 사건의 기록', 'width': 3840, 'height': 2160, 'fps': 30, 'minimum_duration': 600, 'source_target_duration': 1220, 'timing_policy': '실제 낭독 길이에 맞춰 편집. 일반 나레이션 사이 2초 미만. 원문의 30초 음성 기록과 15초 엔딩 유지.', 'visual_policy': '고정된 실사풍 이미지와 장면 전환. 일렁임·워핑·떨림·보간·줌 효과 없음. 주인님 후속 지시 우선.', 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'deliverables': {'final': 'exports/scp_field_files_ep01_scp18904_01.mp4', 'thumbnail': 'exports/thumbnail_field_ep01_scp18904_01.png'}, 'encoding': {'codec': 'H.264/AAC', 'quality': 'CRF20', 'size_policy': '장편 4K 품질 기준. 기존 쇼츠용 50MB 제한을 적용하지 않음.'}}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-18904': '에스씨피 일팔구공사', '27세': '스물일곱 살', '1990년대': '천구백구십 년대', '1998년 11월 14일': '천구백구십팔 년 십일 월 십사 일', '480초': '사백팔십 초', '30초': '삼십 초', '5미터': '오 미터', '8분': '팔 분', '12초': '십이 초', '1시': '한 시', '2분': '이 분', '10분': '십 분', '42분': '사십이 분', '45분': '사십오 분', '50분': '오십 분', '53분': '오십삼 분'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_095/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
print('FIELD FILES 원문과 고정 인물 설정 준비하는 단계 :: ', len(scenes), sum(u['type'] == 'narration' for s in scenes for u in s['units']), flush=True)
