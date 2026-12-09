import hashlib
import html
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_5959'
cache, exports = root / '.production', root / 'exports'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
stage = sys.argv[1]
W, H, fps, sr = 1080, 1920, 30, 48000
duration, body = p['duration_seconds'], p['body_end']
video = exports / p['exports']['video']
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
cues = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))

if stage == 'art':
    card = Image.new('RGBA', (W,H), 'black')
    logo = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (112,112), Image.Resampling.LANCZOS)
    card.alpha_composite(logo, (490-logo.width//2, 430))
    draw = ImageDraw.Draw(card)
    for text, y, size, color in [('SCP-5959', 620, 58, 'white'), ('NEAR-EARTH ANTIMEME', 715, 36, 'white'),
                                ('OBJECT CLASS: EUCLID-SUPERNUS', 820, 29, '#f0cf5a'),
                                ('SECURE. CONTAIN. PROTECT.', 965, 29, 'white'), ('확보. 격리. 보호.', 1030, 34, 'white')]:
        font = ImageFont.truetype(font_path, size)
        box = draw.textbbox((490,y), text, font=font, anchor='mm')
        assert box[0]>=100 and box[1]>=300 and box[2]<=880 and box[3]<=1220, (text,box)
        draw.text((490,y), text, font=font, fill=color, anchor='mm')
    card.convert('RGB').save(root / 'references/ending_card_01.png')
    cover = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (W,H), Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', (W,H))
    opacity = np.interp(np.arange(H), [0,300,460,650,950,1220,H-1], [50,90,25,0,30,135,0]).astype('uint8')
    shade.putalpha(Image.fromarray(np.tile(opacity[:,None],(1,W))))
    cover = Image.alpha_composite(cover,shade)
    draw = ImageDraw.Draw(cover)
    rows = [('SCP 기밀 다큐멘터리',340,37,'white'),('EP.34',410,43,'#e2c769'),
            ('SCP-5959',1035,61,'white'),('항밈 소행성',1125,64,'white')]
    boxes = []
    for text,y,size,color in rows:
        font = ImageFont.truetype(font_path,size)
        box = draw.textbbox((490,y),text,font=font,anchor='mm',stroke_width=3)
        assert box[0]>=100 and box[1]>=300 and box[2]<=880 and box[3]<=1220, (text,box)
        draw.text((490,y),text,font=font,anchor='mm',fill=color,stroke_width=3,stroke_fill='#030609')
        boxes.append({'text':text,'box':list(box)})
    cover.convert('RGB').save(exports / p['exports']['thumbnail'], optimize=True)
    (root / 'prompts/thumbnail_layout_01.json').write_text(json.dumps({'safe_rect':p['safe_rect'],'boxes':boxes},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    dust = Image.new('RGBA',(W,2300))
    brush = ImageDraw.Draw(dust)
    rng = np.random.default_rng(595934)
    for _ in range(1200):
        x,y=int(rng.integers(90,930)),int(rng.integers(500,1620))
        alpha=int(rng.integers(7,35))
        radius=int(rng.choice([1,1,1,2,3]))
        brush.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(171,184,193,alpha))
    dust.save(root / 'references/dust_particles_01.png')
    haze = Image.new('RGBA',(W,2300))
    brush = ImageDraw.Draw(haze)
    for _ in range(38):
        x,y=int(rng.integers(100,870)),int(rng.integers(600,1410))
        rx,ry=int(rng.integers(90,220)),int(rng.integers(10,32))
        brush.ellipse((x-rx,y-ry,x+rx,y+ry),fill=(151,164,176,int(rng.integers(2,9))))
    haze.filter(ImageFilter.GaussianBlur(22)).save(root / 'references/dust_haze_01.png')
    print('EP34 고정 엔딩과 세로 썸네일을 만드는 단계 :: ',exports / p['exports']['thumbnail'],flush=True)

if stage == 'prepare':
    font = ImageFont.truetype(font_path,42)
    subtitle_rows, layout, events, srt = [], [], [], []
    for cue in cues:
        for part in cue['parts']:
            rows,current=[],''
            for word in part['text'].split():
                candidate=(current+' '+word).strip()
                if current and font.getlength(candidate)>724:
                    rows.append(current)
                    current=word
                else:
                    current=candidate
            if current:
                rows.append(current)
            groups=[rows[index:index+2] for index in range(0,len(rows),2)]
            weights=[len(''.join(group)) for group in groups]
            cursor=part['start']
            for group,weight in zip(groups,weights):
                end=cursor+(part['end']-part['start'])*weight/sum(weights)
                subtitle_rows.append({'start':cursor,'end':end,'rows':group})
                cursor=end
    for index,entry in enumerate(subtitle_rows,1):
        stamps=[]
        for seconds in (entry['start'],entry['end']):
            value=round(seconds*1000)
            hour,value=divmod(value,3600000)
            minute,value=divmod(value,60000)
            second,millisecond=divmod(value,1000)
            stamps.append(f'{hour:02d}:{minute:02d}:{second:02d},{millisecond:03d}')
        srt.extend((str(index),stamps[0]+' --> '+stamps[1],'\n'.join(entry['rows']),''))
        for shot in p['shots']:
            low,high=max(entry['start'],shot['start']),min(entry['end'],shot['end'])
            if low>=high:
                continue
            y=1145
            width=max(font.getlength(row) for row in entry['rows'])
            box=[490-width/2-4,y-len(entry['rows'])*26-4,490+width/2+4,y+len(entry['rows'])*26+4]
            assert box[0]>=100 and box[1]>=300 and box[2]<=880 and box[3]<=1220,entry
            events.append((low,high,'Subtitle',r'{\pos(490,'+str(y)+')}' + r'\N'.join(entry['rows'])))
            layout.append({'shot':shot['id'],'start':low,'end':high,'rows':entry['rows'],'box':box})
    events.extend(((.08,4.5,'Header',r'{\pos(490,334)}SCP 기밀 다큐멘터리  ·  EP.34'),
                   (.08,4.5,'Small',r'{\pos(490,380)}SCP-5959  |  항밈 소행성')))
    ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Subtitle,Malgun Gothic,42,&H00FFFFFF,&H00FFFFFF,&H00040404,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Header,Malgun Gothic,27,&H00EEEEEA,&H00FFFFFF,&H00030303,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Small,Malgun Gothic,26,&H00DCD3BE,&H00FFFFFF,&H00030303,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for low,high,style,text in events:
        stamps=[]
        for seconds in (low,high):
            value=round(seconds*100)
            hour,value=divmod(value,360000)
            minute,value=divmod(value,6000)
            second,centisecond=divmod(value,100)
            stamps.append(f'{hour}:{minute:02d}:{second:02d}.{centisecond:02d}')
        ass+=f'Dialogue: 1,{stamps[0]},{stamps[1]},{style},,0,0,0,,{text}\n'
    (cache / 'captions_01.ass').write_text(ass,encoding='utf-8')
    (cache / 'caption_layout_01.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (exports / 'subtitles_01.srt').write_text('\n'.join(srt),encoding='utf-8')
    review=cache / 'source_review'
    review.mkdir(exist_ok=True)
    for shot in p['shots']:
        photo=Image.open(root / shot['image']).convert('RGB')
        assert abs(photo.width/photo.height-W/H)<.003,(shot['id'],photo.size)
        photo.save(review / f'shot_{shot["id"]:02d}.jpg',quality=95)
    print('EP34 동기화 자막과 원본 검수를 준비하는 단계 :: ',len(subtitle_rows),flush=True)

if stage == 'sound':
    count=round(duration*sr)
    music=np.zeros((count,2),dtype=np.float32)
    effects=np.zeros((count,2),dtype=np.float32)
    rng=np.random.default_rng(595934)
    for tick in np.arange(0,body,2.8):
        first,stop=round(tick*sr),min(round(body*sr),round((tick+3.5)*sr))
        t=np.arange(stop-first,dtype=np.float32)/sr
        envelope=np.minimum(1,t/.45)*np.minimum(1,(len(t)/sr-t)/.65)
        signal=np.zeros(len(t),dtype=np.float32)
        chord=[[48.999,58.270,73.416],[46.249,55,69.296],[43.654,51.913,65.406]][int(tick/2.8)%3]
        for frequency in chord:
            phase=2*np.pi*frequency*t+.04*np.sin(2*np.pi*4.5*t)
            for harmonic in range(1,7):
                signal+=.008/harmonic**1.4*np.sin(phase*harmonic+.12*harmonic)
        music[first:stop,0]+=signal*envelope
        music[first:stop,1]+=signal*envelope*.95
    events=[]
    for tick in np.arange(.45,body-.3,1.07):
        events.extend(((float(tick),'heart',.028,.22),(float(tick+.16),'heart',.017,.15)))
    for shot in p['shots']:
        if shot['id'] in (5,6,7,9,10,11,12,13,14,18):
            events.append((shot['start']+.12,'signal',.017,.16))
        if shot['id'] in (8,10,11,13,14,17):
            for tick in np.arange(shot['start']+.2,shot['end']-.2,1.1):
                events.append((float(tick+rng.uniform(-.1,.1)),'metal',.021,.55))
        if shot['id'] in (6,14,17):
            events.append((shot['start']+.08,'static',.025,.28))
    events.append((body-.14,'cutoff',.08,.14))
    for tick,kind,gain,length in events:
        first,stop=round(tick*sr),min(round(body*sr),round((tick+length)*sr))
        if stop<=first:
            continue
        t=np.arange(stop-first,dtype=np.float32)/sr
        if kind=='heart':
            signal=(np.sin(2*np.pi*(47*t-10*t*t))+.2*np.sin(2*np.pi*77*t))*np.minimum(1,t*160)*np.exp(-t*23)
        elif kind=='metal':
            signal=(np.sin(2*np.pi*183*t)+.5*np.sin(2*np.pi*293*t)+.2*np.sin(2*np.pi*421*t))*np.exp(-t*12)*np.minimum(1,t*140)
        elif kind=='signal':
            signal=np.sin(2*np.pi*(830*t+130*t*t))*np.sin(np.pi*t/length)**2
        else:
            noise=rng.normal(0,.5,len(t)).astype(np.float32)
            signal=(noise-np.convolve(noise,np.ones(11)/11,'same'))*np.minimum(1,t*100)*np.exp(-t*(4 if kind=='cutoff' else 10))
        effects[first:stop,0]+=signal*gain
        effects[first:stop,1]+=signal*gain*.88
    duck=np.ones(count,dtype=np.float32)
    for cue in cues:
        low,high=max(0,round((cue['start']-.04)*sr)),min(count,round((cue['end']+.08)*sr))
        duck[low:high]=.35
    music*=duck[:,None]
    effects*=np.sqrt(duck)[:,None]
    music[round(body*sr):]=0
    effects[round(body*sr):]=0
    with wave.open(str(root / 'audio/narration_01.wav'),'rb') as track:
        voice=np.frombuffer(track.readframes(track.getnframes()),dtype='<i2').astype(np.float32)/32768
    assert len(voice)==count
    mix=music+effects+voice[:,None]
    assert float(np.max(np.abs(mix)))<.99
    for name,data in [('music_01.wav',music),('effects_01.wav',effects),('mix_01.wav',mix)]:
        with wave.open(str(root / 'audio' / name),'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(sr)
            output.writeframes((data*32767).astype('<i2').tobytes())
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(root / 'audio/mix_01.wav'),'-c:a','libmp3lame','-b:a','192k',str(exports / 'audio_mix_01.mp3')],check=True)
    (cache / 'sound_events_01.json').write_text(json.dumps({'events':events,'voice_duck':.35,'peak':float(np.max(np.abs(mix))),'cutoff_time':body},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP34 저음 현악기와 심장박동·신호·금속·통신 음향을 만드는 단계 :: ',duration,flush=True)

if stage == 'clips':
    selected={int(value) for value in sys.argv[2:]} if len(sys.argv)>2 else set(range(1,20))
    plan=p['shots']+[{'id':19,'image':'references/ending_card_01.png','clip':'clips/shot_19_ending_01.mp4','frames':150}]
    regions=json.loads((cache / 'effect_regions_01.json').read_text(encoding='utf-8')) if (cache / 'effect_regions_01.json').exists() else {}
    for shot in plan:
        if shot['id'] not in selected:
            continue
        target=root / shot['clip']
        if target.exists() and len(sys.argv)==2:
            continue
        n=shot['frames']
        command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-filter_complex_threads','1','-threads','2',
                 '-loop','1','-framerate','30','-i',str(root / shot['image'])]
        if shot['id'] not in (2,4,19):
            command+=['-loop','1','-framerate','30','-i',str(root / 'references/dust_particles_01.png'),
                      '-loop','1','-framerate','30','-i',str(root / 'references/dust_haze_01.png')]
        if shot['id'] in (1,3,5,7,9,11,12,13,15,16,17,18):
            main=('scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840'
                  f",zoompan=z='1+.015*(1-cos(PI*on/{max(1,n-1)}))/2':x='iw/2-iw/zoom/2':y='ih*.43-ih*.43/zoom':d={n}:s=1080x1920:fps=30")
        else:
            main='scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1'
        graph='[0:v]'+main+'[v0];'
        current='v0'
        if shot['id']==2:
            graph+='[v0]split=2[observatory][display];[display]crop=118:82:662:906,boxblur=3:1[blurred];'
            graph+="[observatory][blurred]overlay=x=662:y=906:enable='lt(mod(t,1.8),.7)'[observed];"
            current='observed'
        if str(shot['id']) in regions:
            region=regions[str(shot['id'])]
            x,y,w,h=region['box']
            graph+=f'[{current}]split=2[back][region];[region]crop={w}:{h}:{x}:{y}[patch];'
            graph+=f"[back][patch]overlay=x='{x}+1.7*sin(t*1.1)':y='{y}+1.2*sin(t*.8)'[living];"
            current='living'
        if shot['id'] not in (2,4,19):
            speed=17 if shot['id'] in (6,8,10,11,14) else 8
            graph+=f"[{current}][1:v]overlay=x='7*sin(t*.4)':y='-mod(t*{speed},360)':shortest=1[particles];"
            graph+="[particles][2:v]overlay=x='-9*sin(t*.32)':y='-mod(t*6,360)':shortest=1[haze];"
            current='haze'
        if shot['id']==4:
            graph+=f"[{current}]eq=brightness='0.007*sin(10*t)':eval=frame[light];"
            current='light'
        if shot['id']==17:
            graph+=f"[{current}]eq=brightness='0.018*lt(mod(t,1.1),0.1)':eval=frame[impact];"
            current='impact'
        if shot['id']==14:
            graph+=f'[{current}]fade=t=out:st={n/fps-.10}:d=0.10[cut];'
            current='cut'
        graph+=f'[{current}]setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]'
        command+=['-filter_complex',graph,'-map','[out]','-frames:v',str(n),'-an']
        temp=target.with_suffix('.tmp.mp4')
        result=subprocess.run(command+['-c:v','h264_nvenc','-preset','p2','-tune','hq','-rc','vbr','-cq','16','-b:v','0','-bf','0','-g','60',str(temp)],cwd=root,capture_output=True)
        if result.returncode:
            result=subprocess.run(command+['-c:v','libx264','-preset','veryfast','-crf','16','-bf','0','-g','60','-threads','4',str(temp)],cwd=root,capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr.decode('utf-8',errors='replace'))
        temp.replace(target)
        print('EP34 먼지·지형과 안정적인 카메라 이동을 인코딩하는 단계 :: ',shot['id'],n,flush=True)

if stage == 'mux':
    assert duration<120,duration
    listing=cache / 'concat_01.txt'
    plan=p['shots']+[{'clip':'clips/shot_19_ending_01.mp4'}]
    listing.write_text('\n'.join("file '"+(root/s['clip']).as_posix()+"'" for s in plan)+'\n',encoding='utf-8')
    sequence=cache / 'sequence_01.mp4'
    subprocess.run([ff,'-nostdin','-y','-v','error','-f','concat','-safe','0','-i',str(listing),'-an','-c','copy',str(sequence)],check=True)
    bitrate=math.floor((p['encoding']['target_bytes']*8/duration-128000)/1000)
    for attempt in range(2):
        for number in (1,2):
            command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-i',str(sequence)]
            if number==2:
                command+=['-i',str(root / 'audio/mix_01.wav')]
            command+=['-vf','ass=.production/captions_01.ass','-map','0:v:0','-frames:v',str(round(duration*fps)),
                      '-r','30','-fps_mode','cfr','-c:v','libx264','-preset','fast','-profile:v','high','-level:v','4.1',
                      '-b:v',str(bitrate)+'k','-maxrate',str(round(bitrate*1.65))+'k','-bufsize',str(bitrate*3)+'k',
                      '-pass',str(number),'-passlogfile',str(cache / 'vbr_pass_01'),'-pix_fmt','yuv420p','-threads','6']
            command+=['-an','-f','null','NUL'] if number==1 else ['-map','1:a:0','-c:a','aac','-b:a','128k','-ar','48000','-ac','2','-movflags','+faststart',str(video)]
            print('EP34 H.264 VBR 2-Pass로 마무리하는 단계 :: ',number,bitrate,flush=True)
            subprocess.run(command,cwd=root,check=True)
        if 45000000<=video.stat().st_size<=50000000:
            break
        bitrate=math.floor(bitrate*47500000/video.stat().st_size)
    assert 45000000<=video.stat().st_size<=50000000
    p['encoding'].update(actual_video_kbps=bitrate,actual_bytes=video.stat().st_size)
    (root / 'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP34 완성 영상을 저장하는 단계 :: ',video,video.stat().st_size,flush=True)

if stage == 'verify':
    result=subprocess.run([ff,'-nostdin','-v','error','-i',str(video),'-f','null','NUL'],capture_output=True)
    assert result.returncode==0,result.stderr
    info=subprocess.run([ff,'-nostdin','-hide_banner','-i',str(video)],capture_output=True).stderr.decode('utf-8',errors='replace')
    assert '1080x1920' in info and '30 fps' in info and 'Video: h264' in info and 'Audio: aac' in info
    assert duration<120 and p['ending_seconds']==5 and len(p['shots'])==18
    timing=json.loads((cache / 'narration_timing_01.json').read_text(encoding='utf-8'))
    diction=json.loads((cache / 'diction_review_01.json').read_text(encoding='utf-8'))
    assert timing['speed_processing']==1.0 and timing['sentence_count']==19
    assert sum(row['comma_count'] for row in diction)==18
    assert all(len(row['commas'])==row['comma_count'] for row in diction)
    assert all(part['final_quiet_seconds']>=.10 for row in diction for part in row['commas'])
    plan=p['shots']+[{'id':19,'start_frame':round(body*fps),'frames':150}]
    indexes=[]
    for shot in plan:
        indexes.extend((shot['start_frame'],shot['start_frame']+shot['frames']//2,shot['start_frame']+shot['frames']-1))
    folder=cache / 'encoded_frames'
    folder.mkdir(exist_ok=True)
    select='+'.join(f'eq(n,{index})' for index in indexes)
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(video),'-vf',"select='"+select+"'",'-fps_mode','vfr','-q:v','2',str(folder / '%03d.jpg')],check=True)
    files=sorted(folder.glob('*.jpg'))
    assert len(files)==57
    for index,shot in enumerate(plan):
        strip=Image.new('RGB',(1080,640))
        for part in range(3):
            image=Image.open(files[index*3+part])
            assert image.size==(W,H)
            strip.paste(image.resize((360,640),Image.Resampling.LANCZOS),(part*360,0))
        strip.save(cache / f'cut_review_{shot["id"]:02d}.jpg',quality=95)
    record={'episode':'34','special_edition':False,'regular_episode_number':34,'scp_number':'5959',
            'duration_seconds':duration,'script_target_seconds':118,'body_seconds':body,'ending_seconds':5,
            'video_bytes':video.stat().st_size,'resolution':[W,H],'fps':fps,'video_codec':'H.264','audio_codec':'AAC',
            'encoding':'VBR 2-Pass','voice':p['voice'],'tempo_processing':1.0,'scene_count':6,'story_images':18,
            'narration_sentences':19,'marked_comma_pauses':15,'pronunciation_number_pauses':3,'full_audio_video_decode':True,
            'safe_rect':p['safe_rect'],'subtitle_mode':'burned-in Korean and separate SRT','encoded_review_frames':57,
            'source_images_individually_reviewed':False,'encoded_cuts_individually_reviewed':False,
            'direct_audio_listening':False,'video_sha256':hashlib.sha256(video.read_bytes()).hexdigest(),
            'source_sha256':hashlib.sha256((root / 'source_script_01.txt').read_bytes()).hexdigest()}
    (root / 'production_record_01.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP34 재생 오류와 최종 프레임을 확인하는 단계 :: ',57,video.stat().st_size,flush=True)

if stage == 'publish':
    title=p['title']
    thumbnail=p['exports']['thumbnail']
    seconds=round(duration)
    size=video.stat().st_size/1000000
    page='<!doctype html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>body{margin:0;background:#080f15;color:#edf2f6;font:16px/1.7 "Malgun Gothic",sans-serif}main{max-width:1040px;margin:auto;padding:28px}a{color:#b7d4e9}video,img.cover{display:block;width:min(100%,380px);height:auto;margin:22px auto}nav{display:flex;gap:18px;flex-wrap:wrap}.meta{color:#aebecb}</style></head><body><main><h1>'+html.escape(title)+'</h1><p>'+html.escape(p['subtitle'])+'</p><p class="meta">정규 EP.34 · '+f'{seconds//60}분 {seconds%60:02d}초 · 1080×1920 · 30FPS · H.264/AAC · {size:.2f} MB'+'</p><video controls playsinline preload="metadata" poster="'+thumbnail+'" src="'+video.name+'"></video><nav><a href="'+video.name+'" download>영상 MP4</a><a href="'+thumbnail+'" download>세로 썸네일 PNG</a><a href="subtitles_01.srt" download>동기화 자막 SRT</a><a href="narration_01.mp3">나레이션</a><a href="audio_mix_01.mp3">전체 음향</a></nav><a href="'+thumbnail+'"><img class="cover" src="'+thumbnail+'" alt="EP34 항밈 소행성 썸네일"></a><p>6개 장면, 본편 18컷과 5초 고정 엔딩. 원문 나레이션을 모두 문장별로 녹음하고 지정 쉼표에서 자연스럽게 호흡했습니다. 내부 개체의 정확한 외형은 드러내지 않습니다.</p><nav><a href="../source_script_01.txt">제공 원문</a><a href="../narration_script_01.txt">낭독·자막 원고</a><a href="../prompts/generation_manifest_01.json">내장 image_gen 프롬프트</a><a href="../timeline_01.json">타임라인</a><a href="../production_record_01.json">제작 기록</a><a href="../credits_01.txt">출처·라이선스</a><a href="../images/gallery_01.html">본편 이미지</a></nav></main></body></html>'
    (exports / '00_LATEST.html').write_text(page,encoding='utf-8')
    (exports / '00_LATEST.txt').write_text(title+'\n'+f'길이: {seconds//60}분 {seconds%60:02d}초\n용량: {size:.2f} MB\n영상: {video.name}\n전체 안내: 00_LATEST.html\n',encoding='utf-8')
    credits='EP.34 SCP 기밀 다큐멘터리 | SCP-5959 항밈 소행성\n\n대본·각색: 주인님 제공 원문\n원작: SCP-5959 — Near-Earth Antimeme\n원작 저작자: swordlover87\nhttps://scp-wiki.wikidot.com/scp-5959\nSCP 재단 로고: Aelanna / far2\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n본 영상의 SCP 세계관 파생 요소는 동일 라이선스로 제공합니다.\n장면 이미지와 썸네일 배경: 내장 image_gen\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +15% / -16Hz\n저음 현악기·심장박동·전자 신호·금속 진동·통신 잡음: 자체 합성\n자막·문구·화면 효과·편집: 자체 제작\n'
    (root / 'credits_01.txt').write_text(credits,encoding='utf-8')
    (exports / 'upload_text_01.txt').write_text(title+'\n'+p['subtitle']+'\n\n'+credits+'\n#SCP #SCP5959 #항밈소행성 #NearEarthAntimeme #우주공포 #기밀다큐멘터리 #Shorts #Reels\n',encoding='utf-8')
    gallery='<!doctype html><html lang="ko"><head><meta charset="UTF-8"><title>EP34 본편 이미지</title><style>body{background:#080f15;color:white;font:16px sans-serif}main{max-width:1100px;margin:auto}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}figure{margin:0}img{width:100%}</style></head><body><main><h1>EP.34 · 본편 18컷</h1><div class="grid">'
    for shot in p['shots']:
        name=Path(shot['image']).name
        gallery+='<figure><a href="'+name+'"><img loading="lazy" src="'+name+'"></a><figcaption>'+str(shot['id'])+' · SCENE '+str(shot['scene'])+'</figcaption></figure>'
    (root / 'images/gallery_01.html').write_text(gallery+'</div></main></body></html>',encoding='utf-8')
    print('EP34 영상·썸네일과 제작 기록을 연결하는 단계 :: ',exports / '00_LATEST.html',flush=True)
