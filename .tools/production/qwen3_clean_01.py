import argparse
import json
import wave
from pathlib import Path

import av
import numpy as np
from faster_whisper.audio import decode_audio
from faster_whisper.vad import VadOptions, get_speech_timestamps

parser = argparse.ArgumentParser()
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--profile', type=Path, required=True)
parser.add_argument('--record', type=Path, required=True)
options = parser.parse_args()
profile = json.loads(options.profile.read_text(encoding='utf-8'))
settings = profile['cleanup']
sample_rate = 24000
parts = []
with av.open(str(options.input)) as container:
    resampler = av.AudioResampler(format='fltp', layout='mono', rate=sample_rate)
    for frame in container.decode(audio=0):
        for converted in resampler.resample(frame):
            parts.append(converted.to_ndarray().reshape(-1))
    for converted in resampler.resample(None):
        parts.append(converted.to_ndarray().reshape(-1))
audio = np.concatenate(parts).astype(np.float32)
detector_audio = decode_audio(str(options.input), sampling_rate=16000)
detected = get_speech_timestamps(detector_audio, VadOptions(threshold=settings['vad_threshold'], min_speech_duration_ms=80, min_silence_duration_ms=settings['min_silence_ms'], speech_pad_ms=settings['speech_pad_ms']), sampling_rate=16000)
if not detected:
    raise RuntimeError('발화 구간을 찾지 못했습니다.')
spans = []
for row in detected:
    first = max(0, round(row['start'] * sample_rate / 16000))
    last = min(len(audio), round(row['end'] * sample_rate / 16000))
    if spans and (first - spans[-1][1]) / sample_rate < settings['minimum_gap_seconds']:
        spans[-1][1] = last
    else:
        spans.append([first, last])
pieces = []
removed = []
fade_samples = round(settings['fade_seconds'] * sample_rate)
gap_samples = round(settings['retained_gap_seconds'] * sample_rate)
for index, (first, last) in enumerate(spans):
    segment = audio[first:last].copy()
    fade = min(fade_samples, len(segment) // 4)
    if fade:
        segment[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        segment[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    if index:
        previous_end = spans[index - 1][1]
        removed.append({'source_start': previous_end / sample_rate, 'source_end': first / sample_rate, 'retained_silence_seconds': gap_samples / sample_rate})
        pieces.append(np.zeros(gap_samples, dtype=np.float32))
    pieces.append(segment)
clean = np.concatenate(pieces)
integers = np.rint(np.clip(clean, -1, 1 - 1 / 8388608) * 8388608).astype(np.int32)
packed = ((integers[:, None] >> np.array([0, 8, 16])) & 255).astype(np.uint8)
options.output.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(options.output), 'wb') as output:
    output.setnchannels(1)
    output.setsampwidth(3)
    output.setframerate(sample_rate)
    output.writeframes(packed.tobytes())
record = {'source': str(options.input), 'output': str(options.output), 'method': 'Silero speech detection with waveform guards; non-speech gaps replaced with short digital silence', 'source_duration_seconds': len(audio) / sample_rate, 'clean_duration_seconds': len(clean) / sample_rate, 'leading_removed_seconds': spans[0][0] / sample_rate, 'trailing_removed_seconds': (len(audio) - spans[-1][1]) / sample_rate, 'settings': settings, 'removed_intervals': removed, 'speech_span_count': len(spans), 'source_generation_files': 1, 'different_syntheses_concatenated': False, 'speech_pitch_changed': False, 'direct_audio_listening': False}
options.record.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('발화 사이의 비음성 구간을 정리하는 단계 :: ', len(removed), record['source_duration_seconds'], record['clean_duration_seconds'], flush=True)
