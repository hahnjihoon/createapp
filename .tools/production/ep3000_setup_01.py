import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_3000'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
attachment = Path('C:/Users/ais_j/.codex/attachments/8c9ef314-185e-4488-bff4-f5b78e9e9a30/Pasted text.txt')
original = attachment.read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'"([^\"]+)"', original)
if len(blocks) != 8:
    raise RuntimeError('원문 나레이션 문단 수 확인 필요: ' + str(len(blocks)))
groups = blocks[:6] + [' '.join(blocks[6:])]
titles = ['벵골만의 끝없는 생명체', '기억을 변질시키는 관측', '일곱 번째 자리', '같은 얼굴을 기억하는 사람들', '1971년의 실종자', '비어 가는 자신의 기억', '심연에 남은 인생']
scenes = [{'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': re.split(r'(?<=[.!?])\s+', text.strip())} for i, (title, text) in enumerate(zip(titles, groups), 1)]
if re.sub(r'\s+', ' ', ' '.join(' '.join(scene['lines']) for scene in scenes)).strip() != re.sub(r'\s+', ' ', ' '.join(blocks)).strip():
    raise RuntimeError('원문 나레이션 일치 확인 필요')
definitions = [
    (1, 'horizon', '벵골만 · 발견 1971년'),
    (1, 'descent', '추정 길이 600–900km · 전체 미확인'),
    (2, 'secretion', 'CLASS VIII · 기억 손실 및 변질'),
    (2, 'biochem', 'Y-909 · 기억소거제 제조에 활용'),
    (3, 'launch', '특별 조사 기록 3000-19'),
    (3, 'seventh_place', '탑승 인원 6명 · 일곱 번째 빈자리'),
    (4, 'bunk', '주인이 없는 자리'),
    (4, 'first_memory', '외부 기억 · 창작 재연'),
    (4, 'faces', '여섯 명의 기억 · 동일한 얼굴'),
    (5, 'archive', '1971년 · 실종자 얼굴 일치'),
    (5, 'fishing1971', '1971년 벵골만 · 창작 사건 재구성'),
    (6, 'quarantine', '자전적 기억 손실'),
    (6, 'second_memory', '외부 기억의 유입 추정'),
    (7, 'ward', '동일한 해안과 소녀 · 기억 축적 가설'),
    (7, 'last_eye', '기억 변질의 원리: 불명'),
]
p = {'title': 'SCP 기밀 다큐멘터리 EP.19', 'subtitle': 'SCP-3000 — 아난타셰샤', 'tagline': '벵골만의 심연에 떠다니는 잊힌 인생', 'episode': '19', 'scp_number': '3000', 'revision': '01', 'duration_seconds': 132, 'target_duration_seconds': 132, 'maximum_duration_seconds': 140, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC', 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.0, 'extra_sentence_pause_seconds': .042, 'direction': '기존 시리즈와 동일한 한국어 남성, 원문 나레이션 보존, 대사 없음.'},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 7, 'image_count': 15, 'cuts_per_scene': [2, 2, 2, 3, 2, 2, 2], 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'camera_motion': '느린 접근과 안정적인 수평 이동, 미세한 수중 부유물과 빛의 산란', 'crew_count': 6, 'physical_seventh_crew_member': False, 'memory_palette': '따뜻한 금색과 자연광', 'reality_palette': '차가운 청록·남색·심해의 흑암', 'entire_entity_visible': False},
    'audio_policy': {'scene_gap_seconds': .14, 'fill_to_fixed_duration': False, 'never_slow_voice': True, 'duck_music_under_speech': True, 'music_loudness_before_ducking_lufs': -29, 'direct_dialogue': False, 'entity_voice': False},
    'scenes': scenes, 'dialogue': [], 'shot_definitions': [{'id': i, 'scene': scene, 'name': name, 'label': label} for i, (scene, name, label) in enumerate(definitions, 1)], 'shots': [], 'deliverables': {'final': 'exports/scp_document_ep19_scp3000_01.mp4'}, 'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'continuity': {'entity': '머리 지름 약 2.5m의 거대한 곰치형 단일 머리. 짙은 회색의 가죽 같은 거칠고 주름진 피부, 길고 넓은 턱, 작고 깊게 들어간 검고 어두운 눈. 눈 아래 세 갈래의 옅은 회색 주름. 머리 뒤의 몸통은 굵어지며 일부 지름 약 10m. 길이 추정 600–900km, 몸체 끝과 전체 모습은 보이지 않는다. 머리 하나, 뿔·다리·날개·등가시 없음.', 'submersible': '길이 약 9m의 6인승 심해 조사 잠수정. 무광 흰색과 짙은 청록색의 원통형 압력 선체, 작은 원형 관측창, 노란 손잡이와 레일, 앞쪽 두 개의 백색 탐조등, 하부의 짧은 조작팔. 표식과 문구 없음.', 'research_ship': '약 90m 길이의 재단 조사선, 짙은 청록색 선체와 흰 상부 구조, 주황색 선미 A프레임 크레인, 회색 갑판. 표식 없음.',
    'crew': [
        {'id': 'A', 'appearance': '서양인 남성 40세, 짧고 단정한 짙은 갈색 머리, 면도한 얼굴, 회색 눈. 남색 조사 작업복, 무기명 회색 출입증, 검은 손목시계.'},
        {'id': 'B', 'appearance': '서양인 여성 36세, 적갈색 머리를 땋아 뒤로 묶음, 주근깨와 녹색 눈. 같은 남색 작업복과 무기명 회색 출입증.'},
        {'id': 'C', 'appearance': '서양인 남성 48세, 건장한 체형, 민머리와 짧은 회색 수염, 검은 직사각 안경. 같은 남색 작업복과 무기명 회색 출입증.'},
        {'id': 'D', 'appearance': '서양인 여성 32세, 짧은 검은 단발, 각진 턱과 갈색 눈. 같은 남색 작업복과 무기명 회색 출입증.'},
        {'id': 'E', 'appearance': '흑인 미국인 남성 31세, 짧은 곱슬머리와 면도한 얼굴, 갈색 눈. 같은 남색 작업복과 무기명 회색 출입증.'},
        {'id': 'F', 'appearance': '서양인 남성 50세, 짧은 금회색 머리와 단정한 콧수염, 푸른 눈. 같은 남색 작업복과 무기명 회색 출입증.'}],
    'exterior_wardrobe': '갑판 이동 장면에서만 같은 작업복 위에 주황색 구명조끼를 착용한다.', 'fisherman': '벵골 지역 남성 43세, 짙은 피부, 옆으로 넘긴 짧은 검은 머리, 두꺼운 검은 콧수염, 넓은 코, 왼쪽 눈썹의 작은 끊긴 흉터. 바랜 크림색 면 셔츠와 청록색 체크 룽기, 맨발. 기억 장면과 과거 흑백 기록 사진의 얼굴 동일.', 'daughter': '벵골 지역 소녀 7세, 검은 머리를 두 갈래로 땋음, 갈색 눈, 무릎 아래 길이의 노란 면 원피스, 맨발. 해안의 평화로운 기억에만 등장하며 실제 잠수함과 병동에는 나타나지 않는다.'},
    'attribution': {'work': 'SCP-3000', 'author': 'A Random Day, djkaktus, and Joreth', 'source': 'https://scp-wiki.wikidot.com/scp-3000', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '3000-19 조사팀 여섯 명과 일곱 번째 동료의 기억, 특정 실종 어부와 딸, 구조 후 기억 침입과 축적 가설은 제공 대본 기반의 독립 창작 사건. 기억 축적은 공식 확정 설정으로 제시하지 않는다.', 'fact_notes': ['벵골만의 거대한 곰치형 개체, 추정 길이 600–900km, 머리 약 2.5m와 몸통 일부 약 10m, 1971년 발견, Class VIII 인지재해와 Thaumiel 분류, 기억 손실과 변질, Y-909의 기억소거제 활용은 원작에 근거한다.', '실종 어부 한 사람의 신원과 과거 기억은 제공 대본의 창작 인물이며 실제 원작 사건 기록의 재현이라 주장하지 않는다.']}}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-3000': '에스씨피 삼천', '1971년': '천구백칠십일 년', 'SCP': '에스씨피'}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_682/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep682_audio_01.py').read_text(encoding='utf-8').replace('scp_document/scp_682', 'scp_document/scp_3000').replace('SCP-682', 'SCP-3000').replace('EP18', 'EP19')
(base / '.tools/production/ep3000_audio_01.py').write_text(audio, encoding='utf-8')
print('EP19 원문 나레이션·연속성 설정 저장하는 단계 :: ', root, sum(len(' '.join(s['lines'])) for s in scenes), flush=True)
