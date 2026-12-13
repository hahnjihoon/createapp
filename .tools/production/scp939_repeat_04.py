import copy
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_939_ep38'
old = root / '.production/revision_03'
cache = root / '.production/revision_04'
cache.mkdir(parents=True, exist_ok=True)
(root / 'clips/revision_04').mkdir(parents=True, exist_ok=True)
p = json.loads((root / 'project_03.json').read_text(encoding='utf-8'))
shutil.copy2(root / 'exports/00_LATEST.html', root / 'exports/00_VERSION_03.html')
p['revision'] = 4
p['revision_request'] = '첫 구조 요청의 Qwen3 원음 한 개를 그대로 반복합니다. 다쳤다는 대사도 첫 녹음을 재사용하고 마지막 문 좀 열어 주세요는 첫 구조 요청의 해당 문장만 사용합니다.'
p['dialogue_repeat_policy'] = {'12': 1, '14': 4, '23': '첫 발화 1의 첫 문장'}
p['engine'] = '기존 Qwen3-TTS Base 나레이션과 VoiceDesign 대사 원음을 보존하며 첫 대사 구간만 반복 배치'
p['exports']['video'] = 'ep38_scp939_04.mp4'
p['timing_file'] = '.production/revision_04/timeline_01.json'
for shot in p['shots']:
    shot['clip'] = f"clips/revision_04/shot_{shot['id']:02d}_04.mp4"
for filename in ('source_script', 'narration_script'):
    shutil.copy2(root / f'{filename}_03.txt', root / f'{filename}_04.txt')
p['source_script_file'] = 'source_script_04.txt'
p['source_sha256'] = hashlib.sha256((root / 'source_script_04.txt').read_bytes()).hexdigest()
provenance = []
for role, voice in p['voices'].items():
    raw = (root / voice['continuous_audio']).with_suffix('.wav')
    metadata_path = raw.with_suffix('.json')
    metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
    run_raw = Path(metadata['raw_wave'])
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    assert digest == hashlib.sha256(run_raw.read_bytes()).hexdigest(), role
    assert metadata['model'].startswith('Qwen/Qwen3-TTS-12Hz-1.7B-'), role
    assert metadata['post_synthesis_speed_change'] is False
    provenance.append({'role': role, 'model': metadata['model'], 'source': raw.relative_to(root).as_posix(), 'generation_record': metadata_path.relative_to(root).as_posix(), 'wav_sha256': digest, 'matches_qwen_run_raw_wav': True, 'new_synthesis': False})
    shutil.copy2(old / f'{role}_full_48k_01.npy', cache / f'{role}_full_48k_01.npy')
    shutil.copy2(old / f'speech_{role}_01.json', cache / f'speech_{role}_01.json')
report = json.loads((old / 'speech_victim_01.json').read_text(encoding='utf-8'))
original = {row['id']: row for row in report['utterances']}
samples = np.load(cache / 'victim_full_48k_01.npy')
first = original[1]
first_sentence_end = first['character_times'][6][1]
second_sentence_start = first['character_times'][7][0]
candidate_start = round((first_sentence_end + .12) * 48000)
candidate_end = round((second_sentence_start - .12) * 48000)
assert candidate_end > candidate_start
windows = []
for begin in range(candidate_start, candidate_end - 480, 240):
    rms = float(np.sqrt(np.mean(samples[begin:begin + 480] ** 2)))
    windows.append((rms, begin + 240))
minimum = min(value[0] for value in windows)
quiet = [value for value in windows if value[0] <= max(minimum * 1.4, .00015)]
midpoint = (candidate_start + candidate_end) // 2
cut_sample = min(quiet, key=lambda value: abs(value[1] - midpoint))[1]
cut_second = cut_sample / 48000
assert first_sentence_end < cut_second < second_sentence_start
rows = []
for row in report['utterances']:
    identity = copy.deepcopy(row)
    source_id = {12: 1, 14: 4, 23: 1}.get(row['id'], row['id'])
    source = original[source_id]
    identity['source_start'] = source['source_start']
    identity['source_end'] = cut_second if row['id'] == 23 else source['source_end']
    identity['character_times'] = copy.deepcopy(source['character_times'][:7] if row['id'] == 23 else source['character_times'])
    identity['reused_first_utterance_id'] = source_id
    rows.append(identity)
report['utterances'] = rows
report['repeat_edit'] = '첫 발화의 원본 샘플을 재사용하며 새 TTS 합성이나 속도 피치 변경을 하지 않습니다'
report['first_sentence_cut'] = {'second': cut_second, 'sample': cut_sample, 'preceding_speech_end': first_sentence_end, 'following_speech_start': second_sentence_start, 'method': '문장 사이 저에너지 구간 안의 편집점'}
(cache / 'speech_victim_01.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
repeats = []
for row in rows:
    lo = round(row['source_start'] * 48000)
    hi = round(row['source_end'] * 48000)
    repeats.append({'utterance': row['id'], 'first_utterance': row['reused_first_utterance_id'], 'source_start_sample': lo, 'source_end_sample': hi, 'sample_sha256': hashlib.sha256(samples[lo:hi].tobytes()).hexdigest()})
assert repeats[0]['sample_sha256'] == repeats[2]['sample_sha256']
assert repeats[1]['sample_sha256'] == repeats[3]['sample_sha256']
(cache / 'qwen_source_and_repeat_01.json').write_text(json.dumps({'sources': provenance, 'repeated_cues': repeats, 'audio_speed_processing': 1.0, 'direct_audio_listening': False}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
(root / 'project_04.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('첫 Qwen3 녹음을 동일한 샘플로 반복 준비하는 단계 :: ', cut_second, len(repeats), flush=True)
