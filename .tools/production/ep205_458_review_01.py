import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/shorts/scp_458_ep20_5'
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
model=WhisperModel('base',device='cpu',compute_type='int8',cpu_threads=6,local_files_only=True)
rows=[]
ff=str(base/'.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
for u in p['utterances']:
    raw=subprocess.run([ff,'-v','error','-i',str(root/u['take']),'-f','f32le','-ac','1','-ar','16000','pipe:1'],check=True,capture_output=True).stdout
    a=np.frombuffer(raw,dtype='<f4')
    sr=16000
    b=a.copy()
    segs,_=model.transcribe(b,language='ko',beam_size=5,temperature=0,condition_on_previous_text=False,word_timestamps=True)
    segs=list(segs)
    transcript=' '.join(s.text.strip() for s in segs)
    clean1=re.sub('[^가-힣A-Za-z0-9]','',u['spoken']).lower()
    clean2=re.sub('[^가-힣A-Za-z0-9]','',transcript).lower()
    row={'id':u['id'],'voice':u['voice'],'expected':u['spoken'],'recognized':transcript,
         'similarity':round(SequenceMatcher(None,clean1,clean2,autojunk=False).ratio(),4),
         'duration':len(a)/sr,'peak':float(np.max(np.abs(a))),'rms':float(np.sqrt(np.mean(a*a))),
         'words':[{'word':w.word,'start':w.start,'end':w.end} for s in segs for w in s.words]}
    rows.append(row)
    print('문장별 발화를 확인하는 단계 :: ',row['id'],row['similarity'],transcript,flush=True)
(root/'.production/speech_review_01.json').write_text(json.dumps({'engine':'faster-whisper base local CPU int8','direct_audio_listening':False,'utterances':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
