import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
WORK = EPISODE / 'work'
timeline = json.loads((EPISODE / 'timeline/timeline_01.json').read_text(encoding='utf-8'))
credits = json.loads((EPISODE / 'music/credits.json').read_text(encoding='utf-8'))
assert shutil.disk_usage(EPISODE).free > 25 * 1024 ** 3
rate = 48000
count = timeline['total_frames'] * 1600
bed = np.zeros((count, 2), dtype=np.float32)
groups = [(1, 11, 'Long Note Two', 0), (12, 16, 'Clean Soul', 30),
          (17, 18, 'Long Note Two', 250), (19, 21, 'The Dread', 30),
          (22, 27, 'Blue Feather', 20), (28, 30, 'The Dread', 60),
          (31, 36, 'Long Note Two', 280), (37, 40, 'Almost in F', 600)]
music_records = []
for number, (first_scene, last_scene, title, source_offset) in enumerate(groups):
    first = next(scene['first'] for scene in timeline['scenes'] if scene['scene'] == first_scene) / 30
    last = next(scene['last'] for scene in timeline['scenes'] if scene['scene'] == last_scene) / 30
    if last_scene == 40:
        last = timeline['duration']
    start = max(0, first - 4)
    end = min(timeline['duration'], last + 4)
    first_sample, last_sample = round(start * rate), round(end * rate)
    frames = last_sample - first_sample
    track = next(item for item in credits if item['title'] == title)
    decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-ss', str(source_offset),
                              '-i', str(EPISODE / track['file']), '-t', str(frames / rate), '-ar', str(rate),
                              '-ac', '2', '-f', 'f32le', 'pipe:1'], capture_output=True, check=True)
    samples = np.frombuffer(decoded.stdout, dtype='<f4').reshape(-1, 2).copy()
    del decoded
    assert len(samples) >= frames - 2, (title, len(samples), frames)
    if len(samples) < frames:
        samples = np.pad(samples, ((0, frames - len(samples)), (0, 0)))
    samples = samples[:frames]
    gain_db = -28 - float(track['measurement']['input_i'])
    samples *= 10 ** (gain_db / 20)
    fade_in = min(frames // 2, round((.6 if number == 0 else 8) * rate))
    fade_out = min(frames // 2, round((2 if last_scene == 40 else 8) * rate))
    samples[:fade_in] *= (np.sin(np.linspace(0, math.pi / 2, fade_in, dtype=np.float32)) ** 2)[:, None]
    samples[-fade_out:] *= (np.cos(np.linspace(0, math.pi / 2, fade_out, dtype=np.float32)) ** 2)[:, None]
    bed[first_sample:last_sample] += samples
    music_records.append({'first_scene': first_scene, 'last_scene': last_scene, 'title': title,
                          'source_offset_seconds': source_offset, 'start': start, 'end': end,
                          'gain_db': gain_db, 'fade_in_seconds': fade_in / rate, 'fade_out_seconds': fade_out / rate,
                          'source': track['source'], 'license': track['license']})
    print('장면의 감정 흐름에 맞춰 음악을 배치하는 단계 :: ', first_scene, last_scene, title, flush=True)
music_raw = WORK / 'music_bed_raw.wav'
with subprocess.Popen([str(FFMPEG), '-nostdin', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(rate), '-ac', '2',
                       '-i', 'pipe:0', '-c:a', 'pcm_f32le', str(music_raw)], stdin=subprocess.PIPE) as process:
    for first in range(0, count, rate * 5):
        process.stdin.write(bed[first:first + rate * 5].astype('<f4').tobytes())
    process.stdin.close()
    assert process.wait() == 0
analysis = subprocess.run([str(FFMPEG), '-nostdin', '-hide_banner', '-i', str(music_raw), '-af',
                           'loudnorm=I=-28:TP=-3:LRA=12:print_format=json', '-f', 'null', 'NUL'],
                          capture_output=True, text=True, encoding='utf-8', check=True)
measurement = json.loads(analysis.stderr[analysis.stderr.rfind('{'):analysis.stderr.rfind('}') + 1])
normalization = (f'loudnorm=I=-28:TP=-3:LRA=12:measured_I={measurement["input_i"]}:'
                 f'measured_TP={measurement["input_tp"]}:measured_LRA={measurement["input_lra"]}:'
                 f'measured_thresh={measurement["input_thresh"]}:offset={measurement["target_offset"]}:linear=true')
decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', str(music_raw), '-af', normalization,
                          '-ar', str(rate), '-ac', '2', '-f', 'f32le', 'pipe:1'], capture_output=True, check=True)
normalized = np.frombuffer(decoded.stdout, dtype='<f4').reshape(-1, 2)
assert len(normalized) == count
bed[:] = normalized
del decoded, normalized
delay_ms = round(timeline['audio_delay'] * 1000)
decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', timeline['voice'], '-af',
                          f'adelay={delay_ms}:all=1,apad', '-t', str(timeline['duration']), '-ar', str(rate), '-ac', '2',
                          '-f', 'f32le', 'pipe:1'], capture_output=True, check=True)
voice = np.frombuffer(decoded.stdout, dtype='<f4').reshape(-1, 2).copy()
del decoded
assert len(voice) == count
assert timeline['voice_end_seconds'] < timeline['body_frames'] / 30
block = 480
peaks = np.max(np.abs(voice[:count // block * block].reshape(-1, block, 2)), axis=(1, 2))
active = (peaks > .008).astype(np.float32)
duck = np.convolve(active, np.ones(80, dtype=np.float32) / 80, mode='same')
for index, value in enumerate(duck):
    bed[index * block:(index + 1) * block] *= 10 ** (-2 * float(value) / 20)
environment_records = []
for scene in timeline['scenes']:
    scene_number = scene['scene']
    if scene_number in [20, 21, 27]:
        filters, target = 'highpass=f=500,lowpass=f=6500', -47
        label = 'quiet nonrepeating rain texture'
    elif scene_number in [2, 3, 9, 11, 22, 24, 28, 29, 30, 33, 35]:
        filters, target = 'highpass=f=35,lowpass=f=450', -50
        label = 'quiet nonrepeating outdoor air texture'
    else:
        continue
    first, last = scene['first'] * 1600, scene['last'] * 1600
    frames = last - first
    duration = frames / rate
    decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                              f'anoisesrc=color=pink:sample_rate=48000:seed={588800 + scene_number}:duration={duration}',
                              '-af', filters, '-ac', '2', '-f', 'f32le', 'pipe:1'], capture_output=True, check=True)
    noise = np.frombuffer(decoded.stdout, dtype='<f4').reshape(-1, 2).copy()[:frames]
    del decoded
    if len(noise) < frames:
        noise = np.pad(noise, ((0, frames - len(noise)), (0, 0)))
    rms = float(np.sqrt(np.mean(noise ** 2)))
    noise *= 10 ** (target / 20) / max(rms, 1e-8)
    fade = min(frames // 2, round(.8 * rate))
    noise[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
    noise[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    bed[first:last] += noise
    environment_records.append({'scene': scene_number, 'description': label, 'rms_dbfs': target,
                                'source': 'Original procedural texture created for this episode; no third-party recording',
                                'intelligible_speech': False, 'mechanical_pulse_loop': False})
voice_peaks = np.max(np.abs(voice[:count // block * block].reshape(-1, block, 2)), axis=(1, 2))
background_peaks = np.max(np.abs(bed[:count // block * block].reshape(-1, block, 2)), axis=(1, 2))
headroom_limit = 10 ** (-1.3 / 20)
allowance = np.clip((headroom_limit - voice_peaks) / np.maximum(background_peaks, 1e-9), 0, 1)
protected = np.lib.stride_tricks.sliding_window_view(np.pad(allowance, (40, 40), mode='edge'), 81).min(axis=1)
headroom_gains = np.convolve(np.pad(protected, (15, 15), mode='edge'), np.ones(31, dtype=np.float32) / 31, mode='valid')
block_positions = np.arange(len(headroom_gains), dtype=np.float64) * block
for first in range(0, count, rate):
    last = min(count, first + rate)
    gains = np.interp(np.arange(first, last, dtype=np.float64), block_positions, headroom_gains).astype(np.float32)
    bed[first:last] *= gains[:, None]
voice += bed
peak = float(np.max(np.abs(voice)))
assert peak <= headroom_limit + 1e-5, peak
mixed = WORK / 'final_mix_02.wav'
with subprocess.Popen([str(FFMPEG), '-nostdin', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(rate), '-ac', '2',
                       '-i', 'pipe:0', '-c:a', 'pcm_s24le', str(mixed)], stdin=subprocess.PIPE) as process:
    for first in range(0, count, rate * 5):
        process.stdin.write(voice[first:first + rate * 5].astype('<f4').tobytes())
    process.stdin.close()
    assert process.wait() == 0
shutil.copy2(EPISODE / 'audio/revision_02/narration.mp3', EPISODE / 'exports/SCP5888_narration_01.mp3')
report = {'music': music_records, 'music_master_normalization': normalization, 'music_master_measurement': measurement,
          'speech_ducking_db': 2, 'environment': environment_records, 'voice_gain_changed': False,
          'voice_tempo_factor': 1.0, 'voice_fade_out': False, 'voice_crossfade': False, 'voice_cut': False,
          'voice_end_seconds': timeline['voice_end_seconds'], 'total_samples_per_channel': count,
          'sample_rate': rate, 'mix_peak_dbfs': 20 * math.log10(max(peak, 1e-12)),
          'headroom_limit_dbfs': -1.3, 'headroom_control_applies_to_background_only': True,
          'minimum_background_headroom_gain': float(headroom_gains.min()), 'direct_audio_listening': False}
(EPISODE / 'audio/soundscape_02.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('온전한 나레이션과 작은 장면별 배경음을 합치는 단계 :: ', mixed, report['mix_peak_dbfs'], flush=True)
