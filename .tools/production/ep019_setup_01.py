import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_019'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/2741da82-0e31-49d0-8a39-a5d6e15e3a8e/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'나레이션:\s*(.*?)\s*음향:', original, re.S)
if len(blocks) != 20:
    raise RuntimeError('나레이션 컷 수 확인 필요: ' + str(len(blocks)))
titles = ['괴물을 만들어 내는 항아리', '진화하는 생명체', '공격을 멈춘 괴물들', '변화하는 격리시설', '사라진 격리실', '항아리 내부의 세계', '다음 격리 대상']
names = ['pot_hero', 'rim', 'emergence', 'specimens', 'incineration', 'resistance', 'control', 'shards', 'pattern', 'analysis', 'ceramic', 'inner_reveal', 'evacuation', 'contraction', 'empty_site', 'emergency', 'inside_room', 'swarm', 'engraving', 'observer']
labels = ['SCP-019 — THE MONSTER POT', '파괴 불가능한 고대 도자기', '0°C · 약 한 시간마다 출현', 'SCP-019-2 · 불안정한 신체 구조', '격리 대응 · 소각', '소각 저항성 확인', '공격 행동 중단', '도자기질 조각 수집', '반복되는 기하학적 구조', '격리실 공간 구조와 일치', '콘크리트에서 도자기로', '항아리 내부 · 격리실 관측', '인력 철수 · 격리 구역 봉쇄', '격리실 공간 수축', '격리실 소실 · 항아리 잔존', '무선 감시 영상 복구', '항아리 안에 존재하는 격리실', '복제 공간이 아닌 실제 격리실', '항아리 표면에 새겨진 격리실', '다음 격리 대상 · 관측실']
bounds = [0, 6, 12, 18, 24, 30, 36, 42, 48, 54, 60, 67, 74, 81, 88, 95, 102, 109, 115, 125, 135]
scenes, shots = [], []
for scene_id, title in enumerate(titles, 1):
    first, last = (scene_id - 1) * 3, min(scene_id * 3, 20)
    scenes.append({'id': scene_id, 'title': title, 'start': bounds[first], 'end': bounds[last], 'lines': [b.strip() for b in blocks[first:last]]})
for i, (name, label, narration) in enumerate(zip(names, labels, blocks), 1):
    stem = 'shot_' + str(i).zfill(2) + '_' + name + '_01'
    shot = {'id': i, 'scene': min(7, (i - 1) // 3 + 1), 'name': name, 'label': label, 'start': bounds[i - 1], 'end': bounds[i], 'frames': (bounds[i] - bounds[i - 1]) * 30, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'narration': narration.strip()}
    if name in ['emergence', 'ceramic', 'contraction', 'engraving', 'observer']:
        shot['end_image'] = 'references/' + name + '_after_01.png'
    if name == 'contraction':
        shot['mid_image'] = 'references/contraction_middle_01.png'
    revised = shot['image'].replace('_01.png', '_02.png')
    if name in ['specimens', 'pattern', 'inside_room', 'swarm', 'observer'] and (root / revised).exists():
        shot['image'] = revised
    shots.append(shot)
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.22', 'subtitle': 'SCP-019 — 괴물 항아리', 'tagline': '항아리는 자신을 가두는 공간을 삼키고 있었다', 'episode': '22', 'scp_number': '019', 'revision': '01',
    'duration_seconds': 135, 'target_duration_seconds': 135, 'maximum_duration_seconds': 140, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.07},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 7, 'image_count': 20, 'cuts_per_scene': [3, 3, 3, 3, 3, 3, 2], 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'reuse_same_image_across_cuts': False},
    'audio_policy': {'direct_dialogue': False, 'entity_voice': False, 'duck_music_under_speech': True, 'final_one_second_silence': True, 'fixed_script_timeline': True},
    'scenes': scenes, 'shots': shots, 'dialogue': [], 'deliverables': {'final': 'exports/scp_document_ep22_scp019_01.mp4'},
    'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'attribution': {'work': 'SCP-019', 'author': 'Sophia Light', 'source': 'https://scp-wiki.wikidot.com/scp-019', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '도자기 조각 수집, 공간 문양, 격리실 재질 변화와 수축, 내부 격리실과 관측실 문양은 제공 대본의 독립 창작 사건이다.'}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_017/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep017_audio_01.py').read_text(encoding='utf-8')
audio = audio[:audio.index('\ndialogues = []')].replace('scp_document/scp_017', 'scp_document/scp_019').replace('SCP-017', 'SCP-019')
audio += '\n' + (base / '.tools/production/ep019_audio_tail_01.py').read_text(encoding='utf-8')
(base / '.tools/production/ep019_audio_01.py').write_text(audio, encoding='utf-8')
print('EP22 원문과 20컷 설정 저장하는 단계 :: ', root, sum(len(b) for b in blocks), flush=True)
