import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_343'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
timeline = np.arange(count, dtype=np.float32) / rate
rng = np.random.default_rng(17343)
bed = np.zeros(count, dtype=np.float32)
freeze, resume = p['experiment']['freeze_start'], p['experiment']['resume']
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = scene['end'] - scene['start']
    envelope = np.minimum(1, t / .45) * np.minimum(1, (length - t) / .7)
    note = [73.416, 73.416, 69.296, 65.406, 73.416, 73.416, 69.296][scene['id'] - 1]
    score = np.zeros(len(t), dtype=np.float32)
    for ratio, volume in [(1, .0038), (1.4983, .0022), (2, .0016), (2.9966, .0011), (4.004, .0006)]:
        tone = np.zeros(len(t), dtype=np.float32)
        for harmonic in range(1, 6):
            tone += np.sin(2 * np.pi * note * ratio * harmonic * t + .09 * np.sin(2 * np.pi * .25 * t)) / harmonic ** 2
        score += tone * volume
    score *= .8 + .18 * np.sin(2 * np.pi * .12 * t)
    absolute = scene['start'] + t
    stasis = (absolute >= freeze) & (absolute < resume)
    score[stasis] *= .025
    bed[a:b] += score * envelope
    if scene['id'] in [1, 2, 7]:
        for stamp in np.arange(.3, length - .95, 4.4):
            x = np.arange(round(.9 * rate), dtype=np.float32) / rate
            bell = (np.sin(2 * np.pi * note * 8 * x) + .17 * np.sin(2 * np.pi * note * 20.9 * x)) * np.exp(-x * 5) * .0015
            cursor = a + round(stamp * rate)
            bed[cursor:cursor + len(x)] += bell
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    if shot['name'] in ['prague', 'resumed_city']:
        noise = rng.standard_normal(len(t)).astype(np.float32)
        traffic = np.convolve(noise, np.ones(21) / 21, mode='same') * .004
        traffic *= .35 + .65 * np.sin(np.pi * np.minimum(1, t / 2.3)) ** 2
        bed[a:b] += traffic
        if shot['name'] == 'resumed_city':
            for offset in [.35, .58, 1.8]:
                x = np.arange(round(.11 * rate), dtype=np.float32) / rate
                chirp = np.sin(2 * np.pi * (2250 * x + 1850 * x ** 2)) * np.sin(np.pi * x / .11) ** 2 * .0018
                cursor = a + round(offset * rate)
                bed[cursor:cursor + len(x)] += chirp
    if shot['name'] in ['chamber', 'return_visit', 'portrait']:
        for offset in rng.uniform(.15, max(.2, len(t) / rate - .1), max(1, round(len(t) / rate * 2))):
            x = np.arange(round(.035 * rate), dtype=np.float32) / rate
            crackle = rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 140) * .0009
            cursor = a + round(offset * rate)
            bed[cursor:cursor + len(x)] += crackle
    if shot['name'] == 'rooftop':
        for stamp in np.arange(shot['start'] + .3, shot['end'] - .1, 1.0):
            x = np.arange(round(.14 * rate), dtype=np.float32) / rate
            pulse = np.sin(2 * np.pi * 54 * x) * np.exp(-x * 32) * .0013
            cursor = round(stamp * rate)
            bed[cursor:cursor + len(x)] += pulse
for stamp in [freeze, resume]:
    x = np.arange(round(.8 * rate), dtype=np.float32) / rate
    hit = np.sin(2 * np.pi * 46 * x) * np.exp(-x * 6) * .0045
    cursor = round(stamp * rate)
    bed[cursor:cursor + len(x)] += hit
fade = np.minimum(1, timeline / .2) * np.minimum(1, (duration - timeline) / 1.1)
bed *= fade
stereo = np.column_stack([bed, bed + np.roll(bed, 311) * .08])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6500,loudnorm=I=-29:TP=-8:LRA=12,volume=\'if(between(t,' + str(freeze) + ',' + str(resume) + '),0.045,1)\':eval=frame[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=2.3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
metadata = {'original_synthesis': True, 'music': '저음 드론과 넓은 배음 화성, 희미한 종소리의 신비로운 음악', 'effects': ['도시의 공기와 차량', '작은 새소리', '벽난로', '연구원의 내적 심장박동'], 'freeze_start': freeze, 'resume': resume, 'frozen_music_gain': .025, 'ambient_sound_during_freeze': False, 'loudness_before_ducking_lufs': -29, 'duck_music_under_speech': True}
(root / '.production/sound_design_01.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP17 음악·정적·도시 소음 복귀 합성하는 단계 :: ', duration, freeze, resume, flush=True)
