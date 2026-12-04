import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_093'
for folder in ['audio', 'images', 'references', 'prompts', 'exports', '.production']:
    (root / folder).mkdir(parents=True, exist_ok=True)
source_path = Path('C:/Users/ais_j/.codex/attachments/06a85c3d-96a9-4a6c-b4a1-ea110233ed47/Pasted text.txt')
source = source_path.read_text(encoding='utf-8')
shutil.copy2(source_path, root / 'source_script_01.txt')
parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
scenes = []
for index in range(1, len(parts), 3):
    number, title, body = int(parts[index]), parts[index + 1], parts[index + 2]
    if number == 14:
        continue
    blocks = re.findall('“(.*?)”', body[body.index('나레이션'):], re.S)
    units = []
    for block in blocks:
        for paragraph in re.split(r'\n\s*\n', block.strip()):
            text = ' '.join(paragraph.split())
            if text:
                units.append({'type': 'narration', 'line': len(units) + 1, 'text': text, 'origin': 'provided_script'})
    scenes.append({'id': number, 'title': title, 'units': units})
project = {'series': 'SCP: FIELD FILES', 'episode': '03', 'scp_number': '093', 'revision': '01', 'title': 'SCP: FIELD FILES EP.03 — SCP-093', 'subtitle': '홍해의 물체', 'english_title': 'RED SEA OBJECT', 'tagline': '신을 믿었던 세계의 최후', 'object_class': 'EUCLID', 'width': 3840, 'height': 2160, 'fps': 30, 'minimum_duration': 600, 'maximum_duration': 1200, 'source_target_duration': 1160, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'deliverables': {'final': 'exports/scp_field_files_ep03_scp093_01.mp4', 'thumbnail': 'exports/thumbnail_field_ep03_scp093_01.png'}, 'encoding': {'codec': 'H.264/AAC', 'quality': 'CRF20', 'size_policy': '가로형 4K 장편 품질 기준'}, 'visual_policy': '서로 다른 실사풍 정지 장면과 자료 화면. 화면 전체 일렁임·워핑·떨림 없음. 일반 4~7초, 긴박한 장면 2~4초.', 'timing_policy': '원문 전체와 기존 음색·속도 보존. 필요한 경우 기존 단서 분석 해설을 보완. 일반 나레이션 사이 공백 2초 미만. 목표 19분 20초, 반드시 20분 미만.', 'adaptation': '청색·녹색·보라색·황색·적색은 SCP-093 원작 각색. 여섯 번째 탐사와 마지막 반전은 주인님 창작.'}
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-18905': '에스씨피 일팔구공오', 'SCP-093': '에스씨피 공구삼', '1968년': '천구백육십팔 년', '1972년': '천구백칠십이 년', '7.6센티미터': '칠 점 육 센티미터', '37명': '서른일곱 명', '110층': '백십 층', '1분 48초': '일 분 사십팔 초', '2층': '이 층', '1950년대': '천구백오십 년대', '74층': '칠십사 층'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
fixed = base / '.tools/production/field_files/characters/ETHAN_COLE_FA027'
shutil.copy2(fixed / 'identity_master_01.png', root / 'references/character_master_01.png')
shutil.copy2(fixed / 'profile_01.txt', root / 'references/ETHAN_COLE_FA027_profile_01.txt')
shutil.copy2(base / 'scp_document/video/scp_18905/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
for name, generated in [('world_master', 'exec-9c455061-19f4-4844-9b88-0a108ea40d7b.png'), ('disc_master', 'exec-b6ba160d-4a60-4f3e-b647-196e08cb8860.png'), ('thumbnail_background', 'exec-d83a5a4f-3616-47d3-aaed-92196703effc.png')]:
    shutil.copy2(Path('C:/Users/ais_j/.codex/generated_images/01a23510-5e60-7da0-9ebc-cef987fae388') / generated, root / ('references/' + name + '_01.png'))
audio = (base / '.tools/production/field02_audio_01.py').read_text(encoding='utf-8')
audio = audio.replace('scp_document/scp_18905', 'scp_document/video/scp_093').replace('if duration >= 900:', 'if duration >= 1200:').replace('15-minute maximum exceeded', '20-minute maximum exceeded')
audio = audio.replace("special.append({'type': 'mystery_card', 'start': round(cursor * 30) / 30, 'end': round(cursor * 30) / 30 + 1.5})", "special.append({'type': 'final_report', 'start': round(cursor * 30) / 30, 'end': round(cursor * 30) / 30 + 1.5})")
(base / '.tools/production/field03_audio_01.py').write_text(audio, encoding='utf-8')
print('FIELD FILES 3화 제작 원문 준비하는 단계 :: ', len(scenes), sum(len(s['units']) for s in scenes), flush=True)
