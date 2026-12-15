import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path


BASE = Path(__file__).resolve().parents[2]
VOICE_DESCRIPTION = '60대 남성의 중후하고 진지한 다큐멘터리 나레이션입니다. 노인 느낌이 과하지 않은 자연스러운 중저음으로 차분하고 또렷하게 읽습니다.'

parser = argparse.ArgumentParser()
parser.add_argument('--text-file', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--reference-audio', type=Path)
parser.add_argument('--reference-text', type=Path)
parser.add_argument('--device', choices=['auto', 'cuda', 'cpu'], default='auto')
options = parser.parse_args()
if bool(options.reference_audio) != bool(options.reference_text):
    parser.error('--reference-audio와 --reference-text를 함께 지정해야 합니다.')
if options.output.suffix.lower() != '.mp3':
    parser.error('--output은 MP3 경로여야 합니다.')
text = options.text_file.read_text(encoding='utf-8-sig').strip()
if not text:
    parser.error('발화 원고가 비어 있습니다.')
archive = BASE / '.tools/qwen3_runs' / options.output.stem
raw = archive / 'narration.wav'
record_path = archive / 'generation.json'
if options.output.exists() or raw.exists() or record_path.exists():
    parser.error('기존 결과물과 다른 출력 이름을 지정해야 합니다.')

import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

if options.device == 'cuda' and not torch.cuda.is_available():
    parser.error('CUDA를 사용할 수 없습니다.')
device = 'cuda:0' if options.device != 'cpu' and torch.cuda.is_available() else 'cpu'
dtype = torch.bfloat16 if device == 'cuda:0' else torch.float32
model_id = 'Qwen/Qwen3-TTS-12Hz-1.7B-Base' if options.reference_audio else 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
model_path = snapshot_download(model_id, cache_dir=str(BASE / '.tools/qwen3_models'), local_files_only=True, max_workers=1)
print('음성 모델을 불러오는 단계 :: ', model_id, device, flush=True)
model = Qwen3TTSModel.from_pretrained(model_path, device_map=device, dtype=dtype, attn_implementation='sdpa', local_files_only=True)
started = time.perf_counter()
print('전체 원고를 합성하는 단계 :: ', len(text), flush=True)
if options.reference_audio:
    reference_text = options.reference_text.read_text(encoding='utf-8-sig').strip()
    if not reference_text:
        parser.error('기준 음성의 발화 원고가 비어 있습니다.')
    audio, sample_rate = model.generate_voice_clone(text=text, language='Korean', ref_audio=str(options.reference_audio), ref_text=reference_text, x_vector_only_mode=False, non_streaming_mode=True)
else:
    audio, sample_rate = model.generate_voice_design(text=text, language='Korean', instruct=VOICE_DESCRIPTION, non_streaming_mode=True)
samples = np.asarray(audio[0], dtype=np.float32)
if samples.ndim != 1 or not samples.size or not np.isfinite(samples).all():
    raise RuntimeError('음성 데이터가 올바르지 않습니다.')
archive.mkdir(parents=True, exist_ok=True)
options.output.parent.mkdir(parents=True, exist_ok=True)
sf.write(raw, samples, sample_rate, subtype='PCM_24')
(archive / 'narration.txt').write_text(text + '\n', encoding='utf-8')
ffmpeg = BASE / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
subprocess.run([str(ffmpeg), '-nostdin', '-v', 'error', '-n', '-i', str(raw), '-ar', '44100', '-ac', '2', '-b:a', '192k', '-id3v2_version', '3', str(options.output)], check=True)
record = {
    'model': model_id,
    'model_snapshot': str(model_path),
    'text': text,
    'voice_description': None if options.reference_audio else VOICE_DESCRIPTION,
    'actual_style_input': None if options.reference_audio else 'generate_voice_design.instruct',
    'reference_audio': str(options.reference_audio) if options.reference_audio else None,
    'reference_text': reference_text if options.reference_audio else None,
    'reference_sha256': hashlib.sha256(options.reference_audio.read_bytes()).hexdigest() if options.reference_audio else None,
    'generation_settings': model.generate_defaults,
    'non_streaming_mode': True,
    'x_vector_only_mode': False if options.reference_audio else None,
    'manual_seed': None,
    'device': device,
    'sample_rate': sample_rate,
    'duration_seconds': len(samples) / sample_rate,
    'elapsed_seconds': time.perf_counter() - started,
    'whole_text_in_one_call': True,
    'sentence_audio_spliced': False,
    'post_synthesis_speed_change': False,
    'post_synthesis_pitch_change': False,
    'direct_audio_listening': False,
    'perceptual_voice_consistency_verified': False,
    'output': str(options.output),
    'raw_wave': str(raw),
}
record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('음성 파일을 저장하는 단계 :: ', options.output, record['duration_seconds'], flush=True)
