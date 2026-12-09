import asyncio
import json
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path

import edge_tts
import numpy as np

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_3143_ep35'
cache = root / '.production'
takes = cache / 'ep35_revision_takes_02'
takes.mkdir(exist_ok=True)
p = json.loads((root / 'project_02.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
sr, fps = 48000, 30
spf = sr // fps
items = []
for scene in p['scenes']:
    for number, sentence in enumerate(scene['sentences'], 1):
        label = f's{scene["id"]:02d}_{number:02d}'
        items.append({**sentence, 'label': label, 'scene': scene['id'], 'sentence': number})

old = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
old_takes = {}
for scene in old['scenes']:
    for number,sentence in enumerate(scene['sentences'],1):
        old_takes[sentence['spoken']] = f's{scene["id"]:02d}_{number:02d}'
reused = []
assert p['voice'] == old['voice']
for item in items:
    old_label = old_takes.get(item['spoken'])
    if not old_label:
        continue
    for extension in ('.mp3','.jsonl'):
        source = cache / 'sentence_takes_02' / (old_label+extension)
        target = takes / (item['label']+extension)
        if not target.exists():
            shutil.copy2(source,target)
    reused.append(item['label'])
print('EP35 기존 문장 녹음을 유지하는 단계 :: ',len(reused),len(items)-len(reused),flush=True)


async def synthesize():
    semaphore = asyncio.Semaphore(5)

    async def record(item):
        sound = takes / (item['label'] + '.mp3')
        words = takes / (item['label'] + '.jsonl')
        if sound.exists() and words.exists() and sound.stat().st_size > 1000:
            return
        for attempt in range(8):
            async with semaphore:
                try:
                    tts = edge_tts.Communicate(item['spoken'], p['voice']['name'], rate=p['voice']['rate'],
                                               pitch=p['voice']['pitch'], boundary='WordBoundary',
                                               connect_timeout=12, receive_timeout=30)
                    await tts.save(str(sound.with_suffix('.tmp.mp3')), str(words.with_suffix('.tmp.jsonl')))
                    sound.with_suffix('.tmp.mp3').replace(sound)
                    words.with_suffix('.tmp.jsonl').replace(words)
                    print('EP35 문장을 녹음하는 단계 :: ', item['label'], flush=True)
                    return
                except Exception:
                    if attempt == 7:
                        raise
            await asyncio.sleep(min(6, attempt + 1))

    await asyncio.gather(*(record(item) for item in items))


asyncio.run(synthesize())
tracks, cues, scene_timing, reviews = [], [], [], []
cursor = 2 * spf
for scene in p['scenes']:
    start_frame = 0 if scene['id'] == 1 else cursor // spf
    scene_items = [item for item in items if item['scene'] == scene['id']]
    for item in scene_items:
        raw = subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(takes / (item['label'] + '.mp3')),
                              '-af', 'highpass=f=65,lowpass=f=11200,equalizer=f=175:t=q:w=1.1:g=1.0',
                              '-ar', str(sr), '-ac', '1', '-f', 'f32le', 'pipe:1'], check=True, capture_output=True).stdout
        samples = np.frombuffer(raw, dtype='<f4')
        words = [json.loads(line) for line in (takes / (item['label'] + '.jsonl')).read_text(encoding='utf-8').splitlines()]
        words = [word for word in words if word['type'] == 'WordBoundary']
        letters = [re.sub(r'[^0-9가-힣A-Za-z]', '', word['text']).lower() for word in words]
        assert ''.join(letters) == re.sub(r'[^0-9가-힣A-Za-z]', '', item['spoken']).lower(), item['label']
        commas = {len(re.sub(r'[^0-9가-힣A-Za-z]', '', item['spoken'][:mark.start()]))
                  for mark in re.finditer(',', item['spoken'])}
        live = np.flatnonzero(np.abs(samples) > .0012)
        start = max(0, min(int(live[0]), round(words[0]['offset'] * sr / 1e7)) - 1920)
        tail = round((words[-1]['offset'] + words[-1]['duration']) * sr / 1e7)
        stop = min(len(samples), max(int(live[-1]) + 1, tail) + 3360)
        hop = 240
        energy = np.sqrt(np.mean(samples[:len(samples)//hop*hop].reshape(-1, hop)**2, axis=1))
        quiet = np.pad(energy < .005, (1, 1)).astype(np.int8)
        quiet_start = np.flatnonzero(np.diff(quiet) == 1) * hop
        quiet_end = np.flatnonzero(np.diff(quiet) == -1) * hop
        edits, comma_review = [], []
        offset = 0
        for previous, following, text in zip(words, words[1:], letters):
            offset += len(text)
            if offset not in commas:
                continue
            boundary = round(following['offset'] * sr / 1e7)
            near = np.flatnonzero((quiet_start <= boundary + .09 * sr) & (quiet_end >= boundary - .18 * sr)
                                 & (quiet_end - quiet_start >= .035 * sr)
                                 & (quiet_start > start + .03 * sr) & (quiet_end < stop - .03 * sr))
            if not len(near):
                comma_review.append({'before': previous['text'], 'after': following['text'], 'fallback': True})
                continue
            nearest = min(near, key=lambda j: abs((quiet_start[j] + quiet_end[j])/2 - boundary))
            low, high = int(quiet_start[nearest]), int(quiet_end[nearest])
            gap = (high - low)/sr
            extra = max(0, round((p['comma_gap_seconds'] - gap) * sr))
            point = low + int(np.argmin(np.abs(samples[low:high])))
            if extra and not any(abs(point - old[0]) < .06 * sr for old in edits):
                edits.append((point, extra))
            comma_review.append({'before': previous['text'], 'after': following['text'],
                                 'native_quiet_seconds': round(gap, 3),
                                 'final_quiet_seconds': round(gap + extra/sr, 3), 'fallback': False})
        part_bounds = []
        if any(row['fallback'] for row in comma_review) or len(comma_review) != len(commas):
            pieces = []
            phrase_cursor = 0
            phrases = [phrase.strip() for phrase in item['spoken'].split(',') if phrase.strip()]
            for index, phrase in enumerate(phrases, 1):
                phrase_path = takes / f'{item["label"]}_phrase_{index:02d}.mp3'
                phrase_words = phrase_path.with_suffix('.jsonl')
                for attempt in range(8):
                    if phrase_path.exists() and phrase_words.exists() and phrase_path.stat().st_size > 1000:
                        break
                    try:
                        tts = edge_tts.Communicate(phrase + (',' if index < len(phrases) else ''),
                                                   p['voice']['name'], rate=p['voice']['rate'], pitch=p['voice']['pitch'],
                                                   boundary='WordBoundary', connect_timeout=12, receive_timeout=30)
                        asyncio.run(tts.save(str(phrase_path), str(phrase_words)))
                        break
                    except Exception:
                        if attempt == 7:
                            raise
                data = subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(phrase_path),
                                       '-af', 'highpass=f=65,lowpass=f=11200,equalizer=f=175:t=q:w=1.1:g=1.0',
                                       '-ar', str(sr), '-ac', '1', '-f', 'f32le', 'pipe:1'],
                                      check=True, capture_output=True).stdout
                take = np.frombuffer(data, dtype='<f4')
                active = np.flatnonzero(np.abs(take) > .0012)
                marks = [json.loads(line) for line in phrase_words.read_text(encoding='utf-8').splitlines()]
                marks = [mark for mark in marks if mark['type'] == 'WordBoundary']
                assert ''.join(re.sub(r'[^0-9가-힣A-Za-z]', '', mark['text']).lower() for mark in marks) == re.sub(r'[^0-9가-힣A-Za-z]', '', phrase).lower()
                left = max(0, min(int(active[0]), round(marks[0]['offset'] * sr / 1e7)) - 1440)
                last_word = round((marks[-1]['offset'] + marks[-1]['duration']) * sr / 1e7)
                right = min(len(take), max(int(active[-1])+1, last_word) + 1920)
                pieces.append(take[left:right])
                part_bounds.append((phrase_cursor/sr, (phrase_cursor+right-left)/sr))
                phrase_cursor += right-left
                if index < len(phrases):
                    pieces.append(np.zeros(round(p['comma_gap_seconds'] * sr), dtype=np.float32))
                    phrase_cursor += round(p['comma_gap_seconds'] * sr)
            recording = np.concatenate(pieces)
            comma_review = [{'final_quiet_seconds': p['comma_gap_seconds'], 'fallback': True,
                             'method': '완전한 어절 경계의 구절별 재녹음'} for _ in commas]
        else:
            pieces, last = [], start
            for point, extra in sorted(edits):
                pieces.extend((samples[last:point], np.zeros(extra, dtype=np.float32)))
                last = point
            pieces.append(samples[last:stop])
            recording = np.concatenate(pieces)
            boundary_points = [0.0]
            offset = 0
            for previous, following, text in zip(words, words[1:], letters):
                offset += len(text)
                if offset in commas:
                    point = round(following['offset']*sr/1e7)
                    point += sum(extra for position, extra in edits if position <= point)
                    boundary_points.append(max(0, point-start)/sr)
            boundary_points.append(len(recording)/sr)
            part_bounds = list(zip(boundary_points, boundary_points[1:]))
        display_parts = [part.strip() for part in item['text'].split(',') if part.strip()]
        assert len(display_parts) == len(part_bounds), item['label']
        cue = {'scene': scene['id'], 'sentence': item['sentence'], 'text': item['text'],
               'spoken': item['spoken'], 'start': cursor/sr, 'end': (cursor+len(recording))/sr,
               'take': item['label'], 'parts': [{'text': text + (',' if index < len(display_parts)-1 else ''),
                 'start': cursor/sr+low, 'end': cursor/sr+high}
                 for index, (text, (low, high)) in enumerate(zip(display_parts, part_bounds))]}
        cues.append(cue)
        tracks.append((cursor, recording))
        reviews.append({'id': item['label'], 'comma_count': len(commas), 'commas': comma_review,
                        'sentence_recorded_separately': True, 'tempo_processing': 1.0})
        cursor += len(recording)
        if item is not scene_items[-1]:
            cursor += round(p['sentence_gap_seconds'] * sr)
    end_frame = math.ceil((cursor + .16 * sr)/spf)
    scene_timing.append({'scene': scene['id'], 'start_frame': start_frame, 'end_frame': end_frame,
                         'speech_start': next(c['start'] for c in cues if c['scene'] == scene['id']),
                         'speech_end': cues[-1]['end']})
    scene['start'], scene['end'] = start_frame/fps, end_frame/fps
    cursor = end_frame * spf
    print('EP35 장면의 실제 음성 길이를 확정하는 단계 :: ', scene['id'], round(scene['end']-scene['start'], 2), flush=True)
body_frames = scene_timing[-1]['end_frame']
total_frames = body_frames + round(p['ending_seconds'] * fps)
mix = np.zeros(total_frames*spf, dtype=np.float32)
for position, take in tracks:
    mix[position:position+len(take)] = take
temporary = cache / 'narration_unleveled_02.wav'
with wave.open(str(temporary), 'wb') as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sr)
    output.writeframes((np.clip(mix, -1, 1)*32767).astype('<i2').tobytes())
subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(temporary), '-af', 'loudnorm=I=-17:TP=-2:LRA=6',
                '-ar', str(sr), '-ac', '1', '-c:a', 'pcm_s16le', str(root / 'audio/narration_02.wav')], check=True)
subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(root / 'audio/narration_02.wav'),
                '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_02.mp3')], check=True)
timing = {'scenes': scene_timing, 'body_frames': body_frames, 'total_frames': total_frames,
          'voice': p['voice'], 'speed_processing': 1.0, 'sentence_count': len(cues), 'reused_sentence_takes': reused, 'direct_audio_listening': False}
mapping = {1: [1, 3], 2: [2, 4, 5], 3: [1, 3], 4: [1], 5: [1, 3], 6: [2, 4], 7: [2, 3]}
for scene, allocation in zip(p['scenes'], scene_timing):
    selected = [shot for shot in p['shots'] if shot['scene'] == scene['id']]
    speech = [cue for cue in cues if cue['scene'] == scene['id']]
    changes = mapping[scene['id']]
    cuts = [allocation['start_frame']]
    if scene['id'] == 4:
        cuts.extend([round((speech[0]['end']+speech[1]['start'])/2*fps), round((2*speech[1]['start']+speech[1]['end'])/3*fps), round((speech[1]['start']+2*speech[1]['end'])/3*fps)])
    for zero_based in ([] if scene['id'] == 4 else changes):
        before, after = speech[zero_based-1], speech[zero_based]
        cuts.append(round((before['end']+after['start'])/2*fps))
    cuts.append(allocation['end_frame'])
    assert len(cuts) == len(selected)+1, (scene['id'], cuts)
    for shot, lo, hi in zip(selected, cuts, cuts[1:]):
        shot.update(start_frame=lo, frames=hi-lo, start=lo/fps, end=hi/fps)
        assert hi > lo
assert total_frames/fps < p['maximum_duration_seconds'], total_frames/fps
p['duration_seconds'], p['body_end'] = total_frames/fps, body_frames/fps
(root / 'project_02.json').write_text(json.dumps(p, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(root / 'timeline_02.json').write_text(json.dumps(p['shots'], ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(cache / 'captions_02.json').write_text(json.dumps(cues, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(cache / 'diction_review_02.json').write_text(json.dumps(reviews, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(cache / 'narration_timing_02.json').write_text(json.dumps(timing, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print('EP35 자연스러운 나레이션을 완료하는 단계 :: ', p['duration_seconds'], len(cues), sum(r['comma_count'] for r in reviews), flush=True)
