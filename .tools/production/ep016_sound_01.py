import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_016'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
t = np.arange(count, dtype=np.float32) / rate
rng = np.random.default_rng(13016)
bed = np.zeros(count, dtype=np.float32)
for frequency, amplitude in [(32.7, .0025), (49, .0038), (65.41, .0018), (98, .0010)]:
    bed += np.sin(2 * np.pi * frequency * t) * amplitude * (.75 + .2 * np.sin(2 * np.pi * .07 * t))
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    local = np.arange(b - a, dtype=np.float32) / rate
    length = scene['end'] - scene['start']
    envelope = np.minimum(1, local / .35) * np.minimum(1, (length - local) / .45)
    root_note = [65.41, 58.27, 65.41, 69.3, 58.27, 49, 65.41, 49][scene['id'] - 1]
    for ratio, volume in [(1, .0015), (1.1892, .0009), (1.4983, .0008)]:
        frequency = root_note * ratio * 2
        string = np.zeros(len(local), dtype=np.float32)
        for harmonic in range(1, 7):
            vibrato = .08 * np.sin(2 * np.pi * (4.7 + harmonic * .07) * local)
            string += np.sin(2 * np.pi * frequency * harmonic * local + vibrato) / harmonic ** 1.45
        bed[a:b] += string * volume * envelope * (.65 + .3 * np.sin(local * .8) ** 2)
    wind = rng.standard_normal(b - a).astype(np.float32)
    wind = np.convolve(wind, np.ones(23) / 23, mode='same')
    wind_gain = .019 if scene['id'] in [2, 3, 4, 5] else .006 if scene['id'] in [6, 8] else .002
    bed[a:b] += wind * wind_gain * envelope
    if scene['id'] in [3, 4, 6, 7]:
        for start in np.arange(scene['start'] + .25, scene['end'] - .8, .76 if scene['id'] in [3, 4] else .93):
            for delay, gain in [(0, 1), (.15, .5)]:
                pulse_t = np.arange(round(.27 * rate), dtype=np.float32) / rate
                heartbeat = (np.sin(2 * np.pi * 57 * pulse_t) + .2 * np.sin(2 * np.pi * 113 * pulse_t)) * np.exp(-pulse_t * 26) * .019 * gain
                cursor = round((start + delay) * rate)
                bed[cursor:cursor + len(heartbeat)] += heartbeat
    if scene['id'] in [2, 5, 6]:
        for offset in [1.2, length * .65]:
            crack_t = np.arange(round(.5 * rate), dtype=np.float32) / rate
            impulse = rng.standard_normal(len(crack_t)).astype(np.float32)
            impulse = np.convolve(impulse, np.ones(3) / 3, mode='same')
            crack = impulse * np.exp(-crack_t * 25) * .045
            crack += np.sin(2 * np.pi * (145 - 80 * crack_t) * crack_t) * np.exp(-crack_t * 10) * .014
            cursor = a + round(offset * rate)
            bed[cursor:cursor + len(crack)] += crack
    if scene['id'] == 5:
        for start in np.arange(scene['start'] + 2.1, scene['end'] - .4, .6):
            x = np.arange(round(.2 * rate), dtype=np.float32) / rate
            step = (rng.standard_normal(len(x)) * .5 + np.sin(2 * np.pi * 103 * x)) * np.exp(-x * 25) * .011
            cursor = round(start * rate)
            bed[cursor:cursor + len(step)] += step
    impact_t = np.arange(round(.7 * rate), dtype=np.float32) / rate
    impact = np.sin(2 * np.pi * (52 - 12 * impact_t) * impact_t) * np.exp(-impact_t * 7) * .023
    bed[a:a + len(impact)] += impact
bed *= np.minimum(1, t / .15) * np.minimum(1, (duration - t) / .45)
stereo = np.column_stack([bed, bed + np.roll(bed, 307) * .08])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
mix = root / 'audio/mix_01.wav'
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=26,lowpass=f=6200,volume=1.5[sound];[sound][control]sidechaincompress=threshold=0.014:ratio=4:attack=7:release=140[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', '48000', '-ac', '2', str(mix)], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(mix), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
events = {'original_synthesis': True, 'effects': ['눈보라', '얼음 균열', '심장박동', '심해 저주파', '현악기 계열의 음산한 합성 음악', '설원 발걸음'], 'duck_music_under_speech': True}
(root / '.production/sound_design_01.json').write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP13 음향 합성하는 단계 :: ', duration, flush=True)
