import argparse
import difflib
import hashlib
import json
import math
import os
import re
import subprocess
import time
from pathlib import Path

os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
import numpy as np
import soundfile as sf

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['generate', 'finish', 'verify'])
parser.add_argument('--attempt', type=int, default=1)
parser.add_argument('--role', choices=['all', 'narrator', 'agent', 'researcher'], default='all')
parser.add_argument('--seed-shift', type=int, default=0)
parser.add_argument('--seed', type=int)
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_529_ep40'
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
work = root / f'.production/tts_test_{args.attempt:02d}'
work.mkdir(parents=True, exist_ok=True)
manifest_path = work / 'generation_01.json'
job = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {'attempt': args.attempt, 'roles': {}}
if args.attempt >= 2:
    for row in project['utterances']:
        if row['voice'] == 'narrator':
            row['spoken'] = row['spoken'].replace('할퀸 자국에는', '발톱이 낸 상처에는')
    job['spoken_edits'] = [{'original': '할퀸 자국에는 이상이 없었습니다.', 'test_spoken': '발톱이 낸 상처에는 이상이 없었습니다.', 'reason': '의미를 보존하며 자동 인식에서 반복적으로 달라지는 발음 표현을 정리했습니다. 원본 영상 대본은 수정하지 않았습니다.'}]
if args.attempt >= 3:
    for row in project['utterances']:
        if row['voice'] == 'narrator':
            row['spoken'] = row['spoken'].replace('새까만 단면에는', '검은 단면에는').replace('검은 면은 만지면', '이 부분은 만지면')
    job['spoken_edits'].append({'original': '새까만 단면에는 / 검은 면은 만지면', 'test_spoken': '검은 단면에는 / 이 부분은 만지면', 'reason': '검은색이라는 정보를 보존하고 반복적으로 다르게 인식되는 표현을 쉬운 말로 정리했습니다.'})
if args.attempt >= 4:
    for row in project['utterances']:
        if row['voice'] == 'agent':
            row['spoken'] = row['spoken'].replace('치즈 한 조각쯤은 괜찮겠죠?', '치즈 한 조각 정도는 괜찮겠죠?')
    job['spoken_edits'].append({'original': '치즈 한 조각쯤은 괜찮겠죠?', 'test_spoken': '치즈 한 조각 정도는 괜찮겠죠?', 'reason': '의미를 보존하며 두 인식기에서 다르게 인식된 표현을 쉬운 말로 정리했습니다.'})
prompts = {
    'narrator': '60세 한국인 남성의 중후하고 단단한 중저음입니다. 사실을 설명하는 다큐멘터리 나레이션을 자연스럽고 또렷하게 읽습니다. 일상적인 대화 속도로 매끄럽게 이어 읽고 자연스러운 억양을 유지합니다. 쉼표에서 짧게 쉬고 문장 끝 음절과 받침을 분명하게 마칩니다.',
    'agent': '30세 한국인 여성의 맑고 자연스러운 중음입니다. 연구원에게 궁금한 점을 정중하게 묻는 일상적인 대화입니다. 또렷한 발음과 자연스러운 의문문의 억양으로 읽습니다.',
    'researcher': '40세 한국인 남성의 안정적이고 자연스러운 중음입니다. 요원의 질문에 사실을 설명하며 정중하고 담담하게 대답합니다. 일상적인 대화 속도로 또렷하게 읽고 쉼표와 문장 사이에 짧게 쉽니다.',
}

if args.stage == 'generate':
    import torch
    from huggingface_hub import snapshot_download
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(6)
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    dtype = torch.bfloat16 if device != 'cpu' else torch.float32
    model_id = 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
    path = snapshot_download(model_id, cache_dir=str(base / '.tools/qwen3_models'), local_files_only=True, max_workers=1)
    print('EP40 테스트 음성 모델을 불러오는 단계 :: ', model_id, device, flush=True)
    model = Qwen3TTSModel.from_pretrained(path, device_map=device, dtype=dtype, attn_implementation='sdpa', local_files_only=True)
    for index, role in enumerate(['narrator', 'agent', 'researcher']):
        if args.role != 'all' and role != args.role:
            continue
        text = ' '.join(row['spoken'] for row in project['utterances'] if row['voice'] == role)
        seed = args.seed + index if args.seed is not None else 52940 + index + (args.attempt - 1) * 1000 + args.seed_shift * 100
        source = work / f'{role}_input_{seed}_01.txt'
        source.write_text(text + '\n', encoding='utf-8')
        target = work / f'{role}_{seed}_01.wav'
        if target.exists():
            raise FileExistsError(target)
        torch.manual_seed(seed)
        if device != 'cpu':
            torch.cuda.manual_seed_all(seed)
        started = time.perf_counter()
        print('EP40 전체 원고에 음색 지시를 직접 적용하는 단계 :: ', role, len(text), prompts[role], flush=True)
        with torch.inference_mode():
            waves, rate = model.generate_voice_design(text=text, language='Korean', instruct=prompts[role], non_streaming_mode=role != 'narrator', max_new_tokens=2048 if role == 'narrator' else 512)
        audio = np.asarray(waves[0], dtype=np.float32)
        assert audio.ndim == 1 and len(audio) > rate and np.isfinite(audio).all()
        sf.write(target, audio, rate, subtype='PCM_24')
        record = {'role': role, 'model': model_id, 'text': text, 'instruct': prompts[role], 'reference_audio': None, 'method': 'direct voice design over the entire speaker script', 'non_streaming_mode': role != 'narrator', 'seed': seed, 'raw_wave': str(target.relative_to(root)), 'sample_rate': rate, 'seconds': len(audio) / rate, 'elapsed_seconds': time.perf_counter() - started, 'device': device, 'dtype': str(dtype), 'post_synthesis_speed_change': False, 'direct_audio_listening': False}
        target.with_suffix('.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        job['roles'][role] = record
        manifest_path.write_text(json.dumps(job, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('EP40 테스트 연속 음성을 저장하는 단계 :: ', role, round(record['seconds'], 2), flush=True)

if args.stage == 'finish':
    import imageio_ffmpeg
    from faster_whisper import WhisperModel
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    asr = WhisperModel(str(base / '.tools/whisper_models/turbo'), device='cpu', compute_type='int8', cpu_threads=4)
    all_rows = {}
    source_audio = {}
    reviews = []
    for role in ['narrator', 'agent', 'researcher']:
        record = job['roles'][role]
        path = root / record['raw_wave']
        raw, rate = sf.read(path, dtype='float32')
        segments, info = asr.transcribe(str(path), language='ko', word_timestamps=True, beam_size=5, vad_filter=True, vad_parameters={'min_silence_duration_ms': 300, 'speech_pad_ms': 120}, condition_on_previous_text=True)
        observed = ''
        starts, ends = [], []
        asr_rows = []
        for segment in segments:
            asr_rows.append({'start': segment.start, 'end': segment.end, 'text': segment.text, 'words': [{'start': w.start, 'end': w.end, 'word': w.word} for w in segment.words]})
            for word in segment.words:
                value = word.word.replace('SCP-529', '에스씨피오이구').replace('SCP529', '에스씨피오이구').replace('SCP', '에스씨피').replace('529', '오이구')
                value = re.sub('[^가-힣A-Za-z0-9]', '', value).lower()
                for offset, char in enumerate(value):
                    observed += char
                    starts.append(word.start + (word.end - word.start) * offset / len(value))
                    ends.append(word.start + (word.end - word.start) * (offset + 1) / len(value))
        rows = [row for row in project['utterances'] if row['voice'] == role]
        parts = [re.sub('[^가-힣A-Za-z0-9]', '', row['spoken']).lower() for row in rows]
        expected = ''.join(parts)
        matcher = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
        differences = [{'operation': tag, 'expected': expected[i:j], 'recognized': observed[a:b]} for tag, i, j, a, b in matcher.get_opcodes() if tag != 'equal']
        passed = matcher.ratio() >= .985 and observed.endswith(expected[-6:]) and all(max(len(item['expected']), len(item['recognized'])) <= 3 for item in differences)
        review = {'role': role, 'expected': expected, 'recognized': observed, 'similarity': matcher.ratio(), 'differences': differences, 'automatic_text_check_passed': passed, 'direct_audio_listening': False, 'asr_segments': asr_rows}
        reviews.append(review)
        (work / f'{role}_review_01.json').write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('EP40 테스트 원고를 자동 대조하는 단계 :: ', role, review['similarity'], differences, flush=True)
        if not passed:
            (work / 'review_01.json').write_text(json.dumps({'passed': False, 'failed_role': role, 'reviews': reviews, 'direct_audio_listening': False}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            raise SystemExit(2)
        indexes, matches = [], []
        for block in matcher.get_matching_blocks():
            for offset in range(block.size):
                indexes.append(block.a + offset)
                matches.append(block.b + offset)
        mapped_starts = np.interp(np.arange(len(expected)), indexes, np.asarray(starts)[matches])
        mapped_ends = np.interp(np.arange(len(expected)), indexes, np.asarray(ends)[matches])
        active = np.flatnonzero(np.abs(raw) > .002)
        boundaries = [max(0, active[0] / rate - .10)]
        cursor = 0
        for index, part in enumerate(parts[:-1]):
            cursor += len(part)
            lo = max(boundaries[-1], float(mapped_ends[cursor - 1]) - .02)
            hi = min(len(raw) / rate, float(mapped_starts[cursor]) + .02)
            if hi > lo:
                sample = raw[round(lo * rate):round(hi * rate)]
                width = max(1, round(.02 * rate))
                power = np.convolve(sample.astype(np.float64) ** 2, np.ones(width) / width, mode='same')
                quiet = np.flatnonzero(power < .000004)
                midpoint = (lo + hi) / 2
                boundary = lo + (int(quiet[np.argmin(np.abs(lo + quiet / rate - midpoint))]) / rate if len(quiet) else float(np.argmin(power)) / rate)
            else:
                boundary = (float(mapped_ends[cursor - 1]) + float(mapped_starts[cursor])) / 2
            boundaries.append(boundary)
        boundaries.append(min(len(raw) / rate, active[-1] / rate + .18))
        meter = subprocess.run([ff, '-nostdin', '-hide_banner', '-i', str(path), '-af', 'loudnorm=I=-19:TP=-2:LRA=8:print_format=json', '-f', 'null', '-'], capture_output=True, check=True)
        loudness = json.JSONDecoder().raw_decode('{' + meter.stderr.decode('utf-8', errors='replace').rsplit('{', 1)[1])[0]
        gain = min(-19 - float(loudness['input_i']), -2 - float(loudness['input_tp']))
        decoded = subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(path), '-af', f'volume={gain:.6f}dB', '-ar', '44100', '-ac', '1', '-f', 'f32le', 'pipe:1'], capture_output=True, check=True)
        source_audio[role] = np.frombuffer(decoded.stdout, dtype='<f4').copy()
        for index, row in enumerate(rows):
            all_rows[row['id']] = {'voice': role, 'start': boundaries[index], 'end': boundaries[index + 1]}
    sr = 44100
    pieces = []
    timing = []
    cursor = 0
    for index, row in enumerate(project['utterances']):
        aligned = all_rows[row['id']]
        piece = source_audio[row['voice']][round(aligned['start'] * sr):round(aligned['end'] * sr)]
        timing.append({'id': row['id'], 'voice': row['voice'], 'start': cursor / sr, 'end': (cursor + len(piece)) / sr})
        pieces.append(piece)
        cursor += len(piece)
        if index + 1 < len(project['utterances']) and project['utterances'][index + 1]['voice'] != row['voice']:
            gap = np.zeros(round(.12 * sr), dtype=np.float32)
            pieces.append(gap)
            cursor += len(gap)
    audio = np.concatenate(pieces)
    width = round(.02 * sr)
    count = len(audio) // width
    levels = np.sqrt(np.mean(audio[:count * width].reshape(count, width) ** 2, axis=1))
    run = 0
    longest = 0
    for quiet in levels < .0025:
        run = run + 1 if quiet else 0
        longest = max(longest, run)
    if longest * .02 >= 2:
        (work / 'review_01.json').write_text(json.dumps({'passed': False, 'reason': 'silence_at_least_two_seconds', 'seconds': longest * .02, 'reviews': reviews}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        raise SystemExit(2)
    assert np.isfinite(audio).all() and np.max(np.abs(audio)) < .95
    wav = work / 'combined_voice_only_01.wav'
    sf.write(wav, np.column_stack([audio, audio]), sr, subtype='PCM_24')
    name = 'EP40_SCP529_test.mp3' if args.attempt == 1 else f'EP40_SCP529_test_{args.attempt:02d}.mp3'
    output = root / 'exports' / name
    if output.exists():
        raise FileExistsError(output)
    subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(wav), '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '192k', '-id3v2_version', '3', str(output)], check=True)
    subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(output), '-f', 'null', '-'], check=True)
    check, sample_rate = sf.read(output)
    assert sample_rate == 44100 and check.ndim == 2 and check.shape[1] == 2
    result = {'passed_automatic_checks': True, 'reviews': reviews, 'output': str(output), 'seconds': len(audio) / sr, 'sha256': hashlib.sha256(output.read_bytes()).hexdigest(), 'longest_quiet_seconds': longest * .02, 'post_synthesis_speed_change': False, 'background_sound': False, 'direct_audio_listening': False, 'timing': timing}
    (work / 'review_01.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 테스트 MP3를 저장하는 단계 :: ', output, round(result['seconds'], 2), flush=True)

if args.stage == 'verify':
    from faster_whisper import WhisperModel
    asr = WhisperModel(str(base / '.tools/whisper_models/turbo'), device='cpu', compute_type='int8', cpu_threads=4)
    name = 'EP40_SCP529_test.mp3' if args.attempt == 1 else f'EP40_SCP529_test_{args.attempt:02d}.mp3'
    output = root / 'exports' / name
    segments, info = asr.transcribe(str(output), language='ko', beam_size=5, vad_filter=True, vad_parameters={'min_silence_duration_ms': 300, 'speech_pad_ms': 120}, condition_on_previous_text=True)
    raw_rows = [{'start': row.start, 'end': row.end, 'text': row.text} for row in segments]
    audio_duration = sf.info(str(output)).duration
    rows = [row for row in raw_rows if row['start'] >= 0 and row['end'] <= audio_duration + .15]
    rejected = [dict(row, reason='ASR timestamp outside actual audio duration') for row in raw_rows if row not in rows]
    observed = ''.join(row['text'] for row in rows)
    observed = observed.replace('SCP-529', '에스씨피오이구').replace('SCP529', '에스씨피오이구').replace('SCP', '에스씨피').replace('529', '오이구')
    observed = re.sub('[^가-힣A-Za-z0-9]', '', observed).lower()
    expected = re.sub('[^가-힣A-Za-z0-9]', '', ''.join(row['spoken'] for row in project['utterances'])).lower()
    matcher = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
    differences = [{'operation': tag, 'expected': expected[i:j], 'recognized': observed[a:b]} for tag, i, j, a, b in matcher.get_opcodes() if tag != 'equal']
    result = {'model': 'faster-whisper large-v3-turbo int8 CPU', 'output': str(output), 'audio_duration': audio_duration, 'similarity': matcher.ratio(), 'expected': expected, 'recognized': observed, 'differences': differences, 'segments': rows, 'rejected_invalid_timestamp_segments': rejected, 'direct_audio_listening': False}
    (work / 'mixed_output_review_01.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 테스트 MP3 전체를 원고와 대조하는 단계 :: ', result['similarity'], differences, flush=True)
