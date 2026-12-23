import copy
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
WORK = EPISODE / 'work/recut02'
REVIEW = EPISODE / 'review/recut02'
WORK.mkdir(parents=True, exist_ok=True)
REVIEW.mkdir(parents=True, exist_ok=True)
voice = Path(json.loads((EPISODE / 'audio/latest_complete.json').read_text(encoding='utf-8'))['directory'])
generation = json.loads((voice / 'generation.json').read_text(encoding='utf-8'))
timing = json.loads((voice / 'timing.json').read_text(encoding='utf-8'))
sources = json.loads((EPISODE / 'script/scenes.json').read_text(encoding='utf-8'))
previous = json.loads((EPISODE / 'timeline/timeline_01.json').read_text(encoding='utf-8'))
manifest = {r['id']: r for r in json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))}
motions = json.loads((EPISODE / 'motion/accepted.json').read_text(encoding='utf-8'))
extra = EPISODE / 'motion/accepted_02_extra.json'
if extra.exists():
    motions.update(json.loads(extra.read_text(encoding='utf-8')))
assert generation['tempo_factor'] == 1.0 and not generation['pitch_changed']
assert not generation['narration_fade_out'] and not generation['narration_crossfade']
selection = [30] + [i for i in range(1, 53) if i not in [30, 49]] + [57, 58]
gaps = {
    1: .48, 2: .68, 3: .8, 4: .5, 5: .65, 6: .5, 7: 1.0,
    8: .45, 9: .75, 10: .65, 11: 2.0, 12: .5, 13: 1.6, 14: .45, 15: 1.2,
    16: .55, 17: 1.0, 18: 1.3, 19: 1.15, 20: .55, 21: 1.8, 22: 1.3, 23: .8,
    24: .55, 25: 2.0, 26: 1.3, 27: 1.3, 28: 1.7, 29: 1.05, 30: .65, 31: 1.25,
    32: .65, 33: 1.2, 34: 1.7, 35: 1.5, 36: .55, 37: 3.0, 38: 1.2, 39: 1.2,
    40: .65, 41: 1.2, 42: .8, 43: 1.1, 44: .65, 45: 1.1, 46: 2.5, 47: 1.5,
    48: .9, 50: .7, 51: 1.0, 52: .7, 57: 1.2, 58: 2.3}
groups = {
    0: [('scene_08_03', .48), ('scene_08_04', 1.0)],
    1: [('scene_01_04', 1.2), ('scene_01_03', .9), ('scene_01_05', .8)],
    2: [('scene_02_01', .9), ('scene_02_02', 1.3), ('scene_02_04', .4), ('scene_02_05', 1.0)],
    3: [('scene_03_01', .9), ('scene_03_02', .55), ('scene_03_03', .8), ('scene_03_04', .65), ('scene_03_05', 1.35)],
    4: [('scene_04_01', .9), ('scene_04_02', 1.1), ('scene_04_04', 1.1), ('scene_04_05', .85)],
    5: [('scene_05_01', .45), ('scene_05_02', .9), ('scene_05_03', .85), ('scene_05_04', 1.45), ('scene_05_05', .55)],
    6: [('scene_06_02', .8), ('scene_06_03', 1.0), ('scene_06_04', 1.4), ('scene_06_05', .75)],
    7: [('scene_07_02', .8), ('scene_07_03', 1.4), ('scene_07_04', 1.15), ('scene_07_05', .65)],
    8: [('scene_08_01', .7), ('scene_08_02', 1.35), ('scene_08_03', .6), ('scene_08_04', 1.0), ('scene_08_05', .7)],
    9: [('scene_09_01', .45), ('scene_09_02', .85), ('scene_09_03', .8), ('scene_09_04', 1.4), ('scene_09_05', .7)],
    10: [('scene_10_01', .4), ('scene_10_02', .85), ('scene_10_03', 1.1), ('scene_10_04', 1.0), ('scene_10_05', .7)],
    11: [('scene_11_01', .4), ('scene_11_02', 1.0), ('scene_11_03', 1.1), ('scene_11_04', .75), ('scene_11_05', .8)],
    12: [('scene_12_01', .8), ('scene_12_02', .9), ('scene_12_03', 1.0), ('scene_12_04', 1.25), ('scene_12_05', .9)],
    13: [('scene_13_02', .8), ('scene_13_03', 1.0), ('scene_13_04', 1.1), ('scene_13_05', .7)],
    14: [('scene_14_01', .65), ('scene_14_03', .6), ('scene_08_03', .7), ('scene_09_04', 1.0), ('scene_14_05', 1.2)]}
samples, rate = sf.read(voice / 'narration_prepared.wav', dtype='float32', always_2d=True)
assert rate == 24000 and samples.shape[1] == 2
cursor = .65
sentences, units, captions, scenes = [], [], [], []
for number in selection:
    source, sentence, unit = sources[number - 1], timing['sentences'][number - 1], generation['unit_positions'][number - 1]
    story = 0 if number == 30 else source['story_scene']
    if not scenes or scenes[-1]['scene'] != story:
        if scenes:
            scenes[-1]['last'] = round(cursor * 30)
        scenes.append({'scene': story, 'first': round((0 if story == 0 else cursor) * 30), 'source_units': []})
    first = round(cursor * rate)
    body = samples[unit['first_sample']:unit['last_sample']]
    last = first + len(body)
    local_start = sentence['start'] - timing['audio_timeline_offset_seconds'] - unit['first_sample'] / rate
    actual_start = first / rate + local_start
    delta = actual_start - sentence['start']
    placed = copy.deepcopy(sentence)
    placed['scene'], placed['unit'] = story, number
    for key in ['start', 'end']:
        placed[key] += delta
    for key in ['character_starts', 'character_ends']:
        placed[key] = [value + delta for value in placed[key]]
    sentences.append(placed)
    for old in previous['captions']:
        if old['sentence_index'] == number:
            caption = copy.deepcopy(old)
            shift = placed['start'] - previous['sentences'][number - 1]['start']
            caption['start'] += shift
            caption['end'] += shift
            caption['scene'] = story
            captions.append(caption)
    units.append({'unit': number, 'scene': story, 'first_sample': first, 'last_sample': last, 'rate': rate,
                  'source_first_sample': unit['first_sample'], 'source_last_sample': unit['last_sample'],
                  'all_normalized_body_samples_preserved': True, 'fade_out': False, 'overlap': False, 'tempo_factor': 1.0})
    scenes[-1]['source_units'].append(number)
    cursor = last / rate + gaps[number]
body_frames = math.ceil(cursor * 30)
scenes[-1]['last'] = body_frames
ending_frames = 450
total_frames = body_frames + ending_frames
duration = total_frames / 30
retimed = np.zeros((round(duration * rate), 2), dtype=np.float32)
for unit in units:
    body = samples[unit['source_first_sample']:unit['source_last_sample']]
    retimed[unit['first_sample']:unit['last_sample']] = body
    assert np.array_equal(retimed[unit['first_sample']:unit['last_sample']], body)
voice_wave = EPISODE / 'audio/narration_visual_02.wav'
sf.write(voice_wave, retimed, rate, subtype='PCM_24')
shots = []
for scene in scenes:
    entries = groups[scene['scene']]
    count = scene['last'] - scene['first']
    weights = np.array([r[1] for r in entries], dtype=float)
    minimum = np.array([45 if weight < .6 else 60 for _, weight in entries], dtype=int)
    maximum = np.array([round(min(7.0, motions[asset]['duration'] * 1.35 + .15) * 30) if asset in motions else 210 for asset, _ in entries])
    assert minimum.sum() <= count <= maximum.sum(), (scene['scene'], count, minimum.sum(), maximum.sum())
    lengths = minimum.copy()
    while lengths.sum() < count:
        candidates = np.where(lengths < maximum)[0]
        index = max(candidates, key=lambda index: weights[index] / (lengths[index] + 1))
        lengths[index] += 1
    at = scene['first']
    for index, ((asset, _), frames) in enumerate(zip(entries, lengths), 1):
        image = manifest[asset]
        assert image['status'] == 'reviewed'
        shot = {'id': f"recut_{scene['scene']:02}_{index:02}", 'asset_id': asset, 'scene': scene['scene'], 'shot': index,
                'first': int(at), 'last': int(at + frames), 'image': str(EPISODE / image['file']),
                'image_sha256': image['sha256'], 'source_motion': motions.get(asset),
                'local_motion': 'steam' if asset == 'scene_08_01' else None}
        shots.append(shot)
        at += frames
    assert at == scene['last']
ass_old = (EPISODE / 'exports/SCP5031_EP14_subtitles_01.ass').read_text(encoding='utf-8')
ass = ass_old.split('[Events]')[0] + '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
srt = ''
for number, caption in enumerate(captions, 1):
    ass_times, srt_times = [], []
    for value in [caption['start'], caption['end']]:
        ticks = round(value * 100)
        hours, ticks = divmod(ticks, 360000)
        minutes, ticks = divmod(ticks, 6000)
        seconds, ticks = divmod(ticks, 100)
        ass_times.append(f'{hours}:{minutes:02}:{seconds:02}.{ticks:02}')
        ticks = round(value * 1000)
        hours, ticks = divmod(ticks, 3600000)
        minutes, ticks = divmod(ticks, 60000)
        seconds, ticks = divmod(ticks, 1000)
        srt_times.append(f'{hours:02}:{minutes:02}:{seconds:02},{ticks:03}')
    ass += f'Dialogue: 1,{ass_times[0]},{ass_times[1]},Default,,0,0,0,,' + caption['text'].replace('\n', '\\N') + '\n'
    srt += f'{number}\n{srt_times[0]} --> {srt_times[1]}\n' + caption['text'] + '\n\n'
(EPISODE / 'exports/SCP5031_EP14_subtitles_02.ass').write_text(ass, encoding='utf-8')
(EPISODE / 'exports/SCP5031_EP14_subtitles_02.srt').write_text(srt, encoding='utf-8')
timeline = {'width': 3840, 'height': 2160, 'fps': 30, 'body_frames': body_frames, 'ending_frames': ending_frames,
            'total_frames': total_frames, 'duration': duration, 'shots': shots, 'scenes': scenes,
            'sentences': sentences, 'captions': captions, 'unit_positions': units, 'voice': str(voice_wave),
            'voice_tempo_factor': 1.0, 'audio_delay': 0, 'caption_font_size': 188,
            'voice_end_seconds': max(u['last_sample'] / rate for u in units),
            'narration_fade_out': False, 'narration_crossfade': False,
            'edit_reference': 'scp_document/shorts/scp_409/exports/SCP409_01.mp4',
            'source_narration_preserved': True, 'omitted_redundant_units': [49, 53, 54, 55, 56],
            'opening_reordered_unit': 30, 'fixed_duration_target': False,
            'pacing': 'Completed native speech and short action-specific rests; no extended still tails, empty-floor holds, morph transitions or optical-flow interpolation.'}
(EPISODE / 'timeline/timeline_02.json').write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding='utf-8')
(WORK / 'voice_preservation.json').write_text(json.dumps({'units': units, 'all_source_samples_identical': True,
    'tempo_factor': 1.0, 'selected_sentences': len(selection), 'total_seconds': duration,
    'reordering_and_redundancy_edits': timeline['omitted_redundant_units']}, ensure_ascii=False, indent=2), encoding='utf-8')
print('발화와 행동 기준으로 새 편집 시간을 확정하는 단계 :: ', len(shots), len(selection), duration, flush=True)
