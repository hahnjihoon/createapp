import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_231'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
timeline = np.arange(count, dtype=np.float32) / rate
rng = np.random.default_rng(15231)
bed = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = scene['end'] - scene['start']
    envelope = np.minimum(1, t / .2) * np.minimum(1, (length - t) / .4)
    intensity = [.68, .82, 1.0, 1.1, 1.13][scene['id'] - 1]
    note = [55, 58.27, 55, 65.41, 49][scene['id'] - 1]
    score = .0035 * np.sin(2 * np.pi * note * t)
    score += .0017 * np.sin(2 * np.pi * note / 2 * t)
    for ratio, volume in [(2, .0015), (2.3784, .0011), (2.9966, .0009)]:
        string = np.zeros(len(t), dtype=np.float32)
        for harmonic in range(1, 8):
            vibrato = .09 * np.sin(2 * np.pi * (4.8 + harmonic * .04) * t)
            string += np.sin(2 * np.pi * note * ratio * harmonic * t + vibrato) / harmonic ** 1.45
        score += string * volume * (.65 + .25 * np.sin(2 * np.pi * 3.2 * t) ** 2)
    for index, stamp in enumerate(np.arange(.1, length - .3, .42)):
        x = np.arange(round(.24 * rate), dtype=np.float32) / rate
        frequency = note * [4, 4.7568, 5.9932, 4.7568][index % 4]
        pluck = (np.sin(2 * np.pi * frequency * x) + .3 * np.sin(2 * np.pi * frequency * 2 * x)) * np.exp(-x * 19) * .0022
        offset = round(stamp * rate)
        score[offset:offset + len(pluck)] += pluck
    bed[a:b] += score * intensity * envelope
    stamp = scene['start'] + .35
    while stamp < scene['end'] - .6:
        x = np.arange(round(.27 * rate), dtype=np.float32) / rate
        heartbeat = np.sin(2 * np.pi * 54 * x) * np.exp(-x * 25) * .013 * intensity
        cursor = round(stamp * rate)
        bed[cursor:cursor + len(heartbeat)] += heartbeat
        second = cursor + round(.14 * rate)
        bed[second:second + len(heartbeat)] += heartbeat * .46
        stamp += float(rng.uniform(.78, 1.1))
    if scene['id'] == 3:
        for stamp in np.arange(scene['start'] + .12, scene['end'] - .2, 1.0):
            x = np.arange(round(.035 * rate), dtype=np.float32) / rate
            tick = (np.sin(2 * np.pi * 1900 * x) + rng.standard_normal(len(x)) * .25) * np.exp(-x * 150) * .009
            cursor = round(stamp * rate)
            bed[cursor:cursor + len(tick)] += tick
    if scene['id'] in [2, 3, 5]:
        for offset in [.2, .55]:
            x = np.arange(round(.095 * rate), dtype=np.float32) / rate
            alert = np.sin(2 * np.pi * 980 * x) * np.minimum(1, x / .008) * np.minimum(1, (.095 - x) / .015) * .0055
            cursor = a + round(offset * rate)
            bed[cursor:cursor + len(alert)] += alert
    impact_t = np.arange(round(.45 * rate), dtype=np.float32) / rate
    impact = np.sin(2 * np.pi * 52 * impact_t) * np.exp(-impact_t * 10) * .014
    bed[a:a + len(impact)] += impact
first = p['shots'][0]
a, b = round(first['start'] * rate), round(first['end'] * rate)
rain = rng.standard_normal(b - a).astype(np.float32)
rain = np.convolve(rain, np.ones(7) / 7, mode='same')
bed[a:b] += rain * .0035
fade = np.minimum(1, timeline / .14) * np.minimum(1, (duration - timeline) / .9)
bed *= fade
stereo = np.column_stack([bed, bed + np.roll(bed, 277) * .07])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6500,volume=1.45[sound];[sound][control]sidechaincompress=threshold=0.014:ratio=4.5:attack=6:release=140[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]'
mix = root / p['active_mix']
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(mix)], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(mix), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
metadata = {'original_synthesis': True, 'music': '현악기 계열의 긴박한 단조 화성과 짧은 오스티나토', 'effects': ['낮은 심장박동', '시계 초침', '경고음', '비'], 'duck_music_under_speech': True, 'distressing_procedure_audio': False}
(root / '.production/sound_design_01.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP15 오케스트라 계열 배경음·심장박동 합성하는 단계 :: ', duration, flush=True)
