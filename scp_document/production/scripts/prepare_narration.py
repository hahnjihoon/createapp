import argparse
import difflib
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('--output-dir', type=Path, required=True)
parser.add_argument('--ffmpeg', type=Path, required=True)
options = parser.parse_args()
ROOT = options.output_dir.resolve()
CACHE = ROOT
FFMPEG = options.ffmpeg.resolve()
assert (CACHE / 'synthesis_complete.json').exists()
units = json.loads((CACHE / 'accepted_units.json').read_text(encoding='utf-8'))
request = json.loads((ROOT / 'synthesis_request.json').read_text(encoding='utf-8'))
source_scenes = request['scenes']
unit_audio, unit_edges = [], []
for unit in units:
    decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', unit['raw_wave'], '-f', 'f32le', '-ar', '24000', '-ac', '1', 'pipe:1'], capture_output=True, check=True)
    samples = np.frombuffer(decoded.stdout, dtype='<f4').copy()
    assert len(samples) == unit['raw_samples']
    ending_review = json.loads((ROOT / f"unit_{unit['unit']:03}.review.json").read_text(encoding='utf-8'))
    assert 'complete_target_cut_sample' in ending_review
    cut = ending_review['complete_target_cut_sample']
    assert cut / 24000 >= ending_review['speech_last'] + .02
    assert cut / 24000 < ending_review['context_first_seconds']
    context = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', unit['generation_raw_wave'], '-f', 'f32le', '-ar', '24000', '-ac', '1', 'pipe:1'], capture_output=True, check=True)
    original = np.frombuffer(context.stdout, dtype='<f4')
    assert np.array_equal(samples[:cut], original[:cut]), unit['unit']
    assert np.max(np.abs(samples[cut:])) == 0
    frame = 120
    energy = np.sqrt(np.mean(samples[:len(samples) // frame * frame].reshape(-1, frame).astype(np.float64) ** 2, axis=1))
    active = np.where(energy > 10 ** (-50 / 20))[0]
    assert len(active)
    unit_audio.append(samples)
    unit_edges.append({'leading_quiet': active[0] * .005, 'trailing_quiet': len(samples) / 24000 - (active[-1] + 1) * .005})
cursor, parts, sentences, unit_positions, pause_records = 0, [], [], [], []
scene_pause_seconds = {scene['scene']: float(scene.get('pause_before', .65)) for scene in source_scenes}
dramatic_pauses = {(scene['scene'], int(index)): float(seconds) for scene in source_scenes for index, seconds in scene.get('sentence_pauses', {}).items()}
seen_sentences, internal_pause_records = {}, []
for unit_index, unit in enumerate(units):
    metadata = ROOT / f"unit_{unit['unit']:03}.review.json"
    review = json.loads(metadata.read_text(encoding='utf-8'))
    assert review['passed'] and review['ending_complete_automatic']
    raw = Path(unit['raw_wave'])
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == unit['raw_sha256']
    samples = unit_audio[unit_index]
    assert len(samples) == unit['raw_samples']
    expected, observed, starts, ends = '', '', [], []
    for sentence in unit['sentences']:
        expected += re.sub('[^가-힣a-z0-9]', '', sentence.lower())
    for segment in review['segments']:
        for word in segment['words']:
            text = word['text'].lower()
            for before, after in unit['normalization_replacements']:
                text = text.replace(before, after)
            text = re.sub('[^가-힣a-z0-9]', '', text)
            for index, letter in enumerate(text):
                observed += letter
                starts.append(word['start'] + (word['end'] - word['start']) * index / len(text))
                ends.append(word['start'] + (word['end'] - word['start']) * (index + 1) / len(text))
    comparison = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
    a_indices, b_indices = [], []
    for block in comparison.get_matching_blocks():
        a_indices.extend(range(block.a, block.a + block.size))
        b_indices.extend(range(block.b, block.b + block.size))
    mapped_starts = np.interp(np.arange(len(expected)), a_indices, np.asarray(starts)[b_indices])
    mapped_ends = np.interp(np.arange(len(expected)), a_indices, np.asarray(ends)[b_indices])
    local_cursor, insertions = 0, []
    previous_count = seen_sentences.get(unit['scene'], 0)
    for local_index, sentence in enumerate(unit['sentences']):
        local_cursor += len(re.sub('[^가-힣a-z0-9]', '', sentence.lower()))
        sentence_number = previous_count + local_index + 1
        wanted = dramatic_pauses.get((unit['scene'], sentence_number))
        if wanted and local_index + 1 < len(unit['sentences']):
            first = max(0, math.ceil((float(mapped_ends[local_cursor - 1]) + .02) / .005))
            last = min(len(samples) // 120, math.floor((float(mapped_starts[local_cursor]) - .02) / .005))
            if last - first >= 6:
                energy = np.sqrt(np.mean(samples[first * 120:last * 120].reshape(-1, 120).astype(np.float64) ** 2, axis=1))
                quiet = np.pad((energy < 10 ** (-48 / 20)).astype(np.int8), (1, 1))
                edges = np.diff(quiet)
                spans = [(a + first, b + first) for a, b in zip(np.where(edges == 1)[0], np.where(edges == -1)[0]) if b - a >= 6]
                if spans:
                    a, b = max(spans, key=lambda v: v[1] - v[0])
                    extra = max(0, round((wanted - (b - a) * .005) * 24000))
                    if extra:
                        cut = round((a + b) / 2) * 120
                        insertions.append((cut, extra))
                        internal_pause_records.append({'scene': unit['scene'], 'after_sentence': sentence_number, 'unit': unit['unit'], 'source_cut_sample': cut, 'added_quiet_seconds': extra / 24000, 'speech_samples_removed': 0, 'inserted_inside_verified_sentence_pause': True})
    for cut, extra in sorted(insertions, reverse=True):
        mapped_starts += (mapped_starts >= cut / 24000) * (extra / 24000)
        mapped_ends += (mapped_ends >= cut / 24000) * (extra / 24000)
        samples = np.concatenate([samples[:cut], np.zeros(extra, dtype=np.float32), samples[cut:]])
    seen_sentences[unit['scene']] = previous_count + len(unit['sentences'])
    at = 0
    for sentence_index, sentence in enumerate(unit['sentences']):
        count = len(re.sub('[^가-힣a-z0-9]', '', sentence.lower()))
        sentences.append({'scene': unit['scene'], 'text': unit['display_sentences'][sentence_index], 'start': float(mapped_starts[at]) + cursor / 24000, 'end': float(mapped_ends[at + count - 1]) + cursor / 24000, 'character_starts': (mapped_starts[at:at + count] + cursor / 24000).tolist(), 'character_ends': (mapped_ends[at:at + count] + cursor / 24000).tolist()})
        at += count
    unit_positions.append({'unit': unit['unit'], 'scene': unit['scene'], 'first_sample': cursor, 'last_sample': cursor + len(samples), 'source_samples': len(unit_audio[unit_index]), 'added_internal_pause_samples': len(samples) - len(unit_audio[unit_index]), 'source_sha256': unit['raw_sha256'], 'all_source_samples_preserved': True, 'fade_out': False, 'crossfade': False})
    parts.append(samples)
    cursor += len(samples)
    if unit_index + 1 < len(units):
        next_unit = units[unit_index + 1]
        desired = .45 if next_unit['scene'] == unit['scene'] else scene_pause_seconds[next_unit['scene']]
        desired = max(desired, dramatic_pauses.get((unit['scene'], seen_sentences[unit['scene']]), 0))
        existing = unit_edges[unit_index]['trailing_quiet'] + unit_edges[unit_index + 1]['leading_quiet']
        extra = max(0, round((desired - existing) * 24000))
        if extra:
            parts.append(np.zeros(extra, dtype=np.float32))
            cursor += extra
        pause_records.append({'after_unit': unit['unit'], 'scene_transition': next_unit['scene'] != unit['scene'], 'existing_quiet_seconds': existing, 'added_quiet_seconds': extra / 24000, 'resulting_quiet_seconds': existing + extra / 24000, 'speech_samples_removed': 0})
for scene in source_scenes:
    spoken = [s['text'] for s in sentences if s['scene'] == scene['scene']]
    assert spoken == scene['sentences'], (scene['scene'], spoken)
combined = np.concatenate(parts)
raw = ROOT / 'narration_raw.wav'
if not raw.exists():
    subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', 'pipe:0', '-c:a', 'pcm_f32le', str(raw)], input=combined.astype('<f4').tobytes(), check=True)
prepared = ROOT / 'narration_prepared.wav'
stereo = 'pan=stereo|c0=c0|c1=c0'
analysis = subprocess.run([str(FFMPEG), '-nostdin', '-hide_banner', '-i', str(raw), '-af', stereo + ',loudnorm=I=-17:TP=-2:LRA=9:print_format=json', '-f', 'null', 'NUL'], capture_output=True, text=True, encoding='utf-8', check=True)
measurement = json.loads(analysis.stderr[analysis.stderr.rfind('{'):analysis.stderr.rfind('}') + 1])
normalization = stereo + f',loudnorm=I=-17:TP=-2:LRA=9:measured_I={measurement["input_i"]}:measured_TP={measurement["input_tp"]}:measured_LRA={measurement["input_lra"]}:measured_thresh={measurement["input_thresh"]}:offset={measurement["target_offset"]}:linear=true'
if not prepared.exists():
    subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-i', str(raw), '-af', normalization, '-ar', '24000', '-ac', '2', '-c:a', 'pcm_s24le', str(prepared)], check=True)
decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', str(prepared), '-f', 'f32le', '-ar', '24000', '-ac', '2', 'pipe:1'], capture_output=True, check=True)
prepared_samples = len(decoded.stdout) // 8
assert abs(prepared_samples - len(combined)) <= 1
offset = 2.0 - sentences[0]['start']
assert offset >= 0
for sentence in sentences:
    sentence['start'] += offset
    sentence['end'] += offset
    sentence['character_starts'] = [value + offset for value in sentence['character_starts']]
    sentence['character_ends'] = [value + offset for value in sentence['character_ends']]
mp3 = ROOT / 'narration.mp3'
if not mp3.exists():
    subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-i', str(prepared), '-c:a', 'libmp3lame', '-b:a', '128k', str(mp3)], check=True)
generation = {'method': 'generate_voice_clone', 'model': request['profile']['model'], 'model_revision': request['profile']['model_revision'], 'seed': request['seed'], 'reference_audio': str(Path(__file__).resolve().parents[1] / 'voice/reference.wav'), 'clone_prompt_sha256': request['clone_prompt_sha256'], 'tempo_factor': 1.0, 'pitch_changed': False, 'narration_fade_out': False, 'narration_crossfade': False, 'source_samples_preserved': True, 'unit_positions': unit_positions, 'boundary_pauses': pause_records, 'internal_sentence_pauses': internal_pause_records, 'source_duration_seconds': len(combined) / 24000, 'prepared_duration_seconds': prepared_samples / 24000, 'normalization': normalization, 'normalization_measurement': measurement, 'direct_audio_listening': False}
(ROOT / 'generation.json').write_text(json.dumps(generation, ensure_ascii=False, indent=2), encoding='utf-8')
(ROOT / 'timing.json').write_text(json.dumps({'narration_onset_seconds': 2.0, 'audio_timeline_offset_seconds': offset, 'complete_voice_end_seconds': offset + len(combined) / 24000, 'sentences': sentences}, ensure_ascii=False, indent=2), encoding='utf-8')
print('말끝과 호흡을 보존한 나레이션과 발화 시각을 저장하는 단계 :: ', mp3, len(combined) / 24000, flush=True)
