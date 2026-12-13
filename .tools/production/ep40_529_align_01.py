import argparse
import difflib
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['profiles', 'align'])
parser.add_argument('--role', choices=['narrator', 'agent', 'researcher'])
parser.add_argument('--asr-model', choices=['small', 'turbo'], default='small')
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_529_ep40'
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
model = WhisperModel(str(base / '.tools/whisper_models' / args.asr_model), device='cpu', compute_type='int8', cpu_threads=2)
records = {}
for role, voice in project['voices'].items():
    if args.role and role != args.role:
        continue
    path = root / (voice['reference_audio'] if args.stage == 'profiles' else voice.get('continuous_audio', f'audio/{role}_continuous_01.wav'))
    output = root / f'.production/{role}_{args.stage}_asr_{args.asr_model}_01.json'
    if output.exists():
        result = json.loads(output.read_text(encoding='utf-8'))
    else:
        segments, info = model.transcribe(str(path), language='ko', word_timestamps=True, beam_size=5, vad_filter=False, condition_on_previous_text=False)
        result = {'role': role, 'engine': f'faster-whisper {args.asr_model} int8 CPU', 'direct_audio_listening': False, 'segments': []}
        for segment in segments:
            result['segments'].append({'start': segment.start, 'end': segment.end, 'text': segment.text, 'words': [{'start': word.start, 'end': word.end, 'word': word.word} for word in segment.words]})
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 음성을 자동 인식하는 단계 :: ', role, ''.join(row['text'] for row in result['segments']), flush=True)
    records[role] = result

if args.stage == 'align' and not args.role:
    aligned = {}
    reviews = []
    for role, result in records.items():
        audio, rate = sf.read(root / project['voices'][role].get('continuous_audio', f'audio/{role}_continuous_01.wav'))
        rows = [row for row in project['utterances'] if row['voice'] == role]
        expected_parts = []
        for row in rows:
            value = re.sub('[^가-힣A-Za-z0-9]', '', row['spoken']).lower()
            expected_parts.append(value)
        expected = ''.join(expected_parts)
        observed = ''
        starts = []
        ends = []
        for segment in result['segments']:
            for word in segment['words']:
                value = word['word'].replace('SCP-529', '에스씨피오이구').replace('SCP529', '에스씨피오이구').replace('SCP', '에스씨피').replace('529', '오이구')
                value = re.sub('[^가-힣A-Za-z0-9]', '', value).lower()
                for offset, char in enumerate(value):
                    observed += char
                    starts.append(word['start'] + (word['end'] - word['start']) * offset / len(value))
                    ends.append(word['start'] + (word['end'] - word['start']) * (offset + 1) / len(value))
        matcher = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
        ratio = matcher.ratio()
        indexes = []
        source_indexes = []
        for block in matcher.get_matching_blocks():
            for offset in range(block.size):
                indexes.append(block.a + offset)
                source_indexes.append(block.b + offset)
        assert len(indexes) > len(expected) * .75, (role, ratio, expected, observed)
        mapped_starts = np.interp(np.arange(len(expected)), indexes, np.asarray(starts)[source_indexes])
        mapped_ends = np.interp(np.arange(len(expected)), indexes, np.asarray(ends)[source_indexes])
        length = len(audio) / rate
        cursor = 0
        role_rows = []
        for row, part in zip(rows, expected_parts):
            role_rows.append(dict(row, char_start=cursor, char_end=cursor + len(part), speech_start=float(mapped_starts[cursor]), speech_end=float(mapped_ends[cursor + len(part) - 1])))
            cursor += len(part)
        active = np.flatnonzero(np.abs(audio) > .002)
        assert len(active)
        first = max(0, active[0] / rate - .10)
        last = min(length, active[-1] / rate + .18)
        boundaries = [first]
        for left, right in zip(role_rows, role_rows[1:]):
            lo = max(boundaries[-1], left['speech_end'] - .02)
            hi = min(length, right['speech_start'] + .02)
            if hi <= lo:
                boundary = (left['speech_end'] + right['speech_start']) / 2
            else:
                width = max(1, round(.02 * rate))
                samples = audio[round(lo * rate):round(hi * rate)]
                levels = np.convolve(samples.astype(np.float64) ** 2, np.ones(width) / width, mode='same')
                quiet = np.flatnonzero(levels < .000004)
                midpoint = (lo + hi) / 2
                boundary = lo + (int(quiet[np.argmin(np.abs(lo + quiet / rate - midpoint))]) / rate if len(quiet) else float(np.argmin(levels)) / rate)
            boundaries.append(boundary)
        boundaries.append(last)
        for index, row in enumerate(role_rows):
            row['source_start'] = boundaries[index]
            row['source_end'] = boundaries[index + 1]
            row['caption_spans'] = []
            offset = row['char_start']
            for chunk in row['caption_chunks']:
                value = chunk.replace('SCP529', '에스씨피오이구')
                value = re.sub('[^가-힣A-Za-z0-9]', '', value).lower()
                assert expected[offset:offset + len(value)] == value, (row['id'], value, expected[offset:offset + len(value)])
                row['caption_spans'].append({'text': chunk, 'source_start': max(row['source_start'], float(mapped_starts[offset]) - .03), 'source_end': min(row['source_end'], float(mapped_ends[offset + len(value) - 1]) + .08)})
                offset += len(value)
            assert offset == row['char_end'], row['id']
            aligned[row['id']] = row
        reviews.append({'role': role, 'source_seconds': length, 'text_similarity': ratio, 'expected': expected, 'recognized': observed, 'source_boundaries': boundaries, 'direct_audio_listening': False})
    output = {'utterances': [aligned[row['id']] for row in project['utterances']], 'reviews': reviews, 'alignment_method': 'Whisper word timestamps plus source character matching; source cuts placed in inter-utterance energy minima', 'post_synthesis_speed_change': False, 'direct_audio_listening': False}
    (root / '.production/aligned_01.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 실제 발화 시각을 정렬하는 단계 :: ', len(aligned), reviews, flush=True)
