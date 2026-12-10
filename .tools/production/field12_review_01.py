import argparse
import hashlib
import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

parser=argparse.ArgumentParser()
parser.add_argument('--end',type=int,default=9999)
parser.add_argument('--redo',action='store_true')
parser.add_argument('--model',default='base',choices=['base','small'])
parser.add_argument('--flagged',action='store_true')
args=parser.parse_args()
base=Path(__file__).resolve().parents[2]
root=base/'scp_document/video/scp_1861_ep12'
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
model=WhisperModel(args.model,device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
ff=str(base/'.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
out=root/('.production/speech_review_small_01.json' if args.model=='small' else '.production/speech_review_01.json')
flagged=None
if args.flagged:
    first=json.loads((root/'.production/speech_review_01.json').read_text(encoding='utf-8'))
    flagged={r['id'] for r in first['utterances'] if r['similarity']<.95}
old=json.loads(out.read_text(encoding='utf-8'))['utterances'] if out.exists() else []
rows={r['id']:r for r in old}
for u in p['utterances']:
    if u['id']>args.end or not (root/u['take']).exists():
        continue
    if flagged is not None and u['id'] not in flagged:
        continue
    audio_hash=hashlib.sha256((root/u['take']).read_bytes()).hexdigest()
    if u['id'] in rows and not args.redo and rows[u['id']].get('audio_sha256')==audio_hash and rows[u['id']]['expected']==u['spoken']:
        continue
    raw=subprocess.run([ff,'-v','error','-i',str(root/u['take']),'-f','f32le','-ac','1','-ar','16000','pipe:1'],check=True,capture_output=True).stdout
    a=np.frombuffer(raw,dtype='<f4')
    segs,_=model.transcribe(a.copy(),language='ko',beam_size=5,temperature=0,condition_on_previous_text=False,word_timestamps=True)
    segs=list(segs)
    text=' '.join(s.text.strip() for s in segs)
    expected=re.sub('[^가-힣A-Za-z0-9]','',u['spoken']).lower()
    actual=re.sub('[^가-힣A-Za-z0-9]','',text).lower()
    rows[u['id']]={'id':u['id'],'expected':u['spoken'],'recognized':text,'similarity':round(SequenceMatcher(None,expected,actual,autojunk=False).ratio(),4),'duration':len(a)/16000,'peak':float(np.max(np.abs(a))),'rms':float(np.sqrt(np.mean(a*a))),'words':[{'word':w.word,'start':w.start,'end':w.end} for s in segs for w in s.words]}
    rows[u['id']]['audio_sha256']=audio_hash
    out.write_text(json.dumps({'engine':'faster-whisper '+args.model+' local CPU int8','direct_audio_listening':False,'utterances':sorted(rows.values(),key=lambda x:x['id'])},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('12화 문장 발화 내용을 자동 확인하는 단계 :: ',u['id'],rows[u['id']]['similarity'],text,flush=True)
