import hashlib
import html
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
original = base / 'scp_document/shorts/scp_5959'
root = original / 'revision_02'
cache = root / '.production'
exports = original / 'exports'
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
stage = sys.argv[1]
fps, sr, W, H = 30, 48000, 1080, 1920
prefix_frames = 2348
prefix_seconds = prefix_frames / fps
video = exports / 'scp_document_ep34_scp5959_02.mp4'
font_path = 'C:/Windows/Fonts/malgunbd.ttf'

if stage == 'setup':
    for folder in ['audio', 'images', 'prompts', 'references', 'clips', 'exports', '.production/sentence_takes_02']:
        (root / folder).mkdir(parents=True, exist_ok=True)
    source = json.loads((original / 'project_01.json').read_text(encoding='utf-8'))
    blocks = [
        (5, '소행성에 갇혀 있던 존재', '''통신이 끊기기 직전, 프레야는 이전과는 다른 형태의 외계 문자를 포착했습니다.
자신이 자유로워졌다는 내용이었습니다.
이후 소행성의 궤도가 급격히 불안정해졌고, 표면에는 거대한 균열이 발생했습니다.
균열은 점차 확대됐으며, 내부에서 발생한 강력한 힘이 소행성을 두 조각으로 갈라놓았습니다.
그리고 그 틈에서, 정체불명의 거대한 존재가 빠져나왔습니다.
재단은 탈출한 존재를 SCP-5959-B로 지정했습니다.'''),
        (6, '감옥을 통제하는 또 다른 존재', '''그러나 여기서 재단이 주목한 것은, 탈출한 존재가 소행성을 조종하던 존재와는 별개라는 점이었습니다.
재단은 이전부터 소행성의 궤도와 지형을 통제하는 지적 존재, 혹은 변칙 구조체가 있다고 추정했습니다.
이것이 SCP-5959-A입니다.
A는 소행성을 통제하는 간수에 가까웠고, B는 그 내부에 감금된 죄수로 추정됐습니다.
탐사선의 접근을 방해했던 지형 변화와 외계 문자의 경고 역시, 내부 존재의 탈출을 막기 위한 행동으로 해석됐습니다.
실제로 B가 탈출한 이후에도, 소행성의 변칙적인 움직임은 멈추지 않았습니다.
두 조각으로 갈라졌던 암석은 스스로 변형되며 결합하기 시작했고, 결국 원래의 형태를 회복했습니다.
A의 정확한 정체와 복구 원리는 밝혀지지 않았지만, 소행성은 여전히 독립적으로 움직이고 있었습니다.'''),
        (7, '간수와 죄수의 전투', '''복구를 마친 소행성은 기존 공전 궤도를 벗어나, 탈출한 B를 추격하기 시작했습니다.
하지만 B 역시 자신을 추격하는 감옥을 향해 공격을 가했습니다.
수십 개의 정체불명 투사체가 소행성에 충돌했고, 소행성은 표면의 먼지를 방출하며 반격했습니다.
그러나 B의 공격은 계속됐습니다.
연속된 충격으로 소행성은 회전과 이동을 통제하지 못했고, 네 번째 공격을 견디지 못한 채 완전히 산산조각 났습니다.
이번에는 파편들이 다시 결합하지 않았습니다.
소멸하기 직전, 소행성의 먼지층이 마지막 외계 문자를 형성했습니다.
해독된 의미는, 실패였습니다.'''),
        (8, '재단이 해방한 존재', '''SCP-5959-B는 광속의 60퍼센트를 넘어 가속했고, 재단은 결국 추적에 실패했습니다.
얼마 후, 탈출한 존재로부터 마지막 통신이 도착했습니다.
그것은 자신이 부당하게 감금됐으며, 별들 사이를 자유롭게 여행하고 싶었을 뿐이라고 주장했습니다.
그리고 자신을 해방해 준 재단에 감사의 뜻을 전했습니다.
하지만 소행성을 통제하던 존재는, 분명히 내부 존재의 거짓말을 믿지 말라고 경고했습니다.
어느 쪽이 진실을 말하고 있었는지는 확인되지 않았습니다.
재단이 무고한 존재를 구한 것인지, 우주에 격리되어 있던 위험한 존재를 해방한 것인지조차 알 수 없었습니다.
결국 재단은 케테르 등급으로의 재분류를 요청했습니다.''')]
    scenes = []
    for number, title, block in blocks:
        sentences = []
        for text in block.splitlines():
            spoken = text.replace('SCP-5959-B', '에스씨피 오천구백오십구 비').replace('SCP-5959-A', '에스씨피 오천구백오십구 에이')
            spoken = spoken.replace('A는', '에이는').replace('A의', '에이의').replace('B는', '비는').replace('B를', '비를').replace('B가', '비가').replace('B의', '비의').replace('B ', '비 ').replace('60퍼센트', '육십 퍼센트')
            sentences.append({'text': text, 'spoken': spoken})
        scenes.append({'id': number, 'title': title, 'sentences': sentences})
    names = ['orbital_instability', 'crack_distortion', 'prisoner_escape', 'independent_entities', 'warden_warning', 'warden_repair', 'warden_pursuit', 'projectile_volley', 'dust_counterattack', 'final_failure', 'inert_debris', 'prisoner_acceleration', 'earth_last_signal']
    shot_scenes = [5,5,5,6,6,6,7,7,7,7,8,8,8]
    p = {'episode': '34', 'revision': 2, 'title': source['title'], 'subtitle': source['subtitle'],
         'width': W, 'height': H, 'fps': fps, 'safe_rect': source['safe_rect'], 'voice': source['voice'],
         'sentence_gap_seconds': .13, 'comma_gap_seconds': .105, 'ending_seconds': 5,
         'prefix_frames': prefix_frames, 'prefix_seconds': prefix_seconds,
         'scenes': scenes, 'shots': [{'id': i+1, 'scene': scene, 'name': name, 'image': f'images/tail_{i+1:02d}_{name}_02.png', 'clip': f'clips/tail_{i+1:02d}_02.mp4'} for i,(scene,name) in enumerate(zip(shot_scenes,names))],
         'encoding': {'target_bytes': 48500000, 'minimum_bytes': 45000000, 'maximum_bytes': 50000000, 'audio_kbps': 128},
         'ending_class': 'EUCLID-SUPERNUS', 'reclassification': 'KETER REQUEST PENDING',
         'original_source': '../source_script_01.txt', 'source_article': 'https://scp-wiki.wikidot.com/scp-5959',
         'policy': '프레야 통신 두절까지 기존 완성본 화면과 오디오 유지. 이후 새 대본 전체 낭독, 길이 제한 없음. 문장별 녹음, 지정 쉼표 호흡, 합성 후 속도 변경 없음. 5959 숫자 사이에 인위적인 쉼표 삽입 금지.'}
    (root / 'project_02.json').write_text(json.dumps(p, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    plain = '\n\n'.join(f'SCENE {number:02d}. {title}\n\n'+block for number,title,block in blocks)
    (root / 'source_narration_02.txt').write_text(plain+'\n', encoding='utf-8')
    (root / 'narration_delivery_02.txt').write_text('\n\n'.join('\n'.join(x['spoken'] for x in scene['sentences']) for scene in scenes)+'\n', encoding='utf-8')
    old = json.loads((original / '.production/captions_01.json').read_text(encoding='utf-8'))
    prefix_cues = [x for x in old if x['end'] <= prefix_seconds]
    (cache / 'prefix_captions_02.json').write_text(json.dumps(prefix_cues, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'narration_full_02.txt').write_text('\n\n'.join([x['text'] for x in prefix_cues]+[x['text'] for scene in scenes for x in scene['sentences']])+'\n', encoding='utf-8')
    for name in ['scp_logo_01.png', 'dust_particles_01.png', 'dust_haze_01.png']:
        shutil.copy2(original / 'references' / name, root / 'references' / name)
    print('EP34 후반부 교체 원고와 유지 구간을 준비하는 단계 :: ', prefix_frames, sum(len(x['sentences']) for x in scenes), flush=True)

if stage != 'setup':
    p = json.loads((root / 'project_02.json').read_text(encoding='utf-8'))
    cues = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
    duration, body = p['duration_seconds'], p['body_end']
    full_duration = prefix_seconds + duration

if stage == 'prepare':
    card = Image.new('RGBA', (W,H), 'black')
    logo = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (112,112), Image.Resampling.LANCZOS)
    card.alpha_composite(logo, (490-logo.width//2,430))
    draw = ImageDraw.Draw(card)
    for text,y,size,color in [('SCP-5959',620,58,'white'), ('NEAR-EARTH ANTIMEME',715,36,'white'),
                              ('OBJECT CLASS: EUCLID-SUPERNUS',820,29,'#f0cf5a'),
                              ('케테르 재분류 요청 중',880,26,'#f0cf5a'),
                              ('SECURE. CONTAIN. PROTECT.',965,29,'white'), ('확보. 격리. 보호.',1030,34,'white')]:
        font = ImageFont.truetype(font_path,size)
        box = draw.textbbox((490,y),text,font=font,anchor='mm')
        assert 100<=box[0] and 300<=box[1] and box[2]<=880 and box[3]<=1220,(text,box)
        draw.text((490,y),text,font=font,anchor='mm',fill=color)
    card.convert('RGB').save(root / 'references/ending_card_02.png')
    font = ImageFont.truetype(font_path,42)
    rows,layout,events,srt = [],[],[],[]
    all_cues = [(x,0) for x in json.loads((cache / 'prefix_captions_02.json').read_text(encoding='utf-8'))]+[(x,prefix_seconds) for x in cues]
    for cue,shift in all_cues:
        for part in cue['parts']:
            lines,current = [],''
            for word in part['text'].split():
                candidate=(current+' '+word).strip()
                if current and font.getlength(candidate)>724:
                    lines.append(current)
                    current=word
                else:
                    current=candidate
            if current:
                lines.append(current)
            groups=[lines[i:i+2] for i in range(0,len(lines),2)]
            weights=[len(''.join(group)) for group in groups]
            cursor=part['start']
            for group,weight in zip(groups,weights):
                end=cursor+(part['end']-part['start'])*weight/sum(weights)
                rows.append({'start':cursor+shift,'end':end+shift,'rows':group})
                width=max(font.getlength(line) for line in group)
                box=[490-width/2-4,1145-len(group)*26-4,490+width/2+4,1145+len(group)*26+4]
                assert 100<=box[0] and 300<=box[1] and box[2]<=880 and box[3]<=1220,(group,box)
                layout.append({'start':cursor+shift,'end':end+shift,'rows':group,'box':box})
                if shift:
                    events.append((cursor,end,'Subtitle',r'{\pos(490,1145)}'+r'\N'.join(group)))
                cursor=end
    for index,row in enumerate(rows,1):
        stamps=[]
        for seconds in (row['start'],row['end']):
            value=round(seconds*1000)
            hour,value=divmod(value,3600000)
            minute,value=divmod(value,60000)
            second,millisecond=divmod(value,1000)
            stamps.append(f'{hour:02d}:{minute:02d}:{second:02d},{millisecond:03d}')
        srt.extend((str(index),stamps[0]+' --> '+stamps[1],'\n'.join(row['rows']),''))
    compare=p['shots'][3]
    events.extend([(compare['start'],compare['end'],'Header',r'{\pos(490,334)}SCP-5959-A  |  소행성 통제체'),
                   (compare['start'],compare['end'],'Header',r'{\pos(490,382)}SCP-5959-B  |  탈출 개체'),
                   (p['shots'][4]['start'],p['shots'][4]['end'],'Header',r'{\pos(490,334)}이전 탐사 기록')])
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
Style: Header,Malgun Gothic,28,&H00D6DEE8,&H00FFFFFF,&H00030303,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1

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
    (cache / 'captions_02.ass').write_text(ass,encoding='utf-8')
    (cache / 'caption_layout_02.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (exports / 'subtitles_02.srt').write_text('\n'.join(srt),encoding='utf-8')
    timeline=json.loads((original / 'timeline_01.json').read_text(encoding='utf-8'))[:14]
    timeline=[{**x,'image':'../'+x['image'],'preserved_prefix':True} for x in timeline]
    for shot in p['shots']:
        timeline.append({**shot,'id':shot['id']+14,'start':shot['start']+prefix_seconds,'end':shot['end']+prefix_seconds,'start_frame':shot['start_frame']+prefix_frames,'preserved_prefix':False})
    (root / 'timeline_full_02.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP34 유지 구간과 새 후반부 자막을 연결하는 단계 :: ',len(rows),full_duration,flush=True)

if stage == 'sound':
    count=round(duration*sr)
    music=np.zeros((count,2),dtype=np.float32)
    effects=np.zeros_like(music)
    rng=np.random.default_rng(595902)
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
        events.append((shot['start']+.12,'signal',.016,.16))
        if shot['id'] in (1,2,3,6,8,9,10):
            for tick in np.arange(shot['start']+.2,shot['end']-.2,1.2):
                events.append((float(tick+rng.uniform(-.09,.09)),'metal',.023,.55))
        if shot['id'] in (8,9,10):
            for tick in np.arange(shot['start']+.4,shot['end']-.4,2.2):
                events.append((float(tick),'static',.024,.28))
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
        duck[max(0,round((cue['start']-.04)*sr)):min(count,round((cue['end']+.08)*sr))]=.35
    music*=duck[:,None]
    effects*=np.sqrt(duck)[:,None]
    music[round(body*sr):]=0
    effects[round(body*sr):]=0
    with wave.open(str(root / 'audio/narration_01.wav'),'rb') as track:
        voice=np.frombuffer(track.readframes(track.getnframes()),dtype='<i2').astype(np.float32)/32768
    mix=music+effects+voice[:,None]
    assert len(voice)==count and float(np.max(np.abs(mix)))<.99
    prefix_samples=prefix_frames*(sr//fps)
    with wave.open(str(original / 'audio/mix_01.wav'),'rb') as track:
        prefix_bytes=track.readframes(prefix_samples)
    prefix=np.frombuffer(prefix_bytes,dtype='<i2').reshape(-1,2).astype(np.float32)/32768
    edge=round(.025*sr)
    mix[:edge]=prefix[-1]*(1-np.linspace(0,1,edge)[:,None])+mix[:edge]*np.linspace(0,1,edge)[:,None]
    tail_bytes=(np.clip(mix,-.99,.99)*32767).astype('<i2').tobytes()
    with wave.open(str(root / 'audio/mix_full_02.wav'),'wb') as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sr)
        output.writeframes(prefix_bytes+tail_bytes)
    with wave.open(str(original / 'audio/narration_01.wav'),'rb') as track:
        spoken_prefix=track.readframes(prefix_samples)
    with wave.open(str(root / 'audio/narration_full_02.wav'),'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sr)
        with wave.open(str(root / 'audio/narration_01.wav'),'rb') as track:
            output.writeframes(spoken_prefix+track.readframes(track.getnframes()))
    for name in ['narration','mix']:
        subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(root / f'audio/{name}_full_02.wav'),'-c:a','libmp3lame','-b:a','192k',str(exports / ('narration_02.mp3' if name=='narration' else 'audio_mix_02.mp3'))],check=True)
    (cache / 'sound_record_02.json').write_text(json.dumps({'prefix_pcm_sha256':hashlib.sha256(prefix_bytes).hexdigest(),'prefix_samples':prefix_samples,'peak':float(np.max(np.abs(mix))),'events':events},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP34 기존 앞부분 오디오를 보존하고 후반부 음향을 연결하는 단계 :: ',full_duration,flush=True)

if stage == 'speech':
    import difflib
    from faster_whisper import WhisperModel

    model=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
    report=[]
    for cue in cues:
        filename=cache / 'sentence_takes_02' / (cue['take']+'.mp3')
        segments,info=model.transcribe(str(filename),language='ko',beam_size=3,condition_on_previous_text=False,vad_filter=False)
        transcript=' '.join(segment.text.strip() for segment in segments)
        expected=re.sub(r'[^가-힣a-z0-9]','',cue['spoken'].lower())
        actual=re.sub(r'[^가-힣a-z0-9]','',transcript.lower())
        ratio=difflib.SequenceMatcher(None,expected,actual).ratio()
        report.append({'take':cue['take'],'expected':cue['spoken'],'transcript':transcript,'literal_similarity':ratio})
        (cache / 'speech_review_02.json').write_text(json.dumps({'method':'faster-whisper small ASR; no direct audio listening','items':report},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('EP34 문장 녹음의 자동 전사를 확인하는 단계 :: ',cue['take'],round(ratio,3),flush=True)
    print('EP34 음성 자동 검수를 마치는 단계 :: ',len(report),min(x['literal_similarity'] for x in report),flush=True)

if stage == 'clips':
    selected={int(x) for x in sys.argv[2:]} if len(sys.argv)>2 else set(range(1,15))
    plan=p['shots']+[{'id':14,'image':'references/ending_card_02.png','clip':'clips/tail_14_02.mp4','frames':150}]
    montage=[]
    for shot in plan:
        if shot['id'] not in selected:
            continue
        target=root / shot['clip']
        if target.exists() and len(sys.argv)==2:
            continue
        n=shot['frames']
        command=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-filter_complex_threads','1','-threads','2']
        if shot['id']==5:
            speech=[x for x in cues if x['scene']==6]
            cut1=round((speech[2]['end']+speech[3]['start'])/2*fps)-shot['start_frame']
            cut2=round((speech[3]['end']+speech[4]['start'])/2*fps)-shot['start_frame']
            lengths=[cut1,cut2-cut1,n-cut2]
            images=[original/'images/shot_03_orbit_avoidance_01.png',original/'images/shot_09_sinkhole_01.png',root/shot['image']]
            graph=''
            for i,(photo,length) in enumerate(zip(images,lengths)):
                command+=['-loop','1','-framerate','30','-i',str(photo)]
                graph+=f'[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,trim=end_frame={length},setpts=PTS-STARTPTS,setsar=1[m{i}];'
            graph+='[m0][m1][m2]concat=n=3:v=1:a=0[v0];'
            layer=3
            position=shot['start_frame']
            for i,(photo,length) in enumerate(zip(images,lengths)):
                montage.append({'id':f'5.{i+1}','start_frame':position,'frames':length,'image':str(photo)})
                position+=length
        else:
            command+=['-loop','1','-framerate','30','-i',str(root/shot['image'])]
            if shot['id']==14:
                main='scale=1080:1920:flags=lanczos,setsar=1'
            elif shot['id']==13:
                main='scale=1210:2152:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920:130:0,setsar=1'
            else:
                main=('scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840'
                      f",zoompan=z='1+.01*(1-cos(PI*on/{max(1,n-1)}))/2':x='iw/2-iw/zoom/2':y='ih*.43-ih*.43/zoom':d={n}:s=1080x1920:fps=30")
            graph='[0:v]'+main+'[v0];'
            layer=1
        current='v0'
        if shot['id']!=14:
            command+=['-loop','1','-framerate','30','-i',str(root / 'references/dust_particles_01.png'),'-loop','1','-framerate','30','-i',str(root / 'references/dust_haze_01.png')]
            speed=13 if shot['id'] in (1,2,3,8,9,10) else 5
            graph+=f"[v0][{layer}:v]overlay=x='4*sin(t*.23)':y='-mod(t*{speed},360)':shortest=1[particles];"
            graph+=f"[particles][{layer+1}:v]overlay=x='-6*sin(t*.28)':y='-mod(t*5,360)':shortest=1[haze];"
            current='haze'
            if shot['id'] in (8,9,10):
                graph+=f"[{current}]eq=brightness='0.014*lt(mod(t,1.9),0.08)':eval=frame[impact];"
                current='impact'
        graph+=f'[{current}]setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]'
        command+=['-filter_complex',graph,'-map','[out]','-frames:v',str(n),'-an']
        temp=target.with_suffix('.tmp.mp4')
        result=subprocess.run(command+['-c:v','h264_nvenc','-preset','p2','-tune','hq','-rc','vbr','-cq','16','-b:v','0','-bf','0','-g','60',str(temp)],capture_output=True)
        if result.returncode:
            result=subprocess.run(command+['-c:v','libx264','-preset','veryfast','-crf','16','-bf','0','-g','60','-threads','4',str(temp)],capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr.decode('utf-8',errors='replace'))
        temp.replace(target)
        print('EP34 후반부 장면을 인코딩하는 단계 :: ',shot['id'],n,flush=True)
    if montage:
        (cache / 'montage_02.json').write_text(json.dumps(montage,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if stage == 'mux':
    assert sum(x['frames'] for x in p['shots'])==round(body*fps)
    plan=p['shots']+[{'clip':'clips/tail_14_02.mp4'}]
    listing=cache / 'concat_02.txt'
    listing.write_text('\n'.join("file '"+(root/x['clip']).as_posix()+"'" for x in plan)+'\n',encoding='utf-8')
    sequence=cache / 'tail_sequence_02.mp4'
    subprocess.run([ff,'-nostdin','-y','-v','error','-f','concat','-safe','0','-i',str(listing),'-an','-c','copy',str(sequence)],check=True)
    bitrate=math.floor((p['encoding']['target_bytes']*8/full_duration-128000)/1000)
    for attempt in range(2):
        for number in (1,2):
            command=[ff,'-nostdin','-y','-v','error','-filter_complex_threads','1','-i',str(original / 'exports/scp_document_ep34_scp5959_01.mp4'),'-i',str(sequence)]
            if number==2:
                command+=['-i',str(root / 'audio/mix_full_02.wav')]
            graph=f'[0:v]trim=end_frame={prefix_frames},setpts=PTS-STARTPTS,setsar=1[front];[1:v]ass=.production/captions_02.ass,setsar=1[tail];[front][tail]concat=n=2:v=1:a=0[out]'
            command+=['-filter_complex',graph,'-map','[out]','-frames:v',str(prefix_frames+round(duration*fps)),'-r','30','-fps_mode','cfr',
                      '-c:v','libx264','-preset','fast','-profile:v','high','-level:v','4.1','-b:v',str(bitrate)+'k','-maxrate',str(round(bitrate*1.9))+'k','-bufsize',str(bitrate*3)+'k',
                      '-pass',str(number),'-passlogfile',str(cache / 'vbr_pass_02'),'-pix_fmt','yuv420p','-threads','6']
            command+=['-an','-f','null','NUL'] if number==1 else ['-map','2:a:0','-c:a','aac','-b:a','128k','-ar','48000','-ac','2','-movflags','+faststart',str(video)]
            print('EP34 후반부 교체본을 2-Pass로 마무리하는 단계 :: ',number,bitrate,flush=True)
            subprocess.run(command,cwd=root,check=True)
        if 45000000<=video.stat().st_size<=50000000:
            break
        bitrate=math.floor(bitrate*48500000/video.stat().st_size)
    assert 45000000<=video.stat().st_size<=50000000
    p.update(full_duration_seconds=full_duration,full_body_end=prefix_seconds+body)
    p['encoding'].update(actual_video_kbps=bitrate,actual_bytes=video.stat().st_size)
    (root / 'project_02.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP34 후반부 교체본을 저장하는 단계 :: ',full_duration,video.stat().st_size,flush=True)

if stage == 'verify':
    result=subprocess.run([ff,'-nostdin','-v','error','-i',str(video),'-f','null','NUL'],capture_output=True)
    assert result.returncode==0,result.stderr
    info=subprocess.run([ff,'-nostdin','-hide_banner','-i',str(video)],capture_output=True).stderr.decode('utf-8',errors='replace')
    assert '1080x1920' in info and '30 fps' in info and 'Video: h264' in info and 'Audio: aac' in info
    timing=json.loads((cache / 'narration_timing_01.json').read_text(encoding='utf-8'))
    diction=json.loads((cache / 'diction_review_01.json').read_text(encoding='utf-8'))
    assert timing['speed_processing']==1.0 and timing['sentence_count']==30
    assert sum(x['comma_count'] for x in diction)==21
    assert all(part['final_quiet_seconds']>=.10 for row in diction for part in row['commas'])
    with wave.open(str(root/'audio/mix_full_02.wav'),'rb') as track:
        prefix=track.readframes(prefix_frames*(sr//fps))
    with wave.open(str(original/'audio/mix_01.wav'),'rb') as track:
        old_prefix=track.readframes(prefix_frames*(sr//fps))
    assert prefix==old_prefix
    plan=json.loads((root / 'timeline_full_02.json').read_text(encoding='utf-8'))
    montage=json.loads((cache / 'montage_02.json').read_text(encoding='utf-8'))
    plan=[x for x in plan if x['id']!=19]+[{**x,'id':'19.'+str(i+1),'start_frame':x['start_frame']+prefix_frames} for i,x in enumerate(montage)]
    plan.append({'id':'ending','start_frame':prefix_frames+round(body*fps),'frames':150})
    plan.sort(key=lambda x:x['start_frame'])
    indexes=[]
    for shot in plan:
        indexes.extend((shot['start_frame'],shot['start_frame']+shot['frames']//2,shot['start_frame']+shot['frames']-1))
    folder=cache / 'encoded_frames'
    folder.mkdir(exist_ok=True)
    select='+'.join(f'eq(n,{index})' for index in indexes)
    subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(video),'-vf',"select='"+select+"'",'-fps_mode','vfr','-q:v','2',str(folder / '%03d.jpg')],check=True)
    files=sorted(folder.glob('*.jpg'))
    assert len(files)==len(plan)*3,(len(files),len(plan))
    for index,shot in enumerate(plan):
        strip=Image.new('RGB',(1080,640))
        for part in range(3):
            photo=Image.open(files[index*3+part])
            assert photo.size==(W,H)
            strip.paste(photo.resize((360,640),Image.Resampling.LANCZOS),(part*360,0))
        strip.save(cache / f'cut_review_{index+1:02d}.jpg',quality=95)
    (cache / 'encoded_review_plan_02.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    record={'episode':'34','revision':2,'full_duration_seconds':full_duration,'prefix_seconds':prefix_seconds,'prefix_frames':prefix_frames,
            'replacement_starts_after':'프레야가 공격당하고 모든 통신이 끊겼습니다.','prefix_source_video':'../exports/scp_document_ep34_scp5959_01.mp4',
            'prefix_mix_pcm_identical':True,'prefix_video_content_reused':True,'video_reencoded_for_file_size':True,
            'video_bytes':video.stat().st_size,'resolution':[W,H],'fps':fps,'video_codec':'H.264','audio_codec':'AAC','encoding':'VBR 2-Pass',
            'voice':p['voice'],'tempo_processing':1.0,'new_narration_sentences':30,'marked_comma_pauses':21,'new_generated_images':13,
            'reused_flashback_images':2,'source_images_individually_reviewed':False,'encoded_cuts_individually_reviewed':False,
            'ending_seconds':5,'ending_object_class':'EUCLID-SUPERNUS','keter_reclassification':'requested, pending',
            'full_audio_video_decode':True,'subtitle_safe_bounds_verified':True,'direct_audio_listening':False,
            'encoded_review_frames':len(files),'video_sha256':hashlib.sha256(video.read_bytes()).hexdigest()}
    (root / 'production_record_02.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EP34 후반부 교체본의 재생 오류와 경계를 확인하는 단계 :: ',len(files),video.stat().st_size,flush=True)

if stage == 'publish':
    size=video.stat().st_size/1000000
    seconds=round(full_duration)
    thumbnail='thumbnail_ep34_scp5959_01.png'
    title=html.escape(p['title'])
    page='<!doctype html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title><style>body{margin:0;background:#080f15;color:#edf2f6;font:16px/1.7 "Malgun Gothic",sans-serif}main{max-width:1040px;margin:auto;padding:28px}a{color:#b7d4e9}video,img.cover{display:block;width:min(100%,380px);height:auto;margin:22px auto}nav{display:flex;gap:18px;flex-wrap:wrap}.meta{color:#aebecb}</style></head><body><main><h1>'+title+'</h1><p>후반부 교체본 · A와 B의 관계, 탈출과 전투, 마지막 통신을 설명합니다.</p><p class="meta">'+f'{seconds//60}분 {seconds%60:02d}초 · 1080×1920 · 30FPS · H.264/AAC · {size:.2f} MB'+'</p><video controls playsinline preload="metadata" poster="'+thumbnail+'" src="'+video.name+'"></video><nav><a href="'+video.name+'" download>교체본 MP4</a><a href="'+thumbnail+'" download>세로 썸네일 PNG</a><a href="subtitles_02.srt" download>전체 동기화 자막 SRT</a><a href="narration_02.mp3">나레이션</a><a href="audio_mix_02.mp3">전체 음향</a></nav><a href="'+thumbnail+'"><img class="cover" src="'+thumbnail+'" alt="EP34 항밈 소행성 썸네일"></a><p>기존 1분 18.267초까지 화면·나레이션을 유지하고 이후를 교체했습니다. 5959의 기존 앞부분 발음은 유지했으며, 새 후반부 녹음은 숫자 사이에 쉼표 없이 이어 읽습니다. 케테르는 확정 등급이 아닌 재분류 요청 상태로 표시합니다.</p><nav><a href="../revision_02/source_narration_02.txt">제공 후반부 원문</a><a href="../revision_02/narration_full_02.txt">전체 낭독 원고</a><a href="../revision_02/prompts/generation_manifest_02.json">내장 image_gen 프롬프트</a><a href="../revision_02/timeline_full_02.json">타임라인</a><a href="../revision_02/production_record_02.json">제작 기록</a><a href="../credits_01.txt">출처·라이선스</a><a href="../revision_02/images/gallery_02.html">새 후반부 이미지</a><a href="scp_document_ep34_scp5959_01.mp4">교체 전 영상</a></nav></main></body></html>'
    (exports / '00_LATEST.html').write_text(page,encoding='utf-8')
    (exports / '00_LATEST.txt').write_text(p['title']+'\n후반부 교체본\n'+f'길이: {seconds//60}분 {seconds%60:02d}초\n용량: {size:.2f} MB\n영상: {video.name}\n전체 안내: 00_LATEST.html\n',encoding='utf-8')
    credits=(original / 'credits_01.txt').read_text(encoding='utf-8')
    (exports / 'upload_text_02.txt').write_text(p['title']+'\n'+p['subtitle']+'\n\n후반부 교체본: 간수 A와 죄수 B의 관계, 탈출·전투·마지막 통신을 설명합니다.\n\n'+credits+'\n#SCP #SCP5959 #항밈소행성 #NearEarthAntimeme #우주공포 #기밀다큐멘터리\n',encoding='utf-8')
    gallery='<!doctype html><html lang="ko"><head><meta charset="UTF-8"><title>EP34 후반부 이미지</title><style>body{background:#080f15;color:white;font:16px sans-serif}main{max-width:1100px;margin:auto}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}figure{margin:0}img{width:100%}</style></head><body><main><h1>EP.34 · 새 후반부 13컷</h1><div class="grid">'
    for shot in p['shots']:
        name=Path(shot['image']).name
        gallery+='<figure><a href="'+name+'"><img loading="lazy" src="'+name+'"></a><figcaption>'+str(shot['id'])+' · SCENE '+str(shot['scene'])+'</figcaption></figure>'
    (root / 'images/gallery_02.html').write_text(gallery+'</div></main></body></html>',encoding='utf-8')
    print('EP34 교체본 재생 페이지를 연결하는 단계 :: ',exports / '00_LATEST.html',flush=True)
