import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_294'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
timeline = np.arange(count, dtype=np.float32) / rate
rng = np.random.default_rng(16294)
bed = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = scene['end'] - scene['start']
    envelope = np.minimum(1, t / .18) * np.minimum(1, (length - t) / .35)
    intensity = [.62, .74, .88, 1.12, 1.02, .72][scene['id'] - 1]
    note = [46, 46, 49, 43.65, 49, 46][scene['id'] - 1]
    drone = .0045 * np.sin(2 * np.pi * note * t)
    drone += .0021 * np.sin(2 * np.pi * note * 1.498 * t + .12 * np.sin(2 * np.pi * .17 * t))
    drone += .0016 * np.sin(2 * np.pi * note * 2.01 * t)
    fluorescent = .0013 * (np.sin(2 * np.pi * 60 * t) + .3 * np.sin(2 * np.pi * 120 * t))
    fluorescent *= .78 + .18 * np.sin(2 * np.pi * .71 * t) ** 2
    room = np.convolve(rng.standard_normal(b - a).astype(np.float32), np.ones(17, dtype=np.float32) / 17, mode='same') * .0007
    bed[a:b] += (drone * intensity + fluorescent + room) * envelope
    if scene['id'] in [3, 4, 5]:
        stamp = scene['start'] + .4
        while stamp < scene['end'] - .5:
            x = np.arange(round(.26 * rate), dtype=np.float32) / rate
            beat = np.sin(2 * np.pi * (55 - 10 * x) * x) * np.exp(-x * 24) * .012 * intensity
            cursor = round(stamp * rate)
            bed[cursor:cursor + len(beat)] += beat
            second = cursor + round(.14 * rate)
            bed[second:second + len(beat)] += beat * .43
            stamp += float(rng.uniform(.82, 1.04))
    if scene['id'] == 4:
        for offset in [.12, .44, 3.8, 4.12, 8.1, 8.42]:
            x = np.arange(round(.17 * rate), dtype=np.float32) / rate
            alert = np.sin(2 * np.pi * (790 + 130 * x) * x) * .008
            alert *= np.minimum(1, x / .012) * np.minimum(1, (.17 - x) / .025)
            cursor = a + round(offset * rate)
            bed[cursor:cursor + len(alert)] += alert
        x = np.arange(round(1.2 * rate), dtype=np.float32) / rate
        shutter = np.convolve(rng.standard_normal(len(x)).astype(np.float32), np.ones(9) / 9, mode='same')
        shutter = (shutter * .007 + np.sin(2 * np.pi * 86 * x) * .003) * np.sin(np.pi * x / 1.2) ** 2
        bed[a:a + len(x)] += shutter
for shot in p['shots']:
    if shot['name'] in ['coffee', 'venom', 'request']:
        start = shot['start'] + .12
        for number in range(6 if shot['name'] != 'request' else 20):
            x = np.arange(round(.045 * rate), dtype=np.float32) / rate
            tick = (rng.standard_normal(len(x)) * .25 + np.sin(2 * np.pi * (1200 + number * 19) * x)) * np.exp(-x * 120) * .008
            cursor = round((start + number * .082) * rate)
            bed[cursor:cursor + len(tick)] += tick
    if shot['name'] in ['coffee', 'venom', 'strange_cup']:
        length = 1.6
        x = np.arange(round(length * rate), dtype=np.float32) / rate
        motor = (.004 * np.sin(2 * np.pi * 94 * x) + .002 * np.sin(2 * np.pi * 188 * x))
        motor *= np.minimum(1, x / .18) * np.minimum(1, (length - x) / .2)
        cursor = round((shot['start'] + .6) * rate)
        bed[cursor:cursor + len(motor)] += motor
        liquid = np.convolve(rng.standard_normal(len(x)).astype(np.float32), np.ones(5) / 5, mode='same') * .0035
        liquid *= np.sin(np.pi * x / length) ** 2 * (.8 + .2 * np.sin(2 * np.pi * 11 * x))
        bed[cursor:cursor + len(liquid)] += liquid
    if shot['name'] == 'recognition':
        x = np.arange(round(.7 * rate), dtype=np.float32) / rate
        impact = np.sin(2 * np.pi * 46 * x) * np.exp(-x * 7) * .015
        cursor = round((shot['start'] + shot['comparison_reveal_offset']) * rate)
        bed[cursor:cursor + len(impact)] += impact
fade = np.minimum(1, timeline / .14) * np.minimum(1, (duration - timeline) / .85)
bed *= fade
stereo = np.column_stack([bed, bed + np.roll(bed, 251) * .065])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6500,loudnorm=I=-29:TP=-8:LRA=8[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=2.3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
metadata = {'original_synthesis': True, 'effects': ['자판기 모터와 추출음', '키보드 입력', '형광등 험', '낮은 드론', '셔터와 비상 경보', '심장박동'], 'loudness_before_ducking_lufs': -29, 'duck_music_under_speech': True, 'full_length_seconds': duration}
(root / '.production/sound_design_01.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP16 배경음과 효과음 합성하는 단계 :: ', duration, flush=True)
