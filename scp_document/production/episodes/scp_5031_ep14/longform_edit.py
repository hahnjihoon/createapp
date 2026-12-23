import json, hashlib, sys
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.optimize import minimize, LinearConstraint
BASE=Path(__file__).resolve().parents[4]
E=BASE/'scp_document/video/scp_5031_ep14'
W=E/'work/long03'
R=E/'review/long03'
t=json.loads((W/'speech.json').read_text(encoding='utf-8'))
motions={}
for file in ['accepted','accepted_02_extra','accepted_03']:
    path=E/'motion'/(file+'.json')
    if path.is_file():
        motions.update(json.loads(path.read_text(encoding='utf-8')))
source={row['id']:row for row in json.loads((E/'script/image_manifest.json').read_text(encoding='utf-8'))}
for p in [E/'images/creature_reference.png',*sorted((E/'images').glob('insert*.png'))]:
    with Image.open(p) as im:
        assert 1.705<im.width/im.height<1.86,(p,im.size)
        im.verify()
    source[p.stem]={'id':p.stem,'file':p.relative_to(E).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
        'generator':'image_gen','prompt':str(E/'script'/(p.stem+'.prompt.request.json')),'size':list(im.size)}
(E/'script/long03/image_manifest.json').write_text(json.dumps(list(source.values()),ensure_ascii=False,indent=2),encoding='utf-8')
cuts=Path(__file__).with_name('longform_cuts.txt').read_text(encoding='utf-8').split('@')[1:]
assert len(cuts)==14
for sc,chapter in zip(t['scenes'],cuts):
    lines=chapter.strip().splitlines()
    n=int(lines[0])
    assert n==sc['scene'] and len(lines)-1==len(sc['cue_frames']),n
    starts=[int(cue+round(30*float(line.split()[0]))) for line,cue in zip(lines[1:],sc['cue_frames'])]
    starts[0]=sc['first']
    starts.append(sc['last'])
    shots=[]
    for k,line in enumerate(lines[1:]):
        specs=line.split()[1:]
        for j,spec in enumerate(specs):
            label,_,opt=spec.partition(':')
            at=starts[k]+round((starts[k+1]-starts[k])*j/len(specs))
            direction=label[-1] if label[-1] in ['<','>'] else ('>' if (len(shots)+n)%3 else '<')
            move='!' in label
            label=label.rstrip('<>!')
            if label=='ref':
                asset='creature_reference'
            else:
                ns,part=label.split('.') if '.' in label else (str(n),label)
                typ='insert' if part.startswith('i') else 'scene'
                asset=f'{typ}_{int(ns):02}_{int(part.lstrip("i")):02}'
            info=source[asset]
            zoom,fx,fy=map(float,opt.split(',')) if opt else (1,.5,.5)
            motion=motions.get(asset) if move else None
            if motion and (asset=='scene_12_04' or motion.get('duration',0)<1.5):
                assert asset=='scene_12_04'
            maxframes=round(min(8.6,(min(4.7083333,motion['duration']) if asset=='scene_12_04' else motion['duration'])*1.35)*30) if motion else 244
            if asset=='scene_01_02':
                maxframes=64
            if asset=='scene_14_04':
                maxframes=100
            if asset in ['scene_01_01','scene_06_01','scene_05_02','scene_12_04','scene_02_03']:
                minframes={'scene_01_01':180,'scene_06_01':210,'scene_05_02':180,'scene_12_04':171,'scene_02_03':150}[asset]
                if zoom>1:minframes=82
            else:
                minframes=65 if len(specs)>1 else 88
            if asset=='scene_12_04':
                at=starts[k+1]-183
            local='steam' if asset=='scene_08_01' and zoom==1 else None
            if not motion:
                if asset=='insert_07_02':local='pan'
                if asset in ['insert_07_03','insert_08_01','insert_08_03','insert_08_06']:local='pot'
                if asset in ['insert_08_02','insert_08_04','insert_11_04']:local='spaghetti'
                if asset=='scene_08_04':local='side'
                if asset in ['insert_05_06','scene_01_04','scene_03_03','insert_01_05','scene_14_01','insert_01_01','scene_14_02']:local='dust'
                if asset in ['insert_09_02','insert_09_06','scene_09_05','scene_09_03','insert_09_05','scene_14_05','insert_14_02','insert_14_03','insert_14_04']:local='sunlight'
                if asset in ['insert_11_11','insert_10_01','scene_10_01','scene_10_04','insert_10_05','scene_11_05','scene_13_03','insert_13_04']:local='warm'
            lock_wide=zoom==1 and asset in {
                'scene_01_05','creature_reference','scene_03_01','scene_03_05','scene_04_02','scene_05_05',
                'scene_06_02','scene_06_03','scene_07_02','scene_08_05','scene_09_05','scene_10_04','scene_10_05',
                'insert_11_09','scene_12_03','insert_12_09','scene_13_02','scene_14_05'}
            if lock_wide and not local and not motion:
                local='dust' if n<7 else 'warm'
            if zoom==1 and not motion:
                lights={'scene_01_01':'door_light','scene_01_05':'guard_light','scene_01_03':'hand_light',
                    'scene_03_04':'window_light','scene_04_02':'tray_light','scene_12_02':'flame_side',
                    'insert_12_08':'flame_front','scene_12_03':'flame_wide','insert_12_11':'wick_smoke'}
                if asset in lights:
                    lock_wide=True
                    local=lights[asset]
            shots.append(dict(locked_wide=lock_wide,asset_id=asset,scene=n,shot=len(shots)+1,id=f'long_{n:02}_{len(shots)+1:02}',ideal_first=at,
                first=at,image=str(E/info['file']),image_sha256=info['sha256'],source_motion=motion,local_motion=local,
                angle=[zoom,fx,fy,direction],minframes=min(minframes,maxframes),maxframes=maxframes,cue=k+1))
    lower=np.array([q['minframes'] for q in shots])
    upper=np.array([q['maxframes'] for q in shots])
    length=sc['last']-sc['first']
    assert lower.sum()<=length<=upper.sum(),(n,length,lower.sum(),upper.sum(),len(shots))
    target=np.array([q['ideal_first'] for q in shots[1:]],float)-sc['first']
    initial=lower+(upper-lower)*((length-sum(lower))/sum(upper-lower))
    A=np.tril(np.ones((len(shots)-1,len(shots))))
    constraints=LinearConstraint(np.ones((1,len(shots))),length,length)
    result=minimize(lambda x:np.sum(((A@x-target)/30)**2),initial,
        jac=lambda x:A.T@(A@x-target)/450,method='SLSQP',bounds=list(zip(lower,upper)),
        constraints=constraints,options={'ftol':1e-9,'maxiter':500})
    assert result.success,result
    points=np.rint(np.r_[0,np.cumsum(result.x)]).astype(int)+sc['first']
    for q,a,b in zip(shots,points[:-1],points[1:]):
        q['first'],q['last']=int(a),int(b)
        assert q['minframes']<=b-a<=q['maxframes']
        if abs(a-q['ideal_first'])>65:
            print('동작 길이에 맞춰 컷 시작을 조정하는 단계 :: ',q['id'],q['asset_id'],round((a-q['ideal_first'])/30,2))
    t['shots']+=shots
    print('장면의 컷 위치와 발화 기준을 확인하는 단계 :: ',n,len(shots),round(length/30,2),round(max(np.diff(points))/30,2))
assert t['shots'][0]['first']==0 and t['shots'][-1]['last']==t['body_frames']
assert all(x['last']==y['first'] for x,y in zip(t['shots'],t['shots'][1:]))
assert all(q['last']-q['first']>=45 for q in t['shots'])
(E/'timeline/timeline_03.json').write_text(json.dumps(t,ensure_ascii=False,indent=2),encoding='utf-8')
print('장편 영상의 최종 컷을 배치하는 단계 :: ',len(t['shots']),sum(bool(q['source_motion']) for q in t['shots']),len(set(q['asset_id'] for q in t['shots'])))
