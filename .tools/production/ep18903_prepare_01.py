import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_18903'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/4ee7d5b0-39a6-426e-873f-4181a6e2d533/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'^"(.+)"\s*$', original, re.M)
if len(blocks) != 6:
    raise RuntimeError('나레이션 장면 수 확인 필요: ' + str(len(blocks)))
titles = ['텅 빈 요람', '비 오는 밤의 방문자', '보호 본능이라는 덫', '입 안의 검은 공허', '남겨진 흔적', '다음 발견자']
bounds = [0, 18, 38, 58, 83, 106, 130]
names = ['abandoned_nursery', 'entity_analysis', 'rainy_house', 'first_contact', 'rejected_bottle', 'ignored_call', 'void_mouth', 'wall_shadows', 'empty_sofa', 'investigation', 'mass_analysis', 'foggy_bus_stop', 'next_woman']
labels = ['폐쇄된 산부인과 · 신생아실', 'SCP-18903 · 인간 모방형 포식 개체', '사건 기록 18903-A', '최초 접촉 · 판단력 변화', '먹이 거부 · 보호 행동 유도', '인지적 영향 확대', '울음 정지 · 포식 시작', '변칙적 흡입 현상', '생체 신호 소실', '피해자 상태 · 사망 추정', '질량 변화 없음 · 흡입된 물질의 행방 불명', '다른 지역 · 동일한 울음', '현재 위치 불명 · 미확보']
scene_ids = [1, 1, 2, 2, 3, 3, 4, 4, 4, 5, 5, 6, 6]
scenes = [{'id': i + 1, 'title': titles[i], 'start': bounds[i], 'end': bounds[i + 1], 'lines': re.split(r'(?<=[.!?])\s+', block)} for i, block in enumerate(blocks)]
p = {'episode': '23', 'scp_number': '18903', 'revision': '01', 'title': 'SCP 기밀 다큐멘터리 EP.23', 'subtitle': 'SCP-18903 텅 빈 요람', 'tagline': 'THE HOLLOW CRADLE', 'duration_seconds': 130, 'maximum_duration_seconds': 140, 'width': 1080, 'height': 1920, 'fps': 30, 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1150}, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'shots': [], 'encoding': {'max_size_bytes': 50000000}, 'deliverables': {'final': 'exports/scp_document_ep23_scp18903_01.mp4', 'thumbnail': 'exports/thumbnail_ep23_scp18903_01.png'}, 'production_notes': ['원문 영상 표기의 EP22는 기존 SCP-2000과 중복되므로 EP23으로 정리', '원문 나레이션은 수정·추가·생략 없이 사용', '복구된 세계의 공식 연도 2026년 배경', '정상 외형과 포식 상태를 별도 이미지로 구분', '실제 수유·신체 노출·신체 훼손 없이 그림자로 소실을 표현', '안전영역을 지키는 썸네일을 영상과 함께 제공'], 'continuity': {'woman': '32세 서양인 여성, 밤색 머리 낮게 느슨하게 묶음. 토프색 라운드넥 가디건, 연회색 하이넥 긴팔 상의, 남색 바지.', 'entity': '창백한 피부, 짙은 검은 눈동자. 회백색 긴팔 아기옷과 아이보리색 담요. 평상시에는 평범한 아기 외형. 포식 시 입 내부만 무반사 검은 공허.', 'basket': '밝은 라탄 바구니와 아이보리색 담요', 'house': '2026년 교외 주택, 따뜻한 황갈색 거실, 회색 소파와 황동 벽시계, 창밖의 폭우'}}
for i, (name, label, scene) in enumerate(zip(names, labels, scene_ids), 1):
    p['shots'].append({'id': i, 'scene': scene, 'name': name, 'label': label, 'image': 'images/shot_' + str(i).zfill(2) + '_' + name + '_01.png', 'clip': 'clips/shot_' + str(i).zfill(2) + '_' + name + '_01.mp4'})
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-18903': '에스씨피 일팔구공삼'}, ensure_ascii=False, indent=2), encoding='utf-8')
logo = base / 'scp_document/scp_2000/references/scp_logo_01.png'
if logo.exists() and not (root / 'references/scp_logo_01.png').exists():
    shutil.copy2(logo, root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep18902_audio_01.py').read_text(encoding='utf-8').replace('scp_document/scp_18902', 'scp_document/scp_18903').replace('EP21', 'EP23')
(base / '.tools/production/ep18903_audio_01.py').write_text(audio, encoding='utf-8')
print('EP23 원문과 인물 연속성 준비하는 단계 :: ', root, [len(' '.join(s['lines'])) for s in scenes], flush=True)
