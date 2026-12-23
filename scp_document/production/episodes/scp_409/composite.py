import sys,subprocess,json,math,time
from pathlib import Path
import numpy as np

base=Path(__file__).resolve().parents[4]
ep=base/'scp_document/shorts/scp_409'
sys.path.insert(0,str(ep/'work/pydeps'))
import cv2 as cv
from scipy.spatial import Delaunay,Voronoi
cv.setNumThreads(3)
ff=str(base/'.tools/bin/ffmpeg.exe')
edit=json.loads((ep/'timeline/edit.json').read_text(encoding='utf8'))
W,H=1080,1920
for row in edit:
    key=row['shot']
    if len(sys.argv)>1 and key not in sys.argv[1:]:
        continue
    print("장면별 동작과 효과를 합성하는 단계 :: ",key,flush=True)
    start=time.monotonic()
    rng=np.random.default_rng(409+row['start'])
    count=row['end']-row['start']
    dest=ep/'work'/f'cut_{key}.mp4'
    tracking=[]
    gemstones=[]
    clip=None
    if 'source_end' in row:
        inp=ep/'motion'/row['motion_video'] if 'motion_video' in row else next((ep/'motion').glob(key+'_seed*.mp4'))
        clip=cv.VideoCapture(str(inp))
        assert clip.isOpened() and clip.get(cv.CAP_PROP_FRAME_COUNT)>row['source_end']
        ok,original=clip.read()
        assert ok
        previous=cv.cvtColor(original,cv.COLOR_BGR2GRAY)
        prev_n=0
        ok,following=clip.read()
        indices=np.linspace(0,row['source_end'],count)
        if key=='07':
            indices=np.interp(np.linspace(0,1,count),[0,.14,.49,1],[0,14,31,row['source_end']])
        if key=='04':
            indices=np.interp(np.linspace(0,1,count),[0,.4,.73,1],[0,41,64,row['source_end']])
    else:
        original=cv.imread(str(ep/'work/end.png' if key=='end' else ep/'images'/f'{key}.png'))
        original=cv.resize(original,(W,H),interpolation=cv.INTER_LANCZOS4)
    if key in ['01','04','05','08']:
        region={
        '01':[(120,285),(172,329),(260,168),(281,219),(228,391),(252,429),(382,227),(411,265),(334,462),(458,349),(492,401),(381,554),(375,762),(426,1007),(436,1080),(370,1100),(210,1167),(167,854),(115,688),(53,624),(48,531),(100,529),(136,604),(94,454),(75,337)],
        '04':[(154,1350),(296,1318),(289,1279),(224,1231),(229,1132),(257,1127),(335,1180),(310,1048),(326,994),(374,981),(412,1072),(429,978),(451,946),(485,951),(533,1081),(567,1022),(614,1066),(646,1200),(741,1345),(628,1503),(436,1525),(327,1468),(159,1436),(117,1400)],
        '05':[(320,344),(318,286),(349,257),(407,238),(463,245),(505,267),(525,323),(503,392),(480,451),(414,500),(352,469),(338,420)],
        '08':[(195,809),(325,764),(482,713),(558,641),(599,629),(659,669),(743,788),(803,916),(803,1033),(720,1058),(553,1092),(436,1148),(406,1135),(322,1000),(291,936)]}[key]
        scale=np.array([544/940,960/1674])
        polygon=np.float32(region)*scale
        trackmask=np.zeros(previous.shape,np.uint8)
        cv.fillPoly(trackmask,[np.int32(polygon)],255)
        points=cv.goodFeaturesToTrack(previous,120,.006,6,mask=trackmask)
        ref_xy=points.copy()
        trans=np.array([[1.,0.,0.],[0.,1.,0.]])
        bbox=cv.boundingRect(np.int32(polygon))
        bx,by,bw,bh=bbox
        grid_count={'01':375,'04':416,'05':172,'08':482}[key]
        pts=rng.uniform([0,0],[bw-1,bh-1],(grid_count,2))
        pts=np.vstack((pts,[[0,0],[0,bh],[bw,bh],[bw,0]]))
        tri=Delaunay(pts)
        facets=np.zeros((bh,bw),np.float32)
        gleam=np.zeros_like(facets)
        spread=np.zeros_like(facets)
        tilts=np.zeros_like(facets)
        for face in tri.simplices:
            v=pts[face]
            x,y=v.mean(axis=0)/[bw,bh]
            a=rng.uniform(0,6.28)
            light=.25+.75*abs(math.cos(a))**8
            phase=(y if key in ('01','04') else 1-y if key=='05' else math.hypot(x-.36,y-.34)*1.24)+rng.uniform(-.048,.055)
            cv.fillConvexPoly(facets,np.int32(v),float(light))
            cv.fillConvexPoly(spread,np.int32(v),float(phase))
            cv.fillConvexPoly(tilts,np.int32(v),a)
            if rng.uniform()<.66:
                cv.line(gleam,tuple(np.int32(v[0])),tuple(np.int32(v[1])),rng.uniform(.08,.63),1)
        shard_mask=cv.GaussianBlur(trackmask[by:by+bh,bx:bx+bw],(5,5),1.16).astype(np.float32)/255.
        texture=cv.imread(str(ep/'images/05.png'))[586:953,191:524]
        texture=cv.resize(texture,(bw,bh),interpolation=cv.INTER_LANCZOS4).astype(np.float32)
        texture=texture*.76+cv.resize(cv.imread(str(ep/'images/06.png'))[1060:1530,100:801],(bw,bh),interpolation=cv.INTER_AREA)*.24
        texture=texture.astype(np.float32)
        spread+=cv.resize(rng.normal(0,.016,(42,33)).astype(np.float32),(bw,bh),interpolation=cv.INTER_CUBIC)
        edge_distance=cv.distanceTransform(np.uint8(shard_mask>.32),cv.DIST_L2,5)
        shard_mask*=np.clip((edge_distance+rng.normal(0,1.8,edge_distance.shape))/10,0,1)
        uv=np.float32([[1,0,bx],[0,1,by],[0,0,1]])
        crystals={
            '08':[(440,807,148,.26,.08),(459,808,102,.68,.14),(398,829,85,-.72,.19),(481,834,102,.41,.22),(429,842,51,-.17,.24),(531,774,94,.47,.31),(373,872,93,-1.08,.36),(560,795,70,1.07,.46),(350,878,120,-.82,.47),(607,763,112,.74,.51),(474,918,54,-.38,.53),(505,902,76,.74,.57),(621,790,49,1.05,.61),(400,904,65,-.36,.65),(577,860,101,.32,.68)],
            '04':[(474,1091,95,-.41,.24),(476,1103,63,.21,.26),(547,1171,88,-.28,.36),(568,1156,106,.21,.38),(405,1181,100,-.57,.42),(429,1203,61,-.1,.5),(488,1257,115,-.53,.58),(521,1261,83,-.22,.62),(581,1325,124,-.07,.67),(612,1326,55,.38,.69),(619,1255,92,.62,.74)],
            '01':[(160,501,82,-.42,.11),(317,542,97,.58,.18),(327,582,66,.95,.2),(222,622,60,-.4,.23),(343,718,127,.33,.27),(327,720,70,.18,.3),(178,731,92,-.76,.32),(244,874,110,-.3,.42),(221,899,81,-.68,.46),(352,935,113,.58,.54),(339,963,67,.28,.58),(269,1003,77,-.04,.67)]
        }.get(key,[])
        facets_image=cv.imread(str(ep/'images/02.png'))[340:879,520:735]
        gemstones=[]
        for j,(x0,y0,span,lean,born) in enumerate(crystals):
            radius=span*rng.uniform(.097,.161)
            spin=rng.uniform(0,1.047)
            face=[]
            for m in range(6):
                ang=spin+m*math.pi/3
                face.append([radius*math.cos(ang),radius*math.sin(ang)*.41])
            gems=[]
            for m in range(6):
                a,b=face[m],face[(m+1)%6]
                if a[1]+b[1]<0:
                    continue
                gems.append((np.float32([a,b,[b[0],b[1]-span*.78],[a[0],a[1]-span*.78]]),rng.uniform(.47,1.02)))
                gems.append((np.float32([[a[0],a[1]-span*.78],[b[0],b[1]-span*.78],[0,-span]]),rng.uniform(.82,1.51)))
            gemstones.append((x0,y0,span,lean,born,gems))
    if key=='06':
        fractures=[]
        for main,(sx,sy,angle,at,length) in enumerate([(740,741,-2.45,.23,557),(745,742,-1.4,.7,543),(687,834,1.98,1.46,742),(692,830,1.13,2.03,780),(624,673,3.49,2.43,408),(775,668,-1.1,2.86,212),(610,973,2.74,3.18,442),(490,1047,1.53,3.56,723),(643,803,3.27,4.14,498),(574,513,-1.8,4.47,332),(668,1150,.72,4.58,423)]):
            x,y=sx,sy
            for j in range(int(length//11)):
                a=angle+rng.normal(0,.38)
                nx,ny=x+math.cos(a)*11,y+math.sin(a)*11
                t=at+j*.010
                fractures.append((t,(int(x),int(y)),(int(nx),int(ny)),3 if j<24 else 2))
                if rng.random()<.143:
                    u,v=x,y
                    dr=a+rng.choice([-1,1])*rng.uniform(.44,1.33)
                    for k in range(rng.integers(4,17)):
                        ang=dr+rng.normal(0,.4)
                        i,h=u+math.cos(ang)*9,v+math.sin(ang)*9
                        fractures.append((t+k*.009,(int(u),int(v)),(int(i),int(h)),1))
                        u,v=i,h
                x,y=nx,ny
                if x<185 or x>907 or y<135:
                    break
        fractures.sort()
        shardcopy=original.copy()
        count_cracks=0
        pieces=[]
        vertices=rng.uniform([-215,-235],[W+215,H+235],(1250,2))
        fields=Voronoi(vertices*np.array([1.24,.78]))
        behind=cv.resize(cv.imread(str(ep/'images/07.png')),(W,H),interpolation=cv.INTER_LANCZOS4)
        behind=cv.GaussianBlur(behind,(35,35),11)
        for v in fields.regions:
            if not v or -1 in v:
                continue
            verts=np.float32(fields.vertices[v]/[1.24,.78])
            center=verts.mean(axis=0)
            if not (-60<center[0]<W+60 and -60<center[1]<H+60):
                continue
            velocity=(center-[545,812])*rng.uniform(.22,1.08)+rng.normal(0,87,2)
            pieces.append((verts,center,velocity,rng.uniform(-1.6,1.6),rng.uniform(.05,1.26)))
    if key=='10':
        slab=original[72:413,298:779].copy()
        left=np.arange(0,H,dtype=np.float32)
        lx=np.interp(left,[72,413,1300],[315,284,235])
        rx=np.interp(left,[72,413,1300],[764,791,846])
        yy,xx=np.indices((1300,660),dtype=np.float32)
        xx+=210
        mx=((xx-lx[:1300,None])/(rx-lx)[:1300,None]*480).astype(np.float32)
        valid=(mx>=0)&(mx<=480)&(yy>=72)
        slab_texture=slab.astype(np.float32)-cv.GaussianBlur(slab,(101,101),24).astype(np.float32)
        noise=cv.resize(rng.normal(0,1,(24,16)).astype(np.float32),(481,1420),interpolation=cv.INTER_CUBIC)
        stone=cv.copyMakeBorder(slab_texture,1079,0,0,0,cv.BORDER_REFLECT_101)
        stone+=noise[...,None]*3
        slab_light=np.float32(cv.GaussianBlur(slab,(121,121),30))
        end_light=np.float32(cv.resize(slab_light[-15:],(481,927),interpolation=cv.INTER_LINEAR))
        light=np.vstack((slab_light,end_light))
        for i in range(341,1268):
            light[i]=light[i]*max(.37,1-(i-341)/1120)+np.array([7,8,8])
        slab_shade=cv.remap(light,mx,yy-72,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        slab_sample=np.concatenate((stone,original[413:452,297:778].astype(np.float32)-light[340][None,:,:]),axis=0)
    if key=='07':
        shards=[]
        for i in range(840):
            ang=rng.uniform(0,math.tau)
            vel=rng.uniform(230,1400)
            shards.append((rng.uniform(-.32,.24),rng.uniform(-125,125),rng.uniform(-150,130),math.cos(ang)*vel,math.sin(ang)*vel-720,rng.uniform(.25,1.48),min(130,rng.lognormal(2.0,1.16)),ang,rng.uniform(-12,12)))
    dust=rng.uniform(0,1,(170,5))
    writer=subprocess.Popen([ff,'-nostdin','-v','error','-y','-f','rawvideo','-s','1080x1920','-r','30','-pix_fmt','bgr24','-i','pipe:0','-vf','scale=out_color_matrix=bt709:flags=lanczos,format=yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-an','-c:v','libx264','-threads','4','-preset','veryfast','-crf','12',str(dest)],stdin=subprocess.PIPE)
    for k in range(count):
        sec=k/30
        p=k/(count-1)
        if clip is not None:
            index=indices[k]
            while prev_n<int(index):
                original=following
                prev_n+=1
                ok,following=clip.read()
                if not ok:
                    following=original.copy()
            f=cv.addWeighted(original,1-(index-prev_n),following,index-prev_n,0)
            if key=='03' and (p<.31 or p>.60):
                retreat=np.clip(max((.31-p)/.31,(p-.60)/.40),0.,1.)
                retreat=retreat**2*(3-2*retreat)
                distance=retreat*(121 if p<.31 else 277)
                sx=2*p
                sy=np.interp(index,[0,8,20,28,40,48,56,64,72,80,84,88,92,96],[0,-1,-1,1,3,6,9,8,6,4,6,11,19,27])
                outline=np.float32([[-5,245],[40,234],[86,213],[124,190],[171,181],[212,170],[246,160],[282,149],[301,148],[309,151],[314,164],[313,185],[305,201],[288,217],[259,231],[229,238],[186,257],[158,275],[183,282],[209,307],[236,363],[245,381],[241,396],[222,411],[208,413],[205,445],[192,469],[197,494],[180,514],[161,517],[92,594],[-5,706]])
                outline[:,0]+=sx
                outline[:,1]+=168+sy
                hand=np.zeros((960,544),np.uint8)
                cv.fillPoly(hand,[np.int32(outline)],255)
                hand=cv.GaussianBlur(hand,(5,5),.94)
                plate=cv.resize(f,(544,960),interpolation=cv.INTER_AREA)
                wall=int(305+sx)
                pivot=int(315+sx)
                top=int(168+sy)
                clean=plate.copy()
                cave=np.zeros_like(plate)
                cave[:]=np.uint8([12,8,5])
                darkness=cv.GaussianBlur(cv.resize(plate[top+234:top+300,247:301],(wall,960)),(25,25),6)
                cave[:,:wall]=darkness
                cover=cv.GaussianBlur(cv.dilate(hand,np.ones((21,21),np.uint8)),(15,15),3).astype(np.float32)/255
                cover[:,:wall]=np.maximum(cover[:,:wall],np.interp(np.arange(960),[0,238,top+135,697,900,960],[0,0,1,1,0,0])[:,None]*np.interp(np.arange(wall),[0,162,247,wall],[1,1,.62,.47])[None,:])
                cover[535:,:wall]*=np.clip((895-np.arange(535,960)[:,None]-.80*np.arange(wall)[None,:])/71,0,1)
                cover[:,wall:]=0
                clean=np.uint8(plate*(1-cover[...,None])+cave*cover[...,None])
                seam=top+136
                early=plate[seam-84:seam,wall:][::-1]
                late=plate[seam+116:seam+212,wall:][::-1]
                blend=np.linspace(0,1,116,dtype=np.float32)[:,None,None]
                fill=cv.resize(early,(544-wall,116))*(1-blend)+cv.resize(late,(544-wall,116))*blend
                mask=cv.GaussianBlur(np.uint8(np.minimum(1,np.arange(116)/7)*np.minimum(1,np.arange(116)[::-1]/9)*255)[:,None],(1,5),1).reshape(-1,1,1)/255
                clean[seam:seam+116,wall:]=np.uint8(plate[seam:seam+116,wall:]*(1-mask)+mask*fill)
                clean[seam+8:seam+105,wall:wall+2]=clean[seam+8:seam+105,wall+2:wall+4]
                transform=cv.getRotationMatrix2D((42,top+290),-10.5*retreat,1+.108*retreat)
                transform[:,2]+=[-distance,distance*.24]
                handlayer=cv.warpAffine(plate,transform,(544,960))
                alpha=cv.warpAffine(hand,transform,(544,960)).astype(np.float32)/255
                reflect_x=2*pivot-1-np.arange(wall,544)
                reflected=handlayer[:,reflect_x]
                sheen=cv.GaussianBlur(alpha[:,reflect_x],(13,13),2.6)[...,None]*(.59-.33*retreat)
                clean[:,wall:]=np.clip(clean[:,wall:]*(1-.53*sheen)+cv.GaussianBlur(reflected,(7,7),1.66)*sheen,0,255).astype(np.uint8)
                output=np.uint8(clean*(1-alpha[...,None])+handlayer*alpha[...,None])
                f=cv.addWeighted(f,1-min(1,distance/12),output,min(1,distance/12),0)
            if key in ['01','04','05','08']:
                gray=cv.cvtColor(f,cv.COLOR_BGR2GRAY)
                if len(points)>7:
                    now,status,error=cv.calcOpticalFlowPyrLK(previous,gray,points,None,winSize=(23,23),maxLevel=3)
                    valid=(status[:,0]>0)&(error[:,0]<32)
                    points=now[valid]
                    ref_xy=ref_xy[valid]
                    if len(points)>7:
                        T,used=cv.estimateAffinePartial2D(ref_xy,points,method=cv.RANSAC,ransacReprojThreshold=3.6)
                        if T is not None and .66<np.linalg.det(T[:,:2])<1.9:
                            trans=trans*.35+T*.65
                previous=gray
                if k%12==0:
                    tracking.append([k,len(points),trans.tolist()])
                source=cv.warpAffine(f,trans@uv,(bw,bh),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP)
                src=cv.cvtColor(source,cv.COLOR_BGR2GRAY).astype(np.float32)
                if key=='05':
                    progress=np.clip((p-.15)*1.68,0,1.23)
                else:
                    progress=np.clip(p*(1.64 if key=='01' else 1.39)-(.02 if key=='01' else .11),0,1.18)
                edges=np.clip(1-abs(spread-progress)*14,0,1)
                opacity=np.clip((progress-spread)*14,0,1)*shard_mask
                if key in ['01','04','08']:
                    skin=cv.cvtColor(source,cv.COLOR_BGR2YCrCb)[:,:,1].astype(np.float32)
                    skin=cv.GaussianBlur(np.clip((skin-121)/12,0,1),(5,5),1.2)
                    opacity*=skin
                glints=(.5+.5*np.sin(tilts+p*7.5))**24
                brite=src*.61+39*(facets-.41)+43*glints+gleam*57+edges*80
                color=texture*.56+brite[...,None]*np.array([1.14,1.025,.865],np.float32)
                if key=='05':
                    relief=src*1.11+13*(facets-.4)+26*glints+gleam*29+edges*74
                    color=texture*.133+relief[...,None]*np.array([1.31,1.13,.91],np.float32)
                layer=np.clip(color-source,-255,255)*opacity[...,None]*(.86 if key!='05' else .93)
                exposure=cv.warpAffine(layer,trans@uv,(544,960))
                f=cv.add(f,exposure,dtype=cv.CV_8U)
            f=cv.resize(f[:,2:542],(W,H),interpolation=cv.INTER_LANCZOS4)
            f=cv.addWeighted(f,1.47,cv.GaussianBlur(f,(7,7),1.63),-.47,0)
            for j,(x0,y0,span,lean,born,gems) in enumerate(gemstones):
                growth=min(1,max(0,(p-born)*4.95))
                if growth<.08:
                    continue
                growth=growth*growth*(3-2*growth)
                angle=lean+math.atan2(trans[1,0],trans[0,0])
                mat=np.array([[math.cos(angle),math.sin(angle)],[-math.sin(angle),math.cos(angle)]])*growth*np.linalg.norm(trans[:,0])
                pt=trans@[x0*544/940,y0*960/1674,1]
                anchor=pt*2-[4,0]
                polygons=[np.int32(face@mat+anchor) for face,br in gems]
                ox,oy,ww,hh=cv.boundingRect(np.vstack(polygons))
                if ox<0 or oy<0 or ox+ww>=W or oy+hh>=H or ww<3 or hh<4:
                    continue
                roi=f[oy:oy+hh,ox:ox+ww]
                reflection=cv.resize(facets_image[17*j:17*j+185,14*(j%8):14*(j%8)+85],(ww,hh),interpolation=cv.INTER_LINEAR)
                level=np.zeros((hh,ww),np.float32)
                for m,(poly,(_,br)) in enumerate(zip(polygons,gems)):
                    poly=poly-[ox,oy]
                    shimmer=.41*(.5+.5*math.cos(sec*2.15+j*4+m*2))**18
                    cv.fillConvexPoly(level,np.int32(poly),br+shimmer)
                    cv.line(level,tuple(poly[0]),tuple(poly[-1]),1.58,1)
                opacity=cv.GaussianBlur(np.float32(level>0),(3,3),.56)[...,None]*min(.83,growth*1.3)
                refracted=reflection*(level[...,None]+.02)+np.array([19,12,4])
                roi[:]=np.uint8(np.clip(roi*(1-opacity)+refracted*opacity,0,255))
            if key=='05':
                yy,xx=np.ogrid[:480,:270]
                band=np.float32(np.exp(-((yy+.42*xx-454+355*p)/52)**2))
                band*=np.float32(.76+.24*np.sin(p*16))
                brightness=cv.resize(band,(W,H))
                f=cv.add(f,cv.multiply(cv.subtract(f,(48,48,48,0)),cv.merge([brightness*.76,brightness*.60,brightness*.46]),dtype=cv.CV_8U))
                for xx,yy,at in [(307,903,.1),(780,797,.23),(613,676,.27),(234,609,.42),(577,524,.57),(395,672,.65),(359,524,.76),(500,498,.87),(397,417,.92)]:
                    spread_time=p-at
                    if .0<spread_time<.108:
                        y=yy+round(19000*spread_time**2)
                        x=xx+int(245*spread_time*math.cos(at*39))
                        cv.line(f,(x,y),(x+4,y+11),(237,219,195),2,cv.LINE_AA)
        else:
            f=original.copy()

        if key in ('02','03'):
            glow=np.zeros((480,270,3),np.uint8)
            center=(int(154+19*np.sin(3*p)),int(211-110*p)) if key=='02' else (155,167)
            cv.circle(glow,center,36,(60,49,35),-1)
            glow=cv.GaussianBlur(glow,(117,117),33)
            f=cv.addWeighted(f,1.,cv.resize(glow,(W,H)),(.70+.50*np.cos(p*5)) if key=='02' else .64*np.exp(-((p-.33)/.113)**2),0)
            if key=='02':
                shine=np.zeros((480,270,3),np.uint8)
                spot=(int(187+20*math.sin(p*5)),int(209-121*math.sin(2.7*p)))
                cv.fillConvexPoly(shine,np.int32([[104,278],[spot[0]-18,spot[1]-3],[spot[0]+23,spot[1]+12]]),(43,32,22))
                cv.circle(shine,spot,21,(105,86,58),-1)
                f=cv.add(f,cv.resize(cv.GaussianBlur(shine,(45,45),12),(W,H)))
            for i in range(25):
                a=(sec+dust[i,0]*3.75)%1.93
                y=int(180+1480*a*a)
                x=int(32+dust[i,1]*(304 if key=='02' else 256))
                if y<900:
                    cv.line(f,(x,y),(x+1,y+int(4+a*19)),(179,154,134),1,cv.LINE_AA)
        if key=='06':
            while count_cracks<len(fractures) and fractures[count_cracks][0]<=sec:
                _,a,b,th=fractures[count_cracks]
                cv.line(shardcopy,(a[0]+2,a[1]+2),(b[0]+2,b[1]+2),(229,218,187),th,cv.LINE_AA)
                cv.line(shardcopy,a,b,(25,19,12),th+1,cv.LINE_AA)
                count_cracks+=1
            f=cv.addWeighted(shardcopy,.77,original,.23,0)
            glow=np.zeros((480,270),np.uint8)
            cv.line(glow,(int(p*315-30),65),(int(p*315-150),404),66,9)
            glow=cv.GaussianBlur(glow,(61,61),16)
            f=cv.add(f,cv.cvtColor(cv.resize(glow,(W,H)),cv.COLOR_GRAY2BGR))
            scale=1+.091*math.sin(p*1.55)
            f=cv.warpAffine(f,cv.getRotationMatrix2D((475,625),0,scale),(W,H),flags=cv.INTER_CUBIC)
            if k>=count-6:
                phase=((k-count+7)/7)**1.83
                back=cv.addWeighted(behind,.77,cv.GaussianBlur(f,(33,33),12),.28,0)
                for coords,center,v,spin,depth in pieces:
                    m=cv.getRotationMatrix2D(tuple(center.astype(float)),phase*spin*29,1+phase*.28*depth)
                    m[:,2]+=(v*phase+[0,phase*phase*110])
                    proj=cv.transform(coords[None,:,:],m)[0]
                    x,y,ww,hh=cv.boundingRect(proj)
                    if x>=W or y>=H or x+ww<=0 or y+hh<=0:
                        continue
                    x=max(0,x)
                    y=max(0,y)
                    ww=min(W-x,ww)
                    hh=min(H-y,hh)
                    m[:,2]-=[x,y]
                    mask=np.zeros((hh,ww),np.uint8)
                    pts=np.int32(proj-[x,y])
                    cv.fillConvexPoly(mask,pts,255,cv.LINE_AA)
                    crop=cv.warpAffine(f,m,(ww,hh),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
                    cv.polylines(crop,[pts],True,(239,221,183),2,cv.LINE_AA)
                    cv.copyTo(crop,mask,back[y:y+hh,x:x+ww])
                f=cv.addWeighted(back,1-.42*phase,behind,.79*phase,43*phase**1.2)
                for radial in [.012,.027,.043]:
                    f=cv.addWeighted(f,.70,cv.warpAffine(f,cv.getRotationMatrix2D((517,855),0,1+radial*phase),(W,H)),.30,0)
        if key=='07':
            a=sec*.48 if sec<.51 else .2448+(sec-.51)*(.22+.1*(sec-.51))
            for delay,xx,yy,vx,vy,vz,size,angle,spin in shards:
                t=a-delay
                if t<0:
                    continue
                z=1-vz*t
                if z<.06:
                    continue
                x=int(505+(xx+vx*t)/z)
                y=int(1230+(yy+vy*t+1100*t*t)/z)
                if not (-90<x<1160 and -90<y<2000):
                    continue
                b=angle+t*spin
                r=min(39,size*.53/z)
                vx0,vy0=math.cos(b)*r,math.sin(b)*r
                tint=.33+.67*abs(math.sin(b*2))
                rgb=tuple(int(tint*u) for u in [243,217,188])
                if r<10:
                    cv.line(f,(x,y),(int(x+vx0),int(y+vy0)),rgb,1,cv.LINE_AA)
                else:
                    edge=np.int32([[x-vx0,y-vy0],[x-.183*vy0,y+.183*vx0],[x+.77*vx0,y+.77*vy0],[x+.22*vy0,y-.22*vx0]])
                    cv.fillConvexPoly(f,edge,rgb,cv.LINE_AA)
                    cv.fillConvexPoly(f,edge[:3],tuple(int(tint*c) for c in [147,110,78]),cv.LINE_AA)
                    cv.polylines(f,[edge[1:]],False,(251,241,210),1,cv.LINE_AA)
            if k<6:
                f=cv.convertScaleAbs(f,alpha=1+.35*math.exp(-k/2),beta=76*math.exp(-k/1.7))
        if key=='10':
            progress=np.clip((sec-.03)/4.53,0,1)
            distance=884*(.76*progress+.24*progress*progress)
            py=413+distance
            my=np.float32(yy+1079-distance-72)
            surface=cv.remap(slab_sample,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)+slab_shade
            leading=yy-py
            surface=np.where((leading>=0)[...,None],surface-slab_shade+light[340][np.clip(mx.astype(int),0,480)],surface)
            panel=f[:1300,210:870]
            infront=valid&(leading<39)
            panel[infront]=np.uint8(np.clip(surface[infront],0,255))
            shade=np.where(valid&(leading>=39),1-.56*np.exp(-np.maximum(0,leading-39)/37),1)
            panel[:]=np.uint8(panel*shade[...,None])
            if sec>4.57:
                f=cv.convertScaleAbs(f,alpha=max(.12,1-(sec-4.57)*2.2))
        if key in ['01','02','03','04','05','06','07','08','09','10']:
            if key in ('05','06','08','09','10','01','04','02'):
                for u,v,r,q,theta in dust:
                    x=int(u*1070+8*math.sin(theta*6+1.3*sec))
                    y=int((v*1900+(q+.15)*sec*23)%1905)
                    if key=='10' and (283<x<798 and y<py+50):
                        continue
                    strength=math.sin(theta*12+sec*(1+q))**10
                    if strength>.37 and f[y,x,0]>120 and f[y,x,0]>=f[y,x,2]-4:
                        cv.circle(f,(x,y),int(1+2*r),(251,238,217),-1,cv.LINE_AA)
                        if r>.7 and strength>.64:
                            cv.line(f,(x-int(19*strength),y+3),(x+int(19*strength),y-3),(245,226,208),1,cv.LINE_AA)
            if key in ('01','04','05','06','08'):
                if key=='01':
                    x,y=int(277+66*math.sin(p*3)),int(385+891*p)
                elif key=='04':
                    x,y=int(448+p*155),int(1140+p*319)
                elif key=='05':
                    x,y=int(459+157*math.cos(7*p)),int(1018-641*p)
                elif key=='06':
                    x,y=int(764-463*p),int(761+316*p)
                else:
                    x,y=int(450+96*p),int(854+173*p)
                h,w=180,238
                shine=np.zeros((h*2,w*2,3),np.uint8)
                cv.ellipse(shine,(w,h),(146,68),-26,0,360,(39,28,16),-1)
                shine=cv.resize(cv.GaussianBlur(cv.resize(shine,(119,90)),(55,55),12),(w*2,h*2))
                roi=f[y-h:y+h,x-w:x+w]
                if roi.shape==shine.shape:
                    roi[:]=cv.addWeighted(roi,1.,shine,.61+.39*math.sin(15*p),0)
        if key=='end':
            gain=min(1,max(0,(k-3)/7))
            if gain<1:
                f=cv.convertScaleAbs(f,alpha=gain)
        writer.stdin.write(f.tobytes())
    writer.stdin.close()
    assert writer.wait()==0
    if clip is not None:
        clip.release()
    (ep/'timeline'/f'cut_{key}.json').write_text(json.dumps({'shot':key,'frames':count,'track':tracking,'duration_seconds':count/30},indent=2),encoding='utf8')
    print("편집 구간을 저장하는 단계 :: ",key,count,round(time.monotonic()-start,2),flush=True)
