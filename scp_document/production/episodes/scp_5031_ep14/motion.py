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
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
sys.path.insert(0, str(BASE / '.tools/ltx_video_src'))
sys.path.insert(0, str(BASE / '.tools/ltx_video_deps'))
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'

import numpy as np
import torch
from safetensors import safe_open

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['prompts', 'encode', 'generate'])
parser.add_argument('--shot')
parser.add_argument('--frames', type=int, default=121)
parser.add_argument('--width', type=int, default=768)
parser.add_argument('--height', type=int, default=448)
parser.add_argument('--seed', type=int, default=503114)
parser.add_argument('--start-image', type=Path)
parser.add_argument('--end-image', type=Path)
parser.add_argument('--plan', type=Path)
options = parser.parse_args()
torch.set_num_threads(2)
plan_path = options.plan.resolve() if options.plan else EPISODE / 'script/motion_plan.json'

if options.stage == 'prompts':
    actions = {
        'scene_02_01': 'A gloved guard hand slowly slides the metal food tray twenty centimeters through the low hatch, then releases it. Tray stays flat against the floor; food does not spill.',
        'scene_02_05': 'The single attached gray clawed hand gently lifts one soft potato piece a few centimeters above the tray and holds it with a careful pincer grip. All other objects remain still.',
        'scene_03_05': 'The woman slowly raises her open right palm toward the observation glass and pauses before touching it. The guard remains still with folded arms. The creature behind the glass remains still.',
        'scene_04_01': 'The chef carefully lowers the soup bowl onto the metal meal tray and withdraws both hands. The other four bowls remain in their places. Calm natural deliberate motion.',
        'scene_04_02': 'The human hands gently slide the neatly arranged meal tray into the transfer shelf and withdraw. Every bowl stays upright on the tray. No new people enter.',
        'scene_04_05': 'One attached gray clawed hand carefully sets the top empty bowl onto a small stack of bowls and withdraws. Bowl shapes and the stack remain rigid.',
        'scene_05_02': 'The hovering creature inclines its small head a few degrees toward the paper and crayons and cautiously extends just one forearm toward them. The other arms remain folded and motionless. No walking or legs.',
        'scene_05_03': 'One gray clawed hand gently rotates one already broken thick crayon piece above the paper. The other broken piece stays on the table. Keep the existing fingers and wrists unchanged.',
        'scene_05_04': 'One gray clawed hand slowly draws one short straight red crayon line on the concrete wall beside the existing parallel red lines. The wall remains rigid, no writing or letters.',
        'scene_06_01': 'The woman and chef take two slow natural steps along the corridor with the tray kept level, then pause. Feet stay grounded, legs alternate naturally, nobody speaks.',
        'scene_06_02': 'One attached gray clawed hand lifts the small handheld mirror a few centimeters from the tray and pauses. The mirror stays a rigid object, with no new face appearing in the reflection.',
        'scene_06_04': 'One gray clawed hand uses the spoon to slowly move a single small food piece into the adjacent bowl. The spoon stays rigid in its grip, no finger changes.',
        'scene_07_03': 'The chef slowly makes two careful downward cuts through the onion on the chopping board. Both natural human hands keep a safe consistent grip. Soft steam rises faintly behind him.',
        'scene_07_04': 'The attached gray clawed hand makes one careful small downward knife cut through the mushroom on the board. The other supporting hand stays still with claws tucked safely away. No extra limbs appear.',
        'scene_08_01': 'Water gently simmers in the pot, with small natural bubbles and a thin faint plume of steam rising vertically. Pot and stove remain rigid and stationary.',
        'scene_08_02': 'One gray clawed hand slowly lifts a small portion of pasta with the tongs above the pot. The pasta hangs naturally under gravity, with faint steam. The existing hand and tongs keep their shape.',
        'scene_08_03': 'One attached gray clawed hand slowly tilts a small ladle to place a little tomato sauce on the pasta. The white plate stays still and the sauce settles naturally. No camera movement.',
        'scene_09_01': 'A very light greenhouse breeze moves a few small leaves by millimeters. Sunlight is steady, glass roof and wooden worktable remain perfectly rigid. Quiet natural air and patient observation.',
        'scene_09_02': 'One gray clawed hand carefully loosens its grip on the flower stem. Two detached white petals slowly fall onto the wooden worktable. Other flowers remain still and connected to their stems.',
        'scene_09_03': 'The woman demonstrates a gentle grip on a single flower stem between her thumb and forefinger, then slightly loosens her grip. The creature hand stays nearby without touching her. Keep all existing hands anatomically unchanged.',
        'scene_09_04': 'One attached gray clawed hand slowly lowers a single white flower stem into the clear glass vase and releases it. The vase stays fixed on the wooden table and other stems remain arranged.',
        'scene_10_02': 'One existing gray clawed fingertip slowly depresses one white piano key and releases it once. Adjacent keys and the piano case remain rigid. No additional fingers or hands appear.',
        'scene_10_03': 'One attached gray clawed hand gently plays three separate adjacent piano keys in a slow sequence, with an obvious pause between notes. The piano remains a rigid fixed object.',
        'scene_11_02': 'The woman gently places the clear vase of white flowers at the center of the table and withdraws her hands. The tablecloth, dishes and all stems remain coherent and still.',
        'scene_11_03': 'The creature carefully lowers the two white pasta plates onto two separate places at the dining table. Plates remain level and rigid, and the food stays on them. Only the existing two active arms move.',
        'scene_12_01': 'The single small candle flame flickers very slightly above the modest cake. The cake, tableware, vase and background remain still. No extra candles or people appear.',
        'scene_12_04': 'The single candle flame gently extinguishes, followed by one thin natural curl of smoke rising above the wick. The cake and surrounding objects remain completely unchanged.',
        'scene_13_03': 'The hovering creature slowly raises ONE existing clawed hand in a hesitant small farewell gesture and holds it, without waving its whole body. All other forearms stay folded and unchanged. No legs.',
        'scene_13_04': 'The woman makes one gentle small farewell wave with her open hand, then holds her palm still. Her face remains calm and consistent, no speaking or lip movement.',
        'scene_14_05': 'One existing gray clawed hand gently pats loose soil around the small potted plant with a single careful movement. The pot stays rigid on the table; only a few leaves tremble slightly. Quiet patient closing moment.',
    }
    prefix = ('Live-action cinematic realism, restrained patient motion. Preserve the exact initial image composition, identities, clothes, anatomy, lighting and object count. '
              'Camera locked on a solid tripod throughout, no shake, no zoom, no pan, no cuts, no transitions. '
              'Rigid straight architecture; no rippling, liquid deformation, morphing, ghosting or sudden movement. ')
    plan = []
    for shot_id, action in actions.items():
        prompt = prefix + action
        plan.append({'id': shot_id, 'image': f'images/{shot_id}.png', 'prompt': prompt,
                     'prompt_sha256': hashlib.sha256(prompt.encode('utf-8')).hexdigest(),
                     'state': 'pending', 'seed': options.seed})
    assert not plan_path.exists(), plan_path
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    print('동작 영상 프롬프트를 보존하는 단계 :: ', len(plan), flush=True)
    sys.exit(0)

models = json.loads((EPISODE / 'work/local_motion_models.json').read_text(encoding='utf-8'))
plan = json.loads(plan_path.read_text(encoding='utf-8'))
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
item = next(row for row in plan if row['id'] == options.shot)
source = options.start_image.resolve() if options.start_image else EPISODE / item['image']
assert source.is_file()
assert options.width % 32 == 0 and options.height % 32 == 0 and options.frames % 8 == 1
embeddings = torch.load(cache / (item['prompt_sha256'] + '.pt'), weights_only=True, map_location='cpu')
assert embeddings['sha256'] == item['prompt_sha256']
checkpoint = models['checkpoint']
with safe_open(checkpoint, framework='pt', device='cpu') as file:
    config = json.loads(file.metadata()['config'])
print('영상 모델을 한 번에 하나씩 준비하는 단계 :: ', item['id'], flush=True)
vae = CausalVideoAutoencoder.from_pretrained(checkpoint).to(dtype=torch.bfloat16, device='cuda').eval()
vae.disable_z_tiling()
vae.disable_hw_tiling()
transformer = Transformer3DModel.from_pretrained(checkpoint).to(dtype=torch.bfloat16, device='cuda').eval()
pipeline = LTXVideoPipeline(tokenizer=None, text_encoder=None, vae=vae, transformer=transformer,
    scheduler=RectifiedFlowScheduler.from_pretrained(checkpoint), patchifier=SymmetricPatchifier(patch_size=1),
    prompt_enhancer_image_caption_model=None, prompt_enhancer_image_caption_processor=None,
    prompt_enhancer_llm_model=None, prompt_enhancer_llm_tokenizer=None,
    allowed_inference_steps=config.get('allowed_inference_steps'))
media = load_image_to_tensor_with_resize_and_crop(str(source), options.height, options.width).to(device='cuda', dtype=torch.bfloat16)
conditions = [ConditioningItem(media, 0, 1.0)]
if options.end_image:
    assert options.end_image.is_file()
    end_media = load_image_to_tensor_with_resize_and_crop(str(options.end_image.resolve()), options.height, options.width).to(device='cuda', dtype=torch.bfloat16)
    conditions.append(ConditioningItem(end_media, options.frames - 1, 1.0))
generator = torch.Generator(device='cuda').manual_seed(options.seed)
torch.manual_seed(options.seed)
started = time.monotonic()
with torch.inference_mode():
    result = pipeline(height=options.height, width=options.width, num_frames=options.frames,
        frame_rate=24, prompt=None, negative_prompt=None, num_inference_steps=8, guidance_scale=1,
        stg_scale=0, rescaling_scale=1, skip_layer_strategy=SkipLayerStrategy.AttentionValues,
        decode_timestep=.05, decode_noise_scale=.025, stochastic_sampling=True,
        prompt_embeds=embeddings['prompt_embeds'].to('cuda'),
        prompt_attention_mask=embeddings['prompt_attention_mask'].to('cuda'),
        negative_prompt_embeds=torch.zeros_like(embeddings['prompt_embeds'], device='cuda'),
        negative_prompt_attention_mask=torch.zeros_like(embeddings['prompt_attention_mask'], device='cuda'),
        conditioning_items=conditions, generator=generator,
        output_type='latent', is_video=True, vae_per_channel_normalize=True, image_cond_noise_scale=.15,
        mixed_precision=False, offload_to_cpu=True, device='cuda', enhance_prompt=False).images
latent_path = EPISODE / 'motion' / f'{item["id"]}_seed{options.seed}_{options.frames}f.latents.pt'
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
tile_size, tile_stride = 10, 6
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
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{options.width}x{options.height}', '-r', '24',
           '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-threads', '2', '-preset', 'medium', '-crf', '16',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(destination)]
process = subprocess.Popen(command, stdin=subprocess.PIPE)
for index in range(options.frames):
    frame = np.rint(np.clip(canvas[index] / weights[:, :, None] / 2 + .5, 0, 1) * 255).astype(np.uint8)
    process.stdin.write(np.ascontiguousarray(frame).tobytes())
process.stdin.close()
assert process.wait() == 0
subprocess.run([str(BASE / '.tools/bin/ffmpeg.exe'), '-v', 'error', '-i', str(destination), '-f', 'null', '-'], check=True)
with source.open('rb') as file:
    source_hash = hashlib.file_digest(file, 'sha256').hexdigest()
record = {'id': item['id'], 'file': str(destination.relative_to(EPISODE)), 'source_sha256': source_hash,
          'conditioning_start_image': str(source),
          'conditioning_end_image': str(options.end_image.resolve()) if options.end_image else None,
          'prompt': item['prompt'], 'prompt_sha256': item['prompt_sha256'], 'model': models,
          'width': options.width, 'height': options.height, 'frames': options.frames, 'fps': 24,
          'seed': options.seed, 'steps': 8, 'guidance': 1, 'native_generated_motion': True,
          'voice_modified': False, 'decode_passed': True, 'visual_review': 'pending',
          'elapsed_seconds': round(time.monotonic() - started, 2),
          'maximum_cuda_allocated_gib': round(torch.cuda.max_memory_allocated() / 1024 ** 3, 3),
          'spatial_decode': {'tile_latents': tile_size, 'stride_latents': tile_stride,
                             'overlap_blend': 'raised sine weights, no temporal interpolation'}}
destination.with_suffix('.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('개별 동작 영상을 저장하고 디코딩하는 단계 :: ', destination, record['elapsed_seconds'], flush=True)
