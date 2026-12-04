import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_3000'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
timeline = np.arange(count, dtype=np.float32) / rate
rng = np.random.default_rng(193000)
bed = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = scene['end'] - scene['start']
    note = [43.65, 43.65, 41.2, 43.65, 38.89, 41.2, 36.71][scene['id'] - 1]
    intensity = [.82, .73, .78, .86, .95, .88, 1.03][scene['id'] - 1]
    envelope = np.minimum(1, t / .4) * np.minimum(1, (length - t) / .6)
    score = np.sin(2 * np.pi * note * t) * .0045
    for ratio, volume in [(1.4983, .0022), (2.003, .0018), (3, .0009), (4.7568, .0004)]:
        score += np.sin(2 * np.pi * note * ratio * t + .13 * np.sin(2 * np.pi * .17 * t)) * volume
    score *= .77 + .2 * np.sin(2 * np.pi * .11 * t) ** 2
    bed[a:b] += score * intensity * envelope
    if scene['id'] in [3, 4, 7]:
        last_caption = max(c['end'] for c in captions if c['scene'] == scene['id'])
        for stamp in [scene['start'] + .12, min(scene['end'] - 1.0, last_caption + .25)]:
            x = np.arange(round(.75 * rate), dtype=np.float32) / rate
            ping = np.sin(2 * np.pi * 910 * x) * np.exp(-x * 7) * .0028
            ping += np.sin(2 * np.pi * 1365 * x) * np.exp(-x * 10) * .00055
            cursor = round(stamp * rate)
            bed[cursor:cursor + len(x)] += ping
            echo = cursor + round(.31 * rate)
            bed[echo:echo + len(x)] += ping * .16
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = len(t) / rate
    if shot['name'] in ['horizon', 'launch', 'fishing1971']:
        sea = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(17) / 17, mode='same')
        sea *= (.0015 + .0020 * np.sin(np.pi * t / 4.7) ** 2)
        bed[a:b] += sea
    if shot['name'] in ['descent', 'secretion', 'last_eye']:
        pressure = np.sin(2 * np.pi * 31 * t) * .0018 + np.sin(2 * np.pi * 93.2 * t) * .001
        pressure *= .8 + .18 * np.sin(2 * np.pi * .21 * t)
        bed[a:b] += pressure
    if shot['name'] in ['seventh_place', 'bunk', 'faces']:
        hum = np.sin(2 * np.pi * 57 * t) * .0008 + np.sin(2 * np.pi * 114 * t) * .00035
        bed[a:b] += hum
        x = np.arange(round(.85 * rate), dtype=np.float32) / rate
        groan = np.sin(2 * np.pi * (83 * x - 7 * x ** 2)) * np.sin(np.pi * x / .85) ** 2 * .0016
        cursor = a + round(.4 * rate)
        bed[cursor:cursor + len(x)] += groan
    if shot['name'] in ['first_memory', 'second_memory']:
        warmth = np.zeros(len(t), dtype=np.float32)
        for note, volume in [(146.83, .0017), (184.997, .0011), (220.0, .0012), (293.66, .0004)]:
            warmth += np.sin(2 * np.pi * note * t + .05 * np.sin(2 * np.pi * .6 * t)) * volume
        surf = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(23) / 23, mode='same')
        surf *= .0018 * (.3 + .7 * np.sin(np.pi * t / 3.3) ** 2)
        bed[a:b] *= .48
        bed[a:b] += (warmth + surf) * np.minimum(1, t / .5) * np.minimum(1, (length - t) / .5)
fade = np.minimum(1, timeline / .3) * np.minimum(1, (duration - timeline) / 1.05)
bed *= fade
stereo = np.column_stack([bed, bed + np.roll(bed, 339) * .085])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=26,lowpass=f=6200,loudnorm=I=-29:TP=-8:LRA=9[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=2.3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
(root / '.production/sound_design_01.json').write_text(json.dumps({'original_synthesis': True, 'music': '저주파 중심 심해 화성과 기억 장면의 따뜻한 배음', 'effects': ['광활한 바다와 바람', '심해 압력과 선체 울림', '작은 소나 탐지음', '잠수함 기계음', '기억 속 잔잔한 해안'], 'direct_dialogue': False, 'entity_voice': False, 'screams_or_jump_scares': False, 'duck_music_under_speech': True}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP19 심해·선체·소나·기억 음향 합성하는 단계 :: ', duration, flush=True)
