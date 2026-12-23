import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
WORK = EPISODE / 'work'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
timeline = json.loads((EPISODE / 'timeline/timeline_01.json').read_text(encoding='utf-8'))
credits = json.loads((EPISODE / 'music/credits.json').read_text(encoding='utf-8'))
rate, duration = 48000, 1200
count = rate * duration
assert shutil.disk_usage(BASE).free > 25 * 1024 ** 3
bed = np.memmap(WORK / 'soundscape_bed.f32', dtype='<f4', mode='w+', shape=(count, 2))
for first in range(0, count, rate * 10):
    bed[first:first + rate * 10] = 0
music_records, environment_records, effect_records, piano_records = [], [], [], []
groups = [(63, 80, 'Long Note Two', 180, -40), (160, 240, 'Long Note Two', 220, -36),
          (240, 400, 'Clean Soul', 0, -32), (400, 560, 'Clean Soul', 0, -35),
          (560, 720, 'Blue Feather', 0, -30), (800, 1185, 'Almost in F', 390, -30)]
for start, end, title, offset, target_lufs in groups:
    track = next(row for row in credits if row['title'] == title)
    source = EPISODE / track['file']
    with source.open('rb') as file:
        assert hashlib.file_digest(file, 'sha256').hexdigest() == track['sha256']
    decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-ss', str(offset), '-i', str(source),
                              '-t', str(end - start), '-ar', str(rate), '-ac', '2', '-f', 'f32le', 'pipe:1'],
                             capture_output=True, check=True)
    samples = np.frombuffer(decoded.stdout, dtype='<f4').reshape(-1, 2).copy()
    del decoded
    assert len(samples) >= round((end - start) * rate) - 2, (title, len(samples), end - start)
    samples = samples[:round((end - start) * rate)]
    if len(samples) < round((end - start) * rate):
        samples = np.pad(samples, ((0, round((end - start) * rate) - len(samples)), (0, 0)))
    gain = target_lufs - float(track['measurement']['input_i'])
    samples *= 10 ** (gain / 20)
    fade = min(round(6 * rate), len(samples) // 3)
    samples[:fade] *= (np.sin(np.linspace(0, math.pi / 2, fade, dtype=np.float32)) ** 2)[:, None]
    samples[-fade:] *= (np.cos(np.linspace(0, math.pi / 2, fade, dtype=np.float32)) ** 2)[:, None]
    bed[round(start * rate):round(end * rate)] += samples
    music_records.append({'start': start, 'end': end, 'title': title, 'source_offset': offset,
                          'gain_db': gain, 'target_lufs_starting_point': target_lufs, 'music_only_fades': True})
    print('장면 분위기에 맞는 작은 음악을 배치하는 단계 :: ', title, start, end, flush=True)

for scene in timeline['scenes']:
    number = scene['scene']
    first, last = round(scene['first'] / 30 * rate), round(scene['last'] / 30 * rate)
    length = last - first
    rng = np.random.default_rng(503100 + number)
    room = 'greenhouse air and foliage' if number == 9 else 'quiet kitchen room' if number in [7, 8] else 'soft dining room' if number >= 11 else 'contained air'
    low, high = (90, 2400) if number == 9 else (65, 900) if number in [7, 8] else (85, 650)
    sos = butter(2, [low, high], btype='bandpass', fs=rate, output='sos')
    state = np.zeros((len(sos), 2))
    amplitude = .0011 if number <= 3 else .00065 if number < 11 else .00045
    for local in range(0, length, rate * 5):
        size = min(rate * 5, length - local)
        noise, state = sosfilt(sos, rng.standard_normal(size).astype(np.float32), zi=state)
        envelope = 1 + .08 * np.sin((np.arange(size, dtype=np.float32) + local) / rate * .23 + number)
        noise = (noise * envelope * amplitude).astype(np.float32)
        bed[first + local:first + local + size, 0] += noise
        bed[first + local:first + local + size, 1] += noise * .94
    edge = min(rate, length // 4)
    bed[first:first + edge] *= np.linspace(.85, 1, edge, dtype=np.float32)[:, None]
    environment_records.append({'scene': number, 'start': first / rate, 'end': last / rate,
                                'kind': room, 'source': 'original procedural room texture', 'seed': 503100 + number})

effects = [
    ('soft_footstep', t, .35, -36) for t in [7.1, 8.0, 9.2, 10.1, 115.5, 116.6, 117.7, 402.1, 403.2, 404.4, 405.4, 854.1, 855.2]
]
effects += [('door_latch', 18.2, 1.0, -35), ('floor_scrape', 39.3, 2.0, -43),
            ('metal_tray', 84.1, 1.2, -31), ('metal_tray', 91.5, .8, -39),
            ('cloth', 134.8, 1.0, -41), ('paper', 165.2, .7, -35),
            ('metal_cup', 198.0, .8, -33), ('metal_cup', 203.5, .6, -38),
            ('ceramic', 261.8, 1.0, -34), ('ceramic', 309.5, 1.0, -34),
            ('paper', 326.8, .9, -38), ('crayon_snap', 356.6, .28, -31),
            ('crayon', 372.2, 1.5, -37), ('crayon', 379.2, 1.0, -39),
            ('metal_cup', 421.5, .5, -38), ('cloth', 437.0, .8, -41),
            ('ceramic', 455.2, .7, -36), ('knife_board', 515.1, .25, -34),
            ('knife_board', 517.0, .25, -36), ('knife_board', 520.2, .25, -35),
            ('knife_board', 532.5, .25, -36), ('knife_board', 536.6, .25, -35),
            ('simmer', 561.0, 14.0, -41), ('simmer', 578.0, 12.0, -43),
            ('ceramic', 608.0, .7, -38), ('leaves', 650.1, 2.0, -42),
            ('leaves', 660.3, .8, -38), ('leaves', 679.5, 1.3, -42),
            ('glass', 695.6, 1.2, -35), ('cloth', 806.3, 1.0, -40),
            ('glass', 821.5, 1.0, -34), ('ceramic', 839.2, .9, -34),
            ('ceramic', 841.8, .8, -36), ('soft_footstep', 856.5, .4, -39),
            ('candle', 937.0, .5, -38), ('ceramic', 951.2, .8, -37),
            ('ceramic', 965.3, .6, -41), ('cloth', 982.1, .9, -39),
            ('soil', 1170.8, 1.1, -39), ('leaves', 1177.5, 1.2, -43)]
for index, (kind, start, seconds, peak_db) in enumerate(effects):
    length = round(seconds * rate)
    t = np.arange(length, dtype=np.float32) / rate
    rng = np.random.default_rng(503200 + index)
    noise = rng.standard_normal(length).astype(np.float32)
    if kind in ['metal_tray', 'metal_cup', 'ceramic', 'glass', 'door_latch']:
        frequencies = {'metal_tray': [271, 721, 1287], 'metal_cup': [741, 1627, 2891],
                       'ceramic': [1100, 2433, 3751], 'glass': [1540, 3337, 5449], 'door_latch': [163, 387, 811]}[kind]
        sound = np.zeros(length, dtype=np.float32)
        for harmonic, frequency in enumerate(frequencies, 1):
            sound += np.sin(2 * math.pi * frequency * t) * np.exp(-t * (8 + harmonic * 3)) / harmonic
        sound += noise * np.exp(-t * 80) * .28
    else:
        high = 650 if kind == 'soft_footstep' else 7500 if kind in ['paper', 'leaves', 'cloth'] else 3300
        sound = sosfilt(butter(2, [95, high], btype='bandpass', fs=rate, output='sos'), noise).astype(np.float32)
        if kind == 'soft_footstep':
            sound += np.sin(2 * math.pi * 84 * t) * np.exp(-t * 27)
        if kind in ['simmer', 'floor_scrape', 'crayon', 'leaves', 'soil', 'paper', 'cloth']:
            envelope = np.maximum(0, np.sin(np.linspace(0, math.pi, length, dtype=np.float32))) ** 1.3
        else:
            envelope = (1 - np.exp(-t * 200)) * np.exp(-t * (45 if kind == 'crayon_snap' else 20))
        sound *= envelope
    attack = min(round(.003 * rate), length // 10)
    sound[:attack] *= np.linspace(0, 1, attack, dtype=np.float32)
    release = min(round(.04 * rate), length // 4)
    sound[-release:] *= np.linspace(1, 0, release, dtype=np.float32)
    sound *= 10 ** (peak_db / 20) / max(float(np.max(np.abs(sound))), 1e-9)
    first = round(start * rate)
    pan = .12 * math.sin(index)
    bed[first:first + length, 0] += sound * math.sqrt(.5 - pan)
    bed[first:first + length, 1] += sound * math.sqrt(.5 + pan)
    effect_records.append({'kind': kind, 'start': start, 'duration': seconds, 'peak_dbfs': peak_db,
                           'source': 'original procedural foley', 'seed': 503200 + index})

notes = [(737.7, 'C4', -26), (746.3, 'D4', -28), (750.2, 'E4', -27),
         (754.4, 'C4', -27), (759.0, 'D4', -28), (763.1, 'E4', -27),
         (774.1, 'C4', -27), (778.6, 'D4', -28), (782.9, 'E4', -27),
         (790.4, 'C4', -31), (794.7, 'E4', -32),
         (1187.0, 'C4', -31), (1190.5, 'D4', -33), (1194.1, 'E4', -32)]
for start, note, peak_db in notes:
    source = EPISODE / 'music/piano_samples' / f'GPiano_sus_{note}_v2_rr1_Player.wav'
    decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', str(source), '-ar', str(rate),
                              '-ac', '2', '-t', '6', '-f', 'f32le', 'pipe:1'], capture_output=True, check=True)
    samples = np.frombuffer(decoded.stdout, dtype='<f4').reshape(-1, 2).copy()
    del decoded
    samples *= 10 ** (peak_db / 20) / max(float(np.max(np.abs(samples))), 1e-8)
    release = min(rate, len(samples) // 4)
    samples[-release:] *= np.linspace(1, 0, release, dtype=np.float32)[:, None]
    first = round(start * rate)
    length = min(len(samples), count - first)
    bed[first:first + length] += samples[:length]
    piano_records.append({'start': start, 'note': note, 'peak_dbfs': peak_db, 'source': str(source.relative_to(EPISODE))})

voice_path = WORK / 'voice_resampled.f32'
subprocess.run([str(FFMPEG), '-nostdin', '-y', '-v', 'error', '-i', timeline['voice'], '-ar', str(rate),
                '-ac', '2', '-f', 'f32le', str(voice_path)], check=True)
voice = np.memmap(voice_path, dtype='<f4', mode='r', shape=(count, 2))
for first in range(0, count, rate):
    sample = voice[first:first + rate]
    if np.max(np.abs(sample)) > .008:
        bed[max(0, first - rate // 3):min(count, first + rate * 4 // 3)] *= 10 ** (-.8 / 20)
quiet_first, quiet_last = round(937.2 * rate), round(939.2 * rate)
bed[quiet_first:quiet_last] *= .06
ending_first = 1185 * rate
for first in range(ending_first, count, rate):
    if first >= 1198 * rate:
        length = min(rate, count - first)
        bed[first:first + length] *= np.linspace((count - first) / (2 * rate), (count - first - length) / (2 * rate), length, dtype=np.float32)[:, None]
background_gain = 1.0
for attempt in range(10):
    peak = 0
    for first in range(0, count, rate * 5):
        candidate = voice[first:first + rate * 5] + bed[first:first + rate * 5] * background_gain
        assert np.isfinite(candidate).all(), first
        peak = max(peak, float(np.max(np.abs(candidate))))
    if peak <= 10 ** (-1.3 / 20):
        break
    background_gain *= .8
assert peak <= 10 ** (-1.3 / 20), peak
mix_path = WORK / 'final_mix.wav'
with subprocess.Popen([str(FFMPEG), '-nostdin', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(rate), '-ac', '2',
                       '-i', 'pipe:0', '-c:a', 'pcm_s24le', str(mix_path)], stdin=subprocess.PIPE) as process:
    for first in range(0, count, rate * 5):
        samples = voice[first:first + rate * 5] + bed[first:first + rate * 5] * background_gain
        process.stdin.write(samples.astype('<f4').tobytes())
    process.stdin.close()
    assert process.wait() == 0
bed.flush()
record = {'rate': rate, 'duration': duration, 'music': music_records, 'environments': environment_records,
          'effects': effect_records, 'piano': piano_records, 'music_scene_10': False,
          'narration_tempo': 1.0, 'narration_fade_or_overlap': False, 'narration_gain_changed': False,
          'background_gain': background_gain, 'sample_peak_dbfs': 20 * math.log10(peak),
          'direct_audio_listening': False, 'source_credits': 'music/credits.json',
          'piano_credits': 'music/piano_samples/credits.json'}
(EPISODE / 'music/soundscape.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('원래 속도 음성과 장면 음향을 완성하는 단계 :: ', duration, record['sample_peak_dbfs'], flush=True)
