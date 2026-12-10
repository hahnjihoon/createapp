import gc
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING','1')
import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/shorts/scp_458_ep20_5'
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
stage=sys.argv[1]
torch.set_num_threads(6)
torch.backends.cuda.matmul.allow_tf32=True
assert torch.cuda.is_available()
models=base/'.tools/qwen3_models'

if stage=='profiles':
    model_id='Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
    local=snapshot_download(model_id,cache_dir=str(models),local_files_only=True)
    print('EP20.5 음색 설계 모델을 불러오는 단계 :: ',model_id,flush=True)
    model=Qwen3TTSModel.from_pretrained(local,device_map='cuda:0',dtype=torch.bfloat16,attn_implementation='sdpa')
    for role,config in p['voices'].items():
        target=root/f'references/voice_{role}_01.wav'
        transcript=target.with_suffix('.txt')
        if target.exists() and transcript.exists():
            continue
        torch.manual_seed(config['seed'])
        torch.cuda.manual_seed_all(config['seed'])
        print('EP20.5 인물별 기준 음색을 합성하는 단계 :: ',role,flush=True)
        with torch.inference_mode():
            wavs,rate=model.generate_voice_design(text=config['reference_text'],language='Korean',instruct=config['description'],max_new_tokens=1024)
        samples=np.asarray(wavs[0],dtype=np.float32)
        assert samples.ndim==1 and len(samples)>rate and np.isfinite(samples).all()
        sf.write(str(target),samples,rate,subtype='PCM_24')
        transcript.write_text(config['reference_text']+'\n',encoding='utf-8')
        target.with_suffix('.json').write_text(json.dumps({'model':model_id,'role':role,'text':config['reference_text'],'description':config['description'],'seed':config['seed'],'sample_rate':rate,'seconds':len(samples)/rate,'speed_processing':1.0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('EP20.5 기준 음색을 보관하는 단계 :: ',role,round(len(samples)/rate,2),flush=True)
    del model
    gc.collect()
    torch.cuda.empty_cache()

if stage=='takes':
    model_id='Qwen/Qwen3-TTS-12Hz-1.7B-Base'
    local=snapshot_download(model_id,cache_dir=str(models),local_files_only=True)
    print('EP20.5 고정 음색 합성 모델을 불러오는 단계 :: ',model_id,flush=True)
    model=Qwen3TTSModel.from_pretrained(local,device_map='cuda:0',dtype=torch.bfloat16,attn_implementation='sdpa')
    prompts={}
    vectors={}
    for role in p['voices']:
        reference=root/f'references/voice_{role}_01.wav'
        prompts[role]=model.create_voice_clone_prompt(ref_audio=str(reference),ref_text=reference.with_suffix('.txt').read_text(encoding='utf-8').strip(),x_vector_only_mode=False)
        vectors[role]=prompts[role][0].ref_spk_embedding.float().flatten()
    scores={}
    roles=list(vectors)
    for i,left in enumerate(roles):
        for right in roles[i+1:]:
            scores[left+' / '+right]=float(torch.nn.functional.cosine_similarity(vectors[left],vectors[right],dim=0))
    (root/'.production/voice_separation_01.json').write_text(json.dumps({'reference_speaker_cosines':scores,'profiles':p['voices'],'post_pitch_shifting':False,'direct_audio_listening':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    remaining=[row for row in p['utterances'] if not (root/row['take']).exists()]
    for offset in range(0,len(remaining),2):
        rows=remaining[offset:offset+2]
        seed=458+offset
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        print('EP20.5 문장과 대사를 고정 음색으로 녹음하는 단계 :: ',[(row['id'],row['voice']) for row in rows],flush=True)
        started=time.perf_counter()
        with torch.inference_mode():
            wavs,rate=model.generate_voice_clone(text=[row['spoken'] for row in rows],language=['Korean']*len(rows),voice_clone_prompt=[prompts[row['voice']][0] for row in rows],max_new_tokens=1024)
        assert len(wavs)==len(rows)
        for row,samples in zip(rows,wavs):
            samples=np.asarray(samples,dtype=np.float32)
            assert samples.ndim==1 and len(samples)>.4*rate and np.isfinite(samples).all()
            active=np.flatnonzero(np.abs(samples)>.0012)
            assert len(active)
            lo=max(0,int(active[0])-round(.08*rate))
            hi=min(len(samples),int(active[-1])+1+round(.16*rate))
            samples=samples[lo:hi]
            target=root/row['take']
            sf.write(str(target),samples,rate,subtype='PCM_24')
            target.with_suffix('.json').write_text(json.dumps({'id':row['id'],'voice':row['voice'],'text':row['spoken'],'model':model_id,'reference':f'references/voice_{row["voice"]}_01.wav','sample_rate':rate,'duration_seconds':len(samples)/rate,'batch_seed':seed,'batch_elapsed_seconds':time.perf_counter()-started,'speed_processing':1.0,'trim_leading_seconds':lo/rate,'trim_trailing_seconds':(len(wavs[rows.index(row)])-hi)/rate,'tail_padding_seconds':.16},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print('EP20.5 문장 녹음을 보관하는 단계 :: ',row['id'],row['voice'],round(len(samples)/rate,2),flush=True)
