import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_173'
p = json.loads((root / 'project_03.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
t = np.arange(count, dtype=np.float32) / rate
rng = np.random.default_rng(14173)
bed = .0028 * np.sin(2 * np.pi * 47 * t) + .0013 * np.sin(2 * np.pi * 70.5 * t)
noise = rng.standard_normal(count).astype(np.float32)
bed += np.convolve(noise, np.ones(51) / 51, mode='same') * .0025
events = []
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    local = np.arange(b - a, dtype=np.float32) / rate
    length = scene['end'] - scene['start']
    envelope = np.minimum(1, local / .25) * np.minimum(1, (length - local) / .25)
    if scene['id'] == 3:
        rain = rng.standard_normal(b - a).astype(np.float32)
        rain -= np.convolve(rain, np.ones(29) / 29, mode='same')
        bed[a:b] += rain * .0038 * envelope
        events.append({'type': 'rain_on_wet_asphalt', 'start': scene['start'], 'end': scene['end']})
    if scene['id'] in [4, 5, 6]:
        rail = rng.standard_normal(b - a).astype(np.float32)
        rail = np.convolve(rail, np.ones(17) / 17, mode='same')
        modulation = .6 + .3 * np.sin(2 * np.pi * .65 * local) ** 2
        rail *= modulation * .011 * envelope
        rail += np.sin(2 * np.pi * 88 * local) * .0021 * envelope
        bed[a:b] += rail
        if scene['id'] != 6:
            for stamp in np.arange(scene['start'] + .15, scene['end'] - .3, .52):
                x = np.arange(round(.16 * rate), dtype=np.float32) / rate
                click = (np.sin(2 * np.pi * 162 * x) + .2 * rng.standard_normal(len(x))) * np.exp(-x * 38) * .009
                cursor = round(stamp * rate)
                bed[cursor:cursor + len(click)] += click
        events.append({'type': 'subway_running_rumble' if scene['id'] != 6 else 'subway_braking_room_tone', 'start': scene['start'], 'end': scene['end']})
    if scene['id'] in [1, 4, 5]:
        stamp = scene['start'] + .7
        while stamp < scene['end'] - .5:
            x = np.arange(round(.3 * rate), dtype=np.float32) / rate
            pulse = np.sin(2 * np.pi * 55 * x) * np.exp(-x * 25) * (.017 if scene['id'] == 5 else .010)
            cursor = round(stamp * rate)
            bed[cursor:cursor + len(pulse)] += pulse
            second = cursor + round(.15 * rate)
            bed[second:second + len(pulse)] += pulse * .45
            stamp += float(rng.uniform(.67, 1.12))
        events.append({'type': 'irregular_heartbeat', 'start': scene['start'], 'end': scene['end']})
for entry in p['dialogue']:
    if entry['type'] == 'transmission':
        for stamp in [entry['start'] - .04, entry['end'] - .03]:
            x = np.arange(round(.12 * rate), dtype=np.float32) / rate
            static = rng.standard_normal(len(x)).astype(np.float32)
            static -= np.convolve(static, np.ones(13) / 13, mode='same')
            static *= np.exp(-x * 34) * .010
            cursor = max(0, round(stamp * rate))
            bed[cursor:cursor + len(static)] += static
        events.append({'type': 'radio_static', 'start': entry['start'], 'end': entry['end']})
scrapes = []
for shot in p['shots']:
    if shot.get('blink_out'):
        scrapes.append((shot['end'] - .12, .28, .020))
confirm = next(d for d in p['dialogue'] if d['id'] == 'controller_confirm')
scrapes.append((confirm['end'] + .13, .43, .045))
scrapes.append((p['speech_end'] + .04, .61, .045))
for start, length, gain in scrapes:
    x = np.arange(round(length * rate), dtype=np.float32) / rate
    raw = rng.standard_normal(len(x)).astype(np.float32)
    coarse = np.convolve(raw, np.ones(5) / 5, mode='same') - np.convolve(raw, np.ones(53) / 53, mode='same')
    envelope = np.minimum(1, x / .025) * np.minimum(1, (length - x) / .06)
    texture = coarse * (.65 + .35 * np.sin(2 * np.pi * 27 * x) ** 2)
    texture += np.sin(2 * np.pi * 173 * x) * .12 + np.sin(2 * np.pi * 287 * x) * .08
    scrape = texture * envelope * gain
    cursor = round(start * rate)
    bed[cursor:cursor + len(scrape)] += scrape
    events.append({'type': 'concrete_scrape', 'start': start, 'end': start + length})
silence_start = p['speech_end'] + .69
bed *= np.minimum(1, t / .15)
bed[round(silence_start * rate):] = 0
stereo = np.column_stack([bed, bed + np.roll(bed, 239) * .07])
sound = root / 'audio/sound_design_02.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
mix = root / p['active_mix']
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6600,volume=1.7[sound];[sound][control]sidechaincompress=threshold=0.014:ratio=4:attack=7:release=140[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(mix)], check=True)
with wave.open(str(mix), 'rb') as source:
    mixed = np.frombuffer(source.readframes(source.getnframes()), dtype=np.int16).reshape(-1, 2).copy()
mixed[round(silence_start * rate):] = 0
with wave.open(str(mix), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes(mixed.tobytes())
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(mix), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_03.mp3')], check=True)
events.append({'type': 'complete_silence', 'start': silence_start, 'end': duration})
(root / '.production/sound_events_02.json').write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
p['final_silence_start'] = silence_start
(root / 'project_03.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP14 열차·무전·콘크리트 마찰음 저장하는 단계 :: ', duration, silence_start, flush=True)
