import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_019'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
rng = np.random.default_rng(22019)
music = np.zeros(count, dtype=np.float32)
effects = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = len(t) / rate
    note = [46.25, 43.65, 41.2, 38.89, 36.71, 38.89, 36.71][scene['id'] - 1]
    score = np.sin(2 * np.pi * note * t) * .0038
    for ratio, volume in [(1.4983, .0018), (2.003, .0013), (2.8284, .0006), (4.004, .00035)]:
        score += np.sin(2 * np.pi * note * ratio * t + .08 * np.sin(2 * np.pi * .17 * t)) * volume
    score *= np.minimum(1, t / .35) * np.minimum(1, (length - t) / .3)
    if scene['id'] >= 4:
        score *= 1 + .3 * t / length
    if scene['id'] == 7:
        pulse = np.exp(-(t % 1.2) * 12)
        score += np.sin(2 * np.pi * 43 * t) * pulse * .003
    music[a:b] += score
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    name = shot['name']
    noise = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(39) / 39, mode='same')
    effects[a:b] += noise * .0012
    if name in ['pot_hero', 'rim', 'emergence', 'control', 'analysis', 'emergency']:
        effects[a:b] += np.sin(2 * np.pi * 60 * t) * .0006 + np.sin(2 * np.pi * 120 * t) * .00025
    if name in ['rim', 'inner_reveal', 'inside_room', 'swarm']:
        resonance = np.sin(2 * np.pi * 81.7 * t + .1 * np.sin(t * 1.2)) * .0017
        resonance += np.sin(2 * np.pi * 163.9 * t) * .0005
        effects[a:b] += resonance
    if name in ['emergence', 'specimens', 'resistance', 'swarm']:
        breath = noise * (np.sin(2 * np.pi * .4 * t) ** 8) * .004
        effects[a:b] += breath
    if name == 'incineration':
        effects[a:b] += noise * .014 + np.sin(2 * np.pi * 53 * t) * .002
    if name in ['emergence', 'specimens', 'shards', 'pattern', 'ceramic', 'swarm', 'observer', 'engraving']:
        stamps = [.6, 1.8, 3.25, 4.6]
        if name == 'observer':
            stamps = [.5, 2.7, 5.2, 8.88]
        for stamp in stamps:
            length = .18 if name in ['shards', 'pattern', 'observer'] else .4
            x = np.arange(round(length * rate), dtype=np.float32) / rate
            clink = (np.sin(2 * np.pi * 1427 * x) + .5 * np.sin(2 * np.pi * 2191 * x)) * np.exp(-x * 29) * .004
            clink += rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 22) * .0008
            cursor = a + round(stamp * rate)
            end = min(b, cursor + len(x))
            if end > cursor:
                effects[cursor:end] += clink[:end - cursor]
    if name == 'evacuation':
        alarm = np.sin(2 * np.pi * (620 * t + 30 * np.sin(2 * np.pi * .65 * t))) * .0016
        effects[a:b] += alarm * (np.sin(2 * np.pi * .7 * t) > .1)
        effects[a:b] += np.sin(2 * np.pi * 43 * t) * .001 * np.minimum(1, t / 2)
    if name == 'contraction':
        rise = np.minimum(1, np.maximum(0, t - 1.0) / 4)
        effects[a:b] += (np.sin(2 * np.pi * (44 * t - .3 * t * t)) * .003 + noise * .005) * rise
    if name == 'empty_site':
        music[a:a + round(.65 * rate)] *= .04
        effects[a:a + round(.65 * rate)] *= .05
    if name == 'emergency':
        for stamp in [.08, .85, 1.25]:
            x = np.arange(round(.13 * rate), dtype=np.float32) / rate
            static = rng.standard_normal(len(x)).astype(np.float32) * np.sin(np.pi * x / .13) ** 2 * .004
            cursor = a + round(stamp * rate)
            effects[cursor:cursor + len(x)] += static
timeline = np.arange(count, dtype=np.float32) / rate
bed = music + effects
bed *= np.minimum(1, timeline / .2)
bed[round((duration - 1) * rate):] = 0
stereo = np.column_stack([bed, bed + np.roll(bed, 263) * .05])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6200,loudnorm=I=-29:TP=-8:LRA=9[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled,afade=t=out:st=133.94:d=0.06[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
print('EP22 환경음과 소각·도자기 음향 저장하는 단계 :: ', duration, flush=True)
