import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_023'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/58cfb2d7-56f5-41d5-a845-eb9e7f0dc490/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'나레이션:\s*(.*?)\s*음향:', original, re.S)
if len(blocks) != 22:
    raise RuntimeError('나레이션 컷 수 확인 필요: ' + str(len(blocks)))
titles = ['죽음을 예고하는 검은 마견', '교도소에 나타난 검은 형체', '흉악범들과의 최초 조우', '교도소를 질주하는 검은 마견', '교도소 전체의 집단 노출', '죽음을 기다리는 365일', '128명의 동시 사망', '아무도 남지 않은 교도소']
counts = [3, 3, 3, 3, 3, 2, 2, 3]
names = ['entity', 'ash_evidence', 'prison', 'cctv', 'walking', 'sprint', 'inmates', 'cell_door', 'phasing', 'control_run', 'leap', 'basement', 'surveillance', 'reflections', 'exposure', 'seasons', 'countdown', 'anniversary', 'forensics', 'closure', 'empty_block', 'last_sighting']
labels = ['SCP-023 — BLACK SHUCK', '시선 접촉 종료 · 정확히 1년 뒤', '고위험 교도소 · 수감자 128명', '사건 발생 당일 · AM 02:13', '개체 식별 완료 · 어깨 높이 1.5m', '비정상적인 이동 속도 감지', '최초 수감자 목격 기록', '철창 앞에 멈춰 선 검은 마견', '물리적 장애물 관통 · 통과 물질 소각', '중앙 통제동 침입', '상층 격리구역 돌파', '교도소 전역 비상경계', '중앙 감시 시스템 이상 발생', '반사 표면 변칙 현상 발생', 'AM 02:17 · 집단 시선 접촉 종료', '사건 발생 이후 · 지나가는 계절', '사건 발생 1주년 · 남은 시간 24시간 미만', '정확히 1년 뒤 · AM 02:17', '수감자 생존자 0명 · 내부에 남은 재', '시설 운영 영구 중단', '수용 인원 0명', '시선을 마주치지 마십시오.']
scenes, shots = [], []
offset = 0
for scene_id, (title, count) in enumerate(zip(titles, counts), 1):
    scenes.append({'id': scene_id, 'title': title, 'start': 0, 'end': 0, 'lines': [b.strip() for b in blocks[offset:offset + count]]})
    for i in range(offset, offset + count):
        stem = 'shot_' + str(i + 1).zfill(2) + '_' + names[i] + '_01'
        shot = {'id': i + 1, 'scene': scene_id, 'name': names[i], 'label': labels[i], 'start': 0, 'end': 0, 'frames': 0, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'narration': blocks[i].strip()}
        shots.append(shot)
    offset += count
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.23', 'subtitle': 'SCP-023 — 검은 마견', 'tagline': '1년 뒤, 교도소는 비어 있었다', 'episode': '23', 'scp_number': '023', 'revision': '01',
    'duration_seconds': 150, 'target_duration_seconds': None, 'maximum_duration_seconds': 170, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+0%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.0},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 8, 'image_count': 22, 'cuts_per_scene': counts, 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'reuse_same_image_across_cuts': False},
    'audio_policy': {'direct_dialogue': False, 'entity_voice': False, 'duck_music_under_speech': True, 'natural_pacing_first': True, 'fill_to_fixed_duration': False, 'forced_speedup': False, 'latest_user_instruction': '최대 2분 50초. 자연스러운 낭독과 흐름 우선. 어색한 강제 축약·가속과 목표 길이를 채우는 늘이기 없음.'},
    'scenes': scenes, 'shots': shots, 'dialogue': [], 'deliverables': {'final': 'exports/scp_document_ep23_scp023_01.mp4'},
    'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'attribution': {'work': 'SCP-023', 'author': 'Pig_catapult', 'source': 'https://scp-wiki.wikidot.com/scp-023', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '산악 교도소, 수감자 128명과 관계자들의 집단 노출, 모든 화면·반사체의 동시 시선 접촉과 1년 뒤 동시 사망은 제공 대본의 독립 창작 사건이다.'}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-023': '에스씨피 공이삼'}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_019/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep017_audio_01.py').read_text(encoding='utf-8')
audio = 'import math\n' + audio[:audio.index('\ndialogues = []')].replace('scp_document/scp_017', 'scp_document/scp_023').replace('SCP-017', 'SCP-023')
audio += '\n' + (base / '.tools/production/ep023_audio_tail_01.py').read_text(encoding='utf-8')
(base / '.tools/production/ep023_audio_01.py').write_text(audio, encoding='utf-8')
print('EP23 원문과 자연스러운 낭독 설정 저장하는 단계 :: ', root, sum(len(b) for b in blocks), flush=True)
