import html
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_18905'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
ff = imageio_ffmpeg.get_ffmpeg_exe()
sr = 48000
W, H = 3840, 2160
fonts = {size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size) for size in [40, 48, 52, 58, 64, 72, 80, 84, 96, 110, 128, 176, 224]}

if stage == 'sound':
    captions=json.loads((root/'.production/captions_01.json').read_text(encoding='utf-8'))
    rng=np.random.default_rng(218905)
    effects=[]
    for name,gain,freq,length in [('lights_begin',.028,62,.28),('house_blackout',.05,39,.22),('evening_alert',.016,980,.3),('new_center_light',.025,76,.25),('mystery_card',.035,47,.45)]:
        shot=next(s for s in p['shots'] if s['name']==name)
        t=np.arange(round(length*sr),dtype=np.float32)/sr
        effect=gain*(np.sin(2*np.pi*freq*t)+rng.normal(0,.3,len(t)))*np.exp(-t*12)
        effects.append((shot['start'],effect))
    drop=next(s for s in p['shots'] if s['name']=='not_me_message')['start']
    peak=0
    with wave.open(str(root/'audio/narration_01.wav'),'rb') as narration,wave.open(str(root/'audio/mix_01.wav'),'wb') as output:
        output.setnchannels(2);output.setsampwidth(2);output.setframerate(sr)
        for a in range(0,round(p['duration_seconds']*sr),2*sr):
            b=min(round(p['duration_seconds']*sr),a+2*sr)
            t=np.arange(a,b,dtype=np.float32)/sr
            spoken=np.frombuffer(narration.readframes(b-a),dtype=np.int16).astype(np.float32)/32768
            scene=next((s for s in p['scenes'] if s['start']<=float(t[0])<s['end']),p['scenes'][-1])
            tense={1:.65,2:.45,3:.6,4:.85,5:.7,6:.8,7:1,8:.45,9:1,10:.65,11:1}[scene['id']]
            frequencies=[36.71,55,73.42] if scene['id'] in [1,2,3,8] else [32.7,49,77.78]
            bed=np.zeros(len(t),dtype=np.float32)
            for i,freq in enumerate(frequencies):
                bed+=(.005*tense/(1+i*.7))*np.sin(2*np.pi*freq*t+.12*np.sin(t*.5))
            if scene['id']==7:
                bed+=.012*np.sin(2*np.pi*48*t)*np.exp(-np.mod(t,.55)*22)
                bed+=rng.normal(0,.002,len(t)).astype(np.float32)*np.exp(-np.mod(t,.55)*70)
            if scene['id']==9:
                bed+=.003*np.sin(2*np.pi*(91*t+.4*np.sin(t*1.6)))
            if float(np.sqrt(np.mean(spoken**2)))>.004:
                bed*=.55
            mute=(t>=drop)&(t<drop+1.05)
            for special in p['special_segments']:
                if special['type'] in ['pause','mystery_card']:
                    mute|=(t>=special['start'])&(t<special['end'])
            bed[mute]=0
            ambience=rng.normal(0,.0009 if scene['id']==8 else .0015,len(t)).astype(np.float32)
            bed+=ambience
            stereo=np.column_stack([spoken+bed,spoken+bed*.92])
            for start,effect in effects:
                ea,eb=max(a,round(start*sr)),min(b,round(start*sr)+len(effect))
                if eb>ea:stereo[ea-a:eb-a]+=effect[ea-round(start*sr):eb-round(start*sr),None]
            ending=t>=p['body_end']
            stereo[ending]=(.004*np.sin(t[ending]*2*np.pi*35)*np.exp(-(t[ending]-p['body_end'])/5)+ambience[ending]*.75)[:,None]
            peak=max(peak,float(np.max(np.abs(stereo))))
            output.writeframes((np.clip(stereo,-.98,.98)*32767).astype(np.int16).tobytes())
    subprocess.run([ff,'-y','-v','error','-i',str(root/'audio/mix_01.wav'),'-c:a','libmp3lame','-b:a','160k',str(root/'exports/audio_mix_01.mp3')],check=True)
    print('FIELD FILES 2화 배경 음악과 효과음 저장하는 단계 :: ',peak,flush=True)

if stage == 'plan':
    captions=json.loads((root/'.production/captions_01.json').read_text(encoding='utf-8'))
    photos=json.loads((root/'prompts/photo_plan_01.json').read_text(encoding='utf-8'))['photos']
    graphics=json.loads((root/'prompts/native_plan_01.json').read_text(encoding='utf-8'))['graphics']
    available={(c['scene'],c['line']):c for c in captions}
    photo_by_name={s['name']:s for s in photos}
    shots=[]
    for scene in p['scenes']:
        start=0 if scene['id']==1 else scene['start']
        if scene['id']==2:start=round((scene['start']+1.6)*30)/30
        end=scene['end'] if scene['id']==1 else scene['end']+.12
        if scene['id']==11:end=next(s['start'] for s in p['special_segments'] if s['type']=='mystery_card')
        local=[]
        for item in photos+graphics:
            if item.get('excluded') or item['scene']!=scene['id']:continue
            line=math.floor(item['line']);fraction=item['line']-line
            c=available.get((scene['id'],line))
            if c is None:continue
            shot=dict(item)
            shot['cue']=c['start']+(c['end']-c['start'])*fraction
            shot['priority']=3 if shot['type']=='photo' else 1
            if shot['name'] in ['please_get_out','something_inside','not_me_message','eyebrow_reveal','torn_sleeve_inside','ethan_in_window','real_ethan_office','silent_lookalike']:shot['priority']=5
            if shot['name']=='silent_lookalike':shot['cue']=end-3.2
            local.append(shot)
        local.sort(key=lambda s:s['cue'])
        minimum,maximum=(2,4) if scene['id'] in [7,9,11] else (4,8)
        while len(local)>math.floor((end-start)/minimum):
            remove=min(range(len(local)),key=lambda i:(local[i]['priority'],min(abs(local[i]['cue']-x['cue']) for j,x in enumerate(local) if j!=i)))
            local.pop(remove)
        serial=0
        while len(local)<math.ceil((end-start)/maximum):
            points=[start]+[max(start,min(end,s['cue'])) for s in local[1:]]+[end]
            gap=max(range(len(points)-1),key=lambda i:points[i+1]-points[i])
            cue=(points[gap]+points[gap+1])/2
            c=min([c for c in captions if c['scene']==scene['id']],key=lambda c:abs((c['start']+c['end'])/2-cue))
            serial+=1;name='record_detail_%02d_%02d'%(scene['id'],serial)
            words=c['text'].split();half=max(1,len(words)//2)
            rows=[['현장 기록',' '.join(words[:half])],['확인된 내용',' '.join(words[half:])]]
            local.append({'scene':scene['id'],'name':name,'type':'graphic','layout':'brief','title':scene['title']+' · 기록 검토','rows':rows,'image':'images/g_'+name+'_01.png','priority':0,'cue':cue})
            local.sort(key=lambda s:s['cue'])
        cursor=start
        for i,shot in enumerate(local):
            remain=len(local)-i-1
            if remain:
                lo=max(cursor+minimum,end-remain*maximum)
                hi=min(cursor+maximum,end-remain*minimum)
                stop=max(lo,min(hi,local[i+1]['cue']))
            else:stop=end
            shot.update({'start':round(cursor*30)/30,'end':round(stop*30)/30})
            shots.append(shot);cursor=stop
    opening=next(s for s in p['special_segments'] if s['type']=='opening')
    shots.append({'scene':0,'name':'opening','type':'card','image':'references/opening_card_01.png','start':round(opening['start']*30)/30,'end':round((p['scenes'][1]['start']+1.6)*30)/30})
    mystery=next(s for s in p['special_segments'] if s['type']=='mystery_card')
    shots.append({'scene':11,'name':'mystery_card','type':'card','image':'references/mystery_card_01.png','start':mystery['start'],'end':p['body_end']})
    shots.append({'scene':12,'name':'ending','type':'card','image':'references/ending_card_01.png','start':p['body_end'],'end':p['duration_seconds']})
    shots.sort(key=lambda s:s['start'])
    overlays={'please_get_out':'PLEASE GET ME OUT.\n“여기서 꺼내주세요.”','something_inside':'SOMETHING IS IN HERE.\n“여기 안에 무언가 있습니다.”','not_me_message':'THAT WAS NOT ME.\n“당신들이 데려간 사람은 제가 아닙니다.”','laser_measurement':'외부 깊이 · 약 12m','sleeve_tear':'현장 기록 · 오른쪽 소매 손상','unchanged_face':'MICHAEL WARD · 관측 나이 약 34세','patient_asleep':'의료 시설 · 실시간 감시','second_michael':'SCP-18905 내부 · 실시간 감시','office_week_later':'현장조사 종료 일주일 후','real_ethan_office':'동일 시각 · 재단 사무소','ethan_in_window':'SCP-18905 · 2층 중앙 창문'}
    for i,shot in enumerate(shots):
        shot.update({'id':i,'frames':round((shot['end']-shot['start'])*30)})
        shot['overlay']=overlays.get(shot['name'],'')
    for shot in shots:
        if shot['type']!='graphic':continue
        image=Image.new('RGB',(W,H),'#0b141c');d=ImageDraw.Draw(image)
        d.text((240,190),'SCP: FIELD FILES  /  FI-18905',font=fonts[52],fill='#adbbc3')
        d.line((240,310,3600,310),fill='#314651',width=4)
        d.text((240,430),shot['title'],font=fonts[96],fill='white')
        layout=shot['layout'];rows=shot['rows']
        if layout=='spatial':
            d.rectangle((430,830,1420,1500),outline='#9bbfca',width=8)
            d.text((925,1120),'외부 깊이',font=fonts[64],fill='#c8dbe2',anchor='mm')
            d.text((925,1280),'12m',font=fonts[96],fill='white',anchor='mm')
            d.line((1750,1180,3400,1180),fill='#d5b67a',width=12)
            for x in range(1900,3350,220):d.line((x,1100,x,1260),fill='#d5b67a',width=5)
            d.text((2600,930),'창문 너머로 이어지는 복도',font=fonts[64],fill='white',anchor='mm')
            d.text((2600,1430),'정확한 길이 · 미확인',font=fonts[64],fill='#d5b67a',anchor='mm')
            d.text((240,1690),'개념도 · 실제 축척 및 내부 전체 구조를 의미하지 않음',font=fonts[52],fill='#aabac2')
        elif layout=='timeline':
            y=1110;d.line((600,y,3240,y),fill='#5b7886',width=10)
            for i,(label,value) in enumerate(rows):
                x=650+i*(2540/max(1,len(rows)-1))
                d.ellipse((x-24,y-24,x+24,y+24),fill='#d8bd83')
                d.text((x,890),label,font=fonts[72],fill='#b9d2dc',anchor='mm')
                d.text((x,1350),value,font=fonts[80],fill='white',anchor='mm')
        elif layout=='boundary' and shot['name']=='material_boundary':
            d.rectangle((1820,760,1940,1500),fill='#657985')
            d.line((420,980,3180,980),fill='#d8c489',width=12)
            d.polygon([(3180,980),(3100,930),(3100,1030)],fill='#d8c489')
            d.text((520,810),'빛 · 통과',font=fonts[80],fill='#d8c489')
            d.line((420,1370,1780,1370),fill='#c88983',width=12)
            d.line((1730,1290,1730,1450),fill='#c88983',width=15)
            d.text((520,1520),'물질 · 경계 통과 방법 미확인',font=fonts[72],fill='#d9d4cf')
        elif layout in ['dual_michael','dual_ethan','sleeve','identity']:
            if layout in ['dual_michael','dual_ethan']:
                d.text((240,625),'2026 · 19:17:08 · LIVE' if layout=='dual_michael' else '2026 · CASE CLOSED +7D · 23:41:08 · LIVE',font=fonts[52],fill='#dfc183')
            keys={'dual_michael':['clinic_identity','who_inside'],'dual_ethan':['real_ethan_office','ethan_in_window'],'sleeve':['jacket_on_chair','torn_sleeve_inside'],'identity':['archival_michael','unchanged_face']}[layout]
            labels={'dual_michael':['의료 시설 · LIVE','SCP-18905 · LIVE'],'dual_ethan':['실제 에단 · 재단 사무소','감시 속 인물 · 주택 내부'],'sleeve':['사무실의 실제 재킷','창문 안 인물의 재킷'],'identity':['2003년 실종 기록','2026년 관측 영상']}[layout]
            for i,key in enumerate(keys):
                path=root/photo_by_name[key]['image']
                if not path.exists():raise RuntimeError('대조 자료 이미지 대기: '+str(path))
                panel=ImageOps.contain(Image.open(path).convert('RGB'),(1540,900),method=Image.Resampling.LANCZOS)
                x=260+i*1770
                image.paste(panel,(x+(1540-panel.width)//2,760+(900-panel.height)//2))
                d.rectangle((x,740,x+1540,1680),outline='#4c6572',width=5)
                d.text((x+770,1760),labels[i],font=fonts[58],fill='#dfc183',anchor='mm')
        else:
            for i,(label,value) in enumerate(rows):
                y=760+i*180
                d.rounded_rectangle((260,y-22,3580,y+140),radius=18,fill='#13242e',outline='#2b424e',width=2)
                d.text((320,y+42),label,font=fonts[58],fill='#9fb8c4',anchor='lm')
                size=64; font=fonts[size]
                while font.getlength(value)>1660 and size>40:
                    size-=4; font=ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf',size)
                d.text((1840,y+42),value,font=font,fill='#e1c182' if '미확인' in value or 'EUCLID' in value or 'UN' in value else 'white',anchor='lm')
            if layout=='hypothesis':d.text((240,1690),'가설 검토 자료 · 어떠한 원리도 확정되지 않음',font=fonts[58],fill='#d7ba7f')
        image.save(root/shot['image'])
    logo=Image.open(root/'references/scp_logo_01.png').convert('RGBA')
    for name in ['opening','ending','mystery']:
        image=Image.new('RGBA',(W,H),'black');d=ImageDraw.Draw(image)
        if name!='mystery':
            mark=ImageOps.contain(logo,(280,280),method=Image.Resampling.LANCZOS)
            image.alpha_composite(mark,(1920-mark.width//2,360))
        rows=[('SCP: FIELD FILES',820,128),('EPISODE 02',1010,64),('SCP-18905',1220,110),('문이 없는 집',1420,96),('THE HOUSE WITHOUT A DOOR',1600,64)] if name=='opening' else [('SCP-18905',820,128),('THE HOUSE WITHOUT A DOOR',1040,80),('OBJECT CLASS : EUCLID',1260,72),('기밀 기록 종료',1450,64),('SECURE. CONTAIN. PROTECT.',1630,64),('확보. 격리. 보호.',1770,64)] if name=='ending' else [('ADDITIONAL ANOMALY DETECTED',710,96),('IDENTIFIED SUBJECT: FA-027',1010,80),('ETHAN COLE',1190,96),('ORIGIN: UNKNOWN',1480,80)]
        for text,y,size in rows:
            if text=='OBJECT CLASS : EUCLID':
                prefix,grade='OBJECT CLASS : ','EUCLID';font=fonts[size]
                x=1920-(font.getlength(prefix)+font.getlength(grade))/2
                d.text((x,y),prefix,font=font,fill='white',anchor='lm');d.text((x+font.getlength(prefix),y),grade,font=font,fill='#dfc078',anchor='lm')
            else:d.text((1920,y),text,font=fonts[size],fill='#dfc078' if name=='mystery' and text.startswith('ORIGIN') else 'white',anchor='mm')
        image.convert('RGB').save(root/'references'/(name+'_card_01.png'))
    p['shots']=shots
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FIELD FILES 2화 장면과 대조 자료 배치하는 단계 :: ',len(shots),p['duration_seconds'],flush=True)

if stage=='thumbnail':
    image=ImageOps.fit(Image.open(root/'references/thumbnail_background_01.png').convert('RGBA'),(W,H),method=Image.Resampling.LANCZOS);d=ImageDraw.Draw(image)
    mark=ImageOps.contain(Image.open(root/'references/scp_logo_01.png').convert('RGBA'),(128,128),method=Image.Resampling.LANCZOS)
    image.alpha_composite(mark,(240,160))
    for xy,text,size,color in [((420,190),'SCP: FIELD FILES · EP.02',64,'white'),((240,1390),'SCP-18905',176,'white'),((240,1640),'문이 없는 집',176,'white'),((245,1950),'그곳에서 나온 사람은 누구인가',64,'#dfbd77')]:
        d.text(xy,text,font=fonts[size],fill=color,stroke_width=5,stroke_fill='#080b0e')
    prefix,grade='OBJECT CLASS : ','EUCLID';font=fonts[52]
    d.text((245,1260),prefix,font=font,fill='white',stroke_width=4,stroke_fill='black');d.text((245+font.getlength(prefix),1260),grade,font=font,fill='#dfbd77',stroke_width=4,stroke_fill='black')
    image.convert('RGB').save(root/p['deliverables']['thumbnail'],optimize=True)
    print('FIELD FILES 2화 썸네일 저장하는 단계 :: ',root/p['deliverables']['thumbnail'],flush=True)

if stage in ['prepare', 'render']:
    captions=json.loads((root/'.production/captions_01.json').read_text(encoding='utf-8'))
    events=[];srt=[]
    for c in captions:
        rows=[];row=''
        for word in c['text'].split():
            candidate=(row+' '+word).strip()
            if row and fonts[84].getlength(candidate)>3060:
                rows.append(row);row=word
            else:
                row=candidate
        if row:rows.append(row)
        groups=[rows[i:i+2] for i in range(0,len(rows),2)]
        weights=[len(''.join(g)) for g in groups];cursor=c['start']
        for group,weight in zip(groups,weights):
            end=cursor+(c['end']-c['start'])*weight/sum(weights)
            events.append((cursor,end,'Caption',r'{\pos(1920,1940)}'+r'\N'.join(group)))
            stamps=[]
            for seconds in [cursor,end]:
                value=round(seconds*1000);h,value=divmod(value,3600000);m,value=divmod(value,60000);sec,ms=divmod(value,1000)
                stamps.append(f'{h:02d}:{m:02d}:{sec:02d},{ms:03d}')
            srt.append(str(len(srt)+1)+'\n'+stamps[0]+' --> '+stamps[1]+'\n'+'\n'.join(group)+'\n')
            cursor=end
    for scene in p['scenes']:
        header_start=scene['start']+.1
        if scene['id']==2:
            header_start=next(s['end'] for s in p['shots'] if s['name']=='opening')+.1
        events.append((header_start,min(scene['end'],header_start+4),'Header',r'{\pos(240,175)}'+str(scene['id']).zfill(2)+'  |  '+scene['title']))

    for shot in p['shots']:
        text=shot.get('overlay','')
        if text:
            events.append((shot['start']+.08,shot['end']-.06,'Fact',r'{\pos(260,1550)}'+text.replace('\n',r'\N')))
        if shot['type']=='photo' and shot['scene'] in [7,9,11]:
            stamp='2026 / DAY 03 / 03:17:00 / LIVE' if shot['scene']==7 else '2026 / DAY 03 / 19:17:08 / LIVE' if shot['scene']==9 else '2026 / CASE CLOSED +7D / 23:41:08 / LIVE'
            events.append((shot['start'],shot['end'],'Header',r'{\an9\pos(3600,180)\fs40}'+stamp))
    srt=[]
    for start,end,style,text in sorted(events):
        if style!='Caption':
            continue
        clean=re.sub(r'\{[^}]*\}','',text).replace(r'\N','\n')
        stamps=[]
        for seconds in [start,end]:
            value=round(seconds*1000);h,value=divmod(value,3600000);m,value=divmod(value,60000);sec,ms=divmod(value,1000)
            stamps.append(f'{h:02d}:{m:02d}:{sec:02d},{ms:03d}')
        srt.append(str(len(srt)+1)+'\n'+stamps[0]+' --> '+stamps[1]+'\n'+clean+'\n')
    ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,84,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
Style: Header,Malgun Gothic,58,&H00D9E5E8,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,7,240,240,180,1
Style: Fact,Malgun Gothic,52,&H00AFD5D8,&H000000FF,&H00060606,&HA0000000,-1,0,0,0,100,100,0,0,3,3,1,7,260,260,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for start,end,style,text in sorted(events):
        stamps=[]
        for seconds in [start,end]:
            value=round(seconds*100);h,value=divmod(value,360000);m,value=divmod(value,6000);sec,cs=divmod(value,100)
            stamps.append(f'{h}:{m:02d}:{sec:02d}.{cs:02d}')
        ass+='Dialogue: 1,'+stamps[0]+','+stamps[1]+','+style+',,0,0,0,,'+text+'\n'
    (root/'.production/captions_01.ass').write_text(ass,encoding='utf-8')
    (root/'exports/subtitles_01.srt').write_text('\n'.join(srt),encoding='utf-8')
    concat=['ffconcat version 1.0']
    frames=root/'.production/frames';frames.mkdir(exist_ok=True)
    for shot in p['shots']:
        source=root/shot['image']
        if not source.exists():raise RuntimeError('장면 이미지 누락: '+str(source))
        target=frames/('%03d.png'%shot['id'])
        if not target.exists() or target.stat().st_mtime<source.stat().st_mtime:
            image=ImageOps.fit(Image.open(source).convert('RGB'),(W,H),method=Image.Resampling.LANCZOS)
            image.save(target,compress_level=2)
        concat.extend(["file '"+target.as_posix()+"'",'option framerate 30','duration %.9f'%(shot['frames']/30)])
    concat.extend(["file '"+target.as_posix()+"'",'option framerate 30'])
    (root/'.production/images_01.ffconcat').write_text('\n'.join(concat)+'\n',encoding='utf-8')
    if stage=='prepare':
        print('FIELD FILES 자막과 4K 화면 준비하는 단계 :: ',len(p['shots']),flush=True)
        sys.exit(0)
    final=root/p['deliverables']['final']
    command=[ff,'-y','-v','error','-f','concat','-safe','0','-i',str(root/'.production/images_01.ffconcat'),'-i',str(root/'audio/mix_01.wav'),'-vf','fps=30,setsar=1,ass=.production/captions_01.ass','-t',str(p['duration_seconds']),'-r','30','-fps_mode','cfr','-c:v','libx264','-preset','fast','-tune','stillimage','-crf','20','-profile:v','high','-level:v','5.1','-pix_fmt','yuv420p','-g','180','-threads','10','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(final)]
    command[-1:-1]=['-progress',str(root/'.production/render_progress_01.txt'),'-stats_period','1']
    print('FIELD FILES 4K 장편 인코딩하는 단계 :: ',p['duration_seconds'],len(p['shots']),final,flush=True)
    subprocess.run(command,cwd=root,check=True)
    p['encoding']['actual_bytes']=final.stat().st_size
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FIELD FILES 완성 영상 저장하는 단계 :: ',final.stat().st_size,flush=True)



if stage=='publish':
    video=root/p['deliverables']['final'];thumbnail=root/p['deliverables']['thumbnail']
    length=f"{int(p['duration_seconds']//60)}분 {p['duration_seconds']%60:.2f}초";size=f'{video.stat().st_size/1000000:.2f} MB'
    title=p['title']+' — '+p['subtitle']
    style="body{margin:0;background:#0c151d;color:#e9eef0;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1240px;margin:auto;padding:28px}a{color:#b9d9df}video,.cover{width:100%;height:auto}.box{background:#172833;padding:20px;margin:24px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:15px}figure{margin:0}figure img{width:100%}figcaption{font-size:14px}"
    header='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>'+style+'</style></head><body><main>'
    body=header+'<h1>'+html.escape(title)+'</h1><p>'+length+' · 3840×2160 · 16:9 · 30FPS · H.264/AAC · '+size+'</p><video controls preload="metadata" poster="'+thumbnail.name+'" src="'+video.name+'"></video><p><a href="'+video.name+'" download>완성 영상 MP4</a> · <a href="'+thumbnail.name+'" download>가로형 썸네일 PNG</a> · <a href="subtitles_01.srt">한국어 자막 SRT</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="'+thumbnail.name+'"><img class="cover" src="'+thumbnail.name+'"></a>'
    body+='<div class="box">FIELD FILES 2화입니다. EP.01의 에단 콜 기준 얼굴, 한국어 남성 목소리와 +13% 속도·-16Hz를 유지했습니다. 일렁임·워핑·떨림·줌 없이 새 장면을 전환합니다. 원문 125개 나레이션 구간을 보존하고 기존 최소 10분 조건을 위해 기존 단서에 근거한 짧은 해설 8구간을 보완했습니다. 가로형 4K 출력이며 원본 생성 이미지는 생성 해상도를 사용합니다.</div>'
    body+='<div class="box">주택은 이번 대본에 명시된 2층 구조, 정면 창문 2개·3개로 통일했습니다. 마이클의 구조 전후·동시 출현에 같은 기준 얼굴을 사용했습니다. 일반 구간은 4~8초, 긴박한 구간은 2~4초의 장면 전환을 우선하며 지정된 오프닝·15초 공통 엔딩은 별도로 유지합니다. 나레이션 사이 공백은 2초 미만으로 배치했습니다. 실사풍 생성 이미지와 기밀 자료 그래픽으로 구성한 비공식 창작 영상이며 실제 사건 기록이나 실제 촬영 영상이 아닙니다.</div>'
    body+='<p><a href="../images/gallery_01.html">모든 장면</a> · <a href="../prompts/image_prompts_01.json">내장 image_gen 프롬프트</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">사용한 나레이션</a> · <a href="../production_additions_01.json">보완 해설</a> · <a href="../references/character_master_01.png">에단 기준 이미지</a> · <a href="../references/house_master_01.png">주택 기준 이미지</a> · <a href="../references/michael_master_01.png">마이클 기준 이미지</a></p></main></body></html>'
    (root/'exports/00_LATEST.html').write_text(body,encoding='utf-8')
    cards=[]
    for shot in p['shots']:
        if 1<=shot['scene']<=11 and shot['type']!='card':
            name=Path(shot['image']).name
            cards.append('<figure><a href="'+name+'"><img src="'+name+'" loading="lazy"></a><figcaption>'+str(shot['scene']).zfill(2)+' · '+html.escape(shot['name'])+'</figcaption></figure>')
    (root/'images/gallery_01.html').write_text(header+'<h1>FIELD FILES EP.02 장면</h1><div class="grid">'+''.join(cards)+'</div></main></body></html>',encoding='utf-8')
    credits='SCP: FIELD FILES EP.02 — SCP-18905\n문이 없는 집 / THE HOUSE WITHOUT A DOOR\n\nSCP 세계관을 바탕으로 한 주인님 제공 창작 대본의 비공식 영상입니다. 공식 SCP 항목이나 실제 사건 기록으로 소개하지 않습니다.\n대본·고정 인물 설정: 주인님\n장면 이미지·썸네일 배경: 내장 image_gen\n자료 그래픽·정확한 문구·자막·음향·편집: 자체 제작\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +13% / -16Hz\nSCP Foundation 및 원본 로고: https://scp-wiki.wikidot.com/\n로고: Aelanna·far2 / CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n영상의 SCP 세계관 파생 요소는 동일 라이선스로 제공합니다.\n'
    (root/'credits_01.txt').write_text(credits,encoding='utf-8')
    (root/'exports/upload_text_01.txt').write_text(title+'\n그곳에서 나온 사람은 누구인가\n\n출입문이 없는 집. 창문 안에서 발견된23년 전의 실종자.\n\n'+credits+'\n#SCP #FIELD_FILES #SCP18905 #문이없는집 #기밀다큐멘터리\n',encoding='utf-8')
    (root/'exports/00_LATEST.txt').write_text(title+'\n'+length+' · '+size+'\n영상: '+video.name+'\n썸네일: '+thumbnail.name+'\n안내: 00_LATEST.html\n',encoding='utf-8')
    print('FIELD FILES 2화 전체 파일 안내 저장하는 단계 :: ',length,size,flush=True)
