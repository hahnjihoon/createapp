import asyncio
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import numpy as np

base = Path(__file__).resolve().parents[2]
root = base / os.environ.get('SCP_FIELD_EPISODE_DIR', 'scp_document/video/scp_18906_ep09')
cache = root / '.production'
takes = cache / 'sentence_takes_01'
takes.mkdir(exist_ok=True)
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
episode = project['episode']
voice = project['voice']
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
sr = 48000
fps = project['fps']
spf = sr // fps
items = {}
for scene in project['scenes']:
    for number, sentence in enumerate(scene['sentences'], 1):
        label = f's{scene["id"]:02d}_{number:02d}'
        items[label] = {**sentence, 'scene': scene['id'], 'sentence': number,
                        'mp3': takes / (label + '.mp3'), 'words': takes / (label + '.jsonl')}

async def synthesize():
    pending = {label: take for label, take in items.items()
               if not (take['mp3'].is_file() and take['mp3'].stat().st_size > 1000
                       and take['words'].is_file() and take['words'].stat().st_size > 0)}
    semaphore = asyncio.Semaphore(2 if len(pending) < 20 else 6)
    done = len(items) - len(pending)

    async def save(label, take):
        nonlocal done
        sound_temp = take['mp3'].with_suffix('.mp3.tmp')
        word_temp = take['words'].with_suffix('.jsonl.tmp')
        spoken = take['spoken']
        for attempt in range(10):
            async with semaphore:
                try:
                    synthesis = edge_tts.Communicate(spoken, voice['name'], pitch=voice['pitch'],
                                                        rate=voice['rate'], boundary='WordBoundary',
                                                        connect_timeout=12, receive_timeout=24)
                    await synthesis.save(str(sound_temp), str(word_temp))
                    words = [json.loads(line) for line in word_temp.read_text(encoding='utf-8').splitlines()]
                    if sound_temp.stat().st_size <= 1000 or not any(word['type']=='WordBoundary' for word in words):
                        raise ValueError('음성과 단어 시각이 필요합니다')
                    sound_temp.replace(take['mp3'])
                    word_temp.replace(take['words'])
                    done += 1
                    if done % 10 == 0 or done == len(items):
                        print(f'FIELD FILES {episode}화 문장을 녹음하는 단계 :: ', done, len(items), flush=True)
                    return None
                except Exception as error:
                    sound_temp.unlink(missing_ok=True)
                    word_temp.unlink(missing_ok=True)
                    if attempt == 4 and isinstance(error, edge_tts.exceptions.NoAudioReceived):
                        spoken = spoken.removesuffix('.')
                    if attempt == 9:
                        return f'{label} {type(error).__name__}'
            await asyncio.sleep(min(10, 1.2*(attempt+1)))
        return label

    failures = [error for error in await asyncio.gather(*(save(label, take) for label, take in pending.items()))
                if error is not None]
    if failures:
        raise RuntimeError(', '.join(failures))

asyncio.run(synthesize())
if 'generate' in sys.argv[1:]:
    raise SystemExit(0)

tracks, cues, scene_timing, diction_review = [], [], [], []
cursor = 2 * spf
for scene in project['scenes']:
    number = scene['id']
    scene_start = 0 if number == 1 else cursor // spf
    for index in range(1, len(scene['sentences'])+1):
        label = f's{number:02d}_{index:02d}'
        take = items[label]
        raw = subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(take['mp3']),
                              '-af', 'highpass=f=65,lowpass=f=11200,equalizer=f=175:t=q:w=1.1:g=1.2',
                              '-ar', str(sr), '-ac', '1', '-f', 'f32le', 'pipe:1'],
                             check=True, capture_output=True).stdout
        voice_pcm = np.frombuffer(raw, dtype='<f4')
        metadata = [json.loads(line) for line in take['words'].read_text(encoding='utf-8').splitlines()]
        words = [record for record in metadata if record['type']=='WordBoundary']
        raw_words = [re.sub(r'[^0-9가-힣A-Za-z]', '', word['text']).lower() for word in words]
        spoken = re.sub(r'[^0-9가-힣A-Za-z]', '', take['spoken']).lower()
        assert ''.join(raw_words)==spoken, label
        comma_offsets = {len(re.sub(r'[^0-9가-힣A-Za-z]', '', take['spoken'][:mark.start()]))
                         for mark in re.finditer(',', take['spoken'])}
        live = np.flatnonzero(np.abs(voice_pcm) > .0022)
        start = max(0, min(int(live[0]), round(words[0]['offset']*sr/1e7)) - 1440)
        tail = round((words[-1]['offset'] + words[-1]['duration'])*sr/1e7)
        stop = min(len(voice_pcm), max(int(live[-1])+1, tail) + 2160)
        assert tail <= len(voice_pcm) + 2400, label

        hop = 480
        frames = voice_pcm[:len(voice_pcm)//hop*hop].reshape(-1, hop)
        energy = np.sqrt(np.mean(frames**2, axis=1))
        quiet = np.pad(energy < .0075, (1,1), constant_values=False).astype(np.int8)
        quiet_starts = np.flatnonzero(np.diff(quiet)==1)
        quiet_ends = np.flatnonzero(np.diff(quiet)==-1)
        edits = []
        offset = 0
        for previous, following, letters in zip(words, words[1:], raw_words):
            offset += len(letters)
            expected_pause = offset in comma_offsets
            boundary = following['offset']*sr/1e7
            nearby = np.flatnonzero((quiet_starts*hop <= boundary + .16*sr)
                                    & (quiet_ends*hop >= boundary - .15*sr)
                                    & (quiet_starts*hop > start+2400) & (quiet_ends*hop < stop-2400))
            if len(nearby):
                gap = min(nearby, key=lambda candidate: abs((quiet_starts[candidate]+quiet_ends[candidate])*hop/2-boundary))
                left, right = int(quiet_starts[gap]*hop), int(quiet_ends[gap]*hop)
                quiet_sec = (right-left)/sr
            else:
                quiet_sec = 0
            action = 'keep'
            if expected_pause and .02 <= quiet_sec < .065:
                point = left + int(np.argmin(np.abs(voice_pcm[left:right])))
                extra = round((.085-quiet_sec)*sr)
                edits.append((point, point, extra))
                action = 'add_room_at_marked_break'
            elif not expected_pause and quiet_sec >= .175:
                # Preserve both ends of the quiet interval for the consonant releases and onset.
                center = (left + right)//2
                margin = round(.057*sr)
                first, second = center - margin, center + margin
                if not any(point < second and next_point > first for point, next_point, _ in edits):
                    low = left + margin
                    high = right - margin
                    low += int(np.argmin(np.abs(voice_pcm[low-96:low+97]))) - 96
                    high += int(np.argmin(np.abs(voice_pcm[high-96:high+97]))) - 96
                    edits.append((low, high, 0))
                    action = 'shorten_unmarked_gap'
                else:
                    action = 'same_physical_gap'
            elif expected_pause and quiet_sec < .02:
                action = 'review_weak_marked_break'
            if expected_pause or action != 'keep':
                diction_review.append({'id': label, 'before': previous['text'], 'after': following['text'],
                                       'take_seconds': round(boundary/sr,3), 'quiet_seconds': round(quiet_sec,3),
                                       'expected': expected_pause, 'action': action})

        parts = []
        last = start
        for point, next_point, extra in sorted(edits):
            if point <= last:
                continue
            parts.append(voice_pcm[last:point])
            parts.append(np.zeros(extra, dtype=np.float32))
            last = next_point
        parts.append(voice_pcm[last:stop])
        recording = np.concatenate(parts) if len(parts)>1 else parts[0]
        cue_start = cursor/sr
        cue_end = (cursor+len(recording))/sr
        tracks.append((cursor, recording))
        cues.append({'scene': number, 'sentence': index, 'text': take['text'], 'start': cue_start,
                     'end': cue_end, 'take': label})
        cursor += len(recording)
        if index == 1:
            first_speech = cue_start
        if index < len(scene['sentences']):
            cursor += round(.14*sr)
    tail_seconds = project.get('closing_picture_seconds', .19) if scene is project['scenes'][-1] else .19
    scene_end = (cursor + round(tail_seconds*sr) + spf-1)//spf
    cursor = scene_end*spf
    scene_timing.append({'scene': number, 'start_frame': scene_start, 'end_frame': scene_end,
                         'speech_start': first_speech, 'speech_end': cue_end})
    print(f'FIELD FILES {episode}화 실제 발화 길이를 맞추는 단계 :: ', number,
          round(cue_end-first_speech, 2), flush=True)

body_frames = scene_timing[-1]['end_frame']
total_frames = body_frames + project['ending_seconds']*fps
mixed = np.zeros(total_frames*spf, dtype=np.float32)
for start, audio in tracks:
    mixed[start:start+len(audio)] = audio
temporary = cache / 'narration_unleveled_01.wav'
with wave.open(str(temporary), 'wb') as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sr)
    output.writeframes((np.clip(mixed, -1, 1)*32767).astype('<i2').tobytes())
output_wav = root / 'audio/narration_01.wav'
subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(temporary), '-af', 'loudnorm=I=-17:TP=-2:LRA=6',
                '-ar', str(sr), '-ac', '1', '-c:a', 'pcm_s16le', str(output_wav)], check=True)
with wave.open(str(output_wav), 'rb') as output:
    assert output.getnframes() == total_frames*spf
subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(output_wav), '-c:a', 'libmp3lame', '-b:a', '192k',
                str(root / 'exports/narration_01.mp3')], check=True)
(cache / 'captions_01.json').write_text(json.dumps(cues, ensure_ascii=False, indent=2), encoding='utf-8')
(cache / 'diction_review_01.json').write_text(json.dumps(diction_review, ensure_ascii=False, indent=2), encoding='utf-8')
timing = {'scenes': scene_timing, 'body_frames': body_frames, 'total_frames': total_frames,
          'voice': voice, 'speed_processing': 1.0, 'sentence_count': len(cues)}
(cache / 'narration_timing_01.json').write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'FIELD FILES {episode}화 문장과 호흡을 확인하는 단계 :: ', len(cues), total_frames/fps, flush=True)
