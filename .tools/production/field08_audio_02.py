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
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
sample_rate = 48000
fps = project['fps']
frame_samples = sample_rate // fps
voice_rate = '+20%'
voice = project['voice']
corrections = {
    '원인불명의': '원인 불명의',
    '전전두피질': '전전두 피질',
    '생활환경에서도': '생활 환경에서도',
    '관리번호를': '관리 번호를',
    '결론낼 수는': '결론 내릴 수는',
    '항목보다, 검사를': '항목보다 검사를',
    '증거가, 독일의': '증거가 독일의',
}
pronunciation = {
    'SCP-18906이라는': '에스씨피 일팔구공육이라는',
    'SCP-18906': '에스씨피 일팔구공육',
    'CT': '씨티',
}
(audio / 'source').mkdir(exist_ok=True)
(cache / 'tts').mkdir(exist_ok=True)

scenes = []
for scene in project['scenes']:
    corrected = scene['narration']
    for before, after in corrections.items():
        corrected = corrected.replace(before, after)
    spoken = corrected
    for before, after in pronunciation.items():
        spoken = spoken.replace(before, after)
    scenes.append({'id': scene['id'], 'text': corrected, 'spoken': spoken})

(root / 'narration_script_02.txt').write_text(
    '\n\n'.join(scene['text'] for scene in scenes) + '\n', encoding='utf-8'
)


async def generate():
    concurrency = asyncio.Semaphore(3)

    async def save(scene):
        name = f's{scene["id"]:02d}_+20_02'
        source = audio / 'source' / f'{name}.mp3'
        metadata = cache / 'tts' / f'{name}.jsonl'
        if source.exists() and source.stat().st_size > 1000 and metadata.exists() and metadata.stat().st_size > 0:
            return source, metadata
        temporary_source = source.with_suffix('.tmp')
        temporary_metadata = metadata.with_suffix('.tmp')
        async with concurrency:
            for attempt in range(5):
                try:
                    request = edge_tts.Communicate(scene['spoken'], voice['name'], pitch=voice['pitch'],
                                                   rate=voice_rate, boundary='WordBoundary',
                                                   connect_timeout=15, receive_timeout=32)
                    await request.save(str(temporary_source), str(temporary_metadata))
                    words = [json.loads(line) for line in temporary_metadata.read_text(encoding='utf-8').splitlines() if line]
                    if not words:
                        raise ValueError('단어 타임코드가 없습니다.')
                    temporary_metadata.write_text(
                        ''.join(json.dumps(word, ensure_ascii=False) + '\n' for word in words), encoding='utf-8'
                    )
                    temporary_source.replace(source)
                    temporary_metadata.replace(metadata)
                    print('FIELD FILES 8화 새 나레이션을 녹음하는 단계 :: ', scene['id'], voice_rate, flush=True)
                    return source, metadata
                except Exception as error:
                    temporary_source.unlink(missing_ok=True)
                    temporary_metadata.unlink(missing_ok=True)
                    if attempt == 4:
                        raise RuntimeError(f'{scene["id"]} 장면 나레이션 생성 실패') from error
                    print('FIELD FILES 8화 음성 생성 재시도하는 단계 :: ', scene['id'],
                          attempt + 1, type(error).__name__, flush=True)
                    await asyncio.sleep(2.5 * (attempt + 1))

    results = await asyncio.gather(*(save(scene) for scene in scenes), return_exceptions=True)
    failed = [str(result) for result in results if isinstance(result, Exception)]
    if failed:
        raise RuntimeError(', '.join(failed))
    return results


sources = asyncio.run(generate())
if len(sys.argv) > 1 and sys.argv[1] == 'generate':
    raise SystemExit(0)

# Word timing remains tied to the original synthesis samples, without time stretching.
prepared = []
tracks = []
timings = []
sentences = []
for scene, (source, metadata) in zip(scenes, sources):
    raw = subprocess.run([ff, '-v', 'error', '-i', str(source), '-af',
                          'highpass=f=65,lowpass=f=11200,equalizer=f=175:t=q:w=1.1:g=1.2',
                          '-ar', str(sample_rate), '-ac', '1', '-f', 'f32le', 'pipe:1'],
                         capture_output=True, check=True).stdout
    wave_data = np.frombuffer(raw, dtype='<f4')
    live = np.flatnonzero(np.abs(wave_data) > .0022)
    first = max(0, int(live[0]) - 2300)
    last = min(len(wave_data), int(live[-1]) + 3900)
    prepared.append((scene, metadata, first, wave_data[first:last]))

reference = json.loads((cache / 'narration_timing_01.json').read_text(encoding='utf-8'))
reference_seconds = sum(item['duration'] for item in reference)
synthesized_seconds = sum(len(narr) / sample_rate for _, _, _, narr in prepared)
pace_multiplier = max(1.0, synthesized_seconds * 1.30 / reference_seconds)
start_frame = 0
for scene, metadata, first, original in prepared:
    narr = original
    if pace_multiplier > 1.0:
        raw = subprocess.run([
            ff, '-v', 'error', '-f', 'f32le', '-ar', str(sample_rate), '-ac', '1', '-i', 'pipe:0',
            '-af', f'atempo={pace_multiplier:.8f}', '-f', 'f32le', 'pipe:1',
        ], input=original.tobytes(), capture_output=True, check=True).stdout
        narr = np.frombuffer(raw, dtype='<f4')
    word_scale = len(narr) / len(original)
    lead = 2 if scene['id'] == 1 else 3
    stop_frame = start_frame + lead + (len(narr) + frame_samples - 1)//frame_samples + 4
    start_sample = (start_frame + lead) * frame_samples
    start_time = start_sample / sample_rate
    end_time = (start_sample + len(narr)) / sample_rate
    tracks.append((start_sample, narr))
    timings.append({'scene': scene['id'], 'start_frame': start_frame, 'end_frame': stop_frame,
                    'speech_start': start_time, 'speech_end': end_time, 'rate': voice_rate,
                    'pace_multiplier': pace_multiplier})

    boundaries = [json.loads(line) for line in metadata.read_text(encoding='utf-8').splitlines() if line]
    words = [word for word in boundaries if word['type'] == 'WordBoundary']
    tokens = [re.sub(r'[^0-9가-힣A-Za-z]', '', word['text']).lower() for word in words]
    indices = np.cumsum([0, *map(len, tokens)])
    spoken_text = ''.join(tokens)
    used = 0
    for index, sentence in enumerate(re.split(r'(?<=[.!?])\s+', scene['text']), 1):
        said = sentence
        for before, after in pronunciation.items():
            said = said.replace(before, after)
        compact = re.sub(r'[^0-9가-힣A-Za-z]', '', said).lower()
        assert compact and spoken_text[used:used + len(compact)] == compact, (scene['id'], index)
        left = min(len(words) - 1, int(np.searchsorted(indices, used, side='right') - 1))
        right = min(len(words) - 1, int(np.searchsorted(indices, used + len(compact), side='left') - 1))
        word_start = max(0, words[left]['offset'] / 10_000_000 - first / sample_rate) * word_scale
        word_end = max(0, (words[right]['offset'] + words[right]['duration']) / 10_000_000 - first / sample_rate) * word_scale
        lower = start_time if index == 1 else start_time + word_start
        upper = min(end_time, start_time + word_end + .12)
        if sentences and sentences[-1]['end'] > lower:
            sentences[-1]['end'] = lower
        assert upper > lower
        sentences.append({'scene': scene['id'], 'sentence': index, 'start': lower, 'end': upper, 'text': sentence})
        used += len(compact)
    assert len(spoken_text) == used, scene['id']
    sentences[-1]['end'] = end_time
    print('FIELD FILES 8화 실제 발화 길이를 확인하는 단계 :: ', scene['id'], round(len(narr) / sample_rate, 2), flush=True)
    start_frame = stop_frame

body_end_frame = start_frame
total_frames = body_end_frame + (project['duration'] - project['body_end']) * fps
full = np.zeros(total_frames * frame_samples, dtype=np.float32)
for begin, narr in tracks:
    full[begin:begin + len(narr)] = narr
temporary = cache / 'narration_before_level_02.wav'
with wave.open(str(temporary), 'wb') as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype('<i2').tobytes())
subprocess.run([ff, '-y', '-v', 'error', '-i', str(temporary), '-af',
                'loudnorm=I=-17:TP=-2:LRA=6', '-ar', str(sample_rate), '-ac', '1',
                '-c:a', 'pcm_s16le', str(audio / 'narration_02.wav')], check=True)
with wave.open(str(audio / 'narration_02.wav'), 'rb') as source:
    assert source.getnframes() == total_frames * frame_samples
subprocess.run([ff, '-y', '-v', 'error', '-i', str(audio / 'narration_02.wav'),
                '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_02.mp3')], check=True)
(cache / 'speech_sentences_02.json').write_text(json.dumps(sentences, ensure_ascii=False, indent=2), encoding='utf-8')
(cache / 'narration_timing_02.json').write_text(
    json.dumps({'scenes': timings, 'body_frames': body_end_frame, 'total_frames': total_frames,
                'reference_seconds': reference_seconds, 'pace_multiplier': pace_multiplier,
                'relative_pace': reference_seconds / sum(len(narr) / sample_rate for _, narr in tracks)},
               ensure_ascii=False, indent=2), encoding='utf-8'
)
print('FIELD FILES 8화 감속 없이 나레이션 타임라인을 확정하는 단계 :: ',
      round(body_end_frame / fps, 2), round(total_frames / fps, 2), round(pace_multiplier, 4), flush=True)

