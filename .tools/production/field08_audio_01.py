import asyncio
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import numpy as np

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_18906'
cache = root / '.production'
audio_dir = root / 'audio'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
voice = p['voice']['name']
pitch = p['voice']['pitch']
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
sr = 48000
aliases = {'SCP-18906이라는': '에스씨피 일팔구공육이라는', 'SCP-18906': '에스씨피 일팔구공육', 'CT': '씨티'}
(audio_dir / 'source').mkdir(exist_ok=True)
(cache / 'tts').mkdir(exist_ok=True)
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')


async def generate(rates):
    concurrent = asyncio.Semaphore(5)

    async def save(scene, rate):
        id = scene['id']
        label = f's{id:02d}_{rate:+03d}'
        source = audio_dir / 'source' / f'{label}_01.mp3'
        metadata = cache / 'tts' / f'{label}_01.jsonl'
        spoken = scene['narration']
        for old, new in aliases.items():
            spoken = spoken.replace(old, new)
        if source.exists() and source.stat().st_size > 1000 and metadata.exists() and metadata.stat().st_size > 0:
            return id, source, metadata
        async with concurrent:
            for attempt in range(5):
                try:
                    voice_request = edge_tts.Communicate(spoken, voice, pitch=pitch, rate=f'{rate:+d}%',
                                                         boundary='WordBoundary', connect_timeout=15, receive_timeout=32)
                    await voice_request.save(str(source), str(metadata))
                    words = [json.loads(row) for row in metadata.read_text(encoding='utf-8').splitlines() if row]
                    if not words:
                        raise ValueError('단어 타임코드 없음')
                    metadata.write_text(''.join(json.dumps(item, ensure_ascii=False) + '\n' for item in words), encoding='utf-8')
                    print('FIELD FILES 8화 나레이션 음성 저장하는 단계 :: ', id, rate, flush=True)
                    break
                except Exception as error:
                    if attempt == 4:
                        raise RuntimeError(f'{id:02d} 장면 음성 생성 실패') from error
                    source.unlink(missing_ok=True)
                    metadata.unlink(missing_ok=True)
                    await asyncio.sleep(1.2 * (attempt + 1))
        return id, source, metadata

    return await asyncio.gather(*(save(scene, rates[scene['id']]) for scene in p['scenes'] if scene['id'] in rates))


def measure(generated):
    result = {}
    for id, source, metadata in generated:
        bytes_ = subprocess.run([ff, '-v', 'error', '-i', str(source), '-af',
                                 'highpass=f=65,lowpass=f=11200,equalizer=f=175:t=q:w=1.1:g=1.2',
                                 '-ar', str(sr), '-ac', '1', '-f', 'f32le', 'pipe:1'],
                                capture_output=True, check=True).stdout
        pcm = np.frombuffer(bytes_, dtype='<f4')
        live = np.flatnonzero(np.abs(pcm) > .0022)
        start = max(0, int(live[0]) - 2300)
        end = min(len(pcm), int(live[-1]) + 3900)
        meta = [json.loads(row) for row in metadata.read_text(encoding='utf-8').splitlines() if row]
        boundary = [{'text': v['text'], 'start': max(0, v['offset'] / 10_000_000 - start / sr),
                     'end': max(0, (v['offset'] + v['duration']) / 10_000_000 - start / sr)}
                    for v in meta if v['type'] == 'WordBoundary']
        assert boundary and end > start
        result[id] = (pcm[start:end], boundary)
    return result


stage = sys.argv[1]
base_rate = -8
initial = {scene['id']: base_rate for scene in p['scenes']}
tracks = measure(asyncio.run(generate(initial)))
for scene in p['scenes']:
    id = scene['id']
    print('FIELD FILES 8화 장면 낭독 길이 확인하는 단계 :: ', id, round(len(tracks[id][0]) / sr, 3),
          scene['end'] - scene['start'], flush=True)
if stage == 'measure':
    raise SystemExit(0)

targets = {s['id']: s['end'] - s['start'] - (.62 if s['id'] != 28 else .46) for s in p['scenes']}
rates = {}
for id, (pcm, boundary) in tracks.items():
    ratio = len(pcm) / sr / targets[id]
    if not .96 <= ratio <= 1.04:
        rates[id] = max(-16, min(9, round((100 + base_rate) * ratio - 100)))
fitted = measure(asyncio.run(generate(rates)))
tracks.update(fitted)
narration = np.zeros(p['duration'] * sr, dtype=np.float32)
notes = []
captions = []
from PIL import ImageFont
font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 78)
for scene in p['scenes']:
    id = scene['id']
    original, words = tracks[id]
    target = targets[id]
    tempo = len(original) / sr / target
    pcm = original
    for _ in range(3):
        bytes_ = subprocess.run([ff, '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1',
                                 '-i', 'pipe:0', '-af', f'atempo={tempo:.7f}', '-f', 'f32le', 'pipe:1'],
                                input=original.tobytes(), capture_output=True, check=True).stdout
        pcm = np.frombuffer(bytes_, dtype='<f4')
        error = len(pcm) / sr - target
        if abs(error) < .055:
            break
        tempo *= len(pcm) / sr / target
    lead = .19 if id != 1 else .12
    offset = scene['start'] + lead
    first = round(offset * sr)
    stop = first + len(pcm)
    assert stop < scene['end'] * sr
    narration[first:stop] = pcm
    notes.append({'scene': id, 'tts_rate': rates.get(id, base_rate), 'tempo_fit': round(tempo, 7),
                  'start': first / sr, 'end': stop / sr, 'duration': len(pcm) / sr})
    text = scene['narration']
    sentences = re.split(r'(?<=[.!?])\s+', text)
    spoken_used = 0
    tokens = [re.sub(r'[^0-9가-힣A-Za-z]', '', w['text']).lower() for w in words]
    flattened = ''.join(tokens)
    word_offsets = np.cumsum([0, *map(len, tokens)])
    for sentence_i, sentence in enumerate(sentences):
        terms = sentence.split()
        groups = []
        index = 0
        while index < len(terms):
            end = index + 1
            while end < len(terms) and font.getlength(' '.join(terms[index:end+1])) < 2750:
                end += 1
            if len(terms) - end == 1 and end - index > 4:
                end -= 2
            groups.append(' '.join(terms[index:end]))
            index = end
        for group_i, group in enumerate(groups):
            spoken = group
            for old, new in aliases.items():
                spoken = spoken.replace(old, new)
            compact = re.sub(r'[^0-9가-힣A-Za-z]', '', spoken).lower()
            idx = np.searchsorted(word_offsets, spoken_used, side='right') - 1
            final_idx = np.searchsorted(word_offsets, spoken_used + len(compact), side='left') - 1
            actual = flattened[spoken_used:spoken_used + len(compact)]
            if actual != compact:
                raise RuntimeError(f'장면 {id:02d} 자막 단어 기준 불일치: {actual} / {compact}')
            start = offset + words[max(0, min(idx, len(words)-1))]['start'] / tempo
            end = offset + words[max(0, min(final_idx, len(words)-1))]['end'] / tempo + .085
            if sentence_i == 0 and group_i == 0:
                start = offset
            if sentence_i == len(sentences)-1 and group_i == len(groups)-1:
                end = stop / sr
            if captions and captions[-1]['end'] > start:
                captions[-1]['end'] = round(start, 4)
            captions.append({'scene': id, 'sentence': sentence_i + 1, 'start': round(start, 4),
                             'end': round(min(end, scene['end'] - .03), 4), 'text': group})
            spoken_used += len(compact)
    if spoken_used != len(flattened):
        raise RuntimeError(f'장면 {id:02d} 낭독과 원고 비교 필요')
    print('FIELD FILES 8화 원문 낭독과 자막 동기화하는 단계 :: ', id, rates.get(id, base_rate),
          round(tempo, 3), round(stop / sr, 2), flush=True)

input_track = cache / 'narration_before_level_01.wav'
with wave.open(str(input_track), 'wb') as record:
    record.setnchannels(1)
    record.setsampwidth(2)
    record.setframerate(sr)
    record.writeframes((np.clip(narration, -.999, .999) * 32767).astype('<i2').tobytes())
subprocess.run([ff, '-y', '-v', 'error', '-i', str(input_track), '-af', 'loudnorm=I=-17:TP=-2:LRA=6',
                '-ar', str(sr), '-ac', '1', '-c:a', 'pcm_s16le', str(audio_dir / 'narration_01.wav')], check=True)
subprocess.run([ff, '-y', '-v', 'error', '-i', str(audio_dir / 'narration_01.wav'),
                '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_01.mp3')], check=True)
(cache / 'captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(cache / 'narration_timing_01.json').write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding='utf-8')
print('FIELD FILES 8화 동기화 자막 기록하는 단계 :: ', len(captions), flush=True)

