import argparse
import json
import os
import subprocess
import time
from pathlib import Path

base = Path(__file__).resolve().parents[2]
os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')

parser = argparse.ArgumentParser(description='로컬 Qwen3-TTS로 한국어 나레이션 WAV와 MP3를 생성합니다.')
source = parser.add_mutually_exclusive_group(required=True)
source.add_argument('--text-file', type=Path)
source.add_argument('--project', type=Path)
parser.add_argument('--scene', type=int, default=1)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--reference-audio', type=Path)
parser.add_argument('--reference-text', type=Path)
parser.add_argument('--local-only', action='store_true')
parser.add_argument('--device', choices=['auto', 'cpu', 'cuda'], default='auto')
parser.add_argument('--max-new-tokens', type=int, default=2048)
parser.add_argument('--seed', type=int, default=35)
parser.add_argument('--non-streaming', action='store_true')
parser.add_argument('--temperature', type=float)
parser.add_argument('--subtalker-temperature', type=float)
parser.add_argument('--voice-description', default='A native Korean man around sixty years old, with an audibly mature, ordinary low-mid male voice, a little age-related vocal grain, and steady natural breath. Give a quiet, matter-of-fact explanation to an adult listener, like a senior researcher describing events calmly. Use a measured, slightly slow pace with smooth connected Korean phrasing and short natural breaths. Keep natural but restrained pitch movement, even volume, and only modest emphasis. Finish polite Korean sentence endings fully and plainly. Maintain one speaker throughout. Avoid dramatic storytelling, suspenseful emphasis, theatrical character acting, an announcer cadence, exaggerated breathiness, an artificial growl, or artificial bass. Do not drag syllables or add long silences.')
options = parser.parse_args()

if options.project:
    project = json.loads(options.project.read_text(encoding='utf-8'))
    scene = next(row for row in project['scenes'] if row['id'] == options.scene)
    text = ' '.join(row['spoken'] for row in scene['sentences'])
else:
    text = options.text_file.read_text(encoding='utf-8-sig').strip()
if not text:
    raise ValueError('낭독 원고가 비어 있습니다.')
if bool(options.reference_audio) != bool(options.reference_text):
    raise ValueError('고정 음색을 사용할 때는 기준 음성과 기준 원고를 함께 지정해야 합니다.')

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel
from huggingface_hub import snapshot_download

device = 'cuda:0' if options.device != 'cpu' and torch.cuda.is_available() else 'cpu'
if options.device == 'cuda' and device == 'cpu':
    raise RuntimeError('GPU용 PyTorch와 NVIDIA GPU 연결을 확인해야 합니다.')
if options.max_new_tokens < 1:
    raise ValueError('--max-new-tokens must be positive.')
torch.manual_seed(options.seed)
if device != 'cpu':
    torch.cuda.manual_seed_all(options.seed)
torch.set_num_threads(6)
torch.backends.cuda.matmul.allow_tf32 = True
model_dtype = torch.bfloat16 if device != 'cpu' else torch.float32
model_id = 'Qwen/Qwen3-TTS-12Hz-1.7B-Base' if options.reference_audio else 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
output = options.output.resolve()
output.parent.mkdir(parents=True, exist_ok=True)
work = base / '.tools/qwen3_runs' / output.stem
work.mkdir(parents=True, exist_ok=True)
(work / 'narration.txt').write_text(text + '\n', encoding='utf-8')
if device == 'cpu':
    print('Qwen3 음성 모델을 CPU로 불러오는 단계 :: ', model_id, flush=True)
else:
    print('Qwen3 음성 모델을 GPU로 불러오는 단계 :: ', model_id, torch.cuda.get_device_name(), flush=True)
started = time.perf_counter()
model_path = snapshot_download(model_id, cache_dir=str(base / '.tools/qwen3_models'), local_files_only=options.local_only, max_workers=1)
model = Qwen3TTSModel.from_pretrained(
    model_path,
    device_map=device,
    dtype=model_dtype,
    attn_implementation='sdpa',
    cache_dir=str(base / '.tools/qwen3_models'),
    local_files_only=options.local_only,
)
print('Qwen3 한국어 나레이션을 합성하는 단계 :: ', len(text), flush=True)
generation_settings = {}
if options.non_streaming:
    generation_settings['non_streaming_mode'] = True
if options.temperature is not None:
    if not 0 < options.temperature <= 2:
        raise ValueError('합성 온도는 0보다 크고 2 이하여야 합니다.')
    generation_settings['temperature'] = options.temperature
if options.subtalker_temperature is not None:
    if not 0 < options.subtalker_temperature <= 2:
        raise ValueError('음향 합성 온도는 0보다 크고 2 이하여야 합니다.')
    generation_settings['subtalker_temperature'] = options.subtalker_temperature
with torch.inference_mode():
    if options.reference_audio:
        wavs, rate = model.generate_voice_clone(
            text=text, language='Korean',
            ref_audio=str(options.reference_audio.resolve()),
            ref_text=options.reference_text.read_text(encoding='utf-8-sig').strip(),
            max_new_tokens=options.max_new_tokens,
            **generation_settings,
        )
    else:
        wavs, rate = model.generate_voice_design(
            text=text, language='Korean', instruct=options.voice_description,
            max_new_tokens=options.max_new_tokens,
            **generation_settings,
        )
samples = np.asarray(wavs[0], dtype=np.float32)
if samples.ndim != 1 or not len(samples) or not np.isfinite(samples).all():
    raise RuntimeError('생성된 음성 데이터가 올바르지 않습니다.')
wave_path = work / 'narration.wav'
sf.write(str(wave_path), samples, rate, subtype='PCM_24')
ffmpeg = base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
if not ffmpeg.is_file():
    import imageio_ffmpeg
    ffmpeg = Path(imageio_ffmpeg.get_ffmpeg_exe())
subprocess.run([
    str(ffmpeg), '-nostdin', '-y', '-v', 'error', '-i', str(wave_path),
    '-af', 'loudnorm=I=-17:TP=-2:LRA=9', '-ar', '44100', '-ac', '2',
    '-c:a', 'libmp3lame', '-b:a', '192k', '-id3v2_version', '3', str(output),
], check=True)
record = {
    'model': model_id, 'language': 'Korean', 'text': text,
    'voice_description': options.voice_description if not options.reference_audio else None,
    'reference_audio': str(options.reference_audio.resolve()) if options.reference_audio else None,
    'seed': options.seed, 'attention': 'sdpa', 'dtype': str(model_dtype).removeprefix('torch.'),
    'device': device, 'max_new_tokens': options.max_new_tokens,
    'gpu': torch.cuda.get_device_name() if device != 'cpu' else None, 'torch': torch.__version__,
    'sample_rate': rate, 'duration_seconds': len(samples) / rate,
    'elapsed_seconds': time.perf_counter() - started,
    'peak': float(np.max(np.abs(samples))),
    'output': str(output), 'raw_wave': str(wave_path),
    'post_synthesis_speed_change': False, 'direct_audio_listening': False,
    'generation_settings': generation_settings,
}
(work / 'generation.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('Qwen3 MP3를 저장하는 단계 :: ', output, round(record['duration_seconds'], 2), flush=True)
