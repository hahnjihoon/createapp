import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_18905'
for directory in ['audio', 'images', 'references', 'prompts', 'exports', '.production']:
    (root / directory).mkdir(parents=True, exist_ok=True)
source = Path('C:/Users/ais_j/.codex/attachments/8e377027-9300-4875-82cd-1c0428d194a3/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(source, encoding='utf-8')
parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
scenes = []
for index in range(1, len(parts), 3):
    number, title, body = int(parts[index]), parts[index+1], parts[index+2]
    if number == 12:
        continue
    section = body[body.index('나레이션'):]
    blocks = re.findall('“(.*?)”', section, re.S)
    units = []
    line_number = 0
    for block_index, block in enumerate(blocks):
        if number == 11 and block_index == 1:
            units.append({'type': 'pause', 'duration': 1.05})
        for line in re.split(r'\n\s*\n', block.strip()):
            text = ' '.join(line.split())
            line_number += 1
            units.append({'type': 'narration', 'line': line_number, 'text': text})
    scenes.append({'id': number, 'title': title, 'units': units})
assert len(scenes)==11 and all(s['units'] for s in scenes)
p = {'series': 'SCP: FIELD FILES', 'episode': '02', 'scp_number': '18905', 'revision': '01', 'title': 'SCP: FIELD FILES EP.02 — SCP-18905', 'subtitle': '문이 없는 집', 'english_title': 'THE HOUSE WITHOUT A DOOR', 'tagline': '그곳에서 나온 사람은 누구인가', 'object_class': 'EUCLID', 'width': 3840, 'height': 2160, 'fps': 30, 'minimum_duration': 600, 'maximum_duration': 900, 'source_target_duration': 825, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'timing_policy': '원문과 현재 음색·속도를 유지하고 실제 낭독 길이에 맞춰 편집. 일반 음성 사이 2초 미만. 15분 미만.', 'visual_policy': '일렁임·워핑·떨림·줌 없이 새 장면으로 전환. 일반 4~8초, 긴박한 장면 2~4초를 우선. 동일 이미지 반복 금지.', 'scenes': scenes, 'deliverables': {'final': 'exports/scp_field_files_ep02_scp18905_01.mp4', 'thumbnail': 'exports/thumbnail_field_ep02_scp18905_01.png'}, 'encoding': {'codec': 'H.264/AAC', 'quality': 'CRF20', 'size_policy': '가로형 4K 장편 품질 기준'}, 'continuity': {'ethan': 'EP.01과 동일 인물 ETHAN_COLE_FA027. SCENE07부터 오른쪽 소매 찢김. 마지막 사무실에서는 검은 셔츠 착용, 찢어진 재킷은 의자에 걸려 있음.', 'house': '1920~1930년대 2층 회백색 목조주택, 정면 1층 창문 2개·2층 3개, 짙은 회색 지붕과 굴뚝 1개. 출입문 없음. 이번 대본의 명시적 외형 설정 우선.', 'michael': '실종 당시 34세 모습의 동일 인물, 녹색 산림 관리원 재킷·베이지 셔츠·갈색 바지, 오른쪽 턱 아래 작은 흉터. 구조 전후·두 인물 동일 얼굴.'}}
(root / 'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
aliases = {'SCP-18904': '에스씨피 일팔구공사', 'SCP-18905': '에스씨피 일팔구공오', 'Euclid': '유클리드', '2026년': '이천이십육 년', '2003년': '이천삼 년', '23년': '이십삼 년', '57세': '쉰일곱 살', '12미터': '십이 미터', '16시간': '십육 시간', '3시 17분': '세 시 십칠 분', '1층': '일 층', '2층': '이 층'}
(root/'pronunciation_01.json').write_text(json.dumps(aliases,ensure_ascii=False,indent=2),encoding='utf-8')
fixed = base/'.tools/production/field_files/characters/ETHAN_COLE_FA027'
shutil.copy2(fixed/'identity_master_01.png',root/'references/character_master_01.png')
shutil.copy2(fixed/'profile_01.txt',root/'references/ETHAN_COLE_FA027_profile_01.txt')
logos = list((base/'scp_document').glob('*/references/scp_logo_01.png'))
if not logos:
    raise RuntimeError('기존 SCP 로고 원본 확인 필요')
shutil.copy2(logos[0],root/'references/scp_logo_01.png')
lines=[u['text'] for s in scenes for u in s['units'] if u['type']=='narration']
print('FIELD FILES 2화 원문 준비하는 단계 :: ',[(s['id'],sum(u['type']=='narration' for u in s['units'])) for s in scenes],len(lines),sum(len(re.sub(r'\s','',line)) for line in lines),flush=True)
