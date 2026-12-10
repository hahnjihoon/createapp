import json
import os
import time
from pathlib import Path

os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING','1')
import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/shorts/scp_1507'
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
torch.set_num_threads(6)
torch.backends.cuda.matmul.allow_tf32=True
assert torch.cuda.is_available()
model_id='Qwen/Qwen3-TTS-12Hz-1.7B-Base'
local=snapshot_download(model_id,cache_dir=str(base/'.tools/qwen3_models'),local_files_only=True)
print('기존 Qwen3 음색 모델을 불러오는 단계 :: ',model_id,flush=True)
model=Qwen3TTSModel.from_pretrained(local,device_map='cuda:0',dtype=torch.bfloat16,attn_implementation='sdpa')
reference=root/'references/voice_narrator_01.wav'
prompt=model.create_voice_clone_prompt(ref_audio=str(reference),ref_text=reference.with_suffix('.txt').read_text(encoding='utf-8').strip(),x_vector_only_mode=False)
remaining=[u for u in p['utterances'] if not (root/u['take']).exists()]
for offset in range(0,len(remaining),2):
    rows=remaining[offset:offset+2]
    seed=1507+rows[0]['id']
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    print('문장별 나레이션을 녹음하는 단계 :: ',[r['id'] for r in rows],flush=True)
    started=time.perf_counter()
    with torch.inference_mode():
        wavs,rate=model.generate_voice_clone(text=[r['spoken'] for r in rows],language=['Korean']*len(rows),voice_clone_prompt=[prompt[0]]*len(rows),max_new_tokens=1024)
    for row,a in zip(rows,wavs):
        a=np.asarray(a,dtype=np.float32)
        assert a.ndim==1 and len(a)>.4*rate and np.isfinite(a).all()
        active=np.flatnonzero(np.abs(a)>.0012)
        assert len(active)
        lo=max(0,int(active[0])-round(.08*rate))
        hi=min(len(a),int(active[-1])+1+round(.18*rate))
        samples=a[lo:hi]
        target=root/row['take']
        sf.write(str(target),samples,rate,subtype='PCM_24')
        target.with_suffix('.json').write_text(json.dumps({'id':row['id'],'voice':'narrator','text':row['spoken'],
            'model':model_id,'reference':'references/voice_narrator_01.wav','sample_rate':rate,'duration_seconds':len(samples)/rate,
            'batch_seed':seed,'batch_elapsed_seconds':time.perf_counter()-started,'speed_processing':1.0,
            'trim_leading_seconds':lo/rate,'trim_trailing_seconds':(len(a)-hi)/rate,'tail_padding_seconds':.18},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('문장 녹음을 보관하는 단계 :: ',row['id'],round(len(samples)/rate,2),flush=True)
