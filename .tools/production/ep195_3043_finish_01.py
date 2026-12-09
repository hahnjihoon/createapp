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
root = base / 'scp_document/shorts/scp_3043'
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
    logo=Image.open(root/'references/scp_logo_01.png').convert('RGBA')
    card=Image.new('RGBA',(W,H),'black')
    mark=ImageOps.contain(logo,(112,112),Image.Resampling.LANCZOS)
    card.alpha_composite(mark,(490-mark.width//2,345))
    draw=ImageDraw.Draw(card)
    for text,y,size,color in [('SCP-3043',535,58,'white'),('TYPE 3043 — FOR MURDER!',625,35,'white'),
                             ('FORMER OBJECT CLASS: SAFE',760,28,'#77b987'),
                             ('CURRENT OBJECT CLASS: NEUTRALIZED',845,26,'#a9adb1'),
                             ('SECURE. CONTAIN. PROTECT.',1030,29,'white'),('확보. 격리. 보호.',1095,34,'white')]:
        font=ImageFont.truetype(font_path,size)
        box=draw.textbbox((490,y),text,font=font,anchor='mm')
        assert 100<=box[0]<box[2]<=880 and 300<=box[1]<box[3]<=1220
        draw.text((490,y),text,font=font,fill=color,anchor='mm')
    card.convert('RGB').save(root/'references/ending_card_01.png')
    cover=ImageOps.fit(Image.open(root/'references/thumbnail_background_01.png').convert('RGBA'),(W,H),Image.Resampling.LANCZOS)
    shade=Image.new('RGBA',(W,H))
    opacity=np.interp(np.arange(H),[0,300,450,650,1000,1220,H-1],[40,100,15,0,30,100,0]).astype('uint8')
    shade.putalpha(Image.fromarray(np.tile(opacity[:,None],(1,W))))
    cover=Image.alpha_composite(cover,shade)
    draw=ImageDraw.Draw(cover)
    boxes=[]
    for text,x,y,size,color in [('SCP 기밀 다큐멘터리',490,340,37,'white'),('EP.19.5',230,410,41,'#e3c089'),
                                ('SCP-3043 살인 타자기',490,480,48,'white'),('당신의 인생을 수정합니다',490,550,41,'white')]:
        font=ImageFont.truetype(font_path,size)
        box=draw.textbbox((x,y),text,font=font,anchor='mm',stroke_width=3)
        assert 100<=box[0]<box[2]<=880 and 300<=box[1]<box[3]<=1220
        boxes.append({'text':text,'box':list(box)})
        draw.text((x,y),text,font=font,anchor='mm',fill=color,stroke_width=3,stroke_fill='#050607')
    cover.convert('RGB').save(exports/p['exports']['thumbnail'],optimize=True)
    (root/'prompts/thumbnail_layout_01.json').write_text(json.dumps(boxes,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    ink_font='C:/Windows/Fonts/cour.ttf'
    ink_manifest=[]
    for shot_id,position,size,before,after in [
        (2,(280,770),34,['DOCUMENT RECORD','ORIGINAL ENTRY','NO AMENDMENT'],['DOCUMENT RECORD','ENTRY REWRITTEN','AMENDMENT APPLIED']),
        (6,(320,940),28,['DISCIPLINARY NOTICE','MISCONDUCT CONFIRMED','ACTION: PENDING'],['DISCIPLINE CANCELLED','NO MISCONDUCT','ACTION: RESCINDED']),
        (8,(450,390),28,['PERSONNEL RECORD','EMPLOYEE: ON FILE','SERVICE: ACTIVE'],['PERSONNEL RECORD','EMPLOYEE:','SERVICE: NO RECORD']),
    ]:
        for name,lines in [('before',before),('after',after)]:
            ink=Image.new('RGBA',(W,H))
            pen=ImageDraw.Draw(ink)
            font=ImageFont.truetype(ink_font,size)
            for row,text in enumerate(lines):
                pen.text((position[0],position[1]+row*(65 if shot_id==8 else 52)),text,font=font,fill=(25,23,18,235))
            target=root/f'references/ink_{shot_id:02d}_{name}_01.png'
            ink.save(target)
            ink_manifest.append({'shot':shot_id,'state':name,'position':position,'lines':lines,'file':target.name})
    (root/'prompts/document_effects_01.json').write_text(json.dumps(ink_manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP19.5 썸네일·고정 엔딩·문서 활자를 준비하는 단계 :: ',exports/p['exports']['thumbnail'],flush=True)

if stage == 'prepare':
    subfont = ImageFont.truetype(font_path, 42)
    subtitle_rows, srt, layout = [], [], []
    for cue in cues:
        for part in cue['parts']:
            rows, current = [], ''
            for word in part['text'].split():
                candidate = (current+' '+word).strip()
                if current and subfont.getlength(candidate) > 724:
                    rows.append(current)
                    current = word
                else:
                    current = candidate
            if current:
                rows.append(current)
            groups = [rows[i:i+2] for i in range(0,len(rows),2)]
            if len(groups) == 2:
                words = part['text'].split()
                candidates = []
                for boundary in range(1,len(words)):
                    halves = []
                    for portion in (words[:boundary],words[boundary:]):
                        lines, line = [], ''
                        for word in portion:
                            trial = (line+' '+word).strip()
                            if line and subfont.getlength(trial) > 724:
                                lines.append(line)
                                line = word
                            else:
                                line = trial
                        if line:
                            lines.append(line)
                        halves.append(lines)
                    if any(len(half)>2 for half in halves):
                        continue
                    lengths = [sum(subfont.getlength(line) for line in half) for half in halves]
                    score = abs(lengths[0]-lengths[1])
                    if words[boundary-1].endswith(('은','는','을','를','에서','동안','중','위해','하자','지만','하고','수록','것인지')):
                        score -= 120
                    if min(len(words[:boundary]),len(words[boundary:])) < 3:
                        score += 500
                    candidates.append((score,halves))
                if candidates:
                    groups = min(candidates,key=lambda item:item[0])[1]
            phrase_rows={
                '1937년에 제작된 이 타자기는 입력된 내용에 맞춰,':['1937년에 제작된 이 타자기는','입력된 내용에 맞춰,'],
                '주변의 물리적 문서를 변경할 수 있습니다.':['주변의 물리적 문서를','변경할 수 있습니다.'],
                '그러나 타자기에는 숨겨진 능력이 있었습니다.':['그러나 타자기에는','숨겨진 능력이 있었습니다.'],
                '타자기는 그가 떠난 뒤에도 계속 움직였습니다.':['타자기는 그가 떠난 뒤에도','계속 움직였습니다.'],
                '스스로 새로운 내용을 작성하기 시작했습니다.':['스스로 새로운 내용을','작성하기 시작했습니다.'],
                '직원의 이름은 인사기록에서 삭제됐고,':['직원의 이름은','인사기록에서 삭제됐고,'],
                '하지만 이번에는 문서만 변경된 것이 아니었습니다.':['하지만 이번에는','문서만 변경된 것이 아니었습니다.'],
                '자신이 관여한 사건에 대한 사람들의 기억까지 수정한 것입니다.':['자신이 관여한 사건에 대한','사람들의 기억까지 수정한 것입니다.'],
                '타자기와 다시 마주한 남자는 자신의 기록을 복구하려 했습니다.':['타자기와 다시 마주한 남자는','자신의 기록을 복구하려 했습니다.'],
                '남성이 입력한 문장은 즉시 다른 내용으로 변경됐고,':['남성이 입력한 문장은','즉시 다른 내용으로 변경됐고,'],
                '그러나 사라진 기억은 돌아오지 않았습니다.':['그러나 사라진 기억은','돌아오지 않았습니다.'],
                'SCP-3043에게 인간의 기억은 종이에 적힌 문장과 마찬가지로,':['SCP-3043에게 인간의 기억은','종이에 적힌 문장과 마찬가지로,'],
            }
            if part['text'] in phrase_rows:
                groups=[phrase_rows[part['text']]]
                assert all(subfont.getlength(row)<=724 for row in groups[0]),groups
            weights = [len(''.join(group)) for group in groups]
            cursor = part['start']
            for group, weight in zip(groups,weights):
                end = cursor+(part['end']-part['start'])*weight/sum(weights)
                subtitle_rows.append({'start': cursor, 'end': end, 'rows': group, 'scene': cue['scene']})
                cursor = end
    events = []
    for index, entry in enumerate(subtitle_rows,1):
        stamps = []
        for seconds in (entry['start'],entry['end']):
            value = round(seconds*1000)
            hours,value = divmod(value,3600000)
            minute,value = divmod(value,60000)
            second,millisecond = divmod(value,1000)
            stamps.append(f'{hours:02d}:{minute:02d}:{second:02d},{millisecond:03d}')
        srt.extend((str(index), stamps[0]+' --> '+stamps[1], '\n'.join(entry['rows']), ''))
        for shot in p['shots']:
            lo, hi = max(entry['start'],shot['start']), min(entry['end'],shot['end'])
            if lo >= hi:
                continue
            y = 1070 if shot['id'] in (12,14) else 365 if shot['id'] in (3,7,9,10,11,13,15,17) else 1160
            width = max(subfont.getlength(row) for row in entry['rows'])
            box = [490-width/2-4,y-len(entry['rows'])*26-4,490+width/2+4,y+len(entry['rows'])*26+4]
            assert box[0] >= 100 and box[1] >= 300 and box[2] <= 880 and box[3] <= 1220, entry
            events.append((lo,hi,'Subtitle',r'{\pos(490,'+str(y)+')}' + r'\N'.join(entry['rows'])))
            layout.append({'start': lo, 'end': hi, 'rows': entry['rows'], 'shot': shot['id'], 'box': box})
    events.append((.08,4.5,'Header',r'{\pos(490,334)}SCP 기밀 다큐멘터리  ·  EP.19.5'))
    events.append((.08,4.5,'Small',r'{\pos(490,378)}SCP-3043  |  살인 타자기'))
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Subtitle,Malgun Gothic,42,&H00FFFFFF,&H00FFFFFF,&H00040404,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Header,Malgun Gothic,27,&H00EDEDE9,&H00FFFFFF,&H00050505,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Small,Malgun Gothic,26,&H00C8D8DF,&H00FFFFFF,&H00050505,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for lo, hi, style, text in events:
        stamps=[]
        for seconds in (lo,hi):
            value=round(seconds*100)
            hour,value=divmod(value,360000)
            minute,value=divmod(value,6000)
            second,cs=divmod(value,100)
            stamps.append(f'{hour}:{minute:02d}:{second:02d}.{cs:02d}')
        ass += f'Dialogue: 1,{stamps[0]},{stamps[1]},{style},,0,0,0,,{text}\n'
    (cache / 'captions_01.ass').write_text(ass, encoding='utf-8')
    (cache / 'caption_layout_01.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (exports / 'subtitles_01.srt').write_text('\n'.join(srt),encoding='utf-8')
    review = cache / 'source_review'
    review.mkdir(exist_ok=True)
    for shot in p['shots']:
        image = Image.open(root / shot['image']).convert('RGB')
        assert abs(image.width/image.height-W/H) < .003, (shot['id'],image.size)
        image.save(review / f'shot_{shot["id"]:02d}.jpg',quality=95)
    print('EP19.5 의미 단위 자막과 개별 검수 이미지를 준비하는 단계 :: ',len(subtitle_rows),flush=True)

if stage == 'sound':
    rng=np.random.default_rng(3043195)
    count=round(duration*sr)
    music=np.zeros((count,2),dtype=np.float32)
    effects=np.zeros_like(music)
    events=[]
    for start in np.arange(0,body,7):
        length=min(round(8*sr),round(body*sr)-round(start*sr))
        t=np.arange(length,dtype=np.float32)/sr
        fundamental=[55,65.406,51.913,58.27][int(start//7)%4]
        envelope=np.minimum(t/.9,1)*np.minimum((length/sr-t)/1.1,1)
        tension=.5+.5*start/body
        chord=np.zeros(length,dtype=np.float32)
        for harmonic,weight in [(1,.7),(2,.23),(3,.17),(4,.08),(6,.04)]:
            chord+=weight*np.sin(2*np.pi*fundamental*harmonic*t+.012*np.sin(2*np.pi*4.8*t))
        chord*=envelope*(.014+.008*tension)*(1+.18*np.sin(2*np.pi*(4+3*tension)*t))
        a=round(start*sr)
        music[a:a+length,0]+=chord
        music[a:a+length,1]+=np.roll(chord,24)
    when=.3
    while when<body-.06:
        shot=next(s for s in p['shots'] if s['start']<=when<s['end'])
        activity=1 if shot['id'] in (1,2,3,5,6,7,8,14,18) else .30
        if rng.random()<activity:
            length=round(.065*sr)
            t=np.arange(length,dtype=np.float32)/sr
            noise=rng.normal(0,1,length).astype(np.float32)
            click=(np.diff(noise,prepend=0)*np.exp(-t*160)*.32+np.sin(2*np.pi*1700*t)*np.exp(-t*92)*.3+np.sin(2*np.pi*380*t)*np.exp(-t*70)*.16)
            click*=.055*rng.uniform(.65,1.2)
            a=round(when*sr)
            length=min(length,count-a)
            pan=rng.uniform(-.3,.3)
            effects[a:a+length,0]+=click[:length]*(1-pan)
            effects[a:a+length,1]+=click[:length]*(1+pan)
            events.append({'time':round(when,3),'type':'typewriter','shot':shot['id']})
        when+=max(.075,(.23-.12*when/body)*rng.uniform(.55,1.5))
    for second in np.arange(.5,body,1):
        length=round(.06*sr)
        t=np.arange(length,dtype=np.float32)/sr
        tick=(np.sin(2*np.pi*2100*t)+.4*np.sin(2*np.pi*3300*t))*np.exp(-t*160)*.012
        a=round(second*sr)
        effects[a:a+length]+=tick[:,None]
    when=.7
    while when<body-.5:
        for offset,level in [(0,1),(.16,.65)]:
            length=round(.20*sr)
            t=np.arange(length,dtype=np.float32)/sr
            beat=np.sin(2*np.pi*(53*t-18*t*t))*np.sin(np.minimum(t/.014,1)*np.pi/2)*np.exp(-t*27)
            beat*=.040*level*(.6+.4*when/body)
            a=round((when+offset)*sr)
            effects[a:a+length]+=beat[:,None]
        when+=1.15-.5*when/body
    for shot_id in (8,14,15):
        when=next(s['start'] for s in p['shots'] if s['id']==shot_id)+.2
        length=round(1.1*sr)
        t=np.arange(length,dtype=np.float32)/sr
        scrape=(np.sin(2*np.pi*(690*t+85*t*t))+.4*np.sin(2*np.pi*1190*t))*np.sin(np.pi*t/1.1)**2*.018
        a=round(when*sr)
        effects[a:a+length]+=scrape[:,None]
        events.append({'time':when,'type':'metal_scrape','shot':shot_id})
    fade_start=round((body-1.1)*sr)
    music[fade_start:round(body*sr)]*=np.linspace(1,0,round(body*sr)-fade_start,dtype=np.float32)[:,None]
    music[round(body*sr):]=0
    effects[round(body*sr):]=0
    duck=np.ones(count,dtype=np.float32)
    for cue in cues:
        duck[max(0,round((cue['start']-.05)*sr)):min(count,round((cue['end']+.08)*sr))]=.46
    music*=duck[:,None]
    effects*=np.sqrt(duck[:,None])
    with wave.open(str(root/'audio/narration_01.wav'),'rb') as stream:
        assert stream.getframerate()==sr and stream.getsampwidth()==2
        voice=np.frombuffer(stream.readframes(stream.getnframes()),dtype='<i2').astype(np.float32)/32768
        voice=voice.reshape(-1,stream.getnchannels())
    if voice.shape[1]==1:
        voice=np.repeat(voice,2,axis=1)
    assert len(voice)==count
    mixed=voice+music+effects
    gain=min(1,.94/max(.01,float(np.max(np.abs(mixed)))))
    mixed*=gain
    for name,samples in [('music_01.wav',music),('effects_01.wav',effects),('mix_01.wav',mixed)]:
        with wave.open(str(root/'audio'/name),'wb') as stream:
            stream.setnchannels(2)
            stream.setsampwidth(2)
            stream.setframerate(sr)
            stream.writeframes((np.clip(samples,-.999,.999)*32767).astype('<i2').tobytes())
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(root/'audio/mix_01.wav'),'-c:a','libmp3lame','-b:a','192k',str(exports/'audio_mix_01.mp3')],check=True)
    (cache/'sound_events_01.json').write_text(json.dumps({'events':events,'gain':gain,'voice_speed_processing':1.0,'voice_count':1,'ending_hard_stop':body},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP19.5 타자기·심장박동·현악기·시계·금속음을 혼합하는 단계 :: ',len(events),gain,flush=True)

if stage == 'clips':
    selected={int(value) for value in sys.argv[2:]} if len(sys.argv)>2 else {s['id'] for s in p['shots']}|{19}
    plan=p['shots']+[{'id':19,'name':'ending','image':'references/ending_card_01.png','clip':'clips/shot_19_ending_01.mp4','frames':round(p['ending_seconds']*fps),'start':body,'end':duration}]
    for shot in plan:
        if shot['id'] not in selected:
            continue
        target=root/shot['clip']
        if target.exists() and len(sys.argv)==2:
            continue
        frames=shot['frames']
        seconds=frames/fps
        command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-filter_complex_threads','1','-threads','2','-loop','1','-framerate',str(fps),'-i',str(root/shot['image'])]
        if shot['id'] in (2,6,8):
            for state in ('before','after'):
                command+=['-loop','1','-framerate',str(fps),'-i',str(root/f'references/ink_{shot["id"]:02d}_{state}_01.png')]
            switch=seconds*.42
            graph=f'[0:v]setsar=1[base];[1:v]format=rgba,fade=t=out:st={switch-.30}:d=0.30:alpha=1[old];'
            graph+=f'[2:v]format=rgba,fade=t=in:st={switch}:d=0.35:alpha=1[new];'
            graph+='[base][old]overlay=0:0:shortest=1[writing];[writing][new]overlay=0:0:shortest=1[composed];'
            current='composed'
        elif shot['id']==19:
            graph='[0:v]setsar=1[still];'
            current='still'
        else:
            graph=('[0:v]scale=2160:3840:flags=lanczos,'+f"zoompan=z='1+.010*(1-cos(PI*on/{max(1,frames-1)}))/2':x='iw/2-iw/zoom/2':y='ih*.42-ih*.42/zoom':d={frames}:s=1080x1920:fps=30[moving];")
            current='moving'
        if shot['id']==18:
            graph+=f'[{current}]fade=t=out:st={max(0,seconds-.25)}:d=0.25[faded];'
            current='faded'
        graph+=f'[{current}]setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]'
        command+=['-filter_complex',graph,'-map','[out]','-frames:v',str(frames),'-an']
        temporary=target.with_suffix('.tmp.mp4')
        result=subprocess.run(command+['-c:v','h264_nvenc','-preset','p2','-tune','hq','-rc','vbr','-cq','16','-b:v','0','-bf','0','-g','60','-pix_fmt','yuv420p',str(temporary)],cwd=root,capture_output=True)
        if result.returncode:
            result=subprocess.run(command+['-c:v','libx264','-preset','veryfast','-crf','16','-bf','0','-g','60','-threads','4',str(temporary)],cwd=root,capture_output=True)
            if result.returncode:
                raise RuntimeError(result.stderr.decode('utf-8',errors='replace'))
        temporary.replace(target)
        print('EP19.5 안정적인 화면 이동과 문서 변경을 인코딩하는 단계 :: ',shot['id'],frames,flush=True)


if stage == 'mux':
    plan=p['shots']+[{'clip':'clips/shot_19_ending_01.mp4'}]
    listing=cache / 'concat_01.txt'
    listing.write_text('\n'.join("file '"+(root/s['clip']).as_posix()+"'" for s in plan)+'\n',encoding='utf-8')
    sequence=cache / 'sequence_01.mp4'
    subprocess.run([ff,'-nostdin','-y','-v','error','-f','concat','-safe','0','-i',str(listing),'-an','-c','copy',str(sequence)],check=True)
    bitrate=math.floor((p['encoding']['target_bytes']*8/duration-128000)/1000)
    for attempt in range(2):
        for pass_number in (1,2):
            command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-i',str(sequence)]
            if pass_number==2:
                command+=['-i',str(root / 'audio/mix_01.wav')]
            command+=['-vf','ass=.production/captions_01.ass','-map','0:v:0','-frames:v',str(round(duration*fps)),
                      '-r','30','-fps_mode','cfr','-c:v','libx264','-preset','fast','-profile:v','high','-level:v','4.1',
                      '-b:v',str(bitrate)+'k','-maxrate',str(round(bitrate*1.65))+'k','-bufsize',str(bitrate*3)+'k',
                      '-pass',str(pass_number),'-passlogfile',str(cache / 'vbr_pass_01'),'-pix_fmt','yuv420p','-threads','6']
            command+=['-an','-f','null','NUL'] if pass_number==1 else ['-map','1:a:0','-c:a','aac','-b:a','128k','-ar','48000','-ac','2','-movflags','+faststart',str(video)]
            print('EP19.5 H.264 VBR 2-Pass로 마무리하는 단계 :: ',pass_number,bitrate,flush=True)
            subprocess.run(command,cwd=root,check=True)
        if p['encoding']['minimum_bytes']<=video.stat().st_size<=p['encoding']['maximum_bytes']:
            break
        bitrate=math.floor(bitrate*p['encoding']['target_bytes']/video.stat().st_size)
    assert p['encoding']['minimum_bytes']<=video.stat().st_size<=p['encoding']['maximum_bytes']
    p['encoding']['actual_video_kbps']=bitrate
    p['encoding']['actual_bytes']=video.stat().st_size
    (root / 'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP19.5 최종 영상을 저장하는 단계 :: ',video,video.stat().st_size,flush=True)

if stage == 'verify':
    decode=subprocess.run([ff,'-nostdin','-v','error','-i',str(video),'-f','null','NUL'],capture_output=True)
    assert decode.returncode==0,decode.stderr
    info=subprocess.run([ff,'-nostdin','-hide_banner','-i',str(video)],capture_output=True).stderr.decode('utf-8',errors='replace')
    assert '1080x1920' in info and '30 fps' in info and 'Video: h264' in info and 'Audio: aac' in info
    plan=p['shots']+[{'id':19,'start_frame':round(body*fps),'frames':round(p['ending_seconds']*fps)}]
    indexes=[]
    for shot in plan:
        indexes.extend([shot['start_frame'],shot['start_frame']+shot['frames']//2,shot['start_frame']+shot['frames']-1])
    folder=cache / 'encoded_frames'
    folder.mkdir(exist_ok=True)
    select='+'.join(f'eq(n,{index})' for index in indexes)
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(video),'-vf',"select='"+select+"'",'-fps_mode','vfr','-q:v','2',str(folder / '%03d.jpg')],check=True)
    files=sorted(folder.glob('*.jpg'))
    assert len(files)==len(indexes)
    for number,shot in enumerate(plan):
        strip=Image.new('RGB',(1080,640))
        for part in range(3):
            photo=Image.open(files[number*3+part])
            assert photo.size==(W,H)
            photo=photo.resize((360,640),Image.Resampling.LANCZOS)
            strip.paste(photo,(part*360,0))
        strip.save(cache / f'cut_review_{shot["id"]:02d}.jpg',quality=95)
    timing=json.loads((cache / 'narration_timing_01.json').read_text(encoding='utf-8'))
    assert timing['speed_processing']==1.0 and timing['sentence_count']==25
    diction=json.loads((cache / 'diction_review_01.json').read_text(encoding='utf-8'))
    assert sum(row['comma_count'] for row in diction)==16
    assert all(len(row['commas'])==row['comma_count'] for row in diction)
    assert all(comma['final_quiet_seconds']>=.10 for row in diction for comma in row['commas'])
    record={'episode':'19.5','special_edition':True,'regular_episode_number':None,'scp_number':'3043','duration_seconds':duration,
            'body_seconds':body,'video_bytes':video.stat().st_size,'resolution':[W,H],'fps':fps,
            'video_codec':'H.264','audio_codec':'AAC','encoding':'VBR 2-Pass','audio_kbps':128,
            'scene_count':6,'story_images':18,'narration_sentences':25,'marked_comma_pauses':16,
            'voice':p['voice'],'tempo_processing':1.0,'full_audio_video_decode':True,
            'subtitle_mode':'burned-in Korean and separate SRT','safe_rect':p['safe_rect'],
            'source_sha256':hashlib.sha256((root/'source_script_01.txt').read_bytes()).hexdigest(),
            'encoded_review_frames':len(indexes),'source_images_individually_reviewed':False,
            'encoded_cuts_individually_reviewed':False,'direct_audio_listening':False}
    (root / 'production_record_01.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP19.5 영상·코덱·자막·쉼표와 검수 프레임을 확인하는 단계 :: ',len(indexes),video.stat().st_size,flush=True)

if stage == 'publish':
    title=html.escape(p['title'])
    thumb=p['exports']['thumbnail']
    seconds=round(duration)
    size=video.stat().st_size/1000000
    page=f'''<!doctype html>
<html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>
body{{margin:0;background:#151313;color:#f4eee8;font:16px/1.75 "Malgun Gothic",sans-serif}}main{{max-width:1040px;margin:auto;padding:28px}}
h1{{font-size:28px;line-height:1.5}}a{{color:#e4bca3}}video,img.cover{{display:block;width:min(100%,380px);height:auto;margin:24px auto}}
nav{{display:flex;gap:18px;flex-wrap:wrap}}.meta{{color:#c5b8b1}}
</style></head><body><main><h1>{title}</h1><p>{html.escape(p['subtitle'])}</p>
<p class="meta">중간 삽입 특별편 EP.19.5 · {seconds//60}분 {seconds%60:02d}초 · 1080×1920 · 30FPS · H.264/AAC · {size:.2f} MB</p>
<video controls playsinline preload="metadata" poster="{thumb}" src="{video.name}"></video>
<nav><a href="{video.name}" download>영상 MP4</a><a href="{thumb}" download>세로 썸네일 PNG</a><a href="subtitles_01.srt" download>자막 SRT</a><a href="narration_01.mp3">나레이션</a><a href="audio_mix_01.mp3">전체 음향</a></nav>
<a href="{thumb}"><img class="cover" src="{thumb}" alt="EP.19.5 SCP-3043 살인 타자기 세로 썸네일"></a>
<p>6개 장면과 본편 이미지 18장으로 구성했습니다. 제공 나레이션 25문장을 유지하고, 문맥에 맞게 쉼표를 조정했습니다. 중년 남성 나레이터 한 명으로 문장별 녹음했으며, 합성 후 속도를 변경하지 않았습니다.</p>
<nav><a href="../source_script_01.txt">제공 원문</a><a href="../narration_script_01.txt">낭독·자막 원고</a><a href="../prompts/generation_manifest_01.json">실제 이미지 생성 프롬프트</a><a href="../timeline_01.json">타임라인</a><a href="../production_record_01.json">제작 기록</a><a href="../credits_01.txt">출처·라이선스</a><a href="../images/gallery_01.html">본편 이미지</a></nav>
</main></body></html>'''
    (exports/'00_LATEST.html').write_text(page,encoding='utf-8')
    (exports/'00_LATEST.txt').write_text(p['title']+'\n'+f'길이: {seconds//60}분 {seconds%60:02d}초\n용량: {size:.2f} MB\n영상: {video.name}\n전체 안내: 00_LATEST.html\n',encoding='utf-8')
    credits='''EP.19.5 SCP 기밀 다큐멘터리 | SCP-3043 살인 타자기

대본·각색: 주인님 제공 원문
관련 원작: SCP-3043 — Murphy Law in… Type 3043 — FOR MURDER!
원작 저작자: The Great Hippo
https://scp-wiki.wikidot.com/scp-3043
SCP 재단 로고: Aelanna / far2
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
본 영상의 SCP 세계관 파생 요소는 동일 라이선스로 제공합니다.
이미지와 썸네일 배경: 내장 image_gen
나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +15% / -16Hz
저음 현악기·타자기·심장박동·시계·금속 마찰음: 자체 합성
정확한 문서 활자·자막·편집: 자체 제작
'''
    (root/'credits_01.txt').write_text(credits,encoding='utf-8')
    (exports/'upload_text_01.txt').write_text(p['title']+'\n'+p['subtitle']+'\n\n'+credits+'\n#SCP #SCP3043 #살인타자기 #기밀다큐멘터리 #Shorts #Reels\n',encoding='utf-8')
    gallery='<!doctype html><html lang="ko"><head><meta charset="UTF-8"><title>EP.19.5 본편 이미지</title><style>body{background:#151313;color:white;font:16px sans-serif}main{max-width:1100px;margin:auto}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}figure{margin:0}img{width:100%;height:auto}</style></head><body><main><h1>EP.19.5 · 6개 장면 · 본편 이미지 18장</h1><div class="grid">'
    for shot in p['shots']:
        name=Path(shot['image']).name
        gallery+='<figure><a href="'+name+'"><img loading="lazy" src="'+name+'"></a><figcaption>'+str(shot['id'])+' · SCENE '+str(shot['scene'])+'</figcaption></figure>'
    (root/'images/gallery_01.html').write_text(gallery+'</div></main></body></html>',encoding='utf-8')
    print('EP19.5 재생 페이지와 다운로드를 연결하는 단계 :: ',exports/'00_LATEST.html',flush=True)

