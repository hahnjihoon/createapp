import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_017'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
rng = np.random.default_rng(21017)
music = np.zeros(count, dtype=np.float32)
effects = np.zeros(count, dtype=np.float32)
signal = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = len(t) / rate
    note = [46.25, 43.65, 41.2, 36.71, 38.89, 41.2, 36.71][scene['id'] - 1]
    envelope = np.minimum(1, t / .3) * np.minimum(1, (length - t) / .35)
    score = np.sin(2 * np.pi * note * t) * .004
    for ratio, volume in [(1.4983, .0018), (2.003, .0014), (3.002, .0008), (4.004, .0004)]:
        score += np.sin(2 * np.pi * note * ratio * t + .07 * np.sin(2 * np.pi * .16 * t)) * volume
    if scene['id'] == 6:
        score *= 1 + .75 * t / length
    music[a:b] += score * envelope
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    name = shot['name']
    noise = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(31) / 31, mode='same')
    effects[a:b] += noise * .001
    if name in ['radio_room', 'receiver', 'entity', 'chamber', 'control', 'deployment', 'final_entity']:
        effects[a:b] += np.sin(2 * np.pi * 60 * t) * .0008 + np.sin(2 * np.pi * 120 * t) * .0003
    if name in ['probe', 'interior', 'debris', 'settlement', 'survivors', 'lights']:
        effects[a:b] += np.sin(2 * np.pi * 93 * t) * .0007 + np.sin(2 * np.pi * 185 * t) * .0004
    if name in ['metal_test', 'absorption']:
        stamp = .7 if name == 'absorption' else 1.35
        x = np.arange(round(.7 * rate), dtype=np.float32) / rate
        impact = np.sin(2 * np.pi * (64 * x - 23 * x * x)) * np.exp(-x * 9) * .021
        impact += rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 21) * .002
        cursor = a + round(stamp * rate)
        end = min(count, cursor + len(x))
        effects[cursor:end] += impact[:end - cursor]
    if name == 'restored':
        for stamp in [.05, 1.65, 2.02]:
            x = np.arange(round(.15 * rate), dtype=np.float32) / rate
            burst = rng.standard_normal(len(x)).astype(np.float32) * np.sin(np.pi * x / .15) ** 2 * .004
            cursor = a + round(stamp * rate)
            end = min(count, cursor + len(x))
            effects[cursor:end] += burst[:end - cursor]
    if name in ['assembly', 'control']:
        for stamp in [.25, .7, 1.4]:
            x = np.arange(round(.04 * rate), dtype=np.float32) / rate
            click = rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 100) * .003
            cursor = a + round(stamp * rate)
            end = min(b, cursor + len(x))
            if end > cursor:
                effects[cursor:end] += click[:end - cursor]
    if name in ['radio_room', 'receiver', 'transmitter', 'last_survivor']:
        pattern = [(.0, .09), (.18, .09), (.36, .09), (.7, .27), (1.06, .27), (1.42, .27), (1.82, .09), (2.0, .09), (2.18, .09)]
        for cycle in np.arange(.1, (b - a) / rate, 3.4):
            for offset, length in pattern:
                cursor = a + round((cycle + offset) * rate)
                end = min(b, cursor + round(length * rate))
                if end <= cursor:
                    continue
                x = np.arange(end - cursor, dtype=np.float32) / rate
                fade = np.minimum(1, x / .008) * np.minimum(1, (len(x) / rate - x) / .012)
                signal[cursor:end] += np.sin(2 * np.pi * 740 * x) * fade * .010
black_start = duration - 1.25
timeline = np.arange(count, dtype=np.float32) / rate
fade = np.minimum(1, np.maximum(0, black_start - timeline) / .25)
bed = (music + effects) * fade
for name, sound in [('sound_design_01.wav', bed), ('distress_signal_01.wav', signal)]:
    stereo = np.column_stack([sound, sound + np.roll(sound, 263) * .03])
    with wave.open(str(root / 'audio' / name), 'wb') as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6200,loudnorm=I=-30:TP=-9:LRA=9[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=3:attack=8:release=120[bed];[voice][bed][2:a]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.93:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(root / 'audio/sound_design_01.wav'), '-i', str(root / 'audio/distress_signal_01.wav'), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
print('EP21 구조 신호와 음향 저장하는 단계 :: ', duration, flush=True)
