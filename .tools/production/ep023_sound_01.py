import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_023'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
rng = np.random.default_rng(23023)
music = np.zeros(count, dtype=np.float32)
effects = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = len(t) / rate
    note = [43.65, 41.2, 38.89, 36.71, 34.65, 43.65, 32.7, 36.71][scene['id'] - 1]
    score = np.sin(2 * np.pi * note * t) * .0036
    for ratio, volume in [(1.4983, .0016), (2.003, .0012), (2.8284, .0006), (4.004, .0003)]:
        score += np.sin(2 * np.pi * note * ratio * t + .07 * np.sin(t)) * volume
    score *= np.minimum(1, t / .4) * np.minimum(1, (length - t) / .3)
    if scene['id'] in [2, 4, 5]:
        score += np.sin(2 * np.pi * 55 * t) * np.exp(-(t % .72) * 20) * .0016
    music[a:b] += score
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = len(t) / rate
    name = shot['name']
    white = rng.standard_normal(len(t)).astype(np.float32)
    noise = np.convolve(white, np.ones(37) / 37, mode='same')
    effects[a:b] += noise * .0009
    stamps = []
    kind = 'step'
    if name in ['entity', 'cell_door', 'basement', 'last_sighting', 'walking']:
        breath = np.maximum(0, np.sin(2 * np.pi * .33 * t)) ** 4
        effects[a:b] += noise * breath * .008
        effects[a:b] += np.sin(2 * np.pi * 51 * t + 1.1 * np.sin(2 * np.pi * 13 * t)) * breath * .0016
    if name == 'walking':
        stamps = np.arange(.25, length, .38)
    if name in ['sprint', 'control_run']:
        stamps = np.arange(1.0 if name == 'sprint' else .1, length, .19)
        effects[a:b] += noise * .006
    if name == 'last_sighting':
        stamps = np.arange(length * .53, length - 1.25, .21)
    if name == 'leap':
        stamps = [.55, 2.65]
        kind = 'impact'
        effects[a:b] += noise * np.exp(-((t - 1.7) / .65) ** 2) * .01
    if name == 'basement':
        stamps = [1.45, 2.1, 2.55, 2.9]
        alarm = np.sin(2 * np.pi * (580 * t + 30 * np.sin(2 * np.pi * .6 * t)))
        effects[a:b] += alarm * (np.sin(2 * np.pi * .75 * t) > .15) * .0008
    if name == 'cell_door':
        stamps = [.1]
        kind = 'scrape'
    if name == 'prison':
        effects[a:b] += noise * .012 + white * .0006
        stamps = [.65]
        kind = 'thunder'
    if name in ['cctv', 'surveillance']:
        effects[a:b] += np.sin(2 * np.pi * 60 * t) * .0006
        stamps = [.65, 1.25, 1.8, 2.35, 3.0] if name == 'surveillance' else [.62]
        kind = 'static'
    if name == 'phasing':
        effects[a:b] += (white * .0015 + noise * .012) * np.exp(-((t - 2.0) / 1.2) ** 2)
        stamps = [1.55]
        kind = 'impact'
    if name == 'reflections':
        effects[a:b] += (np.sin(2 * np.pi * 1613 * t) + .4 * np.sin(2 * np.pi * 2331 * t)) * .0006 * np.minimum(1, t / 3)
    if name in ['seasons', 'countdown', 'anniversary']:
        stamps = np.arange(.1, length - (.9 if name == 'anniversary' else 0), 1.0)
        kind = 'tick'
        if name == 'seasons':
            effects[a:b] += noise * .004
    if name == 'countdown':
        effects[a:b] += np.sin(2 * np.pi * 49 * t) * np.exp(-(t % 1.15) * 17) * .003
    if name == 'forensics':
        stamps = [.6, 3.8]
        kind = 'beep'
    if name == 'closure':
        effects[a:b] += (np.sin(2 * np.pi * 47 * t) + .3 * np.sin(2 * np.pi * 94 * t)) * .003 * np.maximum(0, 1 - t / length)
        stamps = [length - 1.5]
        kind = 'gate'
    if name == 'empty_block':
        stamps = [.7, 3.0, 5.4]
        kind = 'drip'
    for stamp in stamps:
        span = 1.4 if kind == 'thunder' else .65 if kind in ['gate', 'impact'] else .3
        x = np.arange(round(span * rate), dtype=np.float32) / rate
        if kind in ['step', 'impact', 'gate', 'thunder']:
            amount = .009 if kind == 'step' else .024
            effect = np.sin(2 * np.pi * (54 * x - 13 * x * x)) * np.exp(-x * (15 if kind == 'step' else 5)) * amount
            effect += rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 24) * amount * .22
        elif kind == 'static':
            effect = rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 30) * .005
        elif kind == 'scrape':
            effect = rng.standard_normal(len(x)).astype(np.float32) * np.sin(np.pi * x / span) ** 2 * .004
        else:
            frequency = {'tick': 1900, 'beep': 920, 'drip': 1120}[kind]
            effect = np.sin(2 * np.pi * frequency * x) * np.exp(-x * (65 if kind == 'tick' else 23)) * .003
        if name == 'last_sighting':
            effect *= max(.12, 1 - (stamp - length * .53) / (length * .4))
        cursor = a + round(stamp * rate)
        end = min(b, cursor + len(x))
        if end > cursor:
            effects[cursor:end] += effect[:end - cursor]
    if name == 'exposure':
        cut = b - round(.65 * rate)
        music[cut:b] = 0
        effects[cut:b] = 0
        x = np.arange(round(.12 * rate), dtype=np.float32) / rate
        effects[cut:cut + len(x)] += np.sin(2 * np.pi * 43 * x) * np.exp(-x * 50) * .018
    if name == 'anniversary':
        cut = a + round((length - 1.2) * rate)
        music[cut:b] = 0
        effects[cut:b] = 0
        x = np.arange(round(.3 * rate), dtype=np.float32) / rate
        effects[cut:cut + len(x)] += np.sin(2 * np.pi * 38 * x) * np.exp(-x * 20) * .013
timeline = np.arange(count, dtype=np.float32) / rate
bed = music + effects
bed *= np.minimum(1, timeline / .2) * np.minimum(1, (duration - timeline) / 1.8)
bed[round((duration - 1.25) * rate):] = 0
cursor = round((duration - .72) * rate)
x = np.arange(round(.4 * rate), dtype=np.float32) / rate
beat = np.sin(2 * np.pi * 47 * x) * np.exp(-x * 20) * .008
bed[cursor:cursor + len(x)] += beat
stereo = np.column_stack([bed, bed + np.roll(bed, 263) * .05])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6200,loudnorm=I=-29:TP=-8:LRA=9[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
print('EP23 배경음과 효과음 저장하는 단계 :: ', duration, flush=True)
