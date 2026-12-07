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
audio = root / 'audio'
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
reference_timing = json.loads((cache / 'narration_timing_01.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
sample_rate = 48000
fps = project['fps']
frame_samples = sample_rate // fps
rate = '+28%'
voice = project['voice']
pronunciation = {
    'SCP-18906이라는': '에스씨피 일팔구공육이라는',
    'SCP-18906': '에스씨피 일팔구공육',
    'CT': '씨티',
}
take_cache = cache / 'sentence_takes_03'
take_cache.mkdir(exist_ok=True)

paragraphs = (root / 'narration_script_02.txt').read_text(encoding='utf-8').strip().split('\n\n')
assert len(paragraphs) == len(project['scenes'])
scenes = []
for scene, paragraph in zip(project['scenes'], paragraphs):
    sentences = []
    for index, sentence in enumerate(re.split(r'(?<=[.!?])\s+', paragraph), 1):
        spoken = sentence
        for before, after in pronunciation.items():
            spoken = spoken.replace(before, after)
        label = f's{scene["id"]:02d}_{index:02d}'
        sentences.append({'scene': scene['id'], 'sentence': index, 'text': sentence, 'spoken': spoken,
                          'source': take_cache / (label + '.mp3'), 'metadata': take_cache / (label + '.jsonl')})
    scenes.append(sentences)


async def generate():
    misses = [item for scene in scenes for item in scene
              if not (item['source'].is_file() and item['source'].stat().st_size > 1000
                      and item['metadata'].is_file() and item['metadata'].stat().st_size)]
    concurrency = asyncio.Semaphore(2 if len(misses) <= 15 else 5)
    complete = sum(len(scene) for scene in scenes) - len(misses)
    total = sum(len(scene) for scene in scenes)

    async def save(item):
        nonlocal complete
        source = item['source']
        metadata = item['metadata']
        temp_sound = source.with_suffix('.mp3.tmp')
        temp_words = metadata.with_suffix('.jsonl.tmp')
        spoken = item['spoken']
        for attempt in range(8):
            async with concurrency:
                try:
                    request = edge_tts.Communicate(spoken, voice['name'], pitch=voice['pitch'],
                                                   rate=rate, boundary='WordBoundary',
                                                   connect_timeout=12, receive_timeout=22)
                    await request.save(str(temp_sound), str(temp_words))
                    words = [json.loads(line) for line in temp_words.read_text(encoding='utf-8').splitlines() if line]
                    if not any(word['type'] == 'WordBoundary' for word in words) or temp_sound.stat().st_size <= 1000:
                        raise ValueError('문장 음성 또는 단어 타임코드 누락')
                    temp_words.write_text(''.join(json.dumps(word, ensure_ascii=False) + '\n' for word in words),
                                          encoding='utf-8')
                    temp_sound.replace(source)
                    temp_words.replace(metadata)
                    complete += 1
                    if complete % 8 == 0 or complete == total:
                        print('FIELD FILES 8화 문장별 나레이션을 저장하는 단계 :: ', complete, total, flush=True)
                    return
                except Exception as error:
                    temp_sound.unlink(missing_ok=True)
                    temp_words.unlink(missing_ok=True)
                    if isinstance(error, edge_tts.exceptions.NoAudioReceived) and attempt == 2:
                        spoken = spoken.removesuffix('.')
                    if attempt == 7:
                        return f'{source.stem} {type(error).__name__}'
            await asyncio.sleep(min(12, 1.2 * (attempt + 1)))

    results = await asyncio.gather(*(save(item) for item in misses))
    errors = [result for result in results if result is not None]
    if errors:
        raise RuntimeError(', '.join(errors))


asyncio.run(generate())
if len(sys.argv) > 1 and sys.argv[1] == 'generate':
    raise SystemExit(0)

word_cues = []
scene_timing = []
voice_segments = []
cursor = 2 * frame_samples
for index, scene in enumerate(scenes):
    scene_start = 0 if index == 0 else cursor // frame_samples
    first_speech = None
    last_speech = None
    for item in scene:
        raw = subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(item['source']),
                              '-af', 'highpass=f=65,lowpass=f=11200,equalizer=f=175:t=q:w=1.1:g=1.2',
                              '-ar', str(sample_rate), '-ac', '1', '-f', 'f32le', 'pipe:1'],
                             capture_output=True, check=True).stdout
        recording = np.frombuffer(raw, dtype='<f4')
        words = [json.loads(line) for line in item['metadata'].read_text(encoding='utf-8').splitlines() if line]
        words = [word for word in words if word['type'] == 'WordBoundary']
        expected = re.sub(r'[^0-9가-힣A-Za-z]', '', item['spoken']).lower()
        heard = re.sub(r'[^0-9가-힣A-Za-z]', '', ''.join(word['text'] for word in words)).lower()
        assert heard == expected, (item['scene'], item['sentence'])
        sound = np.flatnonzero(np.abs(recording) > .0022)
        boundary_start = round(words[0]['offset'] * sample_rate / 10_000_000)
        boundary_end = round((words[-1]['offset'] + words[-1]['duration']) * sample_rate / 10_000_000)
        start = max(0, min(int(sound[0]), boundary_start) - 1400)
        stop = min(len(recording), max(int(sound[-1]), boundary_end) + 2000)
        spoken = recording[start:stop]
        assert start <= boundary_start and boundary_end <= len(recording)+2400
        cue_start = cursor / sample_rate
        cue_end = (cursor + len(spoken)) / sample_rate
        if first_speech is None:
            first_speech = cue_start
        last_speech = cue_end
        voice_segments.append((cursor, spoken))
        word_cues.append({'scene': item['scene'], 'sentence': item['sentence'], 'text': item['text'],
                          'start': cue_start, 'end': cue_end})
        cursor += len(spoken)
        if item is not scene[-1]:
            cursor += round(sample_rate * .13)
    scene_end = (cursor + round(sample_rate * .17) + frame_samples - 1) // frame_samples
    cursor = scene_end * frame_samples
    scene_timing.append({'scene': scene[0]['scene'], 'start_frame': scene_start, 'end_frame': scene_end,
                         'speech_start': first_speech, 'speech_end': last_speech, 'rate': rate,
                         'pace_multiplier': 1.0})
    print('FIELD FILES 8화 종결음과 장면 경계를 맞추는 단계 :: ', scene[0]['scene'],
          round(last_speech-first_speech, 2), flush=True)

body_frames = scene_timing[-1]['end_frame']
total_frames = body_frames + (project['duration']-project['body_end'])*fps
mix = np.zeros(total_frames*frame_samples, dtype=np.float32)
for position, take in voice_segments:
    mix[position:position+len(take)] = take
intermediate = cache / 'narration_before_level_03.wav'
with wave.open(str(intermediate), 'wb') as stream:
    stream.setnchannels(1)
    stream.setsampwidth(2)
    stream.setframerate(sample_rate)
    stream.writeframes((np.clip(mix, -1, 1)*32767).astype('<i2').tobytes())
subprocess.run([ff, '-y', '-v', 'error', '-i', str(intermediate), '-af', 'loudnorm=I=-17:TP=-2:LRA=6',
                '-ar', str(sample_rate), '-ac', '1', '-c:a', 'pcm_s16le', str(audio / 'narration_03.wav')], check=True)
subprocess.run([ff, '-y', '-v', 'error', '-i', str(audio / 'narration_03.wav'), '-c:a', 'libmp3lame',
                '-b:a', '192k', str(root / 'exports/narration_03.mp3')], check=True)
with wave.open(str(audio / 'narration_03.wav'), 'rb') as generated:
    assert generated.getnframes() == total_frames*frame_samples
baseline = sum(item['duration'] for item in reference_timing)
audible = sum(item['speech_end']-item['speech_start'] for item in scene_timing)
(cache / 'speech_sentences_03.json').write_text(json.dumps(word_cues, ensure_ascii=False, indent=2), encoding='utf-8')
(cache / 'narration_timing_03.json').write_text(json.dumps(
    {'scenes': scene_timing, 'body_frames': body_frames, 'total_frames': total_frames,
     'reference_seconds': baseline, 'pace_multiplier': 1.0, 'relative_pace': baseline/audible,
     'sentence_join_seconds': .13, 'sentence_takes': len(word_cues)},
    ensure_ascii=False, indent=2), encoding='utf-8')
print('FIELD FILES 8화 문장별 새 녹음의 실제 길이를 확정하는 단계 :: ',
      len(word_cues), round(total_frames/fps, 3), round(baseline/audible, 4), flush=True)

