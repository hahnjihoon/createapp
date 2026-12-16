import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


BASE = Path(__file__).resolve().parents[2]
PROFILE_PATH = BASE / '.tools/production/voice_profiles/scp7179_approved_20261216/profile.json'
if not PROFILE_PATH.is_file():
    raise RuntimeError('SCP-7179 고정 음색 프로필이 없습니다. 기준 WAV와 원고를 포함한 프로필 폴더를 함께 가져와야 합니다.')
profile = json.loads(PROFILE_PATH.read_text(encoding='utf-8'))
reference_audio = PROFILE_PATH.parent / profile['reference_audio']
reference_text_path = PROFILE_PATH.parent / profile['reference_text']
for path, expected in [(reference_audio, profile['reference_sha256']), (reference_text_path, profile['text_sha256'])]:
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError('고정 음색 기준 파일이 없거나 변경됐습니다. 다른 음색으로 대체하지 않습니다: ' + str(path))

parser = argparse.ArgumentParser()
parser.add_argument('--text-file', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--device', choices=['auto', 'cuda', 'cpu'], default='auto')
parser.add_argument('--seed', type=int, default=profile['seed'])
parser.add_argument('--tempo', type=float, default=profile['tempo_factor'])
parser.add_argument('--max-new-tokens', type=int, default=profile['generation']['max_new_tokens'])
options = parser.parse_args()
if options.output.suffix.lower() != '.mp3' or not .5 <= options.tempo <= 2 or options.max_new_tokens < 1:
    parser.error('출력 MP3 경로와 낭독 속도 및 생성 길이를 확인해야 합니다.')
text = options.text_file.read_text(encoding='utf-8-sig').strip()
reference_text = reference_text_path.read_text(encoding='utf-8-sig').strip()
if not text or not reference_text:
    parser.error('발화 원고 또는 기준 원고가 비어 있습니다.')
archive = BASE / '.tools/qwen3_runs' / options.output.stem
raw = archive / 'narration.wav'
cleaned = archive / 'narration_clean.wav'
prepared = archive / 'narration_prepared.wav'
record_path = archive / 'generation.json'
if options.output.exists() or raw.exists() or record_path.exists():
    parser.error('기존 결과물과 다른 출력 이름을 지정해야 합니다.')
media_candidates = [BASE / '.tools/media/Scripts/python.exe', BASE / '.tools/media/bin/python']
media_python = next((str(path) for path in media_candidates if path.is_file()), None)
if media_python is None and importlib.util.find_spec('faster_whisper'):
    media_python = sys.executable
if media_python is None:
    parser.error('비음성 구간 정리에 필요한 media Python 환경이 없습니다.')
ffmpeg_path = BASE / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
ffmpeg = str(ffmpeg_path) if os.name == 'nt' and ffmpeg_path.is_file() else shutil.which('ffmpeg')
if not ffmpeg:
    try:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        parser.error('FFmpeg 실행 파일을 찾을 수 없습니다.')

import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

if options.device == 'cuda' and not torch.cuda.is_available():
    parser.error('CUDA를 사용할 수 없습니다.')
device = 'cuda:0' if options.device != 'cpu' and torch.cuda.is_available() else 'cpu'
dtype = torch.bfloat16 if device == 'cuda:0' else torch.float32
torch.manual_seed(options.seed)
if device == 'cuda:0':
    torch.cuda.manual_seed_all(options.seed)
torch.set_num_threads(6)
torch.backends.cuda.matmul.allow_tf32 = True
model_id = profile['model']
model_path = None
load_errors = []
for cache in [str(BASE / '.tools/qwen3_models'), None]:
    try:
        model_path = snapshot_download(model_id, revision=profile['model_revision'], cache_dir=cache, local_files_only=True, max_workers=1)
        break
    except Exception as error:
        load_errors.append(str(error))
if not model_path:
    raise RuntimeError('고정된 Qwen3 Base 모델 버전을 로컬 캐시에서 찾지 못했습니다: ' + profile['model_revision'])
print('음성 모델을 불러오는 단계 :: ', model_id, device, flush=True)
model = Qwen3TTSModel.from_pretrained(model_path, device_map=device, dtype=dtype, attn_implementation='sdpa', local_files_only=True)
generation_settings = {key: value for key, value in profile['generation'].items() if key != 'x_vector_only_mode'}
generation_settings['max_new_tokens'] = options.max_new_tokens
started = time.perf_counter()
print('전체 원고를 합성하는 단계 :: ', len(text), flush=True)
with torch.inference_mode():
    audio, sample_rate = model.generate_voice_clone(text=text, language='Korean', ref_audio=str(reference_audio), ref_text=reference_text, x_vector_only_mode=False, **generation_settings)
samples = np.asarray(audio[0], dtype=np.float32)
if samples.ndim != 1 or not samples.size or not np.isfinite(samples).all():
    raise RuntimeError('음성 데이터가 올바르지 않습니다.')
archive.mkdir(parents=True, exist_ok=True)
options.output.parent.mkdir(parents=True, exist_ok=True)
sf.write(raw, samples, sample_rate, subtype='PCM_24')
(archive / 'narration.txt').write_text(text + '\n', encoding='utf-8')
cleanup_record = archive / 'cleanup.json'
subprocess.run([media_python, '-X', 'utf8', str(BASE / '.tools/production/qwen3_clean_01.py'), '--input', str(raw), '--output', str(cleaned), '--profile', str(PROFILE_PATH), '--record', str(cleanup_record)], check=True)
subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-n', '-i', str(cleaned), '-af', f'atempo={options.tempo},{profile["loudness_normalization"]}', '-ar', str(sample_rate), '-ac', '1', '-c:a', 'pcm_s24le', str(prepared)], check=True)
prepared_info = sf.info(prepared)
subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-n', '-i', str(prepared), '-ar', '44100', '-ac', '2', '-b:a', '192k', '-id3v2_version', '3', str(options.output)], check=True)
record = {'profile_id': profile['profile_id'], 'profile_manifest_sha256': hashlib.sha256(PROFILE_PATH.read_bytes()).hexdigest(), 'model': model_id, 'model_revision': profile['model_revision'], 'model_snapshot': str(model_path), 'language': 'Korean', 'text': text, 'voice_description': None, 'actual_style_input': 'approved SCP-7179 reference audio and exact transcript', 'reference_audio': str(reference_audio), 'reference_text': reference_text, 'reference_sha256': profile['reference_sha256'], 'source_run': profile['source_run'], 'generation_settings': {**model.generate_defaults, **generation_settings}, 'non_streaming_mode': True, 'x_vector_only_mode': False, 'manual_seed': options.seed, 'device': device, 'dtype': str(dtype), 'sample_rate': sample_rate, 'duration_seconds': prepared_info.duration, 'source_duration_seconds': len(samples) / sample_rate, 'clean_duration_seconds': sf.info(cleaned).duration, 'elapsed_seconds': time.perf_counter() - started, 'whole_text_in_one_call': True, 'sentence_audio_spliced': False, 'different_syntheses_concatenated': False, 'post_synthesis_speed_change': options.tempo != 1.0, 'tempo_factor': options.tempo, 'speed_change_authorization': '2026-12-16 주인님 최신 지시: 음높이를 유지하며 15% 빠르게', 'loudness_normalization': profile['loudness_normalization'], 'post_synthesis_pitch_change': False, 'cleanup_record': str(cleanup_record), 'direct_audio_listening': False, 'perceptual_voice_consistency_verified': False, 'output': str(options.output), 'raw_wave': str(raw), 'prepared_wave': str(prepared)}
record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('음성 파일을 저장하는 단계 :: ', options.output, record['duration_seconds'], flush=True)
