import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_040'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
rng = np.random.default_rng(25040)
music = np.zeros(count, dtype=np.float32)
effects = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = len(t) / rate
    note = [46.25, 43.65, 38.89, 36.71, 34.65, 38.89, 36.71, 34.65][scene['id'] - 1]
    score = np.sin(2 * np.pi * note * t) * .0038
    for ratio, volume in [(1.4983, .0018), (2.003, .0012), (2.8284, .00065), (4.004, .0003)]:
        score += np.sin(2 * np.pi * note * ratio * t + .1 * np.sin(2 * np.pi * .13 * t)) * volume
    score *= np.minimum(1, t / .5) * np.minimum(1, (length - t) / .35)
    if scene['id'] in [1, 8]:
        for stamp, frequency in [(1.1, 174.61), (6.8, 155.56), (12.2, 164.81)]:
            x = np.maximum(0, t - stamp)
            piano = (np.sin(2 * np.pi * frequency * x) + .35 * np.sin(2 * np.pi * frequency * 2.002 * x) + .12 * np.sin(2 * np.pi * frequency * 3.003 * x)) * np.exp(-x * 1.8) * .0018
            score += piano * (t >= stamp) * np.minimum(1, x / .015)
    music[a:b] += score
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    name = shot['name']
    noise = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(37) / 37, mode='same')
    effects[a:b] += noise * .0014 + np.sin(2 * np.pi * 58 * t) * .00045
    if name == 'facility':
        effects[a:b] += rng.standard_normal(len(t)).astype(np.float32) * .0018 + noise * .004
        x = np.maximum(0, t - 1.9)
        effects[a:b] += np.sin(2 * np.pi * (34 * x - .2 * x * x)) * np.exp(-x * 1.2) * .004 * (t >= 1.9)
    if name in ['director', 'alpha_change', 'alpha', 'guard', 'beta_change', 'beta']:
        alarm = np.sin(2 * np.pi * (410 * t + 14 * np.sin(t * 4))) * .0007
        effects[a:b] += alarm * (np.sin(t * 3.4) > .4)
    if name in ['alpha_change', 'beta_change', 'gamma_change']:
        effects[a:b] += noise * .0035 * np.sin(t * 2.5) ** 2
        effects[a:b] += np.sin(2 * np.pi * 36 * t) * .002 * np.minimum(1, t / 2)
    if name in ['alpha', 'beta', 'gamma', 'companions', 'scanner', 'memory', 'loyalty', 'eternal']:
        breath = np.maximum(0, np.sin(2 * np.pi * .31 * t)) ** 2
        effects[a:b] += noise * breath * .004
    if name == 'beta':
        effects[a:b] += np.sin(2 * np.pi * 94 * t) * .0015 * np.sin(2 * np.pi * 6 * t) ** 2
    if name in ['beta_change', 'beta', 'gamma', 'loyalty', 'eternal']:
        for stamp in np.arange(.3, len(t) / rate - .2, .72):
            x = np.arange(round(.17 * rate), dtype=np.float32) / rate
            sound = rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 28) * .0012
            sound += np.sin(2 * np.pi * 1230 * x) * np.exp(-x * 50) * .0008
            cursor = a + round(stamp * rate)
            effects[cursor:cursor + len(x)] += sound
    if name in ['mouse', 'classification', 'identification', 'scanner', 'memory']:
        for stamp in [.4, 2.4, 4.4]:
            x = np.arange(round(.1 * rate), dtype=np.float32) / rate
            sound = np.sin(2 * np.pi * 640 * x) * np.sin(np.pi * x / .1) ** 2 * .0014
            cursor = a + round(stamp * rate)
            effects[cursor:cursor + len(x)] += sound
    if name in ['conspiracy', 'dealer', 'gamma_change', 'archive', 'drawing']:
        for stamp in [.8, 2.7, 4.5]:
            x = np.arange(round(.23 * rate), dtype=np.float32) / rate
            sound = rng.standard_normal(len(x)).astype(np.float32) * np.sin(np.pi * x / .23) ** 2 * .001
            if name == 'gamma_change':
                sound += np.sin(2 * np.pi * 1740 * x) * np.exp(-x * 42) * .0025
            cursor = a + round(stamp * rate)
            effects[cursor:cursor + len(x)] += sound
    if name == 'memory':
        for stamp in np.arange(.25, len(t) / rate - .1, 1):
            x = np.arange(round(.045 * rate), dtype=np.float32) / rate
            sound = rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 150) * .0024
            cursor = a + round(stamp * rate)
            effects[cursor:cursor + len(x)] += sound
    if name == 'eternal':
        x = np.maximum(0, t - 5.7)
        effects[a:b] += np.sin(2 * np.pi * 44 * x) * np.exp(-x * 8) * .007 * (t >= 5.7)
timeline = np.arange(count, dtype=np.float32) / rate
bed = music + effects
bed *= np.minimum(1, timeline / .2) * np.minimum(1, (duration - timeline) / .3)
bed[round((duration - .13) * rate):] = 0
stereo = np.column_stack([bed, bed + np.roll(bed, 263) * .055])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6100,loudnorm=I=-29:TP=-8:LRA=9[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled,afade=t=out:st=159.90:d=0.10[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
print('EP25 의료·변형·격리 음향 저장하는 단계 :: ', duration, flush=True)
