import json,math,subprocess
from pathlib import Path
import numpy as np

base=Path(__file__).resolve().parents[4]
e=base/'scp_document/video/scp_5031_ep14'
w=e/'work/long03'
ff=base/'.tools/bin/ffmpeg.exe'
layers={'door_light':(338,178,424),'guard_light':(200,178,442),'window_light':(133,183,449),
        'tray_light':(201,177,445),'hand_light':(640,239,0),
        'flame_side':(286,222,14),'flame_front':(480,291,26),'flame_wide':(633,214,4),
        'wick_smoke':(466,143,0)}
for name,(cx,cy,d) in layers.items():
    dest=w/(name+'.mov')
    if dest.is_file():
        continue
    out=w/(name+'.part.mov')
    image=np.zeros((540,960,4),np.uint8)
    cmd=[str(ff),'-y','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgba','-s','960x540','-r','30','-i','pipe:0','-c:v','qtrle','-an','-pix_fmt','argb',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        if d>=400:
            y,x=np.ogrid[:540,:960]
            halo=np.exp(-((x-cx)/34)**2-((y-cy)/28)**2)
            wall=np.exp(-((x-cx)/86)**2-((y-cy)/70)**2)
            reflection=np.exp(-((x-cx)/18)**2-((y-d)/64)**2)
            lens=np.exp(-((x-cx)/9.2)**6-((y-cy)/7.5)**6)
            on=(90*halo+18*wall+22*reflection).astype('float32')
            off=(195*lens+33*halo+42*reflection).astype('float32')
        if name=='hand_light':
            y,x=np.ogrid[:540,:960]
            beam=np.exp(-((x-645)/126)**6-((y-237)/99)**4)
            image[:,:,:3]=[9,10,10]
        if name=='wick_smoke':
            u,v=np.ogrid[cy:-1:-1,-90:141]
            age=u/89
            cloud=image[:cy+1,cx-90:cx+141]
            cloud[:,:,:3]=[212,201,183]
        if name.startswith('flame_'):
            r=d*6
            x0,x1,y0,y1=cx-r,cx+r,cy-r,cy+r
            y,x=np.ogrid[-r:r,-r:r]
            aura=np.exp(-((x/d)**2+(y/d)**2)/4)
            candle=image[y0:y1,x0:x1]
            candle[:,:,:3]=[255,171,58]
        for i in range(265):
            time=i/30
            if d>=400:
                phase=(time+.61)%2.87
                power=min(1,max(0,(.57-abs(phase-1.23))/.22))
                image[:,:,:3]=[26,20,15] if power>.21 else [255,145,32]
                image[:,:,3]=(off*power if power>.21 else on*(.49+.32*math.sin(time*5.31))*(1-power/.21)).astype(np.uint8)
            if name=='hand_light':
                turn=max(0,min(1,(time-.26)/2.55))
                image[:,:,3]=np.rint(251*beam*(1-turn*turn*(3-2*turn))).astype(np.uint8)
            if name=='wick_smoke':
                born=time-age
                center=age*(13+15*np.cos(2.51*born)+8*np.sin(4.22*born+.3*age))
                thickness=1.7+4.7*age
                curl=age*(4.55*np.sin(6.78*born+1.6*age)+3*np.cos(3.35*born))
                density=.56*np.exp(-((v-center)/thickness)**2)
                density+=.24*np.exp(-((v-center-curl)/(1.15+age*1.47))**2)
                density+=.21*np.exp(-((v-center+curl*.69)/(1.6+age*1.35))**2)
                cloud[:,:,3]=(110*density*np.exp(-1.03*age)*np.clip(1.1-born*.218,0,1)).astype(np.uint8)
            if name.startswith('flame_'):
                breath=.53*math.sin(time*8.1)+.34*math.sin(time*13.9+1.56)+.13*math.sin(time*29.6)
                glint=.44*math.sin(7.7*time+.44)+.34*math.sin(19.5*time)+.22*math.sin(14.9*time)
                tip=np.exp(-((x+breath*np.minimum(0,y)*.34)/(.27*d))**2-((y+.52*d)/(.83*d+.23*glint*d))**4)
                candle[:,:,3]=np.minimum(213,(37+12*glint)*aura+162*tip).astype(np.uint8)
                candle[:,:,1]=171+np.rint(tip*67).astype(np.uint8)
                candle[:,:,2]=58+np.rint(tip*153).astype(np.uint8)
            proc.stdin.write(image.tobytes())
        proc.stdin.close()
        assert proc.wait()==0
    out.replace(dest)
    print('경고등과 관찰창 및 촛불의 국소 조명을 저장하는 단계 :: ',name,flush=True)
(w/'lighting.json').write_text(json.dumps(dict(sources=layers,duration_frames=265,rate=30,warping=False),indent=2),encoding='utf-8')
