import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_2000'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/1b6b7fd9-6703-493d-884c-32300268b11c/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'\n나레이션\s*\n(.*?)\n배경음 및 효과음:', original, re.S)
if len(blocks) != 6:
    raise RuntimeError('나레이션 장면 수 확인 필요: ' + str(len(blocks)))
titles = ['인류가 사라진 이후', '인간을 생산하는 공장', '라자로 프로젝트', '지구를 다시 건설하다', '존재하지 않았던 역사', '확보, 격리, 보호']
bounds = [0, 25, 53, 80, 111, 142, 170]
names = ['extinct_city', 'yellowstone_entrance', 'underground_complex', 'genetic_archive', 'replication_factory', 'first_staff', 'anomaly_verification', 'restoration_baseline', 'reconstruction_workforce', 'city_rebuilding', 'infrastructure', 'rebuilt_civilization', 'earth_lights_restored', 'memory_reconstruction', 'history_archive', 'ordinary_2026', 'foundation_restored', 'scp173_containment', 'scp682_observation', 'standby_archive']
labels = ['2080년 · 인류 절멸 이후', '옐로스톤 · 숨겨진 승강기', '인류 문명 재건을 위한 지하 산업시설', '인류의 유전자·신경계 기록', '50만 대의 인간 복제 장치', '절멸 닷새 뒤 · 첫 재단 인원 복원', 'SCP-18902 변칙 활동 종료 확인', '시간은 흐르고 · 문명을 다시 만든다', '라자로-01 · 첫 재건 인력 투입', '폐허의 해체와 도시 재건', '식량·전력·수도·산업 기반 복구', '50년에 걸친 문명 재건', '다시 켜진 지구의 불빛', '과거의 기억 주입 · 재건 기억 소거', '실제 2130년 · 공식 달력 2026년', '복구된 세계 · 평범한 일상', '재단 지휘체계 복원', 'SCP-173 · 재격리', 'SCP-682 · 외부 관측구역', '다시 비상 대기 상태로']
scene_ids = [1] * 3 + [2] * 3 + [3] * 3 + [4] * 4 + [5] * 3 + [6] * 4
scenes = [{'id': i + 1, 'title': titles[i], 'start': bounds[i], 'end': bounds[i + 1], 'lines': [line.strip() for line in block.splitlines() if line.strip()]} for i, block in enumerate(blocks)]
p = {'episode': '22', 'scp_number': '2000', 'revision': '01', 'title': 'SCP 기밀 다큐멘터리 EP.22', 'subtitle': 'SCP-2000 데우스 엑스 마키나', 'tagline': '제2부 — 신이 되어버린 인간', 'duration_seconds': 170, 'width': 1080, 'height': 1920, 'fps': 30, 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1150}, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'shots': [], 'encoding': {'max_size_bytes': 50000000}, 'deliverables': {'final': 'exports/scp_document_ep22_scp2000_01.mp4'}, 'continuity': {'previous_episode': 'EP21 SCP-18902 유니버스 26', 'extinction_year': 2080, 'maximum_population': 27000000000, 'extinction_population': 0, 'first_replicated_staff_days': 5, 'reconstruction_complete_actual_year': 2130, 'official_calendar_year': 2026, 'time_travel': False, 'previous_survivors': False, 'restoration_protocol': 'CYA-009', 'reconstruction_project': 'LAZARUS-01', 'subsequent_episodes': '복구된 세계에서 진행'}}
for i, (name, label, scene) in enumerate(zip(names, labels, scene_ids), 1):
    p['shots'].append({'id': i, 'scene': scene, 'name': name, 'label': label, 'image': 'images/shot_' + str(i).zfill(2) + '_' + name + '_01.png', 'clip': 'clips/shot_' + str(i).zfill(2) + '_' + name + '_01.mp4'})
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-18902': '에스씨피 일팔구공이', 'SCP-2000': '에스씨피 이천', '2080년': '이천팔십 년', '2026년': '이천이십육 년', '50만 대': '오십만 대', '10만 명': '십만 명', '50년': '오십 년', '라자로-01': '라자로 공일'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
for source, target in [('images/shot_16_earth_without_us_01.png', 'city_reference_01.png'), ('images/shot_19_scp2000_activation_01.png', 'facility_reference_01.png'), ('references/scp_logo_01.png', 'scp_logo_01.png')]:
    if not (root / 'references' / target).exists():
        shutil.copy2(base / 'scp_document/scp_18902' / source, root / 'references' / target)
audio = (base / '.tools/production/ep18902_audio_01.py').read_text(encoding='utf-8').replace('scp_document/scp_18902', 'scp_document/scp_2000').replace('EP21', 'EP22')
(base / '.tools/production/ep2000_audio_01.py').write_text(audio, encoding='utf-8')
print('EP22 연결 설정과 원문 준비하는 단계 :: ', root, sum(len(' '.join(s['lines'])) for s in scenes), flush=True)
