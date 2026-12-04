import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_040'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/219187e1-9710-4adc-ba1d-752f306ce73e/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
sections = re.split(r'(?m)^SCENE (\d+)\. ([^\n]+)\n', original)
names = ['forty', 'mouse', 'classification', 'facility', 'conspiracy', 'cages', 'director', 'alpha_change', 'alpha', 'guard', 'beta_change', 'beta', 'dealer', 'gamma_change', 'gamma', 'recovery', 'companions', 'identification', 'scanner', 'memory', 'loyalty', 'drawing', 'archive', 'eternal']
scenes, shots = [], []
for offset in range(1, len(sections), 3):
    scene_id, title, body = int(sections[offset]), sections[offset + 1].strip(), sections[offset + 2]
    cuts = re.split(r'(?m)^CUT (\d+) — ([^\n]+)\n', body)
    scene_shots = []
    for cut_offset in range(1, len(cuts), 3):
        number, cut_title, text = int(cuts[cut_offset]), cuts[cut_offset + 1].strip(), cuts[cut_offset + 2]
        timing = re.search(r'시간:\s*(\d+):(\d+)\s*~\s*(\d+):(\d+)', text)
        start, end = int(timing[1]) * 60 + int(timing[2]), int(timing[3]) * 60 + int(timing[4])
        narration = re.search(r'나레이션:\s*(.*?)\s*음향:', text, re.S)[1].strip()
        image_prompt = re.search(r'이미지 생성:\s*(.*?)\s*영상 연출:', text, re.S)[1].strip()
        motion = re.search(r'영상 연출:\s*(.*?)\s*화면 표시:', text, re.S)[1].strip()
        label = re.search(r'화면 표시:\s*(.*?)\s*나레이션:', text, re.S)[1].strip()
        label = ' · '.join(line.strip() for line in label.splitlines() if line.strip())
        stem = 'shot_' + str(number).zfill(2) + '_' + names[number - 1] + '_01'
        shot = {'id': number, 'scene': scene_id, 'name': names[number - 1], 'title': cut_title, 'label': label, 'start': start, 'end': end, 'frames': (end - start) * 30, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'narration': narration, 'source_image_prompt': image_prompt, 'source_motion': motion}
        if number in [2, 8, 11, 12, 14, 15, 20, 22]:
            shot['end_image'] = 'references/' + names[number - 1] + '_after_01.png'
        if number == 1:
            shot['portrait'] = 'references/forty_identity_01.png'
        if number in [10, 11] and (root / shot['image'].replace('_01.png', '_02.png')).exists():
            shot['image'] = shot['image'].replace('_01.png', '_02.png')
        if number in [8, 11, 14]:
            shot['state_box'] = {8: [0, 380, 720, 980], 11: [0, 300, 720, 1000], 14: [0, 230, 610, 1050]}[number]
        if number == 13:
            shot['monitor_boxes'] = [[62, 412, 353, 578], [372, 412, 659, 578]]
        if number == 18:
            shot['screen_box'] = [119, 357, 614, 579]
        shots.append(shot)
        scene_shots.append(shot)
    scenes.append({'id': scene_id, 'title': title, 'start': scene_shots[0]['start'], 'end': scene_shots[-1]['end'], 'lines': [s['narration'] for s in scene_shots]})
if len(shots) != 24 or shots[-1]['end'] != 160:
    raise RuntimeError('원문 24컷 시간표 확인 필요')
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.25', 'subtitle': 'SCP-040 — 진화의 아이', 'tagline': '인간의 모습을 잃어버린 자들', 'episode': '25', 'scp_number': '040', 'revision': '01',
    'classification': {'object': 'Anomalous Human', 'containment': 'Active', 'threat': 'Yellow'},
    'duration_seconds': 160, 'target_duration_seconds': 160, 'minimum_duration_seconds': 150, 'maximum_duration_seconds': 170, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.3},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2100, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 8, 'image_count': 24, 'cuts_per_scene': [3] * 8, 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'reuse_same_image_across_cuts': False, 'explicit_gore': False},
    'audio_policy': {'direct_dialogue': False, 'entity_voice': False, 'duck_music_under_speech': True, 'fixed_script_timeline': True},
    'scenes': scenes, 'shots': shots, 'dialogue': [], 'deliverables': {'final': 'exports/scp_document_ep25_scp040_01.mp4', 'thumbnail': 'exports/thumbnail_ep25_scp040_01.png'},
    'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'attribution': {'work': 'SCP-040', 'author': 'Kain Pathos Crow', 'rewrite_author': 'Djoric', 'source': 'https://scp-wiki.wikidot.com/scp-040', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '부패한 연구 책임자와 무기 거래상, 경비 책임자, 산악 불법 연구시설, 인간 유래 변형 개체 α·β·γ 및 기억 잔존과 장기 격리 사건은 제공 대본의 독립 창작이며 SCP 공식 원작과 구분한다.'}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-040': '에스 씨 피 공사공'}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_030/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep030_audio_01.py').read_text(encoding='utf-8')
audio = audio.replace('scp_document/scp_030', 'scp_document/scp_040').replace('SCP-030', 'SCP-040').replace('EP24 22컷', 'EP25 24컷')
(base / '.tools/production/ep040_audio_01.py').write_text(audio, encoding='utf-8')
print('EP25 진화의 아이 원문과 24컷 설정 저장하는 단계 :: ', root, len(shots), flush=True)
