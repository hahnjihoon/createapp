import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_682'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
timeline = np.arange(count, dtype=np.float32) / rate
rng = np.random.default_rng(18682)
bed = np.zeros(count, dtype=np.float32)
quiet_start, quiet_end = p['scenes'][3]['start'], p['scenes'][3]['end']
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = scene['end'] - scene['start']
    envelope = np.minimum(1, t / .3) * np.minimum(1, (length - t) / .4)
    intensity = [.68, .82, .95, .02, 1.05, 1.16, .92, .74][scene['id'] - 1]
    note = [46.25, 46.25, 43.65, 46.25, 49, 43.65, 41.2, 46.25][scene['id'] - 1]
    score = np.sin(2 * np.pi * note * t) * .004
    for ratio, volume in [(1.4983, .0018), (2.003, .0012), (2.3784, .001), (4, .0005)]:
        score += np.sin(2 * np.pi * note * ratio * t + .12 * np.sin(2 * np.pi * .37 * t)) * volume
    score *= .75 + .22 * np.sin(2 * np.pi * .32 * t) ** 2
    bed[a:b] += score * intensity * envelope
    if scene['id'] in [3, 5, 6, 7]:
        stamp = scene['start'] + .25
        while stamp < scene['end'] - .45:
            x = np.arange(round(.22 * rate), dtype=np.float32) / rate
            beat = np.sin(2 * np.pi * (53 - 12 * x) * x) * np.exp(-x * 27) * .008 * intensity
            cursor = round(stamp * rate)
            bed[cursor:cursor + len(x)] += beat
            second = cursor + round(.12 * rate)
            bed[second:second + len(x)] += beat * .4
            stamp += float(rng.uniform(.72, .94))
    if scene['id'] in [5, 6]:
        for offset in [.2, .52, 3.2, 3.52, 7.2, 7.52]:
            x = np.arange(round(.12 * rate), dtype=np.float32) / rate
            alert = np.sin(2 * np.pi * 850 * x) * np.sin(np.pi * x / .12) ** 2 * .0045
            cursor = a + round(offset * rate)
            bed[cursor:cursor + len(x)] += alert
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    if shot['name'] in ['acid', 'aftermath']:
        noise = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(11) / 11, mode='same') * .0013
        bed[a:b] += noise * (.65 + .3 * np.sin(2 * np.pi * 1.9 * t) ** 2)
    if shot['name'] == 'gate':
        x = np.arange(round(1.0 * rate), dtype=np.float32) / rate
        gate = (np.sin(2 * np.pi * 82 * x) * .003 + np.convolve(rng.standard_normal(len(x)), np.ones(13) / 13, mode='same') * .004)
        gate *= np.sin(np.pi * x) ** 2
        bed[a:a + len(x)] += gate
    if shot['name'] == 'wall':
        for offset in [.25, 1.15, 2.4]:
            x = np.arange(round(.55 * rate), dtype=np.float32) / rate
            scrape = np.convolve(rng.standard_normal(len(x)).astype(np.float32), np.ones(5) / 5, mode='same')
            scrape = (scrape + .35 * np.sin(2 * np.pi * 230 * x)) * np.sin(np.pi * x / .55) ** 2 * .004
            cursor = a + round(offset * rate)
            bed[cursor:cursor + len(x)] += scrape
    if shot['name'] == 'eye_crack':
        x = np.arange(round(.65 * rate), dtype=np.float32) / rate
        impact = np.sin(2 * np.pi * 41 * x) * np.exp(-x * 8) * .008
        bed[a:a + len(x)] += impact
fade = np.minimum(1, timeline / .15) * np.minimum(1, (duration - timeline) / .85)
bed *= fade
stereo = np.column_stack([bed, bed + np.roll(bed, 287) * .07])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6000,loudnorm=I=-29:TP=-8:LRA=10,volume=\'if(between(t,' + str(quiet_start) + ',' + str(quiet_end) + '),0.06,1)\':eval=frame[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=2.3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
(root / '.production/sound_design_01.json').write_text(json.dumps({'original_synthesis': True, 'music': '저음 중심 재난형 미스터리 화성', 'effects': ['산성 격리조의 미세한 환경음', '게이트', '금속 긁힘', '경보', '심장박동'], 'human_dialogue': False, 'creature_speech': False, 'quiet_scene': 4, 'duck_music_under_speech': True}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP18 배경음·경보·정적 합성하는 단계 :: ', duration, flush=True)
