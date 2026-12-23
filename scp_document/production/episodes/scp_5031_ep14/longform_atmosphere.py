import math,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

E=Path(__file__).resolve().parents[4]/'scp_document/video/scp_5031_ep14'
W=E/'work/long03'
W.mkdir(exist_ok=True,parents=True)
ff=Path(__file__).resolve().parents[4]/'.tools/bin/ffmpeg.exe'
assets={'pan':(436,284,283,176),'pot':(464,397,271,232),'spaghetti':(458,187,160,147),
        'side':(320,199,158,173),'sunlight':(437,52,355,468),'dust':(546,51,283,462),'warm':(401,36,263,448)}
for serial,(name,(x,y,spread,height)) in enumerate(assets.items()):
    output=W/f'{name}.mov'
    if output.is_file():
        continue
    tmp=W/f'{name}_progress.mov'
    seed=503135+serial
    rng=np.random.default_rng(seed)
    cmd=[str(ff),'-y','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgba','-s','960x540','-r','30','-i','pipe:0','-c:v','qtrle','-an','-pix_fmt','argb',str(tmp)]
    motes=name in ['dust','sunlight','warm']
    streams=[(rng.uniform(-spread,spread),rng.uniform(0,2*math.pi),rng.uniform(.4,1.4),rng.uniform(0,1),rng.uniform(.7,1.5)) for _ in range(34 if motes else 26)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for frame in range(265):
            t=frame/30
            matte=Image.new('L',(960,540))
            draw=ImageDraw.Draw(matte)
            for u,phase,speed,age0,depth in streams:
                if motes:
                    age=(age0+t*speed/36)%1
                    px=x+u-6*t*depth+9*math.sin(t*.4+phase)
                    py=y+age*height+6*math.sin(t*.7+phase)
                    size=depth*.7
                    opacity=int((26 if name=='dust' else 39)*(.75+.25*math.sin(phase+t*.9))*math.sin(age*math.pi))
                    draw.ellipse((px-size,py-size,px+size,py+size),fill=opacity)
                else:
                    age=(age0+t*speed/3.8)%1
                    px=x+u+age*(t*2+12*math.sin(phase+t*1.1))+9*math.sin(age*4+phase+t*.57)
                    py=y-height*age**1.17
                    size=depth*(6+age*16)
                    opacity=int((16 if name=='pan' else 12)*math.sin(age*math.pi)**1.4)
                    draw.ellipse((px-size,py-size*2.6,px+size,py+size*2.6),fill=opacity)
            matte=matte.filter(ImageFilter.GaussianBlur(.64 if motes else 7.5))
            picture=Image.new('RGBA',(960,540),(255,242,212,0) if name in ('sunlight','warm') else (222,225,222,0))
            picture.putalpha(matte)
            proc.stdin.write(picture.tobytes())
        proc.stdin.close()
        assert proc.wait()==0
    tmp.replace(output)
    print('화면과 분리한 공간 입자와 수증기를 저장하는 단계 :: ',name,seed,flush=True)
(W/'atmosphere.json').write_text(json.dumps({'layers':assets,'seeds_start':503135,'rate':30,'duration_frames':265,'image_warp':False},indent=2),encoding='utf-8')
