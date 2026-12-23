import hashlib
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
FF = str(BASE / '.tools/bin/ffmpeg.exe')
WORK = EPISODE / 'work/recut02'
OUT = EPISODE / 'audio/recut02'
OUT.mkdir(exist_ok=True)
t = json.loads((EPISODE / 'timeline/timeline_02.json').read_text(encoding='utf-8'))
rate = 48000
count = t['total_frames'] * 1600
voice, old_rate = sf.read(t['voice'], dtype='float32', always_2d=True)
assert old_rate == 24000
voice = signal.resample_poly(voice, 2, 1, axis=0).astype(np.float32)
assert len(voice) == count
music, effects = np.zeros((count, 2), np.float32), np.zeros((count, 2), np.float32)
scene_index = {r['scene']: r for r in t['scenes']}
credits = json.loads((EPISODE / 'music/credits.json').read_text(encoding='utf-8'))
music_records, events, piano_records = [], [], []
for first_scene, last_scene, title, offset, target in [(0, 3, 'Long Note Two', 180, -36),
    (4, 6, 'Clean Soul', 0, -34), (7, 9, 'Blue Feather', 0, -34), (11, 14, 'Almost in F', 390, -35)]:
    first, last = scene_index[first_scene]['first'] * 1600, scene_index[last_scene]['last'] * 1600
    track = next(r for r in credits if r['title'] == title)
    source = EPISODE / track['file']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == track['sha256']
    result = subprocess.run([FF, '-nostdin', '-v', 'error', '-ss', str(offset), '-i', str(source),
        '-t', str((last - first) / rate + .1), '-ar', str(rate), '-ac', '2', '-f', 'f32le', 'pipe:1'],
        capture_output=True, check=True)
    values = np.frombuffer(result.stdout, '<f4').reshape(-1, 2)[:last - first].copy()
    assert len(values) == last - first
    values *= 10 ** ((target - float(track['measurement']['input_i'])) / 20)
    fade = min(round(1.7 * rate), len(values) // 3)
    values[:fade] *= np.sin(np.linspace(0, math.pi / 2, fade))[:, None] ** 2
    values[-fade:] *= np.cos(np.linspace(0, math.pi / 2, fade))[:, None] ** 2
    music[first:last] += values
    music_records.append({'title': title, 'start': first / rate, 'end': last / rate,
                          'target_lufs': target, 'credit': track['license_page']})
rng = np.random.default_rng(503202)
for scene in t['scenes']:
    first, last = scene['first'] * 1600, scene['last'] * 1600
    noise = signal.sosfilt(signal.butter(2, [110, 1800 if scene['scene'] == 9 else 700],
        btype='bandpass', fs=rate, output='sos'), rng.standard_normal(last - first)).astype(np.float32)
    noise *= .00028
    effects[first:last, 0] += noise
    effects[first:last, 1] += noise * .93
for shot in t['shots']:
    asset = shot['asset_id']
    start, duration = shot['first'] / 30, (shot['last'] - shot['first']) / 30
    cues = []
    if asset == 'scene_01_04': cues = [('cloth', .4, 1.3, .32)]
    if asset == 'scene_01_03': cues = [('scrape', .5, min(1.6, duration - .6), .65)]
    if asset == 'scene_01_05': cues = [('cloth', .2, .7, .22)]
    if asset == 'scene_02_01': cues = [('tray_slide', .06, min(1.9, duration - .2), 1.0), ('door', min(2.15, duration - .4), .38, .6)]
    if asset == 'scene_02_02': cues = [('air', .25, 1.1, .16)]
    if asset == 'scene_02_04': cues = [('cloth', .1, .75, .25)]
    if asset == 'scene_02_05': cues = [('wet', duration * .45, .3, .24)]
    if asset == 'scene_03_01': cues = [('paper', .15, .65, .62), ('paper', duration * .65, .5, .43)]
    if asset == 'scene_03_02': cues = [('paper', .06, .3, .35)]
    if asset == 'scene_03_03': cues = [('metal', .18, .33, .42), ('metal', min(1.4, duration * .7), .2, .24)]
    if asset in ['scene_03_04', 'scene_03_05']: cues = [('cloth', .28, .8, .23)]
    if asset == 'scene_04_01': cues = [('ceramic', duration * .69, .35, .8)]
    if asset == 'scene_04_02': cues = [('tray_slide', .1, min(1.6, duration * .7), .55), ('ceramic', duration * .74, .3, .4)]
    if asset == 'scene_04_04': cues = [('wet', duration * .42, .3, .22)]
    if asset == 'scene_04_05': cues = [('ceramic', duration * .58, .38, .65)]
    if asset == 'scene_05_01': cues = [('paper', .1, .6, .45), ('wood', min(1.0, duration * .6), .18, .4)]
    if asset == 'scene_05_02': cues = [('cloth', .3, .5, .22)]
    if asset == 'scene_05_03': cues = [('snap', .015, .16, .65), ('paper', duration * .6, .35, .22)]
    if asset == 'scene_05_04': cues = [('crayon', .18, .7, .65), ('crayon', duration * .39, .8, .5), ('crayon', duration * .75, .65, .55)]
    if asset == 'scene_06_02': cues = [('metal', .15, .3, .3)]
    if asset == 'scene_06_03': cues = [('cloth', .25, .6, .18)]
    if asset == 'scene_06_04': cues = [('metal', .15, .25, .4), ('wet', duration * .55, .35, .25), ('metal', duration * .86, .25, .3)]
    if asset == 'scene_07_02': cues = [('cloth', .2, .7, .18)]
    if asset == 'scene_07_03': cues = [('knife', .15, .18, .74), ('knife', duration * .45, .17, .6), ('scrape', duration * .58, min(.7, duration * .2), .2), ('knife', duration * .91, .18, .5)]
    if asset == 'scene_07_04': cues = [('knife', duration * .33, .18, .65), ('scrape', duration * .57, .55, .24)]
    if asset == 'scene_07_05': cues = [('wood', .1, .2, .2)]
    if asset == 'scene_08_01': cues = [('water', 0, duration, .7)]
    if asset == 'scene_08_02': cues = [('water', 0, duration, .45), ('wet', duration * .41, .4, .45), ('wet', duration * .76, .3, .35)]
    if asset == 'scene_08_03': cues = [('pour', .03, min(1.65, duration - .1), .6)]
    if asset == 'scene_08_04': cues = [('ceramic', .13, .4, .56)]
    if asset == 'scene_09_01': cues = [('leaf', .05, max(.3, duration - .1), .35)]
    if asset == 'scene_09_02': cues = [('leaf', .24, .7, .35)]
    if asset == 'scene_09_03': cues = [('leaf', .45, .8, .28)]
    if asset == 'scene_09_04': cues = [('leaf', .1, .6, .22), ('glass', duration * .61, .3, .4), ('wet', duration * .76, .4, .22)]
    if asset == 'scene_09_05': cues = [('leaf', .4, .9, .2)]
    if asset == 'scene_11_01': cues = [('cloth', .08, .65, .22)]
    if asset == 'scene_11_02': cues = [('glass', duration * .58, .35, .58), ('cloth', duration * .73, .45, .22)]
    if asset == 'scene_11_03': cues = [('ceramic', duration * .27, .4, .65), ('ceramic', duration * .72, .4, .58)]
    if asset == 'scene_11_04': cues = [('footstep', .06, .25, .3), ('door', .4, .4, .3)]
    if asset == 'scene_11_05': cues = [('wood', .18, .35, .23)]
    if asset == 'scene_12_03': cues = [('ceramic', .18, .3, .23), ('metal', duration * .48, .25, .2)]
    if asset == 'scene_12_04':
        motion = shot['source_motion']
        available = min(motion['duration'], 4.7083333333)
        speed = max(1, min(1.35, duration / available))
        extinction = (4.8 - (motion['trim_end'] - available)) * speed
        cues = [('candle', max(0, extinction - .4), .5, .32)]
    if asset == 'scene_12_05': cues = [('ceramic', duration * .47, .33, .52), ('cloth', duration * .62, .45, .18)]
    if asset == 'scene_13_02': cues = [('wood', .1, .35, .3), ('cloth', .25, .8, .3)]
    if asset == 'scene_13_04': cues = [('cloth', .2, .65, .22)]
    if asset == 'scene_14_03': cues = [('tray_slide', .06, .65, .33)]
    if asset == 'scene_14_05': cues = [('soil', .35, .8, .4), ('leaf', duration * .69, .75, .2)]
    for kind, offset, seconds, volume in cues:
        seconds = min(seconds, duration - offset)
        if seconds > .05:
            events.append({'kind': kind, 'start': start + offset, 'duration': seconds, 'relative_volume': volume,
                           'shot': shot['id'], 'asset': asset})
for number, event in enumerate(events):
    kind, seconds = event['kind'], event['duration']
    length = round(seconds * rate)
    clock = np.arange(length) / rate
    rng = np.random.default_rng(503202 + number)
    noise = rng.standard_normal(length)
    if kind in ['ceramic', 'metal', 'glass', 'wood', 'knife', 'snap', 'door', 'footstep']:
        frequencies = {'ceramic': [937, 1763, 3219, 4861], 'glass': [1617, 3491, 5791],
            'metal': [241, 713, 1347, 2219], 'wood': [151, 397, 893], 'knife': [171, 463, 1171],
            'snap': [193, 711, 1651], 'door': [83, 197, 581], 'footstep': [72, 137, 233]}[kind]
        sound = np.zeros(length)
        decay = 30 if kind in ['knife', 'snap', 'wood'] else 20 if kind in ['ceramic', 'glass'] else 13
        for harmonic, frequency in enumerate(frequencies, 1):
            sound += np.sin(2 * math.pi * frequency * clock + rng.uniform(-.1, .1)) * np.exp(-clock * decay * (1 + harmonic * .43)) / (harmonic ** .7)
        transient = signal.sosfilt(signal.butter(2, [120, 10500], btype='bandpass', fs=rate, output='sos'), noise)
        sound = sound * (.18 if kind in ['ceramic', 'glass', 'knife'] else .35) + transient * np.exp(-clock * (180 if kind == 'knife' else 100))
        sound *= 1 - np.exp(-clock * 3000)
    else:
        low, high = {'paper': (410, 8400), 'cloth': (120, 4300), 'leaf': (720, 9500),
            'soil': (210, 7600), 'crayon': (780, 6700), 'scrape': (130, 3800),
            'tray_slide': (240, 5800), 'air': (230, 1400), 'candle': (320, 3500),
            'water': (460, 9500), 'wet': (170, 4200), 'pour': (230, 6500)}[kind]
        sound = signal.sosfilt(signal.butter(3, [low, high], btype='bandpass', fs=rate, output='sos'), noise)
        envelope = np.maximum(0, np.sin(math.pi * np.arange(length) / max(1, length - 1)))
        grains = signal.sosfilt(signal.butter(2, 19 if kind in ['water', 'pour'] else 32, fs=rate, output='sos'), rng.random(length))
        sound *= envelope ** (.35 if kind in ['water', 'pour'] else 1.1) * np.maximum(0, grains)
        if kind in ['water', 'wet', 'pour']:
            for _ in range(max(1, round(seconds * (12 if kind == 'water' else 7)))):
                at = rng.integers(0, max(1, length - 1))
                size = min(length - at, round(rate * rng.uniform(.018, .067)))
                local = np.arange(size) / rate
                hz = rng.uniform(370, 1900)
                sound[at:at + size] += .22 * np.sin(2 * math.pi * hz * (local + .9 * local * local)) * np.exp(-local * rng.uniform(60, 130))
        if kind == 'tray_slide':
            for at in [.06, .32, .71, 1.15]:
                start = round(at * rate)
                size = min(length - start, round(.09 * rate))
                if size > 0:
                    local = np.arange(size) / rate
                    sound[start:start + size] += .11 * np.sin(2 * math.pi * 417 * local) * np.exp(-local * 44)
    sound *= event['relative_volume'] * .09 / max(float(np.max(np.abs(sound))), 1e-8)
    edge = min(round(.008 * rate), length // 5)
    sound[:edge] *= np.linspace(0, 1, edge)
    sound[-edge:] *= np.linspace(1, 0, edge)
    first = round(event['start'] * rate)
    length = min(length, count - first)
    pan = rng.uniform(-.22, .22)
    effects[first:first + length] += sound[:length, None] * np.sqrt([.5 - pan, .5 + pan])
for shot in t['shots']:
    if shot['asset_id'] not in ['scene_10_02', 'scene_10_03', 'scene_10_04']:
        continue
    first, duration = shot['first'] / 30, (shot['last'] - shot['first']) / 30
    offsets = [(.22, 'C4')] if shot['asset_id'] == 'scene_10_02' else [(.18, 'D4'), (min(1.7, duration - .4), 'E4')] if shot['asset_id'] == 'scene_10_03' else [(.35, 'C4'), (min(2.3, duration - .4), 'E4')]
    for offset, note in offsets:
        source = EPISODE / 'music/piano_samples' / f'GPiano_sus_{note}_v2_rr1_Player.wav'
        values, sample_rate = sf.read(source, dtype='float32', always_2d=True)
        if sample_rate != rate:
            values = signal.resample_poly(values, rate, sample_rate, axis=0)
        if values.shape[1] == 1:
            values = np.repeat(values, 2, axis=1)
        values *= 10 ** (-24 / 20) / max(float(np.max(np.abs(values))), 1e-8)
        start = round((first + offset) * rate)
        size = min(len(values), count - start)
        effects[start:start + size] += values[:size]
        piano_records.append({'start': first + offset, 'note': note, 'source': str(source.relative_to(EPISODE))})
ir_time = np.arange(round(.38 * rate)) / rate
ir = np.random.default_rng(5031).standard_normal(len(ir_time)) * np.exp(-ir_time * 23)
ir[:round(.018 * rate)] = 0
ir /= np.linalg.norm(ir)
for channel in [0, 1]:
    effects[:, channel] += signal.oaconvolve(effects[:, channel], ir)[:count] * .11
measurement = subprocess.run([FF, '-nostdin', '-hide_banner', '-f', 'f32le', '-ar', str(rate), '-ac', '2',
    '-i', 'pipe:0', '-af', 'loudnorm=I=-26:TP=-2:LRA=12:print_format=json', '-f', 'null', 'NUL'],
    input=effects.astype('<f4').tobytes(), capture_output=True, check=True).stderr.decode('utf-8')
level = json.loads(measurement[measurement.rfind('{'):measurement.rfind('}') + 1])
effects *= 10 ** ((-27.0 - float(level['input_i'])) / 20)
effects[:] = .42 * np.tanh(effects / .42)
duck = np.ones(count, np.float32)
for sentence in t['sentences']:
    first, last = max(0, round((sentence['start'] - .12) * rate)), min(count, round((sentence['end'] + .25) * rate))
    duck[first:last] = np.minimum(duck[first:last], .8)
duck = uniform_filter1d(duck, size=4800)
bed = music * duck[:, None] + effects * np.sqrt(duck[:, None])
ending = t['body_frames'] * 1600
fade = min(count - ending, 2 * rate)
bed[-fade:] *= np.linspace(1, 0, fade)[:, None]
room = np.maximum(.00001, np.max(np.abs(bed), axis=1))
safe = np.minimum(1, np.maximum(0, .875 - np.max(np.abs(voice), axis=1)) / room)
gain = uniform_filter1d(minimum_filter1d(safe, size=4800), size=3900)
master = voice + bed * gain[:, None]
assert np.isfinite(master).all() and np.max(np.abs(master)) < .99
sf.write(OUT / 'effects.wav', effects, rate, subtype='PCM_24')
sf.write(OUT / 'music.wav', music, rate, subtype='PCM_24')
sf.write(OUT / 'narration_timeline.wav', voice, rate, subtype='PCM_24')
sf.write(WORK / 'final_mix.wav', master, rate, subtype='PCM_24')
record = {'duration': t['duration'], 'rate': rate, 'music': music_records, 'effects': events,
          'effects_target_lufs_before_ducking': -27, 'effects_before': level,
          'piano': piano_records, 'music_scene_10': False, 'narration_tempo': 1.0,
          'narration_gain_changed': False, 'narration_fade_or_overlap': False,
          'sample_peak_dbfs': 20 * math.log10(float(np.max(np.abs(master)))),
          'direct_audio_listening': False, 'reference': 'SCP-409 action-specific score/foley structure',
          'foley_source': 'Original granular friction, damped physical impacts, liquid droplets and short room reflections; no repeated mechanical pulse bed.',
          'piano_source': 'Versilian VCSL CC0', 'minimum_background_headroom_gain': float(gain.min())}
(OUT / 'mix.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('장면 동작에 맞춘 효과음과 작은 음악을 합치는 단계 :: ', len(events), len(piano_records), t['duration'], record['sample_peak_dbfs'], flush=True)
