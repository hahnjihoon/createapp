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
root = base / 'scp_document/shorts/scp_3143_ep35'
cache, exports = root / '.production', root / 'exports'
p = json.loads((root / 'project_02.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
stage = sys.argv[1]
shot_by_id = {shot['id']:shot for shot in p['shots']}
W, H, fps, sr = 1080, 1920, 30, 48000
duration, body = p['duration_seconds'], p['body_end']
video = exports / p['exports']['video']
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
cues = json.loads((cache / 'captions_02.json').read_text(encoding='utf-8'))

if stage == 'art':
    logo = Image.open(root / 'references/scp_logo_01.png').convert('RGBA')
    card = Image.new('RGBA', (W, H), 'black')
    mark = ImageOps.contain(logo, (112, 112), Image.Resampling.LANCZOS)
    card.alpha_composite(mark, (490-mark.width//2, 345))
    draw = ImageDraw.Draw(card)
    for text, y, size, color in [('SCP-3143', 520, 52, 'white'), ('MURPHY LAW', 585, 42, 'white'),
                                ('OBJECT CLASS: EUCLID', 655, 32, '#e7c85a'),
                                ('SCP-3043', 790, 52, 'white'),
                                ('OBJECT CLASS: NEUTRALIZED', 870, 30, '#a9adb1'),
                                ('SECURE. CONTAIN. PROTECT.', 1045, 29, 'white'),
                                ('확보. 격리. 보호.', 1110, 34, 'white')]:
        font = ImageFont.truetype(font_path, size)
        box = draw.textbbox((490, y), text, font=font, anchor='mm')
        assert box[0] >= 100 and box[1] >= 300 and box[2] <= 880 and box[3] <= 1220
        draw.text((490, y), text, font=font, fill=color, anchor='mm')
    card.convert('RGB').save(root / 'references/ending_card_02.png')
    cover = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (W,H), Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', (W,H))
    opacity = np.interp(np.arange(H), [0, 300, 460, 700, 960, 1220, 1600, H-1], [80, 110, 50, 0, 30, 120, 0, 0]).astype('uint8')
    shade.putalpha(Image.fromarray(np.tile(opacity[:,None], (1,W))))
    cover = Image.alpha_composite(cover, shade)
    draw = ImageDraw.Draw(cover)
    rows = [('SCP 기밀 다큐멘터리', 490, 340, 37, '#f0f0ef'), ('EP.35', 230, 410, 44, '#e7c85a'),
            ('SCP-3143 VS SCP-3043', 490, 1125, 45, '#f5f4f0'), ('현실조작자의 대결', 490, 1190, 44, 'white')]
    boxes = []
    for text, x, y, size, color in rows:
        font = ImageFont.truetype(font_path, size)
        box = draw.textbbox((x,y), text, font=font, anchor='mm', stroke_width=3)
        assert box[0] >= 100 and box[1] >= 300 and box[2] <= 880 and box[3] <= 1220
        boxes.append({'text': text, 'box': list(box)})
        draw.text((x,y), text, font=font, anchor='mm', fill=color, stroke_width=3, stroke_fill='#06090a')
    cover.convert('RGB').save(exports / p['exports']['thumbnail'], optimize=True)
    (root / 'prompts/thumbnail_layout_02.json').write_text(json.dumps({'safe_rect': p['safe_rect'], 'boxes': boxes}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    rain = Image.new('RGBA', (W, 2320))
    brush = ImageDraw.Draw(rain)
    rng = np.random.default_rng(3143185)
    for _ in range(115):
        x, y = int(rng.integers(0,W)), int(rng.integers(0,2320))
        length = int(rng.integers(15,43))
        brush.line((x,y,x-4,y+length), fill=(195,210,218,int(rng.integers(12,40))), width=1)
    rain.save(root / 'references/rain_overlay_02.png')
    smoke = Image.new('RGBA', (W, H))
    brush = ImageDraw.Draw(smoke)
    for offset in range(8):
        points = [(int(455+offset*8+36*math.sin(y/115+offset*.3)),y) for y in range(180,960,8)]
        brush.line(points, fill=(215,220,222,12), width=9)
    smoke.filter(ImageFilter.GaussianBlur(17)).save(root / 'references/smoke_overlay_02.png')
    print('EP35 안전 영역의 썸네일과 엔딩을 만드는 단계 :: ', exports / p['exports']['thumbnail'], flush=True)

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
                    if words[boundary-1] == '영화' and words[boundary].startswith('대본'):
                        continue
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
            y = 365 if shot['id'] in (4,18,21) else 1160
            width = max(subfont.getlength(row) for row in entry['rows'])
            box = [490-width/2-4,y-len(entry['rows'])*26-4,490+width/2+4,y+len(entry['rows'])*26+4]
            assert box[0] >= 100 and box[1] >= 300 and box[2] <= 880 and box[3] <= 1220, entry
            events.append((lo,hi,'Subtitle',r'{\pos(490,'+str(y)+')}' + r'\N'.join(entry['rows'])))
            layout.append({'start': lo, 'end': hi, 'rows': entry['rows'], 'shot': shot['id'], 'box': box})
    events.append((.08,4.5,'Header',r'{\pos(490,334)}SCP 기밀 다큐멘터리  ·  EP.35'))
    events.append((.08,4.5,'Small',r'{\pos(490,378)}SCP-3143 VS SCP-3043'))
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
    (cache / 'captions_02.ass').write_text(ass, encoding='utf-8')
    (cache / 'caption_layout_02.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (exports / 'subtitles_02.srt').write_text('\n'.join(srt),encoding='utf-8')
    review = cache / 'source_review_02'
    review.mkdir(exist_ok=True)
    for shot in p['shots']:
        image = Image.open(root / shot['image']).convert('RGB')
        assert abs(image.width/image.height-W/H) < .003, (shot['id'],image.size)
        image.save(review / f'shot_{shot["id"]:02d}.jpg',quality=95)
    print('EP35 의미 단위 자막과 개별 검수 이미지를 준비하는 단계 :: ',len(subtitle_rows),flush=True)

if stage == 'sound':
    count=round(duration*sr)
    music=np.zeros((count,2),dtype=np.float32)
    effects=np.zeros((count,2),dtype=np.float32)
    rng=np.random.default_rng(3143185)
    for begin in np.arange(0,duration,4.0):
        first,stop=round(begin*sr),min(count,round((begin+4.7)*sr))
        t=np.arange(stop-first,dtype=np.float32)/sr
        envelope=np.minimum(1,t/.8)*np.minimum(1,(len(t)/sr-t)/.9)
        chord=[[55,65.406,82.407],[51.913,61.735,77.782],[48.999,58.270,73.416]][int(begin/4)%3]
        signal=np.zeros(len(t),dtype=np.float32)
        for frequency in chord:
            signal+=(.009*np.sin(2*np.pi*frequency*t+.14*np.sin(2*np.pi*.13*t))
                     +.002*np.sin(2*np.pi*frequency*2.003*t))
        music[first:stop,0]+=signal*envelope
        music[first:stop,1]+=signal*envelope*.94
    events=[]
    for beat,tick in enumerate(np.arange(.3,body,.375)):
        events.append((float(tick),'kick' if beat%2==0 else 'brush',.021 if beat%2==0 else .010,.25))
    for scene in p['scenes']:
        if scene['id'] in (2,5,6):
            for tick in np.arange(scene['start']+.35,min(scene['end']-.3,scene['start']+5),.28):
                events.append((float(tick+rng.uniform(-.035,.035)),'type',.027,.075))
        if scene['id'] in (2,5):
            events.append((scene['start']+.08,'static',.018,.24))
        if scene['id'] in (4,7):
            for tick in np.arange(scene['start']+.3,scene['end']-.3,1.15):
                events.extend(((float(tick),'heart',.026,.23),(float(tick+.16),'heart',.016,.16)))
    for number in (7,13):
        shot=shot_by_id[number]
        events.append((shot['start']+.05,'engine',.045,min(5,shot['end']-shot['start']-.1)))
    events.append((shot_by_id[12]['start']+.12,'gun',.11,.42))
    for offset in (.1,.55):
        events.append((shot_by_id[19]['start']+offset,'gun',.12,.42))
    for tick,kind,gain,length in events:
        first,stop=round(tick*sr),min(count,round((tick+length)*sr))
        t=np.arange(stop-first,dtype=np.float32)/sr
        if kind in ('kick','heart'):
            signal=(np.sin(2*np.pi*(49*t-16*t*t))+.23*np.sin(2*np.pi*83*t))*np.exp(-t*24)*np.minimum(1,t*180)
        elif kind=='type':
            noise=rng.normal(0,.5,len(t)).astype(np.float32)
            signal=(noise+.45*np.sin(2*np.pi*1810*t)+.3*np.sin(2*np.pi*2740*t))*np.exp(-t*95)
        elif kind=='engine':
            frequency=44+16*np.minimum(t/2,1)+3*np.sin(2*np.pi*.75*t)
            phase=2*np.pi*np.cumsum(frequency)/sr
            noise=rng.normal(0,.16,len(t)).astype(np.float32)
            signal=(.6*np.sin(phase)+.25*np.sin(phase*2)+.1*np.sin(phase*3)+noise)*np.minimum(1,t*10)*np.minimum(1,(length-t)*5)
        elif kind=='gun':
            noise=rng.normal(0,.7,len(t)).astype(np.float32)
            signal=(noise*np.exp(-t*45)+.4*np.sin(2*np.pi*88*t)*np.exp(-t*14))*np.minimum(1,t*2500)
        else:
            noise=rng.normal(0,.35,len(t)).astype(np.float32)
            signal=(noise-np.convolve(noise,np.ones(15)/15,'same'))*np.exp(-t*(20 if kind=='brush' else 8))
        effects[first:stop,0]+=signal*gain
        effects[first:stop,1]+=signal*gain*.87
    for shot in p['shots']:
        if shot['id'] in (1,2,3,5,7,9,13,22):
            first,stop=round(shot['start']*sr),round(shot['end']*sr)
            noise=rng.normal(0,.012,stop-first).astype(np.float32)
            noise=np.convolve(noise,np.ones(5)/5,'same').astype(np.float32)
            effects[first:stop,0]+=noise
            effects[first:stop,1]+=np.roll(noise,37)*.9
    duck=np.ones(count,dtype=np.float32)
    for cue in cues:
        low,high=max(0,round((cue['start']-.04)*sr)),min(count,round((cue['end']+.08)*sr))
        duck[low:high]=.36
    music*=duck[:,None]
    effects*=np.sqrt(duck)[:,None]
    fade=np.clip((count-np.arange(count))/(sr*1.2),0,1).astype(np.float32)
    music*=fade[:,None]
    effects*=fade[:,None]
    with wave.open(str(root / 'audio/narration_02.wav'),'rb') as track:
        voice=np.frombuffer(track.readframes(track.getnframes()),dtype='<i2').astype(np.float32)/32768
    assert len(voice)==count
    mix=music+effects+voice[:,None]
    assert np.max(np.abs(mix)) < .99
    for name,data in [('music_02.wav',music),('effects_02.wav',effects),('mix_02.wav',mix)]:
        with wave.open(str(root / 'audio' / name),'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(sr)
            output.writeframes((data*32767).astype('<i2').tobytes())
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(root / 'audio/mix_02.wav'),'-c:a','libmp3lame','-b:a','192k',str(exports / 'audio_mix_02.mp3')],check=True)
    (cache / 'sound_events_02.json').write_text(json.dumps({'events':events,'voice_duck':.36,'peak':float(np.max(np.abs(mix)))},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP35 현악기·재즈 드럼·타자기·빗소리·엔진·심장박동·총성을 만드는 단계 :: ',duration,flush=True)

if stage == 'clips':
    selected={int(value) for value in sys.argv[2:]} if len(sys.argv)>2 else {s['id'] for s in p['shots']}|{24}
    plan=p['shots']+[{'id':24,'name':'ending','image':'references/ending_card_02.png',
                      'clip':'clips/revision_02/shot_24_ending_02.mp4','frames':round(p['ending_seconds']*fps),'start':body,'end':duration}]
    effect_regions=json.loads((cache / 'effect_regions_01.json').read_text(encoding='utf-8')) if (cache / 'effect_regions_01.json').exists() else {}
    for shot in plan:
        if shot['id'] not in selected:
            continue
        target=root / shot['clip']
        if target.exists() and len(sys.argv)==2:
            continue
        frames=shot['frames']
        seconds=frames/fps
        command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-filter_complex_threads','1','-threads','2',
                 '-loop','1','-framerate',str(fps),'-i',str(root / shot['image'])]
        if shot['id'] in (1,3,7,9,13,22):
            command+=['-loop','1','-framerate',str(fps),'-i',str(root / 'references/rain_overlay_02.png')]
        if shot['id'] in (3,15,17,19,21,23):
            command+=['-loop','1','-framerate',str(fps),'-i',str(root / 'references/smoke_overlay_02.png')]
        if shot['id'] in (1,3,4,6,7,8,9,10,13,14,15,16,17,19,21,22,23):
            filters=('scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840'
                     f",zoompan=z='1+.012*(1-cos(PI*on/{max(1,frames-1)}))/2':x='iw/2-iw/zoom/2':y='ih*.42-ih*.42/zoom':d={frames}:s=1080x1920:fps=30")
        else:
            filters='scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1'
        if shot['id'] == 4:
            filters+=",hue=s='max(0,1-t/1.15)'"
        if shot['id'] == 20:
            filters+=",hue=s='min(1,t/1.1)'"
        if shot['id'] in (2,3,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19):
            filters+=",noise=alls=1:allf=t+u,drawbox=x=41:y=0:w=1:h=1920:color=white@.11:t=fill:enable='lt(mod(t,3.73),.12)'"
        graph='[0:v]'+filters+'[v0];'
        current='v0'
        if str(shot['id']) in effect_regions:
            region=effect_regions[str(shot['id'])]
            x,y,w,h=region['box']
            graph+=f'[{current}]split=2[back][piece];[piece]crop={w}:{h}:{x}:{y}[patch];'
            shift=f"{region['pixels']}*sin(2*PI*t*{region['hz']})"
            patch_x=f'{x}+{shift}' if region.get('axis','x')=='x' else str(x)
            patch_y=f'{y}+{shift}' if region.get('axis','x')=='y' else str(y)
            graph+=f"[back][patch]overlay=x='{patch_x}':y='{patch_y}':enable='lt(mod(t,{region['period']}),{region['active']})'[moving];"
            current='moving'
        if shot['id'] in (1,3,7,9,13,22):
            graph+=f"[{current}][1:v]overlay=x=0:y='-mod(t*170,380)':shortest=1[raining];"
            current='raining'
        if shot['id'] in (3,15,17,19,21,23):
            smoke_input = 2 if shot['id'] == 3 else 1
            graph+=f"[{current}][{smoke_input}:v]overlay=x='8*sin(t*.35)':y='-min(t*9,240)':shortest=1[smoking];"
            current='smoking'
        if shot['id']==22:
            graph+=f'[{current}]fade=t=out:st={max(0,seconds-.3)}:d=0.3[fade];'
            current='fade'
        graph+=f'[{current}]setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]'
        command+=['-filter_complex',graph,'-map','[out]','-frames:v',str(frames),'-an']
        temp=target.with_suffix('.tmp.mp4')
        gpu=['-c:v','h264_nvenc','-preset','p2','-tune','hq','-rc','vbr','-cq','16','-b:v','0','-bf','0','-g','60','-pix_fmt','yuv420p',str(temp)]
        result=subprocess.run(command+gpu,cwd=root,capture_output=True)
        if result.returncode:
            cpu=['-c:v','libx264','-preset','veryfast','-crf','16','-bf','0','-g','60','-threads','4',str(temp)]
            result=subprocess.run(command+cpu,cwd=root,capture_output=True)
            if result.returncode:
                raise RuntimeError(result.stderr.decode('utf-8',errors='replace'))
        temp.replace(target)
        print('EP35 안정적인 카메라와 환경 효과를 인코딩하는 단계 :: ',shot['id'],frames,flush=True)

if stage == 'mux':
    plan=p['shots']+[{'clip':'clips/revision_02/shot_24_ending_02.mp4'}]
    listing=cache / 'concat_02.txt'
    listing.write_text('\n'.join("file '"+(root/s['clip']).as_posix()+"'" for s in plan)+'\n',encoding='utf-8')
    sequence=cache / 'sequence_02.mp4'
    subprocess.run([ff,'-nostdin','-y','-v','error','-f','concat','-safe','0','-i',str(listing),'-an','-c','copy',str(sequence)],check=True)
    bitrate=math.floor((p['encoding']['target_bytes']*8/duration-128000)/1000)
    for attempt in range(2):
        for pass_number in (1,2):
            command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-i',str(sequence)]
            if pass_number==2:
                command+=['-i',str(root / 'audio/mix_02.wav')]
            command+=['-vf','ass=.production/captions_02.ass','-map','0:v:0','-frames:v',str(round(duration*fps)),
                      '-r','30','-fps_mode','cfr','-c:v','libx264','-preset','fast','-profile:v','high','-level:v','4.1',
                      '-b:v',str(bitrate)+'k','-maxrate',str(round(bitrate*1.65))+'k','-bufsize',str(bitrate*3)+'k',
                      '-pass',str(pass_number),'-passlogfile',str(cache / 'vbr_pass_02'),'-pix_fmt','yuv420p','-threads','6']
            command+=['-an','-f','null','NUL'] if pass_number==1 else ['-map','1:a:0','-c:a','aac','-b:a','128k','-ar','48000','-ac','2','-movflags','+faststart',str(video)]
            print('EP35 H.264 VBR 2-Pass로 마무리하는 단계 :: ',pass_number,bitrate,flush=True)
            subprocess.run(command,cwd=root,check=True)
        if p['encoding']['minimum_bytes']<=video.stat().st_size<=p['encoding']['maximum_bytes']:
            break
        bitrate=math.floor(bitrate*p['encoding']['target_bytes']/video.stat().st_size)
    assert p['encoding']['minimum_bytes']<=video.stat().st_size<=p['encoding']['maximum_bytes']
    p['encoding']['actual_video_kbps']=bitrate
    p['encoding']['actual_bytes']=video.stat().st_size
    (root / 'project_02.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP35 최종 영상을 저장하는 단계 :: ',video,video.stat().st_size,flush=True)

if stage == 'verify':
    assert duration < 180
    decode=subprocess.run([ff,'-nostdin','-v','error','-i',str(video),'-f','null','NUL'],capture_output=True)
    assert decode.returncode==0,decode.stderr
    info=subprocess.run([ff,'-nostdin','-hide_banner','-i',str(video)],capture_output=True).stderr.decode('utf-8',errors='replace')
    assert '1080x1920' in info and '30 fps' in info and 'Video: h264' in info and 'Audio: aac' in info
    plan=p['shots']+[{'id':24,'start_frame':round(body*fps),'frames':round(p['ending_seconds']*fps)}]
    indexes=[]
    for shot in plan:
        indexes.extend([shot['start_frame'],shot['start_frame']+shot['frames']//2,shot['start_frame']+shot['frames']-1])
    folder=cache / 'encoded_frames_02'
    folder.mkdir(exist_ok=True)
    select='+'.join(f'eq(n,{index})' for index in indexes)
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(video),'-vf',"select='"+select+"'",'-fps_mode','vfr','-q:v','2',str(folder / '%03d.jpg')],check=True)
    files=sorted(folder.glob('*.jpg'))
    assert len(files)==len(indexes)
    (cache / 'cut_review_02').mkdir(exist_ok=True)
    for number,shot in enumerate(plan):
        strip=Image.new('RGB',(1080,640))
        for part in range(3):
            photo=Image.open(files[number*3+part])
            assert photo.size==(W,H)
            photo=photo.resize((360,640),Image.Resampling.LANCZOS)
            strip.paste(photo,(part*360,0))
        strip.save(cache / 'cut_review_02' / f'cut_{shot["id"]:02d}.jpg',quality=95)
    timing=json.loads((cache / 'narration_timing_02.json').read_text(encoding='utf-8'))
    assert timing['speed_processing']==1.0 and timing['sentence_count']==sum(len(scene['sentences']) for scene in p['scenes'])
    diction=json.loads((cache / 'diction_review_02.json').read_text(encoding='utf-8'))
    assert sum(row['comma_count'] for row in diction)==sum(sentence['spoken'].count(',') for scene in p['scenes'] for sentence in scene['sentences'])
    assert all(len(row['commas'])==row['comma_count'] for row in diction)
    assert all(comma['final_quiet_seconds']>=.10 for row in diction for comma in row['commas'])
    record={'episode':'35','regular_episode_number':35,'scp_number':'3143','duration_seconds':duration,
            'body_seconds':body,'video_bytes':video.stat().st_size,'resolution':[W,H],'fps':fps,
            'video_codec':'H.264','audio_codec':'AAC','encoding':'VBR 2-Pass','audio_kbps':128,
            'scene_count':7,'story_images':22,'story_cuts':23,'new_generated_images':0,'narration_sentences':timing['sentence_count'],'marked_comma_pauses':sum(row['comma_count'] for row in diction),
            'voice':p['voice'],'tempo_processing':1.0,'full_audio_video_decode':True,
            'subtitle_mode':'burned-in Korean and separate SRT','safe_rect':p['safe_rect'],
            'source_sha256':hashlib.sha256((root/'source_script_02.txt').read_bytes()).hexdigest(),
            'encoded_review_frames':len(indexes),'source_images_individually_reviewed':False,
            'encoded_cuts_individually_reviewed':False,'direct_audio_listening':False}
    (root / 'production_record_02.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP35 영상·코덱·자막·쉼표와 검수 프레임을 확인하는 단계 :: ',len(indexes),video.stat().st_size,flush=True)

if stage == 'publish':
    title=p['title']
    thumb=p['exports']['thumbnail']
    seconds=round(duration)
    size=video.stat().st_size/1000000
    page='<!doctype html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>body{margin:0;background:#101417;color:#f1f1ed;font:16px/1.7 "Malgun Gothic",sans-serif}main{max-width:1040px;margin:auto;padding:28px}a{color:#d9c49b}video,img.cover{display:block;width:min(100%,380px);height:auto;margin:22px auto}nav{display:flex;gap:18px;flex-wrap:wrap}.meta{color:#b6c2c5}</style></head><body><main><h1>'+html.escape(title)+'</h1><p>'+html.escape(p['subtitle'])+'</p><p class="meta">정규 EP.35 수정본 · '+f'{seconds//60}분 {seconds%60:02d}초 · 1080×1920 · 30FPS · H.264/AAC · {size:.2f} MB'+'</p><video controls playsinline preload="metadata" poster="'+thumb+'" src="'+video.name+'"></video><nav><a href="'+video.name+'" download>수정 영상 MP4</a><a href="'+thumb+'" download>세로 썸네일 PNG</a><a href="subtitles_02.srt" download>동기화 자막 SRT</a><a href="narration_02.mp3">나레이션</a><a href="audio_mix_02.mp3">전체 음향</a><a href="00_VERSION_01.html">이전 완성본</a></nav><a href="'+thumb+'"><img class="cover" src="'+thumb+'" alt="SCP-3143 VS SCP-3043 썸네일"></a><p>기존 장면을 유지하며 타자기의 초기 능력과 은폐, 기록 공백, 능력 충돌과 자진 격리 제안을 보완했습니다.</p><nav><a href="../source_script_02.txt">추가 제공 원문</a><a href="../narration_script_02.txt">낭독·자막 원고</a><a href="../revision_changes_02.json">반영 내용</a><a href="../timeline_02.json">타임라인</a><a href="../production_record_02.json">제작 기록</a><a href="../credits_02.txt">출처·라이선스</a><a href="../images/gallery_02.html">본편 이미지</a></nav></main></body></html>'
    (exports / '00_LATEST.html').write_text(page,encoding='utf-8')
    (exports / '00_LATEST.txt').write_text(title+'\n'+f'길이: {seconds//60}분 {seconds%60:02d}초\n용량: {size:.2f} MB\n영상: {video.name}\n전체 안내: 00_LATEST.html\n',encoding='utf-8')
    credits=(root / 'credits_01.txt').read_text(encoding='utf-8').split('\n',1)[1]
    credits=title+'\n'+credits+'\n수정본: 기존 장면 이미지 22장과 썸네일 배경 재사용, 새 장면 이미지 생성 0장.\n'
    (root / 'credits_02.txt').write_text(credits,encoding='utf-8')
    provided=(root / 'source_script_02.txt').read_text(encoding='utf-8')
    description=provided.split('유튜브 영상 설명',1)[1].strip()
    (exports / 'upload_text_02.txt').write_text(title+'\n\n'+description+'\n',encoding='utf-8')
    gallery='<!doctype html><html lang="ko"><head><meta charset="UTF-8"><title>EP35 수정본 이미지</title><style>body{background:#101417;color:white;font:16px sans-serif}main{max-width:1100px;margin:auto}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}figure{margin:0}img{width:100%}</style></head><body><main><h1>EP.35 · 기존 이미지 22장 · 본편 23컷</h1><div class="grid">'
    for shot in p['shots']:
        name=Path(shot['image']).name
        gallery+='<figure><a href="'+name+'"><img loading="lazy" src="'+name+'"></a><figcaption>'+str(shot['id'])+' · SCENE '+str(shot['scene'])+'</figcaption></figure>'
    (root / 'images/gallery_02.html').write_text(gallery+'</div></main></body></html>',encoding='utf-8')
    print('EP35 수정본 재생 페이지와 다운로드를 연결하는 단계 :: ',exports / '00_LATEST.html',flush=True)
