import argparse
import gc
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
parser.add_argument('--start', type=int, default=1)
parser.add_argument('--end', type=int, default=9999)
parser.add_argument('--redo', action='store_true')
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_1861_ep12'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
torch.set_num_threads(6)
torch.backends.cuda.matmul.allow_tf32 = True
assert torch.cuda.is_available()
local = snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-Base', cache_dir=str(base / '.tools/qwen3_models'), local_files_only=True)
print('12화 고정 나레이터 모델을 불러오는 단계 :: ',torch.cuda.get_device_name(),flush=True)
model = Qwen3TTSModel.from_pretrained(local, device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')
reference = root / p['voice_reference']
prompt = model.create_voice_clone_prompt(ref_audio=str(reference), ref_text=reference.with_suffix('.txt').read_text(encoding='utf-8').strip(), x_vector_only_mode=False)
remaining = [u for u in p['utterances'] if args.start <= u['id'] <= args.end and (args.redo or not (root/u['take']).exists())]
for u in remaining:
    pieces = []
    records = []
    began = time.perf_counter()
    for index, text in enumerate(u['parts']):
        path = root / f"audio/raw/u{u['id']:03d}_part{index+1:02d}_01.wav"
        seed = 1861000 + u['id']*10 + index + (100000 if args.redo else 0)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        print('12화 한 문장의 짧은 구절을 녹음하는 단계 :: ',u['id'],index+1,text,flush=True)
        with torch.inference_mode():
            wavs, rate = model.generate_voice_clone(text=text+('.' if index==len(u['parts'])-1 else ','), language='Korean', voice_clone_prompt=prompt, max_new_tokens=768)
        a = np.asarray(wavs[0], dtype=np.float32)
        assert a.ndim==1 and np.isfinite(a).all() and len(a)>.5*rate
        sf.write(str(path), a, rate, subtype='PCM_24')
        active = np.flatnonzero(np.abs(a)>.0006)
        assert len(active)
        lo = max(0,int(active[0])-round(.09*rate))
        hi = min(len(a),int(active[-1])+1+round(.24*rate))
        a = a[lo:hi]
        if index:
            pieces.append(np.zeros(round(.14*rate),dtype=np.float32))
        pieces.append(a)
        records.append({'part':index+1,'spoken':text,'raw':path.relative_to(root).as_posix(),'duration':len(a)/rate,'seed':seed,'retained_tail_seconds':.24,'inserted_comma_pause_before_seconds':.14 if index else 0})
        del wavs
        gc.collect()
    a = np.concatenate(pieces)
    duration = len(a)/rate
    assert duration < 35 and .45 < len(u['spoken'])/duration < 16,(u['id'],duration)
    target = root / u['take']
    sf.write(str(target),a,rate,subtype='PCM_24')
    target.with_suffix('.json').write_text(json.dumps({'id':u['id'],'spoken':u['spoken'],'reference':p['voice_reference'],'model':'Qwen/Qwen3-TTS-12Hz-1.7B-Base','duration_seconds':duration,'sample_rate':rate,'parts':records,'post_synthesis_speed':1.0,'pitch_processing':0,'elapsed_seconds':time.perf_counter()-began,'direct_audio_listening':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('12화 문장별 녹음을 보관하는 단계 :: ',u['id'],round(duration,2),flush=True)
    torch.cuda.empty_cache()
del model
gc.collect()
torch.cuda.empty_cache()
