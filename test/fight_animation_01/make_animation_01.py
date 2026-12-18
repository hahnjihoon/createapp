import hashlib
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[1]
FFMPEG = BASE / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
CACHE = ROOT / '.production'
EXPORTS = ROOT / 'exports'
CACHE.mkdir(exist_ok=True)
EXPORTS.mkdir(exist_ok=True)

sequence = [
    'sources/original_01.png',
    'frames/between_01_corrected.png',
    'frames/between_02.png',
    'frames/between_03.png',
    'sources/original_03.png',
    'frames/between_04.png',
    'frames/between_05.png',
    'frames/between_06.png',
    'sources/original_04.png',
    'frames/between_07.png',
    'frames/between_08.png',
    'frames/between_09.png',
    'sources/original_02.png',
]
timeline = []
for index, relative in enumerate(sequence):
    source = ROOT / relative
    assert source.exists(), relative
    subprocess.run([str(FFMPEG), '-nostdin', '-y', '-v', 'error', '-i', str(source), '-vf', 'scale=1280:720:force_original_aspect_ratio=increase:flags=lanczos,crop=1280:720,setsar=1', '-frames:v', '1', '-compression_level', '1', '-update', '1', str(CACHE / f'key_{index:03}.png')], check=True)
    timeline.append({'index': index, 'source': relative, 'key_time': round(.375 + index / 8, 4), 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()})

sample_rate = 48000
duration = 3.0
sound = np.zeros((round(sample_rate * duration), 2), dtype=np.float64)
rng = np.random.default_rng(20261217)
events = [
    (.475, .25, 'swoosh', .07),
    (.875, .12, 'block', .11),
    (1.0625, .20, 'swoosh', .045),
    (1.475, .27, 'swoosh', .08),
    (1.75, .95, 'impact', .36),
]
for start, length, kind, gain in events:
    count = round(length * sample_rate)
    t = np.arange(count) / sample_rate
    noise = rng.normal(size=count)
    if kind == 'swoosh':
        filtered = np.convolve(noise, np.ones(9) / 9, mode='same')
        values = filtered * np.sin(np.pi * np.arange(count) / count) ** 2
    elif kind == 'block':
        filtered = noise - np.convolve(noise, np.ones(31) / 31, mode='same')
        values = (filtered * .5 + np.sin(2 * np.pi * 1600 * t) * .08) * (1 - np.exp(-t * 1000)) * np.exp(-t * 46)
    else:
        low_noise = np.convolve(noise, np.ones(101) / 101, mode='same')
        values = (.8 * np.sin(2 * np.pi * (75 * t - 18 * t ** 2)) + 2 * low_noise) * (1 - np.exp(-t * 180)) * np.exp(-t * 7)
        values += .25 * noise * (1 - np.exp(-t * 1000)) * np.exp(-t * 70)
    values *= gain / max(float(np.max(np.abs(values))), 1e-9)
    offset = round(start * sample_rate)
    count = min(count, len(sound) - offset)
    sound[offset:offset + count] += values[:count, None]
assert np.isfinite(sound).all() and np.max(np.abs(sound)) < .8
with wave.open(str(CACHE / 'action_sfx_01.wav'), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes(np.round(sound * 32767).astype('<i2').tobytes())

base_filter = 'setsar=1,format=yuv420p,tpad=start_mode=clone:start_duration=0.375:stop_mode=clone:stop_duration=2'
animation_filter = base_filter + ',fps=30,scale=1920:1080:flags=lanczos,trim=duration=3,setpts=PTS-STARTPTS'
command = [str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-filter_threads', '4', '-framerate', '8', '-i', str(CACHE / 'key_%03d.png'), '-i', str(CACHE / 'action_sfx_01.wav'), '-vf', animation_filter, '-map', '0:v', '-map', '1:a', '-t', '3', '-r', '30', '-c:v', 'libx264', '-crf', '17', '-preset', 'fast', '-threads', '6', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(EXPORTS / 'fight_animation_01.mp4')]
print('중간 동작을 프레임 애니메이션으로 인코딩하는 단계 :: ', len(sequence), duration, flush=True)
with (CACHE / 'encode_01.log').open('w', encoding='utf-8') as log:
    subprocess.run(command, stdout=log, stderr=log, check=True)

record = {'original_keyframes': 4, 'generated_inbetween_frames': 9, 'unused_generated_drafts': ['frames/between_01.png'], 'image_generation_engine': 'built-in image_gen', 'prompt_set': 'prompts/frames_01.json', 'correction_prompt_and_receipts': 'prompts/generation_receipts_01.json', 'original_order': [1, 3, 4, 2], 'timeline': timeline, 'first_frame_held_until_seconds': .375, 'first_contact_seconds': 1.75, 'full_impact_keyframe_seconds': 1.875, 'duration_seconds': duration, 'resolution': [1920, 1080], 'fps': 30, 'drawn_pose_rate_fps': 8, 'animation_filter': animation_filter, 'optical_flow_used_in_final': False, 'crossfades_used_in_final': False, 'audio': 'Original synthesized transient fight sound effects only; no music, speech, or continuous loop', 'sound_events': events, 'video': 'exports/fight_animation_01.mp4', 'automatically_opened': False}
(ROOT / 'production_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('시험 애니메이션을 저장하는 단계 :: ', EXPORTS / 'fight_animation_01.mp4', flush=True)
