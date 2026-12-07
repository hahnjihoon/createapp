import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_18906'
audio = root / 'audio'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
sr = 48000
version = sys.argv[1] if len(sys.argv) > 1 else '01'
if version != '01':
    timings = json.loads((root / f'.production/narration_timing_{version}.json').read_text(encoding='utf-8'))
    frames = timings['total_frames'] * (sr // p['fps'])
    end = timings['body_frames'] / p['fps']
else:
    frames = p['duration'] * sr
    end = p['body_end']
duration = frames / sr
score = np.zeros((frames, 2), dtype=np.float32)
rng = np.random.default_rng(818906)
chords = [(43, 50, 57), (39, 46, 55), (41, 48, 57), (38, 45, 53), (43, 50, 58), (41, 48, 56)]
for section, tick in enumerate(np.arange(-4, duration - 1, 8.25)):
    first = max(0, round(tick * sr))
    stop = min(frames, round((tick + 13.0) * sr))
    t = np.arange(first, stop, dtype=np.float32) / sr - tick
    chord = chords[section % len(chords)] if tick < end else chords[0]
    strength = .64 + .24 * np.cos(tick * .019)
    if 140 <= tick <= 310:
        strength += .10
    envelope = np.sin(np.pi * np.clip(t / 13.0, 0, 1)) ** 1.5 * strength
    for channel in range(2):
        signal = np.zeros_like(t)
        for j, note in enumerate(chord):
            f = 440 * 2 ** ((note - 69) / 12)
            phase = np.float32(2 * np.pi * (f + (channel - .5) * (j + 1) * .135)) * t
            phase += .17 * np.sin(2 * np.pi * (4.1 + j * .2) * t + j)
            gain = [.029, .0090, .0060][j]
            signal += (np.sin(phase) + .27 * np.sin(phase * 2 + j) + .115 * np.sin(phase * 3.001)) * gain
        score[first:stop, channel] += signal * envelope

for cue, gain, life in [(0, .027, 8), (121, .019, 6), (180, .018, 6), (389, .024, 8),
                         (451, .020, 6), (630, .019, 8), (734, .023, 8), (810, .027, 15)]:
    first = round(cue * end / p['body_end'] * sr)
    stop = min(round(end * sr), first + round(life * sr))
    t = np.arange(stop - first, dtype=np.float32) / sr
    noise = rng.normal(0, 1, len(t)).astype(np.float32)
    noise = np.convolve(noise, np.ones(121, dtype=np.float32) / 121, 'same')
    level = np.sin(np.pi * np.clip(t / life, 0, 1)) ** 1.3
    air = .48 * noise + np.sin(2 * np.pi * (44.0 + .25 * t) * t) * .52
    score[first:stop, 0] += gain * level * air
    score[first:stop, 1] += gain * level * np.roll(air, 233) * .94

with wave.open(str(audio / f'narration_{version}.wav'), 'rb') as track:
    assert track.getnframes() == frames and track.getnchannels() == 1
    voice = np.frombuffer(track.readframes(frames), dtype='<i2').astype(np.float32) / 32768
side_level = np.sqrt(np.mean(voice[:len(voice) // 480 * 480].reshape(-1, 480) ** 2, axis=1))
duck = np.convolve(np.clip(side_level * 18, 0, 1), np.ones(45) / 45, 'same')
for start in range(0, frames, sr * 30):
    stop = min(frames, start + sr * 30)
    positions = np.arange(start, stop, dtype=np.float64)
    shaped = np.interp(positions / 480, np.arange(len(duck)), duck).astype(np.float32)
    fade_out = np.clip((frames - positions) / (sr * 2), 0, 1).astype(np.float32)
    score[start:stop] *= ((1 - shaped * .67) * fade_out)[:, None]
mix = score + voice[:, None]
gain = min(1, .91 / float(np.max(np.abs(mix))))
mix *= gain
for label, signal in [('score', score), ('mix', mix)]:
    with wave.open(str(audio / f'{label}_{version}.wav'), 'wb') as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(sr)
        for start in range(0, frames, sr * 30):
            block = signal[start:start+sr*30]
            out.writeframes((np.clip(block, -1, 1) * 32767).astype('<i2').tobytes())
subprocess.run([ff, '-y', '-v', 'error', '-i', str(audio / f'mix_{version}.wav'), '-c:a', 'libmp3lame', '-b:a', '192k',
                str(root / f'exports/audio_mix_{version}.mp3')], check=True)
print('FIELD FILES 8화 저음 음악과 음성 믹싱하는 단계 :: ', round(duration, 3), round(float(np.max(np.abs(mix))), 3), flush=True)

