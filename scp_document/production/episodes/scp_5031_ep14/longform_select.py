import hashlib,json,sys
from pathlib import Path
import av
import numpy as np
from PIL import Image

base=Path(__file__).resolve().parents[4]
e=base/'scp_document/video/scp_5031_ep14'
r=e/'review/long03/motion'
plan=json.loads((e/'script/motion_plan_04.json').read_text(encoding='utf-8'))
decisions=json.loads((r/'decisions.json').read_text(encoding='utf-8'))
accepted={}
details={}
for i,q in enumerate(plan,1):
    if str(i) not in decisions:
        assert '--partial' in sys.argv,i
        continue
    shot=q['id']
    source=e/q['image']
    f=e/'motion'/f"{shot}_seed{q['seed']}_{q['frames']}f.mp4"
    meta=json.loads(f.with_suffix('.json').read_text(encoding='utf-8'))
    assert meta['source_sha256']==hashlib.sha256(source.read_bytes()).hexdigest() and meta['decode_passed']
    assert meta['prompt_sha256']==q['prompt_sha256'] and meta['seed']==q['seed'] and meta['fps']==24
    assert (r/(shot+'.jpg')).is_file()
    dec=decisions[str(i)]
    details[source.stem]={'shot':shot,'source':q['image'],'candidate':f.name,'six_frame_review':str(r/(shot+'.jpg')),'selection':dec}
    if isinstance(dec,str):
        continue
    lo,hi=dec
    if not hi:
        hi=q['frames']
    assert 0<=lo<hi<=q['frames'] and hi-lo>=36
    sha=hashlib.sha256(f.read_bytes()).hexdigest()
    info=r/(shot+'.inspection.json')
    if info.is_file():
        stats=json.loads(info.read_text(encoding='utf-8'))
        assert stats['sha256']==sha
    else:
        stats={'sha256':sha,'frames':[]}
        last=None
        with av.open(str(f)) as c:
            for k,frame in enumerate(c.decode(video=0)):
                assert frame.width==960 and frame.height==544
                a=np.ndarray((544,frame.planes[0].line_size),np.uint8,buffer=frame.planes[0])[::6,:960:6].astype('float32')
                assert a.std()>2
                diff=0 if last is None else float(np.mean(abs(a-last)))
                stats['frames'].append(dict(number=k,delta=diff,std=float(a.std())))
                last=a
        assert len(stats['frames'])==q['frames']
        info.write_text(json.dumps(stats,indent=2),encoding='utf-8')
    peak=max(stats['frames'][lo+1:hi],key=lambda a:a['delta'])
    if peak['delta']>7:
        print('큰 움직임이 있는 프레임을 확인하는 단계 :: ',shot,peak,flush=True)
    accepted[source.stem]=dict(file=f.relative_to(e).as_posix(),sha256=sha,trim_start=lo/24,trim_end=hi/24,
        duration=(hi-lo)/24,fps=24,visual_review='accepted',native_generated_motion=True,narration_modified=False,
        source_sha256=meta['source_sha256'],selected_frame_range=[lo,hi-1],reverse_action=shot in ['insert_04_03','insert_11_05'])
    if shot=='insert_03_04':
        accepted[source.stem]['picture_crop']=[800,450,88,0]
(r/'selection_report.json').write_text(json.dumps(details,ensure_ascii=False,indent=2),encoding='utf-8')
(e/'motion/accepted_03.json').write_text(json.dumps(accepted,ensure_ascii=False,indent=2),encoding='utf-8')
print('변형이 없는 동작 구간을 확정하는 단계 :: ',len(accepted),len(details),flush=True)
