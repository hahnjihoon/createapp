import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_096'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
t = np.arange(count, dtype=np.float32) / rate
rng = np.random.default_rng(11096)
amplitude = .72 + .18 * np.sin(2 * np.pi * .047 * t)
bed = (.0048 * np.sin(2 * np.pi * 43.65 * t) + .0027 * np.sin(2 * np.pi * 65.41 * t) + .0014 * np.sin(2 * np.pi * 130.81 * t)) * amplitude
noise = rng.standard_normal(count).astype(np.float32)
bed += np.convolve(noise, np.ones(87) / 87, mode='same') * .003
events = [{'type': 'original_low_frequency_mystery_music', 'start': 0, 'end': duration}]
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    local = t[a:b] - scene['start']
    if scene['name'] in ['snowfield', 'pursuit']:
        wind = rng.standard_normal(b - a).astype(np.float32)
        wind = np.convolve(wind, np.ones(23) / 23, mode='same')
        wind *= .013 * np.minimum(1, local / .25) * np.minimum(1, (scene['end'] - scene['start'] - local) / .25)
        bed[a:b] += wind
        events.append({'type': 'wind' if scene['name'] == 'snowfield' else 'sand_and_deep_water_ambience', 'start': scene['start'], 'end': scene['end']})
    if scene['name'] in ['archive', 'prevention', 'containment']:
        for offset in [.3, (scene['end'] - scene['start']) / 2]:
            length = round(.25 * rate)
            x = np.arange(length, dtype=np.float32) / rate
            effect = rng.standard_normal(length).astype(np.float32) * np.exp(-x * 22) * .01
            effect += np.sin(2 * np.pi * (210 if scene['name'] == 'containment' else 530) * x) * np.exp(-x * 30) * .012
            start = a + round(offset * rate)
            bed[start:start + length] += effect
    if scene['name'] == 'pursuit':
        cutoff = next(shot['start'] for shot in p['shots'] if shot['name'] == 'pursuit' and shot['pose'] == 2)
        for stamp in np.arange(scene['start'] + .2, cutoff - .25, .43):
            x = np.arange(round(.22 * rate), dtype=np.float32) / rate
            hit = (np.sin(2 * np.pi * 92 * x) * np.exp(-x * 30) + rng.standard_normal(len(x)) * .2 * np.exp(-x * 90)) * .025
            start = round(stamp * rate)
            bed[start:start + len(hit)] += hit
    if scene['name'] in ['exposure', 'durability']:
        x = np.arange(round(.9 * rate), dtype=np.float32) / rate
        impact = (np.sin(2 * np.pi * 48 * x) + .25 * np.sin(2 * np.pi * 97 * x)) * np.exp(-x * 7) * .022
        bed[a:a + len(impact)] += impact
bed *= np.minimum(1, t / .4) * np.minimum(1, (duration - t) / .55)
stereo = np.column_stack([bed, bed + np.roll(bed, 233) * .065])
source = root / 'audio/sound_design_01.wav'
with wave.open(str(source), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=28,lowpass=f=5000,volume=1.6[quiet];[quiet][control]sidechaincompress=threshold=0.015:ratio=4:attack=8:release=170[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-i', str(source), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / 'audio/mix_01.wav')], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
(root / '.production/sound_events_01.json').write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP11 배경음과 효과음 합성하는 단계 :: ', duration, flush=True)
