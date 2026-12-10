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
from PIL import Image, ImageDraw, ImageFont, ImageOps

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/video/scp_1983_ep11'
cache=root/'.production'
exports=root/'exports'
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
cues=json.loads((cache/'captions_01.json').read_text(encoding='utf-8'))
timing=json.loads((cache/'narration_timing_01.json').read_text(encoding='utf-8'))
W,H,fps,sr=1920,1080,30,48000
body,duration=p['body_end'],p['duration_seconds']
ff=str(base/'.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
font_path='C:/Windows/Fonts/malgunbd.ttf'
video=exports/p['exports']['video']
stage=sys.argv[1]

if stage=='art':
    photo=Image.open(root/'references/thumbnail_background_01.png').convert('RGBA')
    cover=ImageOps.fit(photo,(W,H),Image.Resampling.LANCZOS)
    shade=Image.new('RGBA',(W,H))
    ramp=np.interp(np.arange(H),[0,650,820,1080],[0,0,20,75]).astype('uint8')
    shade.putalpha(Image.fromarray(np.tile(ramp[:,None],(1,W))))
    cover=Image.alpha_composite(cover,shade)
    lettering=Image.new('RGBA',(980,440))
    draw=ImageDraw.Draw(lettering)
    draw.polygon([(70,15),(370,15),(355,78),(55,78)],fill='#a82222')
    draw.text((210,46),'SCP-1983',font=ImageFont.truetype(font_path,43),anchor='mm',fill='white',stroke_width=1,stroke_fill='#540c0c')
    boxes=[]
    for text,x,y,size,color in [('최면 속의',70,107,116,'#ffde63'),('목격자',50,230,200,'white')]:
        font=ImageFont.truetype(font_path,size)
        draw.text((x+8,y+11),text,font=font,anchor='lt',fill='#9c151b',stroke_width=13,stroke_fill='#150509')
        draw.text((x,y),text,font=font,anchor='lt',fill=color,stroke_width=9,stroke_fill='#03070c')
        boxes.append({'text':text,'local_box':list(draw.textbbox((x,y),text,font=font,anchor='lt',stroke_width=13))})
    lettering=lettering.rotate(3,Image.Resampling.BICUBIC,expand=True)
    cover.alpha_composite(lettering,(855,555))
    p['exports']['thumbnail']='thumbnail_field_files_ep11_scp1983_02.png'
    p['thumbnail_revision']='큰 얼굴·문밖으로 뻗는 손·대각선 헤드라이트와 황색·흰색의 두 줄 제목'
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    cover.convert('RGB').save(exports/p['exports']['thumbnail'],optimize=True)
    (root/'prompts/thumbnail_layout_01.json').write_text(json.dumps(boxes,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('FIELD FILES 11화 썸네일의 정확한 문구를 넣는 단계 :: ',exports/p['exports']['thumbnail'],flush=True)

if stage=='prepare':
    font=ImageFont.truetype(font_path,48)
    layout=[]
    srt=[]
    events=[]
    units=[]
    protected={'그것은 심장이었습니다.','하나가 아니었습니다.','최면이 끝났습니다.'}
    for shot in p['shots']:
        owned=[(number,cue) for number,cue in enumerate(cues,1) if shot['start']<=(cue['start']+cue['end'])/2<shot['end']]
        cursor=0
        while cursor<len(owned):
            number,first=owned[cursor]
            selected=[(number,first)]
            texts=[' '.join(re.sub(r'[^0-9A-Za-z가-힣\s]','',first['text']).split())]
            while cursor+len(selected)<len(owned) and len(selected)<3 and first['text'] not in protected:
                next_number,following=owned[cursor+len(selected)]
                if following['text'] in protected or following['end']-first['start']>9.4:
                    break
                clean=' '.join(re.sub(r'[^0-9A-Za-z가-힣\s]','',following['text']).split())
                joined=' '.join(texts+[clean])
                words=joined.split()
                fits=font.getlength(joined)<=1560
                if not fits:
                    segments=texts+[clean]
                    fits=any(max(font.getlength(' '.join(segments[:split])),font.getlength(' '.join(segments[split:])))<=1640 for split in range(1,len(segments)))
                if not fits:
                    break
                selected.append((next_number,following))
                texts.append(clean)
            boundaries=[]
            word_count=0
            for text in texts[:-1]:
                word_count+=len(text.split())
                boundaries.append(word_count)
            clause_boundaries=[]
            word_count=0
            for (_,source),clean in zip(selected,texts):
                for mark in re.finditer(',',source['text']):
                    prefix=' '.join(re.sub(r'[^0-9A-Za-z가-힣\s]','',source['text'][:mark.start()]).split())
                    clause_boundaries.append(word_count+len(prefix.split()))
                word_count+=len(clean.split())
            units.append({'text':' '.join(texts),'scene':first['scene'],'shot':shot['id'],'shot_end':shot['end'],
                          'start':max(first['start'],shot['start']),'end':min(selected[-1][1]['end'],shot['end']),
                          'source_sentence_ids':[number for number,cue in selected],'sentence_word_boundaries':boundaries,
                          'clause_word_boundaries':clause_boundaries,
                          'protected':first['text'] in protected})
            cursor+=len(selected)
    assert sorted(number for unit in units for number in unit['source_sentence_ids'])==list(range(1,len(cues)+1))
    for index,cue in enumerate(units):
        if index+1<len(units) and units[index+1]['shot']==cue['shot']:
            cue['end']=min(units[index+1]['start']-.05,cue['end']+(.9 if cue['protected'] else .6))
        elif cue is not units[-1]:
            cue['end']=min(cue['shot_end']-.025,cue['end']+.18)
    for index,cue in enumerate(units,1):
        text=cue['text']
        assert not re.search(r'[^0-9A-Za-z가-힣 ]',text),text
        if font.getlength(text)<=1560:
            lines=[text]
        else:
            words=text.split()
            choices=[]
            for boundary in range(1,len(words)):
                left,right=' '.join(words[:boundary]),' '.join(words[boundary:])
                lw,rw=font.getlength(left),font.getlength(right)
                if max(lw,rw)>1640:
                    continue
                tail=words[boundary-1]
                score=abs(lw-rw)
                if boundary in cue['sentence_word_boundaries']:
                    score-=10000
                elif boundary in cue['clause_word_boundaries']:
                    score-=2000
                elif tail.endswith(('고','며','거나','더니','아서','어서','하자','지만','때','동안')):
                    score-=450
                elif tail.endswith(('은','는','을','를','었다','했다','됐다','않았다','뒤','때까지','하자','지만','무렵','순간','동안')):
                    score-=100
                elif tail.endswith(('한','같은','없는','있는','다른','그','작은','낡은','검은','붉은')):
                    score+=160
                if min(len(words[:boundary]),len(words[boundary:]))<2:
                    score+=500
                choices.append((score,[left,right]))
            assert choices,('두 줄 자막 범위',index,text)
            lines=min(choices,key=lambda v:v[0])[1]
        stamps=[]
        for seconds in (cue['start'],cue['end']):
            value=round(seconds*1000)
            hour,value=divmod(value,3600000)
            minute,value=divmod(value,60000)
            second,millisecond=divmod(value,1000)
            stamps.append(f'{hour:02d}:{minute:02d}:{second:02d},{millisecond:03d}')
        srt.extend([str(index),stamps[0]+' --> '+stamps[1],'\n'.join(lines),''])
        ass_stamps=[]
        for seconds in (cue['start'],cue['end']):
            value=round(seconds*100)
            hour,value=divmod(value,360000)
            minute,value=divmod(value,6000)
            second,cs=divmod(value,100)
            ass_stamps.append(f'{hour}:{minute:02d}:{second:02d}.{cs:02d}')
        events.append(f'Dialogue: 0,{ass_stamps[0]},{ass_stamps[1]},Subtitle,,0,0,0,,'+r'{\pos(960,1000)}'+r'\N'.join(lines))
        width=max(font.getlength(line) for line in lines)
        box=[960-width/2-5,1000-59*len(lines)-5,960+width/2+5,1005]
        assert box[0]>=90 and box[1]>=60 and box[2]<=1830 and box[3]<=1020
        layout.append({'unit':index,'scene':cue['scene'],'shot':cue['shot'],'source_sentence_ids':cue['source_sentence_ids'],
                       'start':cue['start'],'end':cue['end'],'rows':lines,'box':box})
    ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Subtitle,Malgun Gothic,48,&H00FFFFFF,&H00FFFFFF,&H00040404,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,100,100,80,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    (cache/'captions_01.ass').write_text(ass+'\n'.join(events)+'\n',encoding='utf-8')
    (exports/p['exports'].get('subtitles','subtitles_01.srt')).write_text('\n'.join(srt),encoding='utf-8')
    (cache/'caption_layout_01.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (cache/'caption_units_01.json').write_text(json.dumps(units,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    p['subtitle_policy']='화면 자막은 문장부호를 제거하고 같은 컷 안의 의미 단위로 묶어 표시합니다. 쉼표·마침표는 나레이션 원고와 녹음 호흡에만 사용합니다.'
    p['subtitle_units']=len(units)
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    folder=cache/'source_review'
    folder.mkdir(exist_ok=True)
    for shot in p['shots']:
        if (root/shot['image']).exists():
            photo=Image.open(root/shot['image']).convert('RGB')
            assert photo.size==(W,H)
            photo.save(folder/f'shot_{shot["id"]:02d}.jpg',quality=95)
    print('FIELD FILES 11화 실제 문장만 하단 자막으로 준비하는 단계 :: ',len(layout),flush=True)

if stage=='sound':
    rng=np.random.default_rng(198311)
    count=round(duration*sr)
    music=np.zeros((count,2),dtype=np.float32)
    effects=np.zeros_like(music)
    sound_events=[]
    for scene in p['scenes']:
        a,b=round(scene['start']*sr),round(scene['end']*sr)
        length=b-a
        t=np.arange(length,dtype=np.float32)/sr
        sid=scene['id']
        if sid in (1,2,15):
            hum=(np.sin(2*np.pi*60*t)+.25*np.sin(2*np.pi*120*t))*.0028
            effects[a:b]+=hum[:,None]
        else:
            nodes=max(2,round(length/sr*95))
            wind=np.interp(np.arange(length),np.linspace(0,length-1,nodes),rng.normal(0,1,nodes)).astype(np.float32)
            wind*=.0035 if sid in (4,6,7,8,13,14) else .0016
            effects[a:b,0]+=wind
            effects[a:b,1]+=np.roll(wind,1080)
        if sid in (13,15):
            continue
        chord=[55.0,61.735,65.406,51.913][sid%4]
        strength=.006 if sid<3 else .009 if sid<8 else .011
        if sid==13:
            strength=.002
        pad=np.zeros(length,dtype=np.float32)
        for harmonic,weight in [(1,.8),(1.4983,.25),(2,.20),(3.001,.07),(4,.04)]:
            pad+=weight*np.sin(2*np.pi*chord*harmonic*t+.035*np.sin(2*np.pi*.23*t))
        envelope=np.minimum(t/1.4,1)*np.minimum((length/sr-t)/1.2,1)
        pad*=strength*envelope*(.85+.15*np.sin(2*np.pi*.10*t))
        music[a:b,0]+=pad
        music[a:b,1]+=np.roll(pad,31)
    for sid in (7,23,26,28,29,30,31,39,48,53,54):
        shot=next(s for s in p['shots'] if s['id']==sid)
        a,b=round(shot['start']*sr),round(shot['end']*sr)
        t=np.arange(b-a,dtype=np.float32)/sr
        frequency=38 if sid not in (30,31,53) else 48
        engine=(np.sin(2*np.pi*frequency*t+1.1*np.sin(2*np.pi*1.2*t))+.32*np.sin(2*np.pi*frequency*2*t))*.007
        envelope=np.minimum(t/.3,1)*np.minimum((len(t)/sr-t)/.4,1)
        effects[a:b]+= (engine*envelope)[:,None]
        sound_events.append({'type':'tow_engine','start':a/sr,'end':b/sr,'shot':sid})
    reveal=next(s['start'] for s in p['shots'] if s['id']==41)
    reveal_end=next(s['end'] for s in p['scenes'] if s['id']==11)
    music[round(reveal*sr):round(reveal_end*sr)]*=.28
    for needle,kind,number,interval in [('그때, 벽 너머에서 발소리가 들렸습니다.','wood_steps',4,.70),('한밤중, 자갈을 밟는 소리가 침실 창문 앞에서 멈췄습니다.','gravel_steps',3,.62),('잠시 뒤, 그 옆으로 또 하나가 걸어 나왔습니다.','far_steps',2,.78)]:
        cue=next(c for c in cues if c['text']==needle)
        when=cue['start']+.25
        for step in range(number):
            length=round(.24*sr)
            t=np.arange(length,dtype=np.float32)/sr
            noise=rng.normal(0,1,length).astype(np.float32)
            samples=(np.sin(2*np.pi*78*t)*np.exp(-t*24)*.025+noise*np.exp(-t*66)*(.018 if kind=='gravel_steps' else .006))
            if kind=='far_steps':
                samples*=.22
            a=round((when+step*interval)*sr)
            effects[a:a+length]+=samples[:,None]
        sound_events.append({'type':kind,'start':when,'count':number})
    for needle in ('그것은 심장이었습니다.','하나가 아니었습니다.'):
        cue=next(c for c in cues if c['text']==needle)
        music[max(0,round((cue['start']-.5)*sr)):round((cue['end']+1)*sr)]*=.12
    cue=next(c for c in cues if c['text']=='의자가 유리 탁자에 부딪혔습니다.')
    when=cue['end']+.05
    length=round(.9*sr)
    t=np.arange(length,dtype=np.float32)/sr
    crash=rng.normal(0,1,length).astype(np.float32)*np.exp(-t*13)*.034
    crash+=(np.sin(2*np.pi*2300*t)+.4*np.sin(2*np.pi*3670*t))*np.exp(-t*8)*.016
    a=round(when*sr)
    effects[a:a+length]+=crash[:,None]
    sound_events.append({'type':'glass_break','start':when})
    cue=next(c for c in cues if c['text']=='충격이 왔습니다.')
    when=cue['end']+.035
    length=round(.43*sr)
    t=np.arange(length,dtype=np.float32)/sr
    crash=(np.sin(2*np.pi*(46*t-19*t*t))*.10+rng.normal(0,1,length).astype(np.float32)*.024)*np.exp(-t*14)
    a=round(when*sr)
    effects[a:a+length]+=crash[:,None]
    music[a:a+round(2.2*sr)]*=.12
    effects[a+length:a+round(2.2*sr)]*=.16
    sound_events.append({'type':'vehicle_impact','start':when})
    arrival=next(c for c in cues if c['text']=='얼마나 시간이 흘렀는지는 알 수 없었습니다.')['start']
    end=next(scene['end'] for scene in p['scenes'] if scene['id']==14)
    a,b=round(arrival*sr),round(end*sr)
    t=np.arange(b-a,dtype=np.float32)/sr
    phase=np.cumsum(610+200*np.sin(2*np.pi*.44*t))/sr
    siren=np.sin(2*np.pi*phase)*.006*np.minimum(t/7,1)*np.minimum((len(t)/sr-t)/1.4,1)
    effects[a:b]+=siren[:,None]
    sound_events.append({'type':'distant_siren','start':arrival,'end':end})
    phone=next(c for c in cues if c['text']=='차주에게 전화를 걸자, 차 안에 놓인 휴대전화가 진동했습니다.')
    a=round(phone['parts'][-1]['start']*sr)
    length=round(1.35*sr)
    t=np.arange(length,dtype=np.float32)/sr
    buzz=(np.sin(2*np.pi*120*t)+.25*np.sin(2*np.pi*240*t))*.012*(np.sin(2*np.pi*2.5*t)>.1)
    buzz*=np.minimum(t/.04,1)*np.minimum((1.35-t)/.08,1)
    effects[a:a+length]+=buzz[:,None]
    sound_events.append({'type':'phone_vibration','start':a/sr})
    last_scene=p['scenes'][-1]
    closing_start=round((next(c['end'] for c in reversed(cues) if c['scene']==15))*sr)
    music[round(last_scene['start']*sr):round(body*sr)]=0
    a,b=round(body*sr),count
    t=np.arange(b-a,dtype=np.float32)/sr
    end_bed=np.sin(2*np.pi*55*t)*.0035*np.minimum(t/2,1)*np.minimum((len(t)/sr-t)/2,1)
    music[a:b]+=end_bed[:,None]
    duck=np.ones(count,dtype=np.float32)
    for cue in cues:
        duck[max(0,round((cue['start']-.07)*sr)):min(count,round((cue['end']+.12)*sr))]=.42
    music*=duck[:,None]
    effects*=np.sqrt(duck[:,None])
    with wave.open(str(root/'audio/narration_01.wav'),'rb') as stream:
        assert (stream.getframerate(),stream.getnchannels(),stream.getsampwidth())==(sr,1,2)
        voice=np.frombuffer(stream.readframes(stream.getnframes()),dtype='<i2').astype(np.float32)/32768
    assert len(voice)==count
    mixed=voice[:,None]+music+effects
    peak=float(np.max(np.abs(mixed)))
    gain=min(1,.95/max(.01,peak))
    mixed*=gain
    for name,track in [('music_01.wav',music),('effects_01.wav',effects),('mix_01.wav',mixed)]:
        with wave.open(str(root/'audio'/name),'wb') as stream:
            stream.setnchannels(2)
            stream.setsampwidth(2)
            stream.setframerate(sr)
            stream.writeframes((np.clip(track,-.999,.999)*32767).astype('<i2').tobytes())
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(root/'audio/mix_01.wav'),'-c:a','libmp3lame','-b:a','192k',str(exports/p['exports'].get('audio_mix','audio_mix_01.mp3'))],check=True)
    (cache/'sound_events_01.json').write_text(json.dumps({'events':sound_events,'peak':peak,'gain':gain,'dialogue_tracks':0,'voice_models':p['voices'],'voice_speed_processing':1.0,'closing_quiet_start':closing_start/sr},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('FIELD FILES 11화 절제된 현장음과 단일 나레이터를 혼합하는 단계 :: ',len(sound_events),gain,flush=True)

if stage=='clips':
    requested={int(v) for v in sys.argv[2:]} if len(sys.argv)>2 else set(range(1,60))
    plan=p['shots']+[{'id':59,'image':'references/ending_card_01.png','clip':'clips/shot_59_ending_01.mp4','frames':450,'start':body,'end':duration,'scene':16}]
    landscape={1,3,6,12,18,21,26,28,33,34,39,40,46,49,50,51,52,54,58}
    inserts={4,5,7,14,29,30,31,45,48,53,56}
    for shot in plan:
        sid=shot['id']
        if sid not in requested or not (root/shot['image']).exists():
            continue
        if sid==6 and not (root/p['shots'][sid-2]['image']).exists():
            continue
        target=root/shot['clip']
        if target.exists() and len(sys.argv)==2 and target.stat().st_mtime>=(root/shot['image']).stat().st_mtime:
            continue
        frames=shot['frames']
        seconds=frames/fps
        command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-filter_complex_threads','1','-threads','2','-loop','1','-framerate','30','-i',str(root/shot['image'])]
        if sid==6:
            previous=p['shots'][sid-2]
            command+=['-loop','1','-framerate','30','-i',str(root/previous['image'])]
        if sid==59:
            graph=f'[0:v]fade=t=in:st=0:d=2,fade=t=out:st={seconds-2}:d=2[card];'
            current='card'
        elif sid in (2,5,57,58):
            graph='[0:v]setsar=1[still];'
            current='still'
        else:
            amount=.022 if sid in landscape else .012 if sid in inserts else .006
            graph=('[0:v]scale=3840:2160:flags=lanczos,'+f"zoompan=z='1+{amount}*(1-cos(PI*on/{max(1,frames-1)}))/2':x='iw/2-iw/zoom/2':y='ih*.42-ih*.42/zoom':d={frames}:s=1920x1080:fps=30[camera];")
            current='camera'
        if sid==6:
            graph+='[1:v]format=rgba,fade=t=out:st=0:d=0.35:alpha=1[previous];'
            graph+=f'[{current}][previous]overlay=0:0:shortest=1[match];'
            current='match'
        if sid==55:
            graph+=f'[{current}]fade=t=out:st={seconds-.30}:d=0.30:color=white[torch];'
            current='torch'
        elif sid==56:
            graph+=f'[{current}]fade=t=in:st=0:d=0.35:color=white[wake];'
            current='wake'
        if 41<=sid<=47:
            graph+=f'[{current}]eq=saturation=0.82:brightness=-0.018,colorbalance=bs=0.025:rs=-0.020[late];'
            current='late'
        if sid==31:
            graph+=f'[{current}]eq=brightness=-0.045:saturation=0.8:gamma=0.94[night];'
            current='night'
        graph+=f'[{current}]setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]'
        command+=['-filter_complex',graph,'-map','[out]','-frames:v',str(frames),'-an']
        temporary=target.with_suffix('.tmp.mp4')
        result=subprocess.run(command+['-c:v','h264_nvenc','-preset','p2','-tune','hq','-rc','vbr','-cq','17','-b:v','0','-bf','0','-g','60','-pix_fmt','yuv420p',str(temporary)],cwd=root,capture_output=True)
        if result.returncode:
            result=subprocess.run(command+['-c:v','libx264','-preset','veryfast','-crf','17','-bf','0','-g','60','-threads','4',str(temporary)],cwd=root,capture_output=True)
            if result.returncode:
                raise RuntimeError(result.stderr.decode('utf-8',errors='replace'))
        temporary.replace(target)
        print('FIELD FILES 11화 안정적인 카메라와 매치컷을 인코딩하는 단계 :: ',sid,frames,flush=True)

if stage=='mux':
    plan=p['shots']+[{'clip':'clips/shot_59_ending_01.mp4'}]
    for shot in plan:
        assert (root/shot['clip']).exists(),shot
    listing=cache/'concat_01.txt'
    listing.write_text('\n'.join("file '"+(root/s['clip']).as_posix()+"'" for s in plan)+'\n',encoding='utf-8')
    sequence=cache/'sequence_01.mp4'
    subprocess.run([ff,'-nostdin','-y','-v','error','-f','concat','-safe','0','-i',str(listing),'-an','-c','copy',str(sequence)],check=True)
    bitrate=p['encoding']['video_kbps']
    print('FIELD FILES 11화 GPU 고화질 다중 패스로 마무리하는 단계 :: ',bitrate,flush=True)
    gpu=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-i',str(sequence),'-i',str(root/'audio/mix_01.wav'),
         '-vf','ass=.production/captions_01.ass','-map','0:v:0','-map','1:a:0','-frames:v',str(timing['total_frames']),
         '-r','30','-fps_mode','cfr','-c:v','h264_nvenc','-preset','p6','-tune','hq','-rc','vbr','-multipass','fullres',
         '-cq','19','-b:v',str(bitrate)+'k','-maxrate',str(round(bitrate*1.8))+'k','-bufsize',str(bitrate*3)+'k',
         '-profile:v','high','-level:v','4.1','-pix_fmt','yuv420p','-g','60','-c:a','aac','-b:a','192k','-ar','48000','-ac','2',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(video)]
    accelerated=subprocess.run(gpu,cwd=root,capture_output=True)
    p['encoding']['encoder']='h264_nvenc p6 VBR full-resolution two-pass' if accelerated.returncode==0 else 'libx264 fast VBR two-pass'
    for pass_number in (() if accelerated.returncode==0 else (1,2)):
        command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-i',str(sequence)]
        if pass_number==2:
            command+=['-i',str(root/'audio/mix_01.wav')]
        command+=['-vf','ass=.production/captions_01.ass','-map','0:v:0','-frames:v',str(timing['total_frames']),'-r','30','-fps_mode','cfr','-c:v','libx264','-preset','fast','-profile:v','high','-level:v','4.1','-b:v',str(bitrate)+'k','-maxrate',str(round(bitrate*1.8))+'k','-bufsize',str(bitrate*3)+'k','-pass',str(pass_number),'-passlogfile',str(cache/'vbr_pass_01'),'-pix_fmt','yuv420p','-threads','7']
        command+=['-an','-f','null','NUL'] if pass_number==1 else ['-map','1:a:0','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(video)]
        print('FIELD FILES 11화 H.264 VBR 2-Pass로 마무리하는 단계 :: ',pass_number,bitrate,flush=True)
        subprocess.run(command,cwd=root,check=True)
    p['encoding']['actual_bytes']=video.stat().st_size
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('FIELD FILES 11화 최종 영상을 저장하는 단계 :: ',video,video.stat().st_size,flush=True)

if stage=='verify':
    result=subprocess.run([ff,'-nostdin','-v','error','-i',str(video),'-f','null','NUL'],capture_output=True)
    assert result.returncode==0,result.stderr
    info=subprocess.run([ff,'-nostdin','-hide_banner','-i',str(video)],capture_output=True).stderr.decode('utf-8',errors='replace')
    assert '1920x1080' in info and '30 fps' in info and 'Video: h264' in info and 'Audio: aac' in info
    assert len(p['shots'])==58 and len(cues)==181
    assert len(p['voices'])==1 and p['voices']['A']['name']=='ko-KR-HyunsuMultilingualNeural'
    assert all(voice['rate']=='+10%' for voice in p['voices'].values())
    assert all(sentence['text'].endswith('습니다.') for scene in p['scenes'] for sentence in scene['sentences'])
    assert {scene['voice'] for scene in p['scenes']}=={'A'}
    assert timing['speed_processing']==1.0 and timing['sentence_count']==181
    assert hashlib.sha256((root/'source_script_01.txt').read_bytes()).hexdigest()==p['source_sha256']
    hashes=[hashlib.sha256((root/shot['image']).read_bytes()).hexdigest() for shot in p['shots']]
    assert len(set(hashes))==58
    diction=json.loads((cache/'diction_review_01.json').read_text(encoding='utf-8'))
    assert sum(row['comma_count'] for row in diction)==105
    assert all(len(row['commas'])==row['comma_count'] for row in diction)
    assert all(c['final_quiet_seconds']>=.25 for row in diction for c in row['commas'])
    captions=json.loads((cache/'caption_layout_01.json').read_text(encoding='utf-8'))
    assert all(not re.search(r'[^0-9A-Za-z가-힣 ]',' '.join(row['rows'])) for row in captions)
    assert sorted(n for row in captions for n in row['source_sentence_ids'])==list(range(1,182))
    assert all(len(row['rows'])<=2 for row in captions)
    assert all(next(s['start'] for s in p['shots'] if s['id']==row['shot'])<=row['start']<row['end']<=next(s['end'] for s in p['shots'] if s['id']==row['shot']) for row in captions)
    memory_start=next(cue for cue in cues if cue['scene']==3)
    intro_end=next(cue for cue in reversed(cues) if cue['scene']==2)
    assert memory_start['start']-intro_end['end']>=.75
    assert body-cues[-1]['end']>=6
    plan=p['shots']+[{'id':59,'start_frame':timing['body_frames'],'frames':450}]
    indexes=[]
    for shot in plan:
        indexes.extend([shot['start_frame'],shot['start_frame']+shot['frames']//2,shot['start_frame']+shot['frames']-1])
    folder=cache/'encoded_frames'
    folder.mkdir(exist_ok=True)
    select='+'.join(f'eq(n,{index})' for index in indexes)
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(video),'-vf',"select='"+select+"'",'-fps_mode','vfr','-q:v','2',str(folder/'%03d.jpg')],check=True)
    files=sorted(folder.glob('*.jpg'))
    assert len(files)==177
    for number,shot in enumerate(plan):
        strip=Image.new('RGB',(1920,360))
        for part in range(3):
            photo=Image.open(files[number*3+part])
            assert photo.size==(W,H)
            strip.paste(photo.resize((640,360),Image.Resampling.LANCZOS),(part*640,0))
        strip.save(cache/f'cut_review_{shot["id"]:02d}.jpg',quality=95)
    rooms=sum(s['end']-s['start'] for s in p['shots'] if s['id'] in (2,4,5,56,57,58))
    record={'episode':11,'series':'SCP: FIELD FILES','scp_number':'1983','duration_seconds':duration,'requested_duration_seconds':900,
            'duration_policy':p['duration_policy'],'video_bytes':video.stat().st_size,'resolution':[W,H],'fps':fps,'video_codec':'H.264','audio_codec':'AAC','encoding':'VBR 2-Pass',
            'story_scene_count':15,'ending_scene':16,'story_images':58,'narration_sentences':181,'comma_pauses':105,
            'voices':p['voices'],'voice_speed_processing':1.0,'hypnosis_transition_gap':memory_start['start']-intro_end['end'],
            'narration_style':p['narration_style'],'narrator_count':1,'audio_revision':p['audio_revision'],
            'interview_wide_seconds':next(s['end']-s['start'] for s in p['shots'] if s['id']==2),'all_interview_visuals_seconds':rooms,'closing_quiet_seconds':body-cues[-1]['end'],'ending_seconds':15,
            'source_sha256':p['source_sha256'],'source_preserved':True,'full_audio_video_decode':True,'burned_in_korean_captions':True,
            'encoded_review_frames':len(indexes),'source_images_individually_reviewed':False,'encoded_cuts_individually_reviewed':False,'direct_audio_listening':False,
            'subtitle_units':len(captions),'subtitle_punctuation_removed':True,'subtitle_policy':p['subtitle_policy'],'encoder':p['encoding'].get('encoder'),
            'audio_review_method':'문장별 TTS 단어 경계와 파형, 지정 쉼표 무음, Whisper 인식 대조. 직접 청취 검수는 수행하지 못함.'}
    (root/'production_record_01.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('FIELD FILES 11화 단일 음색·존댓말·호흡·영상 오류와 개별 검수 프레임을 확인하는 단계 :: ',len(indexes),video.stat().st_size,flush=True)

if stage=='publish':
    title=html.escape(p['title'])
    thumb=p['exports']['thumbnail']
    narration=p['exports'].get('narration','narration_01.mp3')
    audio_mix=p['exports'].get('audio_mix','audio_mix_01.mp3')
    subtitles=p['exports'].get('subtitles','subtitles_01.srt')
    interview_wide=next(s['end']-s['start'] for s in p['shots'] if s['id']==2)
    seconds=round(duration)
    size=video.stat().st_size/1000000
    page=f'''<!doctype html>
<html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{margin:0;background:#101416;color:#e9e9e4;font:16px/1.8 "Malgun Gothic",sans-serif}}main{{max-width:1200px;margin:auto;padding:28px}}h1{{font-size:28px;line-height:1.5}}video,img.cover{{display:block;width:100%;height:auto;margin:24px 0}}nav{{display:flex;gap:20px;flex-wrap:wrap}}a{{color:#c6dae1}}.meta{{color:#b7c3c7}}</style></head>
<body><main><h1>{title}</h1><p class="meta">{seconds//60}분 {seconds%60:02d}초 · 1920×1080 · 16:9 · 30FPS · H.264/AAC · {size:.2f} MB</p>
<video controls playsinline preload="metadata" poster="{thumb}" src="{video.name}"></video>
<nav><a href="{video.name}" download>최종 영상 MP4</a><a href="{thumb}" download>가로 썸네일 PNG</a><a href="{subtitles}" download>자막 SRT</a><a href="{narration}">나레이션</a><a href="{audio_mix}">전체 음향</a></nav>
<p>전체 181문장을 ‘~했습니다’ 형태의 존댓말로 다듬고, 처음의 중후한 남성 음색 하나로 통일했습니다. 나레이션은 Microsoft Edge TTS의 ko-KR-HyunsuMultilingualNeural, 기본 속도 대비 +10%, 피치 -16Hz로 새로 합성했습니다. 합성 후 속도는 변경하지 않았습니다. 제공 원문은 그대로 보관했습니다.</p>
<p>초반 조사실 전경은 {interview_wide:.1f}초입니다. 도입을 농가와 검은 현관으로 연결하고, 최면 속 사건 화면에 비중을 두었습니다. 지정된 마지막 6초 정적과 15초 고정 엔딩을 포함했습니다.</p>
<p>화면 자막은 쉼표·마침표 없이 {p['subtitle_units']}개의 의미 단위로 표시합니다. 문장부호는 낭독 원고의 호흡에만 사용했습니다. 썸네일은 내장 image_gen으로 제작한 인물·검은 손·대각선 헤드라이트 구도에 큰 두 줄 문구를 배치했습니다.</p>
<a href="{thumb}"><img class="cover" src="{thumb}" alt="최면 속의 목격자 SCP-1983 가로 썸네일"></a>
<nav><a href="../source_script_01.txt">제공 원문</a><a href="../narration_script_01.txt">낭독 원고</a><a href="../narration_delivery_01.txt">음성 구분 원고</a><a href="../prompts/generation_manifest_01.json">실제 이미지 생성 프롬프트</a><a href="../timeline_01.json">타임라인</a><a href="../production_record_01.json">제작 기록</a><a href="../credits_01.txt">출처·라이선스</a><a href="../images/gallery_01.html">본편 이미지</a></nav>
</main></body></html>'''
    (exports/'00_LATEST.html').write_text(page,encoding='utf-8')
    (exports/'00_LATEST.txt').write_text(p['title']+'\n'+f'길이: {seconds//60}분 {seconds%60:02d}초\n용량: {size:.2f} MB\n영상: {video.name}\n전체 안내: 00_LATEST.html\n',encoding='utf-8')
    credits='''EP.11 SCP 현장 기밀 다큐멘터리 | SCP-1983 어디로도 통하지 않는 문 : 최면 속의 목격자

대본·각색: 주인님 제공 원문
관련 원작: SCP-1983 — Doorway to Nowhere
원작 저작자: DrEverettMann
원작 및 저작자 표기 확인: https://scp-wiki.wikidot.com/scp-1983
라이선스: Creative Commons Attribution-ShareAlike 3.0
https://creativecommons.org/licenses/by-sa/3.0/
본 영상의 SCP 세계관 파생 요소는 동일 라이선스로 제공합니다.
본편은 제공된 목격자 대본을 각색한 작품입니다.
장면 이미지·엔딩·썸네일 배경: 내장 image_gen
나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +10% / -16Hz / 전 구간 단일 음색
발화 문체: 제3자 존댓말 해설
음성 합성 후 속도 보정: 없음
환경음·견인차 엔진·발소리·유리·충돌·사이렌·낮은 배경음: 자체 합성
자막·편집·썸네일 문구: 자체 제작
'''
    (root/'credits_01.txt').write_text(credits,encoding='utf-8')
    (exports/'upload_text_01.txt').write_text(p['title']+'\n\n'+credits+'\n#SCP #SCP1983 #FIELD_FILES #최면속의목격자 #기밀다큐멘터리\n',encoding='utf-8')
    gallery='<!doctype html><html lang="ko"><head><meta charset="UTF-8"><title>EP.11 본편 이미지</title><style>body{background:#101416;color:white;font:16px sans-serif}main{max-width:1400px;margin:auto}.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:20px}figure{margin:0}img{width:100%;height:auto}</style></head><body><main><h1>EP.11 · 본편 이미지 58장</h1><div class="grid">'
    for shot in p['shots']:
        name=Path(shot['image']).name
        gallery+='<figure><a href="'+name+'"><img loading="lazy" src="'+name+'"></a><figcaption>SCENE '+str(shot['scene'])+' · CUT '+str(shot['cut'])+'</figcaption></figure>'
    (root/'images/gallery_01.html').write_text(gallery+'</div></main></body></html>',encoding='utf-8')
    print('FIELD FILES 11화 재생 페이지와 다운로드를 연결하는 단계 :: ',exports/'00_LATEST.html',flush=True)
