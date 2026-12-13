import argparse
import hashlib
import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

parser = argparse.ArgumentParser()
parser.add_argument('--role')
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_7179_ep39'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=6, local_files_only=True)
for role, config in p['voices'].items():
    if args.role and args.role != role:
        continue
    audio = root / config['continuous_audio']
    audio = audio.with_suffix('.wav')
    rows = [u for u in p['utterances'] if u['voice'] == role]
    source = subprocess.run([ff, '-v', 'error', '-i', str(audio), '-f', 'f32le', '-ac', '1', '-ar', '16000', 'pipe:1'], check=True, capture_output=True)
    a = np.frombuffer(source.stdout, dtype='<f4').copy()
    asr_cache = root / f'.production/revision_01/speech_{role}_asr_01.json'
    source_hash = hashlib.sha256(audio.read_bytes()).hexdigest()
    saved = json.loads(asr_cache.read_text(encoding='utf-8')) if asr_cache.exists() else {}
    if saved.get('source_sha256') == source_hash:
        transcript = saved['recognized']
        words = saved['words']
    else:
        segments, info = model.transcribe(a, language='ko', beam_size=5, temperature=0, condition_on_previous_text=False, word_timestamps=True, vad_filter=False)
        segments = list(segments)
        transcript = ' '.join(s.text.strip() for s in segments)
        words = [{'word': w.word, 'start': w.start, 'end': w.end, 'probability': w.probability} for s in segments for w in s.words]
        asr_cache.write_text(json.dumps({'source_sha256': source_hash, 'recognized': transcript, 'words': words}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    recognized = ''
    rec_times = []
    for word in words:
        clean = word['word'].replace('SCP', '에스씨피').replace('scp', '에스씨피')
        for token, value in (('7179', '칠일칠구'), ('300억', '삼백억'), ('34', '서른네'), ('100', '백'), ('3', '삼'), ('6', '육'), ('1', '일')):
            clean = clean.replace(token, value)
        clean = re.sub('[^가-힣A-Za-z0-9]', '', clean).lower()
        for i, char in enumerate(clean):
            recognized += char
            rec_times.append([word['start'] + (word['end'] - word['start']) * i / len(clean), word['start'] + (word['end'] - word['start']) * (i + 1) / len(clean)])
    expected = ''
    offsets = []
    for row in rows:
        clean = re.sub('[^가-힣A-Za-z0-9]', '', row['spoken']).lower()
        offsets.append((len(expected), len(expected) + len(clean)))
        expected += clean
    matcher = SequenceMatcher(None, expected, recognized, autojunk=False)
    ratio = matcher.ratio()
    print('원음 전체 인식 결과를 확인하는 단계 :: ', role, round(ratio, 4), transcript, flush=True)
    known = {}
    for block in matcher.get_matching_blocks():
        for j in range(block.size):
            known[block.a + j] = block.b + j
    assert ratio > .85, (role, ratio, transcript)
    indexes = np.array(sorted(known), dtype=np.float64)
    starts = np.array([rec_times[known[int(i)]][0] for i in indexes], dtype=np.float64)
    ends = np.array([rec_times[known[int(i)]][1] for i in indexes], dtype=np.float64)
    char_starts = np.interp(np.arange(len(expected)), indexes, starts)
    char_ends = np.interp(np.arange(len(expected)), indexes, ends)
    frame = 160
    padded = np.pad(a, (0, (-len(a)) % frame))
    rms = np.sqrt(np.mean(padded.reshape(-1, frame) ** 2, axis=1))
    quiet = rms < .0035
    edges = np.diff(np.r_[False, quiet, False].astype(np.int8))
    quiet_ranges = [(int(left) / 100, int(right) / 100) for left, right in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)) if right - left >= 4]
    boundaries = [0.0]
    boundary_records = []
    for index in range(len(rows) - 1):
        _, left_end = offsets[index]
        right_start, _ = offsets[index + 1]
        last = float(char_ends[left_end - 1])
        following = float(char_starts[right_start])
        target = (last + following) / 2
        candidates = []
        for lo, hi in quiet_ranges:
            position = max(lo + .02, min(hi - .02, target))
            if last - .20 <= position <= following + .35 and position > boundaries[-1] + .5:
                candidates.append((abs(position - target), position, lo, hi))
        if not candidates and rows[index + 1]['id'] == rows[index]['id'] + 1:
            boundary = target
            lo = hi = boundary
            boundary_type = 'virtual cue only; adjacent narration remains sample-continuous without an audio edit'
        else:
            assert candidates, ('문장 사이 안전한 무음 경계가 없습니다', role, rows[index]['id'], last, following, [(lo, hi) for lo, hi in quiet_ranges if last - 1 < lo < following + 1])
            _, boundary, lo, hi = min(candidates)
            boundary_type = 'natural quiet interval'
        boundaries.append(boundary)
        boundary_records.append({'after_id': rows[index]['id'], 'boundary': boundary, 'quiet_start': lo, 'quiet_end': hi, 'quiet_seconds': hi - lo, 'boundary_type': boundary_type})
    boundaries.append(len(a) / 16000)
    utterances = []
    for index, row in enumerate(rows):
        lo, hi = offsets[index]
        timings = [[float(char_starts[j]), float(char_ends[j])] for j in range(lo, hi)]
        matched = sum(j in known for j in range(lo, hi)) / (hi - lo)
        utterances.append(dict(row, source_start=boundaries[index], source_end=boundaries[index + 1], character_times=timings, character_match_fraction=matched))
        print('연속 원음의 발화 경계를 확인하는 단계 :: ', role, row['id'], round(boundaries[index], 3), round(boundaries[index + 1], 3), round(matched, 3), flush=True)
    commas = []
    for index, row in enumerate(rows):
        begin, _ = offsets[index]
        clean_count = 0
        for ch in row['spoken']:
            if re.fullmatch('[가-힣A-Za-z0-9]', ch):
                clean_count += 1
            if ch == ',' and clean_count and begin + clean_count < len(expected):
                point = float(char_ends[begin + clean_count - 1])
                nearby = [(lo, hi) for lo, hi in quiet_ranges if lo - .30 <= point <= hi + .20]
                commas.append({'id': row['id'], 'source_second': point, 'nearby_low_energy_intervals': nearby, 'automatic_pause_candidate': bool(nearby)})
    report = {'role': role, 'engine': 'faster-whisper small CPU int8', 'direct_audio_listening': False, 'expected': expected, 'recognized': transcript, 'similarity': ratio, 'duration': len(a) / 16000, 'words': words, 'utterances': utterances, 'boundary_records': boundary_records, 'commas': commas, 'silence_threshold_rms': .0035, 'audio_speed': 1.0, 'continuous_synthesis': True}
    (root / f'.production/revision_01/speech_{role}_01.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    assert min(row['character_match_fraction'] for row in utterances) > .80, ('발화 일부가 원고와 맞지 않아 확인이 필요합니다', [(row['id'], row['character_match_fraction']) for row in utterances])
    print('전체 화자 원음과 원고를 대조하는 단계 :: ', role, round(ratio, 4), transcript, flush=True)
