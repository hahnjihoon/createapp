import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_017'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/e9f12d39-daf9-4f19-8b61-a21fa46bd7c0/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'나레이션 \(중후한 남자 목소리\):\s*“(.*?)”', original, re.S)
if len(blocks) != 7:
    raise RuntimeError('나레이션 장면 수 확인 필요: ' + str(len(blocks)))
titles = ['31년 만에 도착한 구조 신호', '그림자를 집어삼키는 존재', '소멸 공간 탐사 프로젝트', '그림자 속으로', '사라진 것들의 세계', '잊혀진 생존자들', '그들은 아직도 기다리고 있다']
scenes = []
for i, (title, block) in enumerate(zip(titles, blocks), 1):
    lines = [line.strip() for line in re.split(r'(?<=[.!?])\s+(?=[가-힣A-Z0-9])', block.strip()) if line.strip()]
    scenes.append({'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': lines})
definitions = [
    (1, 'radio_room', '31년 만에 수신된 구조 신호'), (1, 'receiver', '발신 위치 · 확인 불가'),
    (2, 'entity', 'SCP-017 — SHADOW PERSON'), (2, 'chamber', '모든 방향에서 빛을 조사하는 격리실'), (2, 'metal_test', '그림자가 닿는 순간 · 대상 흡수'),
    (3, 'assembly', 'PROJECT: DARK INTERIOR'), (3, 'probe', '직경 20cm · 구체형 무인 탐사구'), (3, 'control', 'CLASSIFIED EXPERIMENT'),
    (4, 'deployment', '그림자 접근 · 실험 개시'), (4, 'absorption', '대상 흡수 · 통신 두절'), (4, 'restored', '14초 후 · 영상 신호 복구'),
    (5, 'interior', 'UNKNOWN ENVIRONMENT'), (5, 'debris', '과거 흡수된 실험 물체'), (5, 'settlement', '암흑 속의 임시 거주 시설'),
    (6, 'transmitter', 'DISTRESS SIGNAL DETECTED'), (6, 'survivors', 'PERSONNEL STATUS: UNKNOWN'), (6, 'lights', '예상보다 훨씬 많은 불빛'),
    (7, 'archive', '31년 전 실종 기록 대조'), (7, 'final_entity', 'SCP-017 — CONTAINED'), (7, 'last_survivor', 'RESCUE OPERATION: SUSPENDED')
]
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.21', 'subtitle': 'SCP-017 — 그림자 인간', 'tagline': '그림자 너머에서 도착한 구조 신호',
    'episode': '21', 'scp_number': '017', 'revision': '01', 'duration_seconds': 135, 'target_duration_seconds': 135, 'maximum_duration_seconds': 140,
    'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.0, 'extra_sentence_pause_seconds': .042},
    'encoding': {'codec': 'libx264', 'mode': 'CRF 21; compress only if over limit', 'max_size_bytes': 50000000, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 7, 'image_count': 20, 'cuts_per_scene': [2, 3, 3, 3, 3, 3, 3], 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'reuse_same_image_across_cuts': False},
    'audio_policy': {'scene_gap_seconds': .14, 'fill_to_fixed_duration': False, 'never_slow_voice': True, 'duck_music_under_speech': True, 'direct_dialogue': False, 'entity_voice': False, 'ending_distress_signal_only': True},
    'scenes': scenes, 'dialogue': [], 'shot_definitions': [{'id': i, 'scene': scene, 'name': name, 'label': label} for i, (scene, name, label) in enumerate(definitions, 1)], 'shots': [],
    'deliverables': {'final': 'exports/scp_document_ep21_scp017_01.mp4'}, 'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'attribution': {'work': 'SCP-017', 'author': 'Sam Swicegood (CityToast)', 'source': 'https://scp-wiki.wikidot.com/scp-017', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '암흑 내부 탐사, 14초 후 신호 복구, 31년 전 요원과 생존자 거주 시설은 제공 대본의 독립 창작 사건이다.'}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-017': '에스씨피 공일칠'}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_3000/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep18901_audio_01.py').read_text(encoding='utf-8').replace('scp_document/scp_18901', 'scp_document/scp_017').replace('SCP-18901', 'SCP-017').replace('EP20', 'EP21')
(base / '.tools/production/ep017_audio_01.py').write_text(audio, encoding='utf-8')
print('EP21 원문과 제작 설정 저장하는 단계 :: ', root, [len(' '.join(s['lines'])) for s in scenes], flush=True)
