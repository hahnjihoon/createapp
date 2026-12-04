from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep3000_render_01.py').read_text(encoding='utf-8')
source = source.replace('scp_document/scp_3000', 'scp_document/scp_18901').replace('EP19', 'EP20').replace('SCP-3000', 'SCP-18901')
start = source.index('missing = []')
end = source.index("if '--final' not in sys.argv:")
clips = '''prepared = {}
plate_quads = {
    1: [(.563,.523),(.673,.520),(.672,.558),(.563,.559)],
    2: [(.624,.515),(.698,.508),(.697,.531),(.623,.536)],
    3: [(.711,.548),(.795,.540),(.793,.573),(.711,.580)],
}
for entry in p['shots']:
    path = root / entry['image']
    if not path.exists():
        continue
    picture = ImageOps.fit(Image.open(path).convert('RGB'), (720,1280), method=Image.Resampling.LANCZOS, centering=(.45,.42))
    if entry['id'] in plate_quads:
        plate = Image.new('RGBA', (256,80), (0,0,0,0))
        pd = ImageDraw.Draw(plate)
        pd.text((128,40), '7XK-418', font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',40), fill=(22,25,28,255), anchor='mm')
        matrix, values = [], []
        for (u,v),(xx,yy) in zip([(0,0),(256,0),(256,80),(0,80)],plate_quads[entry['id']]):
            x,y=xx*720,yy*1280
            matrix.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
            values.extend([u,v])
        coefficients = np.linalg.solve(np.array(matrix),np.array(values))
        overlay = plate.transform((720,1280),Image.Transform.PERSPECTIVE,coefficients,Image.Resampling.BICUBIC)
        picture = Image.alpha_composite(picture.convert('RGBA'),overlay).convert('RGB')
    prepared[entry['id']] = picture
missing = []
for shot in p['shots']:
    required = [root / shot['image']] + [root / shot[key] for key in ['begin_image','end_image','melt_image'] if shot.get(key)]
    absent = [path.name for path in required if not path.exists()]
    if absent:
        missing.extend(absent)
        continue
    clip = root / shot['clip']
    if clip.exists():
        continue
    base = prepared[shot['id']]
    states = {}
    for key in ['begin_image','end_image','melt_image']:
        if shot.get(key):
            states[key] = ImageOps.fit(Image.open(root / shot[key]).convert('RGB'),(720,1280),method=Image.Resampling.LANCZOS,centering=(.45,.42))
    if shot['name']=='comparison':
        real = prepared[3].crop((15,410,705,820))
        mimic = prepared[2].crop((120,380,565,755))
        real = ImageOps.fit(real,(211,113),method=Image.Resampling.LANCZOS)
        mimic = ImageOps.fit(mimic,(211,113),method=Image.Resampling.LANCZOS)
    rng = np.random.default_rng(2018901+shot['id'])
    px = rng.uniform(0,720,35)
    py = rng.uniform(0,1280,35)
    depths = rng.uniform(.2,1,35)
    print('EP20 차량·차원·포식기관 화면 저장하는 단계 :: ',shot['id'],shot['name'],flush=True)
    process = subprocess.Popen([ffmpeg,'-y','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size','720x1280','-framerate','30','-i','pipe:0','-frames:v',str(shot['frames']),'-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-g','60','-threads','4','-movflags','+faststart',str(clip)],stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index/30
        progress = index/max(1,shot['frames']-1)
        current = base
        change = shot.get('change_at',0)
        transition = shot.get('transition')
        if transition=='instant' and t>=change:
            current=states['end_image']
        elif transition=='melt':
            if t>=change+1.45:
                current=Image.blend(states['melt_image'],states['end_image'],min(1,(t-change-1.45)/.85))
            elif t>=change:
                current=Image.blend(base,states['melt_image'],min(1,(t-change)/.9))
        elif transition=='dissolve' and t>=change:
            current=Image.blend(base,states['end_image'],min(1,(t-change)/.7))
        elif transition=='fall':
            current=Image.blend(states['begin_image'],base,min(1,max(0,(t-change)/.75)))
        elif transition=='submerge' and t>=change:
            current=Image.blend(base,states['end_image'],min(1,(t-change)/4.0))
        stable = shot['name'] in ['cctv','airfield','containment','robot','comparison','global']
        zoom = 1 if stable else 1+.014*progress
        width,height=720/zoom,1280/zoom
        left=max(0,min(720-width,326.6667-width/2))
        top=max(0,min(1280-height,580-height/2))
        frame=current.transform((720,1280),Image.Transform.EXTENT,(left,top,left+width,top+height),Image.Resampling.BICUBIC)
        draw=ImageDraw.Draw(frame,'RGBA')
        if shot['name']=='comparison':
            draw.text((343,385),'운송수단 동일성 대조',font=small,fill=(213,229,231,255),anchor='mm')
            frame.paste(real,(116,410))
            frame.paste(mimic,(347,410))
            draw=ImageDraw.Draw(frame,'RGBA')
            draw.text((221,537),'자택 · 실제 차량',font=small,fill=(210,225,228,255),anchor='mm')
            draw.text((452,537),'CCTV · 복제 차량',font=small,fill=(210,225,228,255),anchor='mm')
            draw.text((412,578),'7XK-418 / 번호판·흠집 일치',font=ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf',16),fill=(210,220,193,255),anchor='mm')
        if shot['name']=='global':
            map_layer=Image.new('RGBA',(720,1280),(0,0,0,0))
            draw=ImageDraw.Draw(map_layer,'RGBA')
            draw.rounded_rectangle((103,346,584,621),radius=2,fill=(5,16,25,250),outline=(69,105,123,220),width=1)
            for meridian in range(1,8):
                x=108+meridian*59
                draw.line((x,381,x,578),fill=(49,75,87,150),width=1)
            for parallel in range(1,5):
                y=381+parallel*39
                draw.line((111,y,576,y),fill=(49,75,87,150),width=1)
            continents=[[(142,409),(190,390),(246,407),(238,435),(208,454),(194,477),(169,449)],[(219,467),(247,480),(261,517),(247,563),(231,544),(220,508)],[(322,403),(352,392),(377,409),(360,429),(331,430)],[(335,439),(375,441),(391,477),(370,528),(345,498)],[(378,400),(427,385),(491,403),(547,434),(521,455),(482,447),(452,479),(424,447),(394,431)],[(485,510),(528,510),(547,539),(515,549),(487,531)]]
            for polygon in continents:
                draw.polygon(polygon,fill=(52,86,94,235),outline=(100,138,143,225))
            draw.text((343,364),'GLOBAL / 의심 개체 추적',font=small,fill=(221,229,226,255),anchor='mm')
            markers=[(191,434),(352,422),(475,454),(255,513),(421,460),(515,433)]
            active=min(len(markers),2+int(t/.8))
            for marker,(x,y) in enumerate(markers[:active]):
                radius=4+1.7*np.sin(t*3+marker)**2
                draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(216,81,67,245))
            draw.text((343,598),'의심 운송수단 · '+str(active)+'개 지역 갱신',font=small,fill=(224,181,160,255),anchor='mm')
            map_panel=map_layer.crop((103,346,584,621)).resize((471,178),Image.Resampling.LANCZOS)
            frame.paste(map_panel,(112,404),map_panel)
            draw=ImageDraw.Draw(frame,'RGBA')
        if shot['name'] in ['tunnel','living_tunnel']:
            light=int(5+4*np.sin(t*1.3)**2)
            draw.polygon([(110,520),(280,453),(155,1000),(0,1140)],fill=(196,212,202,light))
        if shot['name'] in ['cavern','dissolve','trapped','absorption','network']:
            for x,y,z in zip(px[:18],py[:18],depths[:18]):
                xx=(x+t*z*1.1)%720
                yy=830+(y*.25+t*z*3)%410
                radius=.7+z*1.3
                draw.ellipse((xx-radius,yy-radius,xx+radius,yy+radius),outline=(199,182,99,round(8+z*12)),width=1)
        if shot['name']=='sundew':
            for x,y,z in zip(px[:10],py[:10],depths[:10]):
                xx=(x+t*z*1.8)%720;yy=(y-t*z*.7)%1280
                draw.ellipse((xx,yy,xx+1,yy+1),fill=(224,220,181,round(6+z*9)))
        if shot['name']=='absorption':
            for pulse in range(3):
                factor=((t*.25+pulse/3)%1)
                x=330+factor*190
                y=680-factor*240
                radius=1.5+factor*1.8
                draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(213,184,109,round(65*(1-factor))))
        if shot['name']=='network' and t>shot['frames']/30-.32:
            draw.rectangle((0,0,719,1279),fill=(0,0,0,255))
            draw.text((326,557),'수신 신호 소실',font=ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf',22),fill=(179,184,173,255),anchor='mm')
        draw.rectangle((0,715,719,807),fill=(3,8,13,55))
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait()!=0:
        raise RuntimeError('장면 인코딩 오류: '+str(shot['id']))
'''
source = source[:start] + clips + source[end:]
start = source.index("duration = p['duration_seconds']")
end = source.index('for start, end, style, text in events:')
events = r'''duration = p['duration_seconds']
end_start = duration - 2.4
title_start = p['shots'][2]['start'] + .2
events.append((title_start,title_start+4.2,'Title','{\\pos(490,470)\\fad(120,180)\\fs21}SCP FOUNDATION\\N{\\fs38}EP.20 — SCP-18901\\N{\\fs38}편도 운송수단\\N{\\fs25}OBJECT CLASS: KETER'))
events.append((.25,title_start-.1,'Credit','{\\an7\\pos(125,340)\\fs23}독자적인 비공식 SCP 창작'))
for scene in p['scenes'][1:]:
    events.append((scene['start']+.1,scene['start']+2.5,'Header','{\\fad(80,160)}'+str(scene['id']).zfill(2)+' | '+scene['title']))
for shot in p['shots']:
    a,b=shot['start']+.12,min(shot['end']-.1,end_start)
    if shot['id']==3:
        a=max(a,title_start+4.35)
    label='비공식 창작 · 사건 재연'
    if shot['name']=='sundew':
        label='포획 방식 설명 · 과학적 비유'
    elif shot['name'] in ['cavern','dissolve','trapped','absorption','network']:
        label='수신 자료 기반 · 창작 재구성'
    events.append((a,b,'Credit','{\\an7\\pos(125,388)}'+label))
    if shot['name'] not in ['comparison','global','last_car']:
        events.append((a,b,'Fact','{\\pos(490,1010)\\fad(80,100)\\fs25}'+shot['label']))
events.extend([
    (end_start,duration,'Title','{\\pos(490,637)\\fs51}SCP-18901'),
    (end_start,duration,'Title','{\\pos(490,710)\\fs36}편도 운송수단'),
    (end_start,duration,'Fact','{\\pos(490,787)\\fs29}OBJECT CLASS: KETER'),
    (end_start,duration,'Title','{\\pos(490,867)\\fs34}격리 불가능'),
    (end_start,duration,'Fact','{\\pos(490,978)\\fs25}SECURE. CONTAIN. PROTECT.'),
    (end_start,duration,'Credit','{\\pos(490,1060)\\fs21}독자적인 비공식 SCP 창작 · CC BY-SA 3.0'),
    (end_start,duration,'Credit','{\\pos(490,1110)\\fs18}세계관: SCP Foundation · 개체 설정·사건·스토리: 자체 창작'),
])
'''
source = source[:start] + events + source[end:]
source = source.replace("str(end_start - .5) + ':d=1.0,ass=", "str(end_start - .03) + ':d=0.03,ass=")
(base / '.tools/production/ep18901_render_01.py').write_text(source, encoding='utf-8')
print('EP20 렌더러 저장하는 단계 :: ', len(source), flush=True)
