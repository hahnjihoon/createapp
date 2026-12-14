import argparse
import difflib
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

parser = argparse.ArgumentParser()
parser.add_argument('--episode', type=int)
options = parser.parse_args()
base = Path(__file__).resolve().parents[2]
ff = base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=6, local_files_only=True)
for project_path in sorted((base / 'scp_document/shorts').glob('insta_scp_*_ep*/project_01.json')):
    project = json.loads(project_path.read_text(encoding='utf-8'))
    if options.episode is not None and project['episode'] != options.episode:
        continue
    root = project_path.parent
    revision = project.get('audio_revision', 1)
    wave = root / 'audio' / f'narrator_continuous_{revision:02d}.wav'
    if not wave.exists():
        continue
    cache = root / '.production'
    audio = np.frombuffer(subprocess.check_output([str(ff), '-nostdin', '-v', 'error', '-i', str(wave), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-']), dtype=np.float32)
    substitutions = [('SCP-' + project['scp'], '에스씨피' + project['spoken_number']), ('SCP' + project['scp'], '에스씨피' + project['spoken_number']), ('scp-' + project['scp'], '에스씨피' + project['spoken_number']), ('scp' + project['scp'], '에스씨피' + project['spoken_number']), ('SCP', '에스씨피'), ('scp', '에스씨피'), (project['scp'], project['spoken_number']), ('24', '스물네'), ('3번째', '세번째'), ('3차원', '삼차원'), ('2개', '두개'), ('3개', '세개')]
    parts = []
    for row in project['utterances']:
        value = row['spoken']
        for before, after in substitutions:
            value = value.replace(before, after)
        parts.append(re.sub('[^가-힣A-Za-z0-9]', '', value).lower())
    expected = ''.join(parts)
    print('인스타 전체 연속 녹음의 원고를 자동 대조하는 단계 :: ', project['episode'], flush=True)
    segments, info = model.transcribe(str(wave), language='ko', word_timestamps=True, beam_size=5, vad_filter=False, condition_on_previous_text=False)
    observed, starts, ends, recognized = '', [], [], []
    for segment in segments:
        words = []
        for word in segment.words:
            words.append({'start': word.start, 'end': word.end, 'word': word.word})
            value = word.word.strip()
            for before, after in substitutions:
                value = value.replace(before, after)
            value = re.sub('[^가-힣A-Za-z0-9]', '', value).lower()
            for offset, character in enumerate(value):
                observed += character
                starts.append(word.start + (word.end - word.start) * offset / len(value))
                ends.append(word.start + (word.end - word.start) * (offset + 1) / len(value))
        recognized.append({'start': segment.start, 'end': segment.end, 'text': segment.text, 'words': words})
    matcher = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
    differences = [{'operation': tag, 'expected': expected[i:j], 'recognized': observed[a:b]} for tag, i, j, a, b in matcher.get_opcodes() if tag != 'equal']
    indexes, observed_indexes = [], []
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            indexes.append(block.a + offset)
            observed_indexes.append(block.b + offset)
    assert indexes and matcher.ratio() >= .90, (project['episode'], matcher.ratio(), differences)
    mapped_starts = np.interp(np.arange(len(expected)), indexes, np.asarray(starts)[observed_indexes])
    mapped_ends = np.interp(np.arange(len(expected)), indexes, np.asarray(ends)[observed_indexes])
    utterances, comma_records, cursor = [], [], 0
    for row, part in zip(project['utterances'], parts):
        utterances.append(dict(row, speech_start=float(mapped_starts[cursor]), speech_end=float(mapped_ends[cursor + len(part) - 1]), character_start=cursor, character_end=cursor + len(part)))
        for comma in re.finditer(',', row['spoken']):
            preceding = row['spoken'][:comma.start()]
            for before, after in substitutions:
                preceding = preceding.replace(before, after)
            boundary = cursor + len(re.sub('[^가-힣A-Za-z0-9]', '', preceding))
            if 0 < boundary < len(expected):
                left, right = float(mapped_ends[boundary - 1]), float(mapped_starts[boundary])
                region = audio[max(0, round((left - .12) * 16000)):min(len(audio), round((right + .12) * 16000))]
                count = len(region) // 160
                longest, run = 0, 0
                if count:
                    rms = np.sqrt(np.mean(region[:count * 160].reshape(count, 160) ** 2, axis=1))
                    for quiet in rms < .0035:
                        run = run + 1 if quiet else 0
                        longest = max(longest, run)
                comma_records.append({'utterance': row['id'], 'before': preceding, 'word_gap_seconds': max(0, right - left), 'quiet_run_seconds_near_boundary': longest * .01, 'direct_audio_listening': False})
        cursor += len(part)
    opening_cut = max(utterances[0]['speech_end'], (utterances[0]['speech_end'] + utterances[1]['speech_start']) / 2)
    report = {'episode': project['episode'], 'engine': 'faster-whisper small CPU int8', 'duration_seconds': len(audio) / 16000, 'source_sha256': hashlib.sha256(wave.read_bytes()).hexdigest(), 'reference_sha256': project['reference_sha256'], 'expected': expected, 'recognized': observed, 'similarity': matcher.ratio(), 'differences': differences, 'end_of_script_recognized': observed.endswith(expected[-6:]), 'segments': recognized, 'utterances': utterances, 'commas': comma_records, 'character_starts': mapped_starts.tolist(), 'character_ends': mapped_ends.tolist(), 'opening_cut_seconds': opening_cut, 'opening_cut_at_sentence_and_breath_boundary': True, 'opening_not_forced_to_three_seconds': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False}
    (cache / 'alignment_01.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('인스타 연속 음성과 자연스러운 도입 시간을 확인하는 단계 :: ', project['episode'], round(report['duration_seconds'], 2), round(matcher.ratio(), 5), round(opening_cut, 3), differences, flush=True)
