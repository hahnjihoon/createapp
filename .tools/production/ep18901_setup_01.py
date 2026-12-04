import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_18901'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/6e50b9cc-143a-4336-97a1-4d45614a70f8/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'\n나레이션\s*\n(.*?)\n음향 연출', original, re.S)
if len(blocks) != 6:
    raise RuntimeError('나레이션 장면 수 확인 필요: ' + str(len(blocks)))
titles = ['두 대의 동일한 차량', '완벽하게 복제된 운송수단', '강제 운전 최면', '터널 끝에서 발견된 공간', '인간을 먹는 차원', '격리 불가능']
scenes = [{'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': [line.strip() for line in block.splitlines() if line.strip()]} for i, (title, block) in enumerate(zip(titles, blocks), 1)]
definitions = [
    (1, 'approach', '심야 · 지하주차장'), (1, 'cctv', '탑승 직후 · 흔적 없는 소실'), (1, 'real_car', '동일 시각 · 자택 차고의 실제 차량'),
    (2, 'comparison', '실제 차량과 복제 차량 · 완전 일치'), (2, 'interior', '개인의 기억까지 재현'), (2, 'airfield', '경비행기 형태의 포식기관'),
    (3, 'experiment', '통제 실험 · 탑승 직후 인지 억제'), (3, 'hypnosis', '눈은 떠 있지만 판단은 멈춘다'), (3, 'tunnel', '외부에서 관측할 수 없는 통로'),
    (4, 'living_tunnel', '벽면에서 확인된 생체 조직'), (4, 'cavern', '규모 미확인 · 거대한 공동'), (4, 'dissolve', '운송수단 해체 · 의식 회복'),
    (5, 'trapped', '고점도 생체 물질 · 이동 제한'), (5, 'sundew', '끈끈이주걱과 유사한 포획 방식'), (5, 'absorption', '생체 에너지 흡수 · 신호 약화'), (5, 'network', '하나의 생명체에 연결된 포식기관'),
    (6, 'containment', '격리 시도 · 개체 소실'), (6, 'robot', '무인 탐사 · 차원 진입 실패'), (6, 'global', '각지에서 계속되는 실종'), (6, 'last_car', '당신의 차가 맞습니까?')
]
p = {'title': 'SCP 기밀 다큐멘터리 EP.20', 'subtitle': 'SCP-18901 — 편도 운송수단', 'tagline': '당신이 타려는 차는, 정말 당신의 차입니까?', 'episode': '20', 'scp_number': '18901', 'revision': '01', 'duration_seconds': 135, 'target_duration_seconds': 135, 'maximum_duration_seconds': 140, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC', 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.0, 'extra_sentence_pause_seconds': .042, 'direction': '기존 시리즈와 동일한 낮고 중후한 한국어 남성. 원문 보존, 인물 대사 없음.'},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 6, 'image_count': 20, 'cuts_per_scene': [3, 3, 3, 3, 4, 4], 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'camera_motion': '안정적인 느린 접근과 수평 이동. 소실은 고정 시점의 순간 전환, 변형은 같은 컷 안의 상태 변화.', 'no_exterior_portal': True, 'no_whole_body': True, 'no_graphic_injury': True},
    'audio_policy': {'scene_gap_seconds': .14, 'fill_to_fixed_duration': False, 'never_slow_voice': True, 'duck_music_under_speech': True, 'direct_dialogue': False, 'entity_voice': False},
    'scenes': scenes, 'dialogue': [], 'shot_definitions': [{'id': i, 'scene': scene, 'name': name, 'label': label} for i, (scene, name, label) in enumerate(definitions, 1)], 'shots': [],
    'deliverables': {'final': 'exports/scp_document_ep20_scp18901_01.mp4'}, 'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'continuity': {'civilian': '백인 남성 42세. 짧고 약간 헝클어진 짙은 갈색 머리, 가벼운 수염, 검은 울 코트와 진회색 셔츠, 검은 숄더백, 검은 차량 열쇠.', 'test_subject': '백인 남성 33세. 짧은 밝은 갈색 머리, 면도한 얼굴, 회색 눈. 짙은 차콜색 긴소매 셔츠, 검은 바지, 검은 신체 카메라 하네스와 왼쪽 관자놀이의 작은 생체 센서. 차량 탑승부터 점액질 장면까지 동일.', 'pilot': '백인 남성 52세, 회색 짧은 머리, 베이지색 캡과 올리브색 비행 재킷, 갈색 가방.', 'blue_sedan': '짙은 청색의 브랜드 없는 현대적인 4도어 세단, 얇은 백색 LED 헤드램프, 작은 검은 수평 그릴, 은색 다섯 갈래 휠, 왼쪽 앞 펜더에 짧은 긁힘. 실제 차량과 복제 차량의 색상·흠집·번호판 모두 동일. 번호판 7XK-418은 편집 단계 삽입.', 'silver_sedan': '은회색의 브랜드 없는 4도어 세단, 검은 하단 그릴, 다섯 갈래 은색 휠, 검은 가죽 실내. 실험, 터널, 공동, 격리실과 무인 탐사에서 동일.', 'aircraft': '흰색과 회색의 단발 피스톤 경비행기. 낮은 날개, 앞쪽 검은 2엽 프로펠러, 청회색 얇은 측면 줄무늬, 고정식 삼륜 착륙장치. 복제기와 격납고 실제 기체는 동일.', 'interior': '낡은 검은 가죽 운전대의 10시 위치에 초승달 모양 마모. 호박색 바늘 계기판. 작은 가족 사진, 검은 뚜껑의 종이 커피컵. 브랜드와 글자 없음.', 'organ': '인간의 형태가 없는 거대한 내부 공동. 어두운 갈색의 젖은 섬유질 벽과 거대한 혈관 같은 관로, 황록색 반투명 점액 호수, 희미한 탁한 호박색 반사광, 곳곳에서 연결되는 커다란 터널. 붉은 피와 신체 훼손 없음. 본체 외부나 전체 규모는 공개하지 않는다.'},
    'attribution': {'work': 'SCP-18901 — 편도 운송수단', 'author': '자체 창작 콘텐츠 · 주인님 제공', 'source': 'https://scp-wiki.wikidot.com/', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': 'SCP 세계관을 기반으로 제작한 독자적인 비공식 창작 에피소드. 개체 설정, 사건, 등장인물과 스토리는 자체 창작이며 공식 SCP 위키에 등록된 개체로 소개하지 않는다.'}}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-18901': '에스씨피 일팔구공일'}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_3000/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep3000_audio_01.py').read_text(encoding='utf-8').replace('scp_document/scp_3000', 'scp_document/scp_18901').replace('SCP-3000', 'SCP-18901').replace('EP19', 'EP20')
(base / '.tools/production/ep18901_audio_01.py').write_text(audio, encoding='utf-8')
print('EP20 원문·인물·운송수단 설정 저장하는 단계 :: ', root, sum(len(' '.join(s['lines'])) for s in scenes), flush=True)
