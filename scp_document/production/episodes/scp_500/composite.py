from pathlib import Path
import json,math,subprocess,sys
import numpy as np
base=Path(__file__).resolve().parents[4]
ep=base/'scp_document/shorts/scp_500'
sys.path.insert(0,str(ep/'work/pydeps'))
import cv2 as cv
cv.setNumThreads(3)
ff=str(base/'.tools/bin/ffmpeg.exe')
W,H=1080,1920
edit=json.loads((ep/'timeline/edit.json').read_text(encoding='utf8'))
for row in edit:
    key=row['shot']
    if len(sys.argv)>1 and key not in sys.argv[1:]:continue
    print("장면별 동작과 효과를 합성하는 단계 :: ",key,flush=True)
    count=row['end']-row['start']
    rng=np.random.default_rng(50000+row['start'])
    dest=ep/'work'/f'cut_{key}.mp4'
    clip=None
    if 'motion_video' in row:
        clip=cv.VideoCapture(str(ep/'motion'/row['motion_video']))
        assert clip.isOpened() and clip.get(cv.CAP_PROP_FRAME_COUNT)>row['source_end']
        ok,first=clip.read()
        assert ok
        ok,nxt=clip.read()
        current=0
        indices=np.linspace(0,row['source_end'],count)
        if key=='03':
            indices=np.interp(np.arange(count),[0,20,44,55,78,113,count-1],[0,4,10,20,30,47,83])
            shelf=[]
            for j in range(21):
                clip.set(cv.CAP_PROP_POS_FRAMES,j)
                shelf.append(clip.read()[1])
            clip.set(cv.CAP_PROP_POS_FRAMES,2)
            split=np.linspace(0,1,14,dtype=np.float32)[:,None,None]
        orig=cv.imread(str(ep/'images'/f'{key}.png'))
        orig=cv.resize(orig,(W,H),interpolation=cv.INTER_LANCZOS4)
    else:
        orig=cv.imread(str(ep/'work/end.png' if key=='end' else ep/'images'/f'{key}.png'))
        orig=cv.resize(orig,(W,H),interpolation=cv.INTER_LANCZOS4)
    if key in ['02','10']:
        y,x=np.mgrid[0:H,0:540].astype(np.float32)
        surface=20+np.exp(-((x-221-.24*y)/142)**2)*44+np.exp(-((x+205-.17*y)/156)**2)*28
        surface+=9*np.sin(x/114+y/85)+15*np.exp(-((y-856)/312)**2)
        grain=rng.normal(0,1,x.shape).astype(np.float32)
        surface+=cv.GaussianBlur(grain,(27,1),6)*11+grain*1.9
        for pos,width in [(30,10),(368,14),(485,12),(501,24),(534,6)]:
            surface[:,pos:pos+width]*=np.interp(np.arange(width)/width,[0,.08,.25,.4,.71,.9,1],[1.87,.44,.22,.41,.48,2.11,.36])[None,:]
        panel=np.uint8(np.clip(surface[:,:,None]*[1.17,1.04,.83],0,255))
        bolt_y=[332,906,1480]
        for cy in bolt_y:
            for side in [-1,1]:
                yy=cy+side*123
                cv.line(panel,(41,yy),(478,yy),(17,14,13),5)
                cv.line(panel,(41,yy+3),(478,yy+3),(95,84,71),1)
                for xx in [85,444]:
                    yy1=cy+side*168
                    for r,c in [(16,(76,62,56)),(15,(9,6,4)),(11,(81,76,65)),(8,(24,20,16))]:
                        cv.circle(panel,(xx,yy1),r,c,-1,cv.LINE_AA)
                    cv.ellipse(panel,(xx,yy1),(11,11),0,168,275,(185,162,137),2,cv.LINE_AA)
            cv.rectangle(panel,(0,cy-85),(456,cy+91),(12,10,8),-1)
            cv.rectangle(panel,(0,cy-84),(455,cy+90),(57,47,35),3)
            cv.rectangle(panel,(0,cy-77),(446,cy+83),(6,5,4),-1)
            for q in [0,351]:
                for j in range(-85,86):
                    amp=int(np.interp(j,[-85,-80,-50,-47,-38,0,45,48,71,85],[20,68,39,140,63,55,27,62,23,11]))
                    cv.line(panel,(q,cy+j),(q+70,cy+j),(amp+6,amp,int(amp*.87)))
                cv.line(panel,(q+71,cy-76),(q+71,cy+81),(12,10,6),3)
        steel=np.interp(np.arange(108),[0,2,5,22,30,34,38,44,50,57,84,96,101,107],[7,26,53,86,98,206,162,92,45,26,41,73,36,8])
        pin=np.uint8(np.clip((steel[:,None]+rng.normal(0,2,(108,346)))[:,:,None]*[1.12,1,.87],0,255))
        pin[:,-15:]=np.uint8(pin[:,-15:]*np.linspace(.21,.95,15)[None,:,None])
        pin[:,-3:]=np.uint8(pin[:,-3:]*.3)
        for r in [34,39,96,103,161,166]:
            pin[:,r:r+3]//=3
    if key in ('04','07'):
        clusters=[(468,870,10,127),(398,830,6,110),(337,811,7,99),(285,785,5,89)] if key=='04' else [(590,715,9,128),(633,595,6,95),(253,714,10,121),(190,864,6,82),(142,974,9,95),(324,1060,5,73)]
        centers=np.float32([[x0,y0] for x0,y0,m,h in clusters])
        prev=cv.cvtColor(orig,cv.COLOR_BGR2GRAY)
        shards=[]
        for idxc,(px,py,nc,mh) in enumerate(clusters):
            for j in range(nc):
                tilt=rng.uniform(-1.24,.57)
                if key=='07' and idxc<2:tilt=rng.uniform(-1.73,-.46)
                length=rng.uniform(.4,1)*mh
                radius=rng.uniform(.125,.20)*length
                phase=rng.uniform(0,6.28)
                delay=rng.uniform(.07,.37)+.095*idxc if key=='04' else rng.uniform(.04,.27)+.062*idxc
                shards.append((idxc,rng.uniform(-29,32),rng.uniform(-12,21),tilt,radius,length,phase,delay))
        shards.sort(key=lambda s:s[0]*100-s[5]+s[2])
    if key=='08':
        dust=rng.uniform([0,200,1,0,0],[910,1500,4,6.28,1],(128,5))
    command=[ff,'-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','pipe:0','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','12','-threads','5','-g','90','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',str(dest)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    for n in range(count):
        u=n/(count-1)
        t=n/30
        q=u*u*(3-2*u)
        if key=='end':
            im=cv.convertScaleAbs(orig,alpha=min(1,n/8))
        elif key in ('02','10'):
            progress=np.clip((t-.42)/1.44 if key=='02' else (4.51-t)/1.49,0,1)
            progress=progress*progress*(3-2*progress)
            dx=round(540*progress)
            z=1+.32*q if key=='02' else 1+.50*(1-q)
            cx=540 if key=='02' else 510
            cy=900 if key=='02' else 861
            matrix=np.float32([[z,0,(1-z)*cx],[0,z,(1-z)*cy]])
            im=cv.warpAffine(orig,matrix,(W,H),flags=cv.INTER_CUBIC)
            if key=='02':
                light=np.interp(t,[0,.43,.67,1.02,2.36,3.95],[.13,.23,.39,.90,1.04,1.09])
            else:
                light=np.interp(t,[0,2.59,3.34,4.19,4.4,4.52],[1.07,.99,.79,.52,.13,0])
            im=cv.convertScaleAbs(im,alpha=light)
            if dx<540:
                dpanel=panel.copy()
                for j,cy0 in enumerate(bolt_y):
                    pos=np.clip(((t if key=='02' else 5.06-t)-.105*j)/.155,0,1)
                    pos=pos*pos*(3-2*pos)
                    shift=round(190*pos)
                    dpanel[cy0-54:cy0+54,71:351-shift]=pin[:,shift:280]
                    clr=(148,178,76) if pos>.8 else (29,47,203)
                    for r in range(15,3,-1):
                        cv.circle(dpanel,(388,cy0),r,tuple(int(c*(1-r/19)**2) for c in clr),-1,cv.LINE_AA)
                    cv.circle(dpanel,(388,cy0),5,clr,-1,cv.LINE_AA)
                for k in range(0,min(107,dx),3):
                    shade=.15+.85*k/107
                    im[:,540-dx+k:543-dx+k]=cv.convertScaleAbs(im[:,540-dx+k:543-dx+k],alpha=shade)
                    im[:,537+dx-k:540+dx-k]=cv.convertScaleAbs(im[:,537+dx-k:540+dx-k],alpha=shade)
                im[:,:540-dx]=dpanel[:,dx:]
                im[:,540+dx:]=dpanel[:,dx:][:,::-1]
            if key=='10' and t>=4.51:
                im=cv.convertScaleAbs(im,alpha=float(np.clip((4.94-t)/.43,0,1)))
        else:
            idx=indices[n]
            while current<int(idx):
                first=nxt
                ok,nxt=clip.read()
                if not ok:nxt=first
                current+=1
            frame=cv.addWeighted(first,1-(idx-current),nxt,idx-current,0)
            if key=='03' and 10<idx<20:
                v=(idx-10)/10
                top=shelf[17].copy()
                dy0=round(31*v**2)
                bottom=cv.copyMakeBorder(shelf[9][0:960-dy0],dy0,0,0,0,cv.BORDER_REFLECT101)
                bottom[410:494+dy0,217:423]=top[466:467,217:423]
                frame[:460]=top[:460]
                frame[460:474]=np.uint8(top[460:474]*(1-split)+bottom[460:474]*split)
                frame[474:]=bottom[474:]
                pc=(round(291-26*v),round(454+140*v*v))
                tile=frame.copy()
                for layer in range(16,-1,-1):
                    shade=int(168-5.5*layer)
                    cv.ellipse(tile,(pc[0],pc[1]+layer-6),(32,round(23-6*np.sin(v*3.14))),-32+39*v,0,360,(int(shade*.19),int(shade*.14),shade),-1,cv.LINE_AA)
                cv.ellipse(tile,(pc[0]-4,pc[1]-14),(24,9),-32+39*v,0,180,(53,44,201),-1,cv.LINE_AA)
                roi=np.s_[pc[1]-46:pc[1]+46,pc[0]-40:pc[0]+40]
                frame[roi]=cv.GaussianBlur(tile[roi],(5,11),1.22,sigmaY=2.7)
            im=cv.resize(frame[:,2:-2],(W,H),interpolation=cv.INTER_CUBIC)
            im=cv.addWeighted(im,1.32,cv.GaussianBlur(im,(7,7),1.44),-.32,0)
            if key in ('04','07'):
                cur=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
                if n:
                    moved,good,errs=cv.calcOpticalFlowPyrLK(prev,cur,centers,None,winSize=(71,71),maxLevel=2)
                    centers+=np.clip(moved-centers,-7,7)*good
                prev=cur
                crystal=im.copy()
                for idxc,offx,offy,tilt,r,length,phi,delay in shards:
                    scale=float(np.clip(((u if key=='04' else 1-u)-delay)/.34,0,1))
                    if scale<.02:continue
                    scale=scale**2*(3-2*scale)
                    bx,by=centers[idxc]
                    bx+=offx
                    by+=offy
                    depth=.24
                    ring=np.arange(6)*np.pi/3+phi
                    xv=np.r_[np.cos(ring)*r,np.cos(ring)*r*.96,0]*math.sqrt(scale)
                    yv=np.r_[np.sin(ring)*r*depth,np.sin(ring)*r*depth-.77*length,-length]*scale
                    xy=np.int32(np.stack([bx+xv*np.cos(tilt)-yv*np.sin(tilt),by+xv*np.sin(tilt)+yv*np.cos(tilt)],axis=1))
                    for k in range(6):
                        k1=(k+1)%6
                        lumin=(.5+.5*np.cos(phi+(k+.5)*np.pi/3+u*.38))**2
                        flicker=math.sin(u*5+phi+k*.35)**22
                        for face,l in [([k,k1,k1+6,k+6],.17+.54*lumin+.21*flicker),([k+6,k1+6,12],.38+.52*lumin+.23*flicker)]:
                            polygon=xy[face]
                            if cv.contourArea(polygon,oriented=True)>0:continue
                            c=(min(255,266*l),min(255,250*l),min(255,223*l))
                            cv.fillConvexPoly(crystal,polygon,c,lineType=cv.LINE_AA)
                            cv.polylines(crystal,[polygon],True,(108+112*lumin,104+109*lumin,94+98*lumin),1,cv.LINE_AA)
                            if lumin>.66:
                                cv.line(crystal,tuple(polygon[0]),tuple(polygon[-1]),(247,237,227),1,cv.LINE_AA)
                crystal=cv.GaussianBlur(crystal,(5,5),1.06)
                im=cv.addWeighted(im,.44,crystal,.56,0)
                if key=='07':
                    morning=np.interp(u,[0,.12,.22,.34,.47,.58,.68,.79,.93,1],[.33,.91,.20,.84,.21,.98,.17,.64,.94,1.])
                    sun=np.interp(u,[0,.14,.23,.37,.47,.58,.69,.84,1],[0,.67,.04,.68,0,.94,0,.7,1.0])
                    im=cv.transform(im,np.float32([[.64+.39*morning-.14*sun,0,0,0],[0,.37+.65*morning,0,0],[0,0,.22+.79*morning+.20*sun,0]]))
                    stripes=np.arange(480,dtype=np.float32)[:,None]*.108+np.arange(270,dtype=np.float32)[None,:]*.048-u*11
                    angle=np.clip(np.sin(stripes),0,1)*np.linspace(.95,.08,270)[None,:]
                    band=cv.resize(np.uint8(angle*(33*sun)),(W,H))
                    im=cv.add(im,cv.merge([band//2,band,np.uint8(band*1.55)]))
            if key=='01':
                if n<5:im=cv.addWeighted(im,n/5,orig,1-n/5,0)
                dy=round(43*q)
                if dy:im=cv.copyMakeBorder(im[dy:,:],0,dy,0,0,cv.BORDER_REFLECT101)
            if key=='03':
                pan=float(np.clip((n-26)/75,0,1))
                pan=pan*pan*(3-2*pan)
                z=1+.64*pan+.06*q
                matrix=np.float32([[z,0,(1-z)*575],[0,z,(1-z)*1920-53*pan]])
                im=cv.warpAffine(im,matrix,(W,H),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT101)
            if key=='05':
                drift=round(28+17*q)
                part=im[:,drift:]
                edge=cv.GaussianBlur(part[:,-25:],(15,71),20)
                edge=cv.resize(edge,(drift,H))
                edge=cv.multiply(edge,np.broadcast_to(np.linspace(.91,.38,drift,dtype=np.float32)[None,:,None],edge.shape),dtype=cv.CV_8U)
                im=np.hstack([part,edge])
                im[:,W-drift-30:]=cv.GaussianBlur(im[:,W-drift-30:],(31,31),8)
            if key=='09':
                im=cv.copyMakeBorder(im[74:,:],0,74,0,0,cv.BORDER_REFLECT101)
            if key=='08':
                specks=np.zeros((960,540,3),dtype=np.uint8)
                for xx,yy,sz,ph,l in dust:
                    ix=round((xx+21*math.sin(ph+t*.56)+3*t)/2)
                    iy=round((yy-(6+13*l)*t)/2)
                    b=max(0,math.sin(ph+.91*t))*max(0,1-xx/840)*83
                    cv.circle(specks,(ix,iy),max(1,round(sz/2)),(b*.59,b*.89,b),-1,cv.LINE_AA)
                glow=cv.resize(cv.GaussianBlur(specks,(9,9),1.4),(W,H))
                im=cv.addWeighted(im,1+.032*q,glow,1,0)
        proc.stdin.write(np.ascontiguousarray(im).tobytes())
    proc.stdin.close()
    assert proc.wait()==0
    if clip is not None:clip.release()
    print("영상 구간을 저장하는 단계 :: ",dest.name,flush=True)
