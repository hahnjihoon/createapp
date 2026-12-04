import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_030'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
rng = np.random.default_rng(24030)
music = np.zeros(count, dtype=np.float32)
effects = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = len(t) / rate
    note = [46.25, 43.65, 43.65, 41.2, 38.89, 36.71, 38.89, 36.71][scene['id'] - 1]
    score = np.sin(2 * np.pi * note * t) * .004
    for ratio, volume in [(1.4983, .0019), (2.003, .0014), (2.8284, .0006), (4.004, .00035)]:
        score += np.sin(2 * np.pi * note * ratio * t + .08 * np.sin(2 * np.pi * .17 * t)) * volume
    score *= np.minimum(1, t / .4) * np.minimum(1, (length - t) / .3)
    if scene['id'] >= 5:
        score *= 1 + .35 * t / length
    music[a:b] += score
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    name = shot['name']
    noise = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(31) / 31, mode='same')
    effects[a:b] += noise * .0011
    if name in ['ariel', 'comparison', 'isolated', 'unknown', 'language', 'memory', 'lights_out']:
        effects[a:b] += np.sin(2 * np.pi * 60 * t) * .0006 + np.sin(2 * np.pi * 120 * t) * .0002
    if name in ['alchemists', 'copies', 'sealed', 'replication']:
        effects[a:b] += noise * .002 * (.6 + .4 * np.sin(t * 13) ** 2)
    if name in ['learning', 'calculator', 'cards', 'vacuum', 'network']:
        interval = .32 if name in ['learning', 'calculator', 'cards'] else .56
        for stamp in np.arange(.14, len(t) / rate - .15, interval):
            x = np.arange(round(.13 * rate), dtype=np.float32) / rate
            sound = (np.sin(2 * np.pi * 1120 * x) + .45 * np.sin(2 * np.pi * 1738 * x)) * np.exp(-x * 58) * .003
            sound += rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 70) * .0014
            cursor = a + round(stamp * rate)
            effects[cursor:cursor + len(x)] += sound
    if name in ['awakening', 'blueprint', 'ariel', 'copies', 'library', 'sealed', 'memory']:
        for stamp in [.6, 2.15, 3.9]:
            x = np.arange(round(.3 * rate), dtype=np.float32) / rate
            sound = rng.standard_normal(len(x)).astype(np.float32) * np.sin(np.pi * x / .3) ** 2 * .0017
            if name == 'awakening':
                sound = np.convolve(sound, np.ones(21) / 21, mode='same') * 3
            cursor = a + round(stamp * rate)
            effects[cursor:cursor + len(x)] += sound
    if name in ['datacenter', 'isolated', 'global', 'successor']:
        effects[a:b] += noise * .004 + np.sin(2 * np.pi * 49 * t) * .0012 + np.sin(2 * np.pi * 98 * t) * .0006
    if name in ['unknown', 'language', 'memory']:
        for k in range(7):
            x = np.arange(round(.17 * rate), dtype=np.float32) / rate
            frequency = [532, 635, 598, 747, 683, 532, 431][k]
            sound = np.sin(2 * np.pi * frequency * x) * np.sin(np.pi * x / .17) ** 2 * .0018
            cursor = a + round((1.2 + k * .42) * rate)
            effects[cursor:cursor + len(x)] += sound
        effects[a:b] += np.sin(2 * np.pi * 35 * t) * .002 * np.minimum(1, t / 1.5)
    if name in ['replication', 'successor']:
        x = np.arange(round(.85 * rate), dtype=np.float32) / rate
        hit = (np.sin(2 * np.pi * (47 * x - 7 * x * x)) * .009 + rng.standard_normal(len(x)).astype(np.float32) * .0008) * np.exp(-x * 5)
        cursor = a + round((.2 if name == 'replication' else 5.05) * rate)
        end = min(b, cursor + len(x))
        effects[cursor:end] += hit[:end - cursor]
    if name == 'lights_out':
        cut = a + round(2.6 * rate)
        effects[cut:b] *= .03
        music[cut:min(b, cut + rate)] *= .08
timeline = np.arange(count, dtype=np.float32) / rate
bed = music + effects
bed *= np.minimum(1, timeline / .2) * np.minimum(1, (duration - timeline) / .12)
stereo = np.column_stack([bed, bed + np.roll(bed, 283) * .065])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6200,loudnorm=I=-29:TP=-8:LRA=9[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled,afade=t=out:st=134.92:d=0.08[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
print('EP24 연금술·기계·AI 음향 저장하는 단계 :: ', duration, flush=True)
