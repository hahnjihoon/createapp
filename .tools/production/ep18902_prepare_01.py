import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_18902'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/063897a8-12de-4e7c-99b3-c0dda0ce2b91/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'\n나레이션\s*\n(.*?)\n배경음 및 효과음:', original, re.S)
if len(blocks) != 6:
    raise RuntimeError('나레이션 장면 수 확인 필요: ' + str(len(blocks)))
titles = ['완벽한 낙원에서 시작된 죽음', '인류 역사상 가장 위대한 번영', '270억 명, 붕괴의 임계점', '인간이 인간이기를 포기하다', '인류의 절멸', '실험 종료, 그리고 재시작']
bounds = [0, 27, 55, 83, 112, 143, 170]
scenes = [{'id': i + 1, 'title': titles[i], 'start': bounds[i], 'end': bounds[i + 1], 'lines': [line.strip() for line in block.splitlines() if line.strip()]} for i, block in enumerate(blocks)]
names = ['laboratory_1968', 'mouse_collapse', 'earth_experiment', 'golden_city', 'abundant_resources', 'population_boom', 'critical_density', 'behavioral_mutation', 'foundation_warning', 'abandoned_society', 'beautiful_ones', 'polar_failure', 'civilization_collapse', 'instinct_loss', 'last_human', 'earth_without_us', 'experiment_results', 'yellowstone', 'scp2000_activation']
labels = ['1968년 · 유니버스 25', '자원은 남아 있었다', '2026년 · 새로운 실험', '2030년대 · 인류의 황금기', '식량·물·에너지의 풍요', '세계 인구 비정상적 증가', '2060년 · 임계점 도달', '공감 능력과 사회적 유대 붕괴', '전 대륙 · 동일한 행동 변화', '2065년 · 가족과 사회의 붕괴', '아름다운 자들 · 행동적 고립', '물리적 격리 실패', '2070년 · 문명의 붕괴', '2075년 · 생존 본능 소멸', '2080년 · 마지막 인간', '인간만 사라진 지구', '정체불명의 실험 종료 신호', '옐로스톤 지하', 'SCP-2000 · 인류의 마지막 보험']
p = {'episode': '21', 'scp_number': '18902', 'revision': '01', 'title': 'SCP 기밀 다큐멘터리 EP.21', 'subtitle': 'SCP-18902 유니버스 26', 'tagline': '제1부 — 인류라는 이름의 실험체', 'duration_seconds': 170, 'width': 1080, 'height': 1920, 'fps': 30, 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1150}, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'shots': [], 'encoding': {'max_size_bytes': 50000000}, 'deliverables': {'final': 'exports/scp_document_ep21_scp18902_01.mp4'}}
for i, (name, label) in enumerate(zip(names, labels), 1):
    scene = min(6, (i - 1) // 3 + 1)
    p['shots'].append({'id': i, 'scene': scene, 'name': name, 'label': label, 'image': 'images/shot_' + str(i).zfill(2) + '_' + name + '_01.png', 'clip': 'clips/shot_' + str(i).zfill(2) + '_' + name + '_01.mp4'})
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-18902': '에스씨피 일팔구공이', 'SCP-2000': '에스씨피 이천', '유니버스 25': '유니버스 이십오', '1968년': '천구백육십팔 년', '2026년': '이천이십육 년', '2040년': '이천사십 년', '2060년': '이천육십 년', '2070년': '이천칠십 년', '2075년': '이천칠십오 년', '2080년': '이천팔십 년', '2,200마리': '이천이백 마리', '150억 명': '백오십억 명', '270억 명': '이백칠십억 명'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
logo = base / 'scp_document/scp_18901/references/scp_logo_01.png'
if logo.exists() and not (root / 'references/scp_logo_01.png').exists():
    shutil.copy2(logo, root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep18901_audio_01.py').read_text(encoding='utf-8')
audio = audio[:audio.index('\n\ndialogues = []')].replace('scp_document/scp_18901', 'scp_document/scp_18902').replace('SCP-18901', 'SCP-18902')
audio += '''
captions = []
timings = []
full = np.zeros(round(duration * sample_rate), dtype=np.float64)
for source in sources:
    scene = source['scene']
    number = str(scene['id']).zfill(2)
    audio = source['audio']
    available = scene['end'] - scene['start'] - .5
    natural_seconds = len(audio) / sample_rate
    tempo = max(1.0, natural_seconds / available)
    if tempo > 1.16:
        raise RuntimeError('자연스러운 속도를 위한 음성 조정 필요: ' + number + ' ' + str(tempo))
    effects = 'atempo=' + str(tempo) + ',highpass=f=80,lowpass=f=10500,equalizer=f=185:t=q:w=0.9:g=1.0,loudnorm=I=-17:TP=-2:LRA=7'
    raw = subprocess.run([ffmpeg, '-v', 'error', '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', '-i', 'pipe:0', '-af', effects, '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', 'pipe:1'], input=(audio * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    voice = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    start = scene['start'] + .18
    a = round(start * sample_rate)
    full[a:a + len(voice)] += voice
    for j, record in enumerate(source['records'], 1):
        captions.append({'scene': scene['id'], 'line': j, 'start': round(start + record['start'] / tempo, 3), 'end': round(min(start + len(voice) / sample_rate, start + record['end'] / tempo), 3), 'text': record['text']})
    timings.append({'scene': scene['id'], 'speech_start': start, 'speech_end': start + len(voice) / sample_rate, 'tempo_fit': tempo, 'natural_seconds': natural_seconds})
    with wave.open(str(root / 'audio' / ('scene_' + number + '_01.wav')), 'wb') as output:
        output.setnchannels(1); output.setsampwidth(2); output.setframerate(sample_rate)
        output.writeframes((voice * 32767).astype(np.int16).tobytes())
    print('EP21 장면 음성 저장하는 단계 :: ', number, timings[-1], flush=True)
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
    output.setnchannels(1); output.setsampwidth(2); output.setframerate(sample_rate)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_01.mp3')], check=True)
(root / 'narration_script_01.txt').write_text('\\n\\n'.join(script), encoding='utf-8')
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/narration_timing_01.json').write_text(json.dumps(timings, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP21 원문 나레이션 완료하는 단계 :: ', duration, len(captions), flush=True)
'''
(base / '.tools/production/ep18902_audio_01.py').write_text(audio, encoding='utf-8')
print('EP21 제작 설정 준비하는 단계 :: ', root, sum(len(' '.join(s['lines'])) for s in scenes), flush=True)
