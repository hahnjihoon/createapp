import argparse
import json
import re
import wave
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

parser = argparse.ArgumentParser(description='FIELD FILES 나레이션의 발화 내용과 공백을 확인합니다.')
parser.add_argument('episode', type=Path, help='에피소드 폴더')
parser.add_argument('--version', default='01')
parser.add_argument('--local-only', action='store_true')
options = parser.parse_args()
root = options.episode.resolve()
cache = root / '.production'
version = options.version
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
timing = json.loads((cache / f'narration_timing_{version}.json').read_text(encoding='utf-8'))
episode08 = root.name == 'scp_18906'
script_version = '02' if episode08 and version == '03' else version
paragraphs = (root / f'narration_script_{script_version}.txt').read_text(encoding='utf-8').strip().split('\n\n')
assert len(paragraphs) == len(timing['scenes'])

model = WhisperModel('base', device='cpu', compute_type='int8', cpu_threads=7, local_files_only=options.local_only)
rate = 48000
samples_per_frame = rate // project['fps']
match_text = re.compile(r'[^0-9가-힣A-Za-z]')
scenes = []
with wave.open(str(root / f'audio/narration_{version}.wav'), 'rb') as track:
    assert (track.getframerate(), track.getnchannels(), track.getsampwidth()) == (rate, 1, 2)
    for scene, paragraph in zip(timing['scenes'], paragraphs):
        track.setpos(scene['start_frame'] * samples_per_frame)
        length = (scene['end_frame'] - scene['start_frame']) * samples_per_frame
        samples = np.frombuffer(track.readframes(length), dtype='<i2')
        segments, _ = model.transcribe(samples[::3].astype(np.float32) / 32768,
                                       language='ko', beam_size=3, temperature=0,
                                       condition_on_previous_text=False)
        transcript = ' '.join(segment.text.strip() for segment in segments)
        expected = match_text.sub('', paragraph).lower()
        recognized = match_text.sub('', transcript).lower()
        similarity = SequenceMatcher(None, expected, recognized, autojunk=False).ratio()
        scenes.append({'scene': scene['scene'], 'similarity': round(similarity, 4), 'transcript': transcript})
        print('나레이션 음성 인식을 확인하는 단계 :: ', scene['scene'], round(similarity, 3), flush=True)
    track.rewind()
    body = np.frombuffer(track.readframes(timing['body_frames'] * samples_per_frame), dtype='<i2')

report = {
    'scenes': scenes,
    'minimum_similarity': min(row['similarity'] for row in scenes),
    'mean_similarity': round(sum(row['similarity'] for row in scenes) / len(scenes), 4),
}
if episode08 and version == '03':
    cues = json.loads((cache / f'speech_sentences_{version}.json').read_text(encoding='utf-8'))
    gaps = []
    for before, after in zip(cues, cues[1:]):
        start, end = round(before['end'] * rate), round(after['start'] * rate)
        assert end - start >= 6240
        middle = body[start + 960:end - 960]
        assert np.max(np.abs(middle.astype(np.int32))) <= 4
        gaps.append((end - start) / rate)
    report.update(sentence_joins=len(gaps), minimum_join_seconds=round(min(gaps), 3),
                  maximum_join_seconds=round(max(gaps), 3))

window = rate // 10
review_end = round(timing['scenes'][-1]['speech_end']*rate) if 'closing_picture_seconds' in project else len(body)
frames = body[:review_end // window * window].reshape(-1, window).astype(np.float32) / 32768
powers = np.sqrt(np.mean(frames**2, axis=1))
quiet = longest = 0
for power in powers:
    quiet = quiet + 1 if power < .004 else 0
    longest = max(quiet, longest)
report['longest_quiet_seconds'] = round(longest / 10, 2)
filename = f'asr_review_{version}.json' if episode08 else f'speech_review_{version}.json'
(cache / filename).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('나레이션 발화 공백을 확인하는 단계 :: ', report['longest_quiet_seconds'], flush=True)
