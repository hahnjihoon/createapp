import argparse
import gc
import hashlib
import json
import os
import time
from pathlib import Path

os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['profiles', 'takes', 'all'])
options = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_529_ep40'
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
torch.set_num_threads(6)
device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
dtype = torch.bfloat16 if device != 'cpu' else torch.float32

if options.stage in ['profiles', 'all']:
    remaining = [name for name in ['agent', 'researcher'] if not (root / project['voices'][name]['reference_audio']).exists()]
    if remaining:
        model_id = 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
        path = snapshot_download(model_id, cache_dir=str(base / '.tools/qwen3_models'), local_files_only=True, max_workers=1)
        print('EP40 인물 기준 음색을 불러오는 단계 :: ', device, flush=True)
        model = Qwen3TTSModel.from_pretrained(path, device_map=device, dtype=dtype, attn_implementation='sdpa', local_files_only=True)
        for name in remaining:
            voice = project['voices'][name]
            torch.manual_seed(voice['seed'])
            started = time.perf_counter()
            print('EP40 인물 기준 음색을 만드는 단계 :: ', name, flush=True)
            with torch.inference_mode():
                waves, rate = model.generate_voice_design(text=voice['reference_text'], language='Korean', instruct=voice['description'], max_new_tokens=256)
            samples = np.asarray(waves[0], dtype=np.float32)
            assert samples.ndim == 1 and len(samples) > rate and np.isfinite(samples).all()
            target = root / voice['reference_audio']
            sf.write(target, samples, rate, subtype='PCM_24')
            (root / voice['reference_transcript']).write_text(voice['reference_text'] + '\n', encoding='utf-8')
            target.with_suffix('.json').write_text(json.dumps({'model': model_id, 'voice': name, 'text': voice['reference_text'], 'description': voice['description'], 'seed': voice['seed'], 'device': device, 'seconds': len(samples) / rate, 'elapsed_seconds': time.perf_counter() - started, 'direct_audio_listening': False}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print('EP40 인물 기준 음색을 저장하는 단계 :: ', name, round(len(samples) / rate, 2), flush=True)
        del model
        gc.collect()
        if device != 'cpu':
            torch.cuda.empty_cache()

if options.stage in ['takes', 'all']:
    remaining = [name for name in project['voices'] if not (root / f'audio/{name}_continuous_01.wav').exists()]
    if remaining:
        model_id = 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'
        path = snapshot_download(model_id, cache_dir=str(base / '.tools/qwen3_models'), local_files_only=True, max_workers=1)
        print('EP40 화자별 연속 합성 모델을 불러오는 단계 :: ', device, flush=True)
        model = Qwen3TTSModel.from_pretrained(path, device_map=device, dtype=dtype, attn_implementation='sdpa', local_files_only=True)
        for name in remaining:
            voice = project['voices'][name]
            source = root / f'audio/{name}_script_01.txt'
            text = source.read_text(encoding='utf-8').strip()
            torch.manual_seed(voice['seed'])
            started = time.perf_counter()
            print('EP40 화자의 전체 원고를 연속 합성하는 단계 :: ', name, len(text), flush=True)
            with torch.inference_mode():
                waves, rate = model.generate_voice_clone(text=text, language='Korean', ref_audio=str(root / voice['reference_audio']), ref_text=(root / voice['reference_transcript']).read_text(encoding='utf-8').strip(), max_new_tokens=2048)
            samples = np.asarray(waves[0], dtype=np.float32)
            assert samples.ndim == 1 and len(samples) > rate and np.isfinite(samples).all()
            target = root / f'audio/{name}_continuous_01.wav'
            sf.write(target, samples, rate, subtype='PCM_24')
            record = {'model': model_id, 'voice': name, 'text': text, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'reference_audio': voice['reference_audio'], 'seed': voice['seed'], 'sample_rate': rate, 'seconds': len(samples) / rate, 'elapsed_seconds': time.perf_counter() - started, 'device': device, 'dtype': str(dtype), 'max_new_tokens': 2048, 'single_continuous_generation': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False}
            target.with_suffix('.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print('EP40 연속 음성을 저장하는 단계 :: ', name, round(record['seconds'], 2), flush=True)
