import argparse
import gc
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'beauty/shorts/ep12'
sys.path.insert(0, str(BASE / '.tools/ltx_video_src'))
sys.path.insert(0, str(BASE / '.tools/ltx_video_deps'))
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'

import numpy as np
import psutil
import torch
from safetensors import safe_open

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['encode', 'generate'])
parser.add_argument('--shot')
parser.add_argument('--frames', type=int, default=121)
parser.add_argument('--width', type=int, default=704)
parser.add_argument('--height', type=int, default=1248)
parser.add_argument('--seed', type=int, default=50035)
parser.add_argument('--single', action='store_true')
options = parser.parse_args()
torch.set_num_threads(2)
plan_path = EPISODE / 'script/motion_plan.json'
while int(subprocess.check_output(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits']).splitlines()[0]) < 11400 or any(str(arg).endswith('run_motion.py') for p in psutil.process_iter(['name','cmdline']) if p.info['name']=='python.exe' for arg in (p.info['cmdline'] or [])):
    time.sleep(6)

models = {'checkpoint':str(BASE / '.tools/ltx_models/direct/ltxv-2b-0.9.6-distilled-04-25.safetensors'), 'text_encoder':str(BASE / '.tools/ltx_models/direct/pixart'), 'license':str(BASE / '.tools/ltx_models/direct/LTX-Video-Open-Weights-License-0.X.txt')}
plan = json.loads(plan_path.read_text(encoding='utf-8'))
for row in plan:
    row['prompt_sha256'] = hashlib.sha256(row['prompt'].encode('utf-8')).hexdigest()
cache = EPISODE / 'motion/prompt_cache'
cache.mkdir(parents=True, exist_ok=True)

if options.stage == 'encode':
    from transformers import T5EncoderModel, T5Tokenizer
    print('영상 프롬프트 인코더를 원래 정밀도로 준비하는 단계 :: ', 'bfloat16', flush=True)
    tokenizer = T5Tokenizer.from_pretrained(models['text_encoder'], subfolder='tokenizer', local_files_only=True)
    encoder = T5EncoderModel.from_pretrained(models['text_encoder'], subfolder='text_encoder',
                                            torch_dtype=torch.bfloat16, low_cpu_mem_usage=True,
                                            local_files_only=True).eval().to('cuda')
    for item in plan:
        target = cache / (item['prompt_sha256'] + '.pt')
        if target.exists():
            continue
        tokens = tokenizer([item['prompt'].lower().strip()], padding='max_length', max_length=256,
                           truncation=True, add_special_tokens=True, return_tensors='pt').to('cuda')
        with torch.inference_mode():
            embeddings = encoder(tokens.input_ids, attention_mask=tokens.attention_mask).last_hidden_state
        torch.save({'prompt_embeds': embeddings.cpu(), 'prompt_attention_mask': tokens.attention_mask.cpu(),
                    'prompt': item['prompt'], 'sha256': item['prompt_sha256']}, target)
        print('영상 프롬프트를 하나씩 저장하는 단계 :: ', item['id'], flush=True)
    del encoder, tokenizer
    gc.collect()
    torch.cuda.empty_cache()
    sys.exit(0)

from ltx_video.inference import load_image_to_tensor_with_resize_and_crop
from ltx_video.models.autoencoders.causal_video_autoencoder import CausalVideoAutoencoder
from ltx_video.models.autoencoders.vae_encode import un_normalize_latents
from ltx_video.models.transformers.symmetric_patchifier import SymmetricPatchifier
from ltx_video.models.transformers.transformer3d import Transformer3DModel
from ltx_video.pipelines.pipeline_ltx_video import ConditioningItem, LTXVideoPipeline
from ltx_video.schedulers.rf import RectifiedFlowScheduler
from ltx_video.utils.skip_layer_strategy import SkipLayerStrategy

assert options.shot
current = next(row for row in plan if row['id'] == options.shot)
batch = [dict(current, seed=options.seed, frames=options.frames)]
if not options.single:
    batch.extend(plan[plan.index(current)+1:])
checkpoint = models['checkpoint']
with safe_open(checkpoint, framework='pt', device='cpu') as file:
    config = json.loads(file.metadata()['config'])
print('영상 모델을 한 번에 하나씩 준비하는 단계 :: ', current['id'], flush=True)
vae = CausalVideoAutoencoder.from_pretrained(checkpoint).to(dtype=torch.bfloat16, device='cuda').eval()
vae.disable_z_tiling()
vae.disable_hw_tiling()

for item in batch:
    options.seed = item['seed']
    options.frames = item['frames']
    if (EPISODE / 'motion' / f'{item["id"]}_seed{options.seed}_{options.frames}f.json').is_file():
        continue
    if not (EPISODE / item['image']).is_file() and item != batch[0]:
        continue
    torch.cuda.reset_peak_memory_stats()
    source = EPISODE / item['image']
    assert source.is_file()
    assert options.width % 32 == 0 and options.height % 32 == 0 and options.frames % 8 == 1
    embeddings = torch.load(cache / (item['prompt_sha256'] + '.pt'), weights_only=True, map_location='cpu')
    assert embeddings['sha256'] == item['prompt_sha256']
    latent_path = EPISODE / 'motion' / f'{item["id"]}_seed{options.seed}_{options.frames}f.latents.pt'
    if latent_path.is_file():
        started = time.monotonic()
        torch.manual_seed(options.seed)
        saved = torch.load(latent_path, map_location='cpu', weights_only=True)
        assert saved['prompt_sha256']==item['prompt_sha256'] and saved['height']==options.height and saved['width']==options.width
        result = saved['latents']
        del saved, embeddings
    else:
        transformer = Transformer3DModel.from_pretrained(checkpoint).to(dtype=torch.bfloat16, device='cuda').eval()
        pipeline = LTXVideoPipeline(tokenizer=None, text_encoder=None, vae=vae, transformer=transformer,
            scheduler=RectifiedFlowScheduler.from_pretrained(checkpoint), patchifier=SymmetricPatchifier(patch_size=1),
            prompt_enhancer_image_caption_model=None, prompt_enhancer_image_caption_processor=None,
            prompt_enhancer_llm_model=None, prompt_enhancer_llm_tokenizer=None,
            allowed_inference_steps=config.get('allowed_inference_steps'))
        media = load_image_to_tensor_with_resize_and_crop(str(source), options.height, options.width).to(device='cuda', dtype=torch.bfloat16)
        generator = torch.Generator(device='cuda').manual_seed(options.seed)
        conditions = [ConditioningItem(media, 0, 1.0)]
        if item.get('end_anchor',False):
            last = media
            if item.get('last_image'):
                last = load_image_to_tensor_with_resize_and_crop(str(EPISODE / item['last_image']), options.height, options.width).to(device='cuda', dtype=torch.bfloat16)
            conditions.append(ConditioningItem(last,options.frames-1,.91))
        torch.manual_seed(options.seed)
        started = time.monotonic()
        with torch.inference_mode():
            result = pipeline(height=options.height, width=options.width, num_frames=options.frames,
                frame_rate=30, prompt=None, negative_prompt=None, num_inference_steps=8, guidance_scale=1,
                stg_scale=0, rescaling_scale=1, skip_layer_strategy=SkipLayerStrategy.AttentionValues,
                decode_timestep=.05, decode_noise_scale=.025, stochastic_sampling=True,
                prompt_embeds=embeddings['prompt_embeds'].to('cuda'),
                prompt_attention_mask=embeddings['prompt_attention_mask'].to('cuda'),
                negative_prompt_embeds=torch.zeros_like(embeddings['prompt_embeds'], device='cuda'),
                negative_prompt_attention_mask=torch.zeros_like(embeddings['prompt_attention_mask'], device='cuda'),
                conditioning_items=conditions, generator=generator,
                output_type='latent', is_video=True, vae_per_channel_normalize=True, image_cond_noise_scale=.15,
                mixed_precision=False, offload_to_cpu=True, device='cuda', enhance_prompt=False).images
        torch.save({'latents': result.cpu(), 'prompt_sha256': item['prompt_sha256'],
                    'width': options.width, 'height': options.height, 'frames': options.frames}, latent_path)
        del pipeline, transformer, media, embeddings
    gc.collect()
    torch.cuda.empty_cache()
    result = result.to(device='cuda', dtype=torch.bfloat16)
    result = result * .975 + torch.randn_like(result) * .025
    latents = un_normalize_latents(result, vae, True)
    del result
    latent_height, latent_width = latents.shape[-2:]
    tile_size, tile_stride = 12, 10
    vertical = sorted(set(list(range(0, max(1, latent_height - tile_size + 1), tile_stride)) + [max(0, latent_height - tile_size)]))
    horizontal = sorted(set(list(range(0, max(1, latent_width - tile_size + 1), tile_stride)) + [max(0, latent_width - tile_size)]))
    canvas_path = EPISODE / 'work' / f'{item["id"]}_motion_decode.f32'
    canvas = np.memmap(canvas_path, dtype='<f4', mode='w+', shape=(options.frames, options.height, options.width, 3))
    canvas[:] = 0
    weights = np.zeros((options.height, options.width), dtype=np.float32)
    for top in vertical:
        for left in horizontal:
            tile = latents[:, :, :, top:top + tile_size, left:left + tile_size]
            height, width = tile.shape[-2] * 32, tile.shape[-1] * 32
            with torch.inference_mode():
                decoded = vae.decode(tile, return_dict=False, target_shape=(1, 3, tile.shape[2] * 8, height, width),
                                     timestep=torch.tensor([.05], device='cuda', dtype=torch.bfloat16))[0]
            assert decoded.shape[2] >= options.frames, decoded.shape
            values = decoded[0, :, :options.frames].permute(1, 2, 3, 0).float().cpu().numpy()
            del decoded
            yy = np.maximum(.02, np.sin(np.linspace(0, math.pi, height, dtype=np.float32)))
            xx = np.maximum(.02, np.sin(np.linspace(0, math.pi, width, dtype=np.float32)))
            blend = yy[:, None] * xx[None, :]
            y, x = top * 32, left * 32
            canvas[:, y:y + height, x:x + width] += values * blend[None, :, :, None]
            weights[y:y + height, x:x + width] += blend
            del values, tile
            torch.cuda.empty_cache()
            print('영상 복원을 작은 영역으로 나눠 진행하는 단계 :: ', item['id'], top, left, flush=True)
    assert np.min(weights) > 0
    canvas.flush()
    destination = EPISODE / 'motion' / f'{item["id"]}_seed{options.seed}_{options.frames}f.mp4'
    assert not destination.exists(), destination
    command = [str(BASE / '.tools/bin/ffmpeg.exe'), '-hide_banner', '-loglevel', 'error', '-y',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{options.width}x{options.height}', '-r', '30',
               '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-threads', '2', '-preset', 'medium', '-crf', '13',
               '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(destination)]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    for index in range(options.frames):
        frame = np.rint(np.clip(canvas[index] / weights[:, :, None] / 2 + .5, 0, 1) * 255).astype(np.uint8)
        process.stdin.write(np.ascontiguousarray(frame).tobytes())
    process.stdin.close()
    assert process.wait() == 0
    del canvas
    canvas_path.unlink()
    subprocess.run([str(BASE / '.tools/bin/ffmpeg.exe'), '-v', 'error', '-i', str(destination), '-f', 'null', '-'], check=True)
    with source.open('rb') as file:
        source_hash = hashlib.file_digest(file, 'sha256').hexdigest()
    record = {'id': item['id'], 'file': str(destination.relative_to(EPISODE)), 'source_sha256': source_hash,
              'image_anchors': [0,options.frames-1] if item.get('end_anchor',False) else [0], 'last_image': item.get('last_image'),
              'prompt': item['prompt'], 'prompt_sha256': item['prompt_sha256'], 'model': models,
              'width': options.width, 'height': options.height, 'frames': options.frames, 'fps': 30,
              'seed': options.seed, 'steps': 8, 'guidance': 1, 'native_generated_motion': True,
              'voice_modified': False, 'decode_passed': True, 'visual_review': 'pending',
              'elapsed_seconds': round(time.monotonic() - started, 2),
              'maximum_cuda_allocated_gib': round(torch.cuda.max_memory_allocated() / 1024 ** 3, 3),
              'spatial_decode': {'tile_latents': tile_size, 'stride_latents': tile_stride,
                                 'overlap_blend': 'raised sine weights, no temporal interpolation'}}
    destination.with_suffix('.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    del latents, weights, frame
    gc.collect()
    torch.cuda.empty_cache()
    print('개별 동작 영상을 저장하고 디코딩하는 단계 :: ', destination, record['elapsed_seconds'], flush=True)
