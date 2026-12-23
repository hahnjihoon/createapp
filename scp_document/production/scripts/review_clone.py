import argparse
import difflib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

parser = argparse.ArgumentParser()
parser.add_argument('metadata', type=Path)
options = parser.parse_args()
item = json.loads(options.metadata.read_text(encoding='utf-8'))
model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=4, local_files_only=True)
segments, _ = model.transcribe(item['raw_wave'], language='ko', word_timestamps=True, beam_size=5, condition_on_previous_text=False)
segments = [{'start': s.start, 'end': s.end, 'text': s.text, 'words': [{'text': w.word, 'start': w.start, 'end': w.end} for w in s.words]} for s in segments]
words = [w for s in segments for w in s['words']]
observed, ranges = '', []
for word in words:
    value = word['text']
    for before, after in item['normalization_replacements']:
        value = value.replace(before, after)
    value = re.sub('[^가-힣A-Za-z0-9]', '', value).lower()
    ranges.append((len(observed), len(observed) + len(value), word))
    observed += value
context_index = observed.rfind('다음기록') if item.get('trailing_context') else -1
if item.get('trailing_context') and context_index < 0:
    context_match = re.search(r'.{2}기록을확인하겠습니다$', observed)
    if context_match:
        context_index = context_match.start()
target_words = [w for first, last, w in ranges if context_index < 0 or last <= context_index]
context_words = [w for first, last, w in ranges if context_index >= 0 and first >= context_index]
if context_index >= 0:
    observed = observed[:context_index]
expected = item['text']
for before, after in item['normalization_replacements']:
    expected = expected.replace(before, after)
expected = re.sub('[^가-힣A-Za-z0-9]', '', expected).lower()
observed = re.sub('[^가-힣A-Za-z0-9]', '', observed).lower()
for before, after in [('되어', '돼'), ('2명', '두명'), ('1명', '한명'), ('14명', '열네명')]:
    expected = expected.replace(before, after)
    observed = observed.replace(before, after)
comparison = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
differences = [{'expected': expected[a:b], 'observed': observed[c:d]} for tag, a, b, c, d in comparison.get_opcodes() if tag != 'equal']
ending_complete = observed.endswith(expected[-3:])
passed = comparison.ratio() >= .92 and ending_complete and not any(len(d['expected']) > 6 or len(d['observed']) > 8 for d in differences)
passed = passed and not any((not d['observed'] and len(d['expected']) >= 3) or (not d['expected'] and len(d['observed']) >= 4) for d in differences)
report = {'passed': passed, 'similarity': comparison.ratio(), 'ending_complete_automatic': ending_complete, 'expected': expected, 'observed': observed, 'differences': differences, 'segments': segments, 'speech_first': target_words[0]['start'] if target_words else 0, 'speech_last': target_words[-1]['end'] if target_words else 0, 'normalization_replacements': item['normalization_replacements'], 'direct_audio_listening': False}
if item.get('trailing_context'):
    report['context_detected'] = context_index >= 0 and bool(context_words)
    report['passed'] = passed = passed and report['context_detected']
    if passed:
        ffmpeg = Path(item['ffmpeg'])
        decoded = subprocess.run([str(ffmpeg), '-nostdin', '-v', 'error', '-i', item['raw_wave'], '-f', 'f32le', '-ar', '24000', '-ac', '1', 'pipe:1'], capture_output=True, check=True)
        samples = np.frombuffer(decoded.stdout, dtype='<f4')
        frame = 120
        energy = np.sqrt(np.mean(samples[:len(samples) // frame * frame].reshape(-1, frame).astype(np.float64) ** 2, axis=1))
        first = max(0, int((report['speech_last'] - .10) / .005))
        last = min(len(energy), int((context_words[0]['start'] + .025) / .005))
        quiet = energy[first:last] < 10 ** (-48 / 20)
        padded = np.pad(quiet.astype(np.int8), (1, 1))
        edges = np.diff(padded)
        spans = [(a + first, b + first) for a, b in zip(np.where(edges == 1)[0], np.where(edges == -1)[0]) if b - a >= 5]
        report.update(context_first_seconds=context_words[0]['start'], post_sentence_quiet_spans_seconds=[[a * .005, b * .005] for a, b in spans])
        if not spans:
            report['passed'] = passed = False
        else:
            a, b = max(spans, key=lambda v: v[1] - v[0])
            cut = round((a + b) / 2) * frame
            if cut / 24000 >= report['speech_last'] + .02 and cut / 24000 < context_words[0]['start']:
                target = np.concatenate([samples[:cut], np.zeros(4320, dtype=np.float32)])
                subprocess.run([str(ffmpeg), '-nostdin', '-n', '-v', 'error', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', 'pipe:0', '-c:a', 'pcm_f32le', item['target_wave']], input=target.astype('<f4').tobytes(), check=True)
                report.update(complete_target_cut_sample=cut, added_quiet_tail_samples=4320, cut_inside_verified_post_sentence_silence=True, narration_fade_out=False, narration_crossfade=False)
                report['segments'] = [{**s, 'words': [w for w in s['words'] if w in target_words], 'text': ''.join(w['text'] for w in s['words'] if w in target_words)} for s in segments if any(w in target_words for w in s['words'])]
            else:
                report['passed'] = passed = False
                report['boundary_uncertain'] = True
options.metadata.with_suffix('.review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('문장 끝까지 원고와 대조하는 단계 :: ', options.metadata.name, comparison.ratio(), ending_complete, passed, differences, flush=True)
