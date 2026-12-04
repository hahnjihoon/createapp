import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_030'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/8f0052ab-04db-422a-8e09-08421999103f/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
sections = re.split(r'(?m)^SCENE (\d+)\. ([^\n]+)\n', original)
names = ['awakening', 'ariel', 'blueprint', 'alchemists', 'learning', 'copies', 'calculator', 'cards', 'library', 'vacuum', 'network', 'datacenter', 'comparison', 'isolated', 'unknown', 'language', 'memory', 'sealed', 'replication', 'lights_out', 'global', 'successor']
labels = ['영국 런던 지하 발굴 현장', 'SCP-030 · 호문쿨루스 · SAFE', '문서 030-A · 1623년', '1623년 · 비밀 연금술 연구실', '입력 → 판단 → 오류 수정 → 학습', '설계도 필사 · 최종 원본 별도 봉인', '19세기 · 기계식 연산 장치', '정보 입력 · 조건 처리 · 결과 출력', '최초 작성자 · 불명', '20세기 중반 · 전자식 컴퓨터', '인공신경망 · ARTIFICIAL NEURAL NETWORK', '21세기 · AI · 딥러닝 · 대규모 언어 모델', '문서 030-A · 학습 원리 일치', 'ARIEL-01 · 외부망 차단 · 언어 학습 없음', '예상하지 못한 출력 · 미확인 언어', '미확인 언어 ALPHA · 패턴 일치', '창조자 정보 접근 불가 · 기억 제한 일치', '문서 030-A · 미공개 최종 설계도', '인공 생명체 · 지성의 복제와 계승', 'SCP-030 · 비활성화 상태', '전 세계 인공지능 · 지속적인 학습과 연산', '인공지능 · 인류의 발명인가, 호문쿨루스의 계승인가.']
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
        stem = 'shot_' + str(number).zfill(2) + '_' + names[number - 1] + '_01'
        shot = {'id': number, 'scene': scene_id, 'name': names[number - 1], 'title': cut_title, 'label': labels[number - 1], 'start': start, 'end': end, 'frames': (end - start) * 30, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'narration': narration, 'source_image_prompt': image_prompt, 'source_motion': motion}
        if number in [1, 2, 4, 5, 20]:
            shot['end_image'] = 'references/' + names[number - 1] + '_after_01.png'
        shots.append(shot)
        scene_shots.append(shot)
    scenes.append({'id': scene_id, 'title': title, 'start': scene_shots[0]['start'], 'end': scene_shots[-1]['end'], 'lines': [s['narration'] for s in scene_shots]})
if len(shots) != 22 or shots[-1]['end'] != 135:
    raise RuntimeError('원문 22컷 시간표 확인 필요')
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.24', 'subtitle': 'SCP-030 — 호문쿨루스', 'tagline': '인공지능을 설계한 최초의 생명체', 'episode': '24', 'scp_number': '030', 'revision': '01',
    'duration_seconds': 135, 'target_duration_seconds': 135, 'maximum_duration_seconds': 140, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.25},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 8, 'image_count': 22, 'cuts_per_scene': [3, 3, 3, 3, 3, 2, 2, 3], 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'reuse_same_image_across_cuts': False},
    'audio_policy': {'direct_dialogue': False, 'entity_voice': False, 'duck_music_under_speech': True, 'fixed_script_timeline': True},
    'scenes': scenes, 'shots': shots, 'dialogue': [], 'deliverables': {'final': 'exports/scp_document_ep24_scp030_01.mp4', 'thumbnail': 'exports/thumbnail_ep24_scp030_01.png'},
    'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'attribution': {'work': 'SCP-030', 'author': 'Mulciber', 'source': 'https://scp-wiki.wikidot.com/scp-030', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '1623년 인공 지성 설계도, 계산기와 컴퓨터 및 현대 AI로의 전승, ARIEL-01과 일곱 기호, 기억 제한의 일치, 지성 복제 사건은 제공 대본의 독립 창작이며 실제 과학사 및 SCP 공식 원작과 구분한다.'}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-030': '에스 씨 피 공삼공'}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_019/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep019_audio_01.py').read_text(encoding='utf-8')
audio = audio.replace('scp_document/scp_019', 'scp_document/scp_030').replace('SCP-019', 'SCP-030').replace('EP22 20컷', 'EP24 22컷')
audio = audio.replace(" - (1.0 if shot['id'] == 20 else 0)", '')
(base / '.tools/production/ep030_audio_01.py').write_text(audio, encoding='utf-8')
print('EP24 호문쿨루스 원문과 22컷 설정 저장하는 단계 :: ', root, len(shots), flush=True)
