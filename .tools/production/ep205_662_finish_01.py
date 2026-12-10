import argparse
import hashlib
import html
import json
import math
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

parser=argparse.ArgumentParser()
parser.add_argument('stage',choices=['prepare','sound','art','clips','mux','verify','publish'])
parser.add_argument('--shot',type=int)
args=parser.parse_args()
base=Path(__file__).resolve().parents[2]
root=base/'scp_document/shorts/scp_662'
cache=root/'.production'
exports=root/'exports'
cache.mkdir(exist_ok=True)
exports.mkdir(exist_ok=True)
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
ff=str(base/'.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
font_path='C:/Windows/Fonts/malgunbd.ttf'
fps=30
sr=48000
timing_path=cache/'timeline_01.json'
if timing_path.exists():
    timing=json.loads(timing_path.read_text(encoding='utf-8'))

if args.stage=='prepare':
    cursor=.22
    cues=[]
    gains=[]
    for i,u in enumerate(p['utterances']):
        result=subprocess.run([ff,'-v','error','-i',str(root/u['take']),'-f','f32le','-ac','1','-ar',str(sr),'pipe:1'],check=True,capture_output=True)
        a=np.frombuffer(result.stdout,dtype='<f4').copy()
        power=np.sqrt(np.mean(a[a*a>.000025]**2))
        gain=min(2.0,.115/max(float(power),.0001),.83/max(float(np.max(np.abs(a))),.0001))
        a*=gain
        np.save(cache/f"utterance_{u['id']:02d}_48k_01.npy",a)
        duration=len(a)/sr
        cue=dict(u,start=round(cursor,6),end=round(cursor+duration,6),duration=duration)
        cues.append(cue)
        gains.append({'id':u['id'],'gain':round(gain,4),'speed':1.0,'pitch_change':0})
        following=p['utterances'][i+1] if i+1<len(p['utterances']) else None
        gap=.28 if following and following['voice']==u['voice'] else .38
        if following and following['shot']!=u['shot']:
            gap=.44
        cursor+=duration+gap
    body_frames=math.ceil((cues[-1]['end']+.65)*fps)
    shots=[]
    start_frame=0
    for s in p['shots']:
        members=[c for c in cues if c['shot']==s['id']]
        following=next((c for c in cues if c['shot']==s['id']+1),None)
        end_frame=round((members[-1]['end']+following['start'])/2*fps) if following else body_frames
        shots.append(dict(s,start_frame=start_frame,end_frame=end_frame,frames=end_frame-start_frame,
                          start=start_frame/fps,end=end_frame/fps,duration=(end_frame-start_frame)/fps,
                          camera='locked; aspect ratio preserved'))
        start_frame=end_frame
    timing={'fps':fps,'sample_rate':sr,'body_frames':body_frames,'ending_frames':150,
            'total_frames':body_frames+150,'duration':(body_frames+150)/fps,'cues':cues,'shots':shots,
            'coffee_change':next(c['start'] for c in cues if c['id']==8)-.20,'audio_gains':gains}
    timing_path.write_text(json.dumps(timing,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    p['timing_file']='.production/timeline_01.json'
    p['actual_duration_seconds']=timing['duration']
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    caption_map={
        1:['SCP662는 작은 은제 호출벨처럼','보이는 변칙 개체입니다'],
        2:['크기는 작고 구조도 단순합니다'],
        3:['하지만 이 벨을 울리는 순간','재단은 늘 같은 인물을 마주하게 됩니다'],
        4:['그는 자신을 집사라고 소개합니다'],
        5:['벨을 울리면 미스터 디즈라 불리는','집사가 나타납니다'],
        6:['집사  부르셨습니까 손님'],
        7:['요원  커피 한 잔을 가져와'],
        8:['집사  준비되었습니다'],
        9:['그는 요청을 이해하고 수행 가능한 일이라면','거의 즉시 처리합니다'],
        10:['음식 문서 소형 물품'],
        11:['대부분의 간단한 요구는','짧은 시간 안에 현실이 됩니다'],
        12:['요원  그렇다면 핵탄두를 가져올 수 있나'],
        13:['집사  죄송합니다만','그 요청은 수행할 수 없습니다'],
        14:['SCP662의 가장 중요한 특징은','무한한 능력이 아니라 선택적인 수행 능력입니다'],
        15:['그 능력의 원리는 아직 밝혀지지 않았습니다'],
        16:['다만 가능한 것은 가져오고','불가능한 것은 정중히 거절합니다'],
        17:['작고 조용한 벨 하나'],
        18:['그러나 그 안에는 아직 설명되지 않은','질서가 숨어 있습니다'],
    }
    captions=[]
    for u in cues:
        items=[(u['start'],u['end']+.08,caption_map[u['id']])]
        if u['id']==14:
            review=json.loads((cache/'speech_review_01.json').read_text(encoding='utf-8'))
            words=next(r['words'] for r in review['utterances'] if r['id']==14)
            word=next(w for w in words if '무한' in w['word'])
            boundary=u['start']+word['start']
            items=[(u['start'],boundary,['SCP662의 가장 중요한 특징은']),
                   (boundary,u['end']+.08,['무한한 능력이 아니라','선택적인 수행 능력입니다'])]
        for begin,end,lines in items:
            assert len(lines)<=2 and all(re.fullmatch('[가-힣A-Za-z0-9 ]+',line) for line in lines)
            size=42
            while max(ImageFont.truetype(font_path,size).getlength(line) for line in lines)>748:
                size-=1
            captions.append({'utterance':u['id'],'start':begin,'end':end,'lines':lines,'font_size':size,'x':490,'bottom':1190 if u['shot'] in (1,5,6) else 1110})
    (cache/'captions_01.json').write_text(json.dumps(captions,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,42,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3.1,0.8,2,100,200,810,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    srt=[]
    for i,c in enumerate(captions,1):
        stamps=[]
        for sec in (c['start'],c['end']):
            v=round(sec*100)
            stamps.append(f'{v//360000}:{v//6000%60:02d}:{v//100%60:02d}.{v%100:02d}')
        text=r'\N'.join(c['lines'])
        ass+=f"Dialogue: 0,{stamps[0]},{stamps[1]},Caption,,0,0,0,,{{\\an2\\pos(490,{c['bottom']})\\fs{c['font_size']}}}{text}\n"
        stamps=[]
        for sec in (c['start'],c['end']):
            v=round(sec*1000)
            stamps.append(f'{v//3600000:02d}:{v//60000%60:02d}:{v//1000%60:02d},{v%1000:03d}')
        srt.append(f"{i}\n{stamps[0]} --> {stamps[1]}\n"+'\n'.join(c['lines'])+'\n')
    (cache/'captions_01.ass').write_text(ass,encoding='utf-8')
    (exports/'subtitles_01.srt').write_text('\n'.join(srt),encoding='utf-8')
    (root/'narration_script_01.txt').write_text('\n\n'.join(p['voices'][u['voice']]['label']+'\n'+u['text'] for u in cues)+'\n',encoding='utf-8')
    print('음성 기준 타임라인을 구성하는 단계 :: ',round(timing['duration'],2),flush=True)

if args.stage=='sound':
    n=timing['total_frames']*(sr//fps)
    narration=np.zeros((n,2),dtype=np.float32)
    for u in timing['cues']:
        a=np.load(cache/f"utterance_{u['id']:02d}_48k_01.npy")
        pan=-.10 if u['voice']=='agent' else .10 if u['voice']=='deeds' else 0
        stereo=np.column_stack((a*(1-pan),a*(1+pan)))
        begin=round(u['start']*sr)
        narration[begin:begin+len(a)]+=stereo
    t=np.arange(n,dtype=np.float32)/sr
    envelope=np.minimum(t/1.6,1)*np.clip((timing['duration']-t)/2,0,1)
    drone=(np.sin(2*np.pi*55*t)*.0022+np.sin(2*np.pi*82.55*t)*.0011+np.sin(2*np.pi*110.08*t)*.00055)
    drone*=envelope*(.94+.06*np.sin(2*np.pi*.08*t))
    ambience=np.column_stack((drone,drone*.97))
    rng=np.random.default_rng(662)
    for second in np.arange(.65,timing['body_frames']/fps,1):
        length=round(.035*sr)
        x=np.arange(length)/sr
        tick=(np.sin(2*np.pi*1450*x)+rng.normal(0,.25,length))*.002*np.exp(-x*130)
        idx=round(second*sr)
        ambience[idx:idx+length,0]+=tick
        ambience[idx:idx+length,1]+=tick*.8
    bells=[]
    for sid in (3,5):
        second=next(s['start'] for s in timing['shots'] if s['id']==sid)+.10
        idx=round(second*sr)
        x=np.arange(round(2.3*sr))/sr
        bell=np.zeros_like(x)
        for freq,amp,decay in ((1080,.030,2.0),(2410,.013,3.6),(3865,.007,5.0),(5515,.003,7)):
            bell+=amp*np.sin(2*np.pi*freq*x)*np.exp(-x*decay)
        bell*=np.minimum(x/.0015,1)
        ambience[idx:idx+len(x)]+=np.column_stack((bell*.96,bell))
        bells.append(second)
    mix=narration+ambience
    peak=float(np.max(np.abs(mix)))
    if peak>.94:
        mix*=.94/peak
    for filename,data in (('narration_01.wav',narration),('mix_01.wav',mix)):
        with wave.open(str(root/'audio'/filename),'wb') as w:
            w.setparams((2,2,sr,0,'NONE','not compressed'))
            w.writeframes((np.clip(data,-1,1)*32767).astype('<i2').tobytes())
    loudness=[]
    for filename in ('narration_01.wav','mix_01.wav'):
        source=root/'audio'/filename
        probe=subprocess.run([ff,'-nostdin','-hide_banner','-i',str(source),'-af','loudnorm=I=-18:TP=-1.5:LRA=8:print_format=json','-f','null','-'],capture_output=True,check=True)
        measured=json.JSONDecoder().raw_decode('{'+probe.stderr.decode('utf-8',errors='replace').rsplit('{',1)[1])[0]
        filt='loudnorm=I=-18:TP=-1.5:LRA=8:linear=false'
        filt+=f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}:offset={measured['target_offset']}"
        temporary=cache/filename
        subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(source),'-af',filt,'-ar','48000','-ac','2','-c:a','pcm_s16le',str(temporary)],check=True)
        temporary.replace(source)
        loudness.append({'file':filename,'input':measured,'target_lufs':-18,'target_true_peak_db':-1.5})
    for name,source in (('narration_01.mp3','narration_01.wav'),('audio_mix_01.mp3','mix_01.wav')):
        subprocess.run([ff,'-nostdin','-y','-v','error','-i',str(root/'audio'/source),'-ar','44100','-ac','2','-c:a','libmp3lame','-b:a','192k','-id3v2_version','3',str(exports/name)],check=True)
    (cache/'sound_01.json').write_text(json.dumps({'speed_processing':1.0,'pitch_processing':0,'voices':3,'bell_times':bells,
        'mix_peak':float(np.max(np.abs(mix))),'voice_rms':float(np.sqrt(np.mean(narration**2))),
        'bed_rms':float(np.sqrt(np.mean(ambience**2))),'loudness':loudness,'mp3':'44.1kHz stereo 192kbps','direct_audio_listening':False},indent=2)+'\n',encoding='utf-8')
    print('음성과 절제된 환경음을 합치는 단계 :: ',len(timing['cues']),flush=True)

if args.stage=='art':
    records=[]
    thumb=Image.open(root/'references/thumbnail_background_01.png').convert('RGB')
    draw=ImageDraw.Draw(thumb)
    entries=[
        ('SCP 기밀 다큐멘터리',115,314,34,'#f5f3eb'),
        ('EP.20.5',700,314,30,'#e5c58b'),
        ('SCP-662',110,365,112,'#ffffff'),
        ('집사의 호출벨',115,493,69,'#e5c58b'),
    ]
    for text,x,y,size,color in entries:
        font=ImageFont.truetype(font_path,size)
        draw.text((x,y),text,font=font,fill=color,stroke_width=3,stroke_fill='#101216',anchor='lt')
        bbox=draw.textbbox((x,y),text,font=font,stroke_width=3,anchor='lt')
        assert bbox[0]>=100 and bbox[1]>=300 and bbox[2]<=880 and bbox[3]<=1220,(text,bbox)
        records.append({'text':text,'bbox':bbox})
    thumb.save(exports/p['exports']['thumbnail'])
    ending=Image.new('RGB',(1080,1920),'black')
    logo=Image.open(root/'references/scp_logo_01.png').convert('RGBA').resize((120,120),Image.Resampling.LANCZOS)
    ending.paste(logo,(430,355),logo)
    draw=ImageDraw.Draw(ending)
    entries=[
        ('SCP-662',545,68,'white'),
        ('BUTLER’S HAND BELL',660,40,'white'),
        ('OBJECT CLASS: SAFE',800,42,'#76ca8b'),
        ('SECURE. CONTAIN. PROTECT.',1000,34,'white'),
        ('확보. 격리. 보호.',1090,33,'white'),
    ]
    for text,y,size,color in entries:
        font=ImageFont.truetype(font_path,size)
        draw.text((490,y),text,font=font,fill=color,anchor='mt')
    ending.save(root/'images/ending_01.png')
    (cache/'art_bounds_01.json').write_text(json.dumps({'thumbnail':records,'safe_area':p['safe_area']},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('썸네일과 고정 엔딩을 구성하는 단계 :: ',p['exports']['thumbnail'],flush=True)

if args.stage=='clips':
    shots=timing['shots']+[{'id':7,'image':'images/ending_01.png','clip':'clips/ending_01.mp4','duration':5,'frames':150}]
    for s in shots:
        if args.shot is not None and s['id']!=args.shot:
            continue
        command=[ff,'-nostdin','-y','-v','error','-threads','4','-filter_complex_threads','2',
                 '-loop','1','-framerate','30','-i',str(root/s['image'])]
        if s['id']==4:
            offset=timing['coffee_change']-s['start']
            command+=['-loop','1','-framerate','30','-i',str(root/'references/coffee_state_01.png')]
            graph=f'[0:v][1:v]xfade=transition=fade:duration=0.12:offset={offset:.6f},format=yuv420p,setsar=1[v]'
        else:
            filters='format=yuv420p,setsar=1'
            if s['id']==6:
                filters+=f",fade=t=out:st={s['duration']-.60:.6f}:d=0.60"
            if s['id']==7:
                filters+=',fade=t=in:st=0:d=0.4,fade=t=out:st=4.3:d=0.7'
            graph=f'[0:v]{filters}[v]'
        command+=['-filter_complex',graph,'-map','[v]','-an','-frames:v',str(s['frames']),'-r','30','-fps_mode','cfr',
                  '-c:v','h264_nvenc','-preset','p4','-tune','hq','-rc','constqp','-qp','17','-bf','0',
                  '-g','60','-pix_fmt','yuv420p',str(root/s['clip'])]
        subprocess.run(command,check=True,cwd=root)
        print('안정된 장면을 인코딩하는 단계 :: ',s['id'],round(s['duration'],2),flush=True)
    concat="ffconcat version 1.0\n"+''.join("file '"+str((root/s['clip']).resolve()).replace('\\','/')+"'\n" for s in shots)
    (cache/'clips_01.ffconcat').write_text(concat,encoding='utf-8')

if args.stage=='mux':
    bitrate=round((47_500_000*8/timing['duration']-192_000-22000)/1000)
    video=exports/p['exports']['video']
    common=[ff,'-nostdin','-y','-hide_banner','-threads','5','-filter_threads','3','-f','concat','-safe','0','-i',str(cache/'clips_01.ffconcat'),
            '-i',str(root/'audio/mix_01.wav'),'-vf','ass=.production/captions_01.ass','-map','0:v:0','-map','1:a:0',
            '-frames:v',str(timing['total_frames']),'-r','30','-fps_mode','cfr']
    command=common+['-c:v','libx264','-preset','veryfast','-threads','6','-b:v',f'{bitrate}k',
                    '-minrate',f'{bitrate}k','-maxrate',f'{bitrate}k','-bufsize',f'{bitrate*2}k',
                    '-x264-params','nal-hrd=cbr:force-cfr=1','-profile:v','high','-level:v','4.1',
                    '-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
                    '-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',
                    '-metadata','title='+p['title'],str(video)]
    with (cache/'encode_01.log').open('w',encoding='utf-8') as log:
        subprocess.run(command,cwd=root,check=True,stdout=log,stderr=log)
    p['encoding']={'encoder':'libx264 veryfast CBR HRD','target_video_kbps':bitrate,'audio':'AAC 192kbps stereo 48kHz',
                   'post_synthesis_speed':1.0,'actual_bytes':video.stat().st_size}
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('최종 영상과 자막을 결합하는 단계 :: ',video.stat().st_size,flush=True)

if args.stage=='verify':
    video=exports/p['exports']['video']
    info=subprocess.run([ff,'-hide_banner','-i',str(video)],capture_output=True).stderr.decode('utf-8',errors='replace')
    assert re.search(r'Video: h264[^\n]*1080x1920[^\n]*30 fps',info),info
    assert re.search(r'Audio: aac[^\n]*48000 Hz, stereo',info),info
    (cache/'media_info_01.txt').write_text(info,encoding='utf-8')
    decode=subprocess.run([ff,'-v','error','-i',str(video),'-progress','pipe:1','-f','null','-'],capture_output=True)
    assert decode.returncode==0 and not decode.stderr,decode.stderr.decode(errors='replace')
    decoded_frames=int(re.findall(rb'frame=(\d+)',decode.stdout)[-1])
    assert decoded_frames==timing['total_frames'],decoded_frames
    assert video.stat().st_size<50_000_000
    assert hashlib.sha256((root/'source_script_01.txt').read_bytes()).hexdigest()==p['source_sha256']
    assert p['audio_speed_processing']==1.0
    captions=json.loads((cache/'captions_01.json').read_text(encoding='utf-8'))
    assert {c['utterance'] for c in captions}==set(range(1,19))
    for c in captions:
        assert len(c['lines'])<=2 and c['end']>c['start']
        assert all(re.fullmatch('[가-힣A-Za-z0-9 ]+',line) for line in c['lines'])
    review_dir=cache/'composition_frames_01'
    review_dir.mkdir(exist_ok=True)
    shots=timing['shots']+[{'id':7,'start':timing['body_frames']/fps,'duration':5}]
    frames=[]
    for s in shots:
        for label,offset in (('start',.10),('middle',s['duration']/2),('end',s['duration']-.10)):
            second=s['start']+offset
            target=review_dir/f"shot_{s['id']:02d}_{label}.png"
            subprocess.run([ff,'-v','error','-y','-ss',str(second),'-i',str(video),'-frames:v','1',str(target)],check=True)
            frames.append({'shot':s['id'],'position':label,'second':second,'file':target.relative_to(root).as_posix()})
    report={'video_decode_errors':0,'audio_decode_errors':0,'bytes':video.stat().st_size,'duration':timing['duration'],
            'resolution':[1080,1920],'fps':30,'story_scenes':3,'camera_cuts_per_scene':[2,2,2],
            'utterances':18,'distinct_voice_references':3,'dialogue_utterances':5,'caption_punctuation':0,
            'source_unchanged':True,'audio_speed_processing':1.0,'direct_audio_listening':False,
            'asr_review_file':'.production/speech_review_01.json','composition_frames':frames,
            'individual_visual_review':'pending'}
    (cache/'verification_01.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('영상과 음성의 오류를 확인하는 단계 :: ',len(frames),'frames',flush=True)

if args.stage=='publish':
    report=json.loads((cache/'verification_01.json').read_text(encoding='utf-8'))
    assert report['individual_visual_review']=='complete'
    secs=round(timing['duration'])
    mb=(exports/p['exports']['video']).stat().st_size/1_000_000
    title=html.escape(p['title'])
    video=p['exports']['video']
    thumb=p['exports']['thumbnail']
    page=f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{background:#101317;color:#eee;font:16px/1.7 "Malgun Gothic",sans-serif;margin:0}}main{{max-width:1050px;margin:auto;padding:28px}}h1{{font-size:27px}}a{{color:#e5c58b}}video{{width:min(100%,440px);max-height:80vh;background:#000}}.thumb{{width:min(100%,380px)}}.box{{background:#1b2025;padding:18px;border-radius:9px;margin:20px 0}}.links a{{display:inline-block;margin:0 20px 12px 0}}</style></head>
<body><main><h1>{title}</h1><p>벨을 울리면 누군가가 온다</p><p>{secs//60}분 {secs%60:02d}초 · 1080×1920 · 30FPS · H.264/AAC · {mb:.2f} MB</p>
<video controls preload="metadata" poster="{thumb}" src="{video}"></video>
<p class="links"><a href="{video}" download>완성 영상 MP4</a><a href="{thumb}" download>썸네일 PNG</a><a href="subtitles_01.srt" download>한국어 자막</a><a href="narration_01.mp3">나레이션과 대사 MP3</a><a href="audio_mix_01.mp3">전체 음향 MP3</a></p>
<div class="box">로컬 Qwen3-TTS로 나레이터·요원·집사 세 음색을 사용했습니다. 원음 속도를 유지하고 세 장면을 각각 두 카메라 구도로 편집했습니다. 커피 전달은 같은 구도의 상태 전환으로 표현했습니다. 화면 자막에는 문장부호를 넣지 않았습니다.</div>
<a href="{thumb}"><img class="thumb" src="{thumb}" alt="EP20.5 SCP662 썸네일"></a>
<p class="links"><a href="../narration_script_01.txt">발화 대본</a><a href="../source_script_01.txt">제공 원문</a><a href="../prompts/generation_manifest_01.json">내장 image_gen 프롬프트와 이미지 기록</a><a href="../images/gallery_01.html">장면 이미지</a><a href="../credits_01.txt">출처</a></p>
<div class="box">검수: 문장별 음성 인식·파형과 최종 파일의 전체 디코딩을 확인했습니다. 각 컷의 시작·중간·끝 프레임과 원본 인체 구도를 개별 확인했습니다. 음성의 직접 청취 검수는 수행하지 않았습니다.</div>
<p>원작 <a href="https://scp-wiki.wikidot.com/scp-662">SCP-662</a> · Rick Revelry · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></main></body></html>'''
    (exports/'00_LATEST.html').write_text(page,encoding='utf-8')
    credits='SCP-662 — Rick Revelry\nhttps://scp-wiki.wikidot.com/scp-662\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n\n원작을 바탕으로 제공된 대본을 영상화한 각색물입니다\n이미지: 내장 image_gen 생성\n음성: 로컬 Qwen3-TTS 1.7B VoiceDesign / Base\n음향: 로컬 합성 드론 시계 초침 은제 벨\n'
    (root/'credits_01.txt').write_text(credits,encoding='utf-8')
    (exports/'upload_text_01.txt').write_text(p['title']+'\n\n'+p['subtitle']+'\n\n'+credits,encoding='utf-8')
    gallery='<!doctype html><html lang="ko"><meta charset="utf-8"><title>EP20.5 장면 이미지</title><style>body{background:#171a1e;color:white;font:18px sans-serif}img{width:min(100%,540px)}figure{display:inline-block;vertical-align:top}</style><h1>EP20.5 본편 6컷</h1>'
    for s in p['shots']:
        gallery+=f'<figure><figcaption>SCENE {s["scene"]} · CUT {s["cut"]}</figcaption><a href="shot_{s["id"]:02d}_01.png"><img src="shot_{s["id"]:02d}_01.png"></a></figure>'
    gallery+='<figure><figcaption>같은 구도의 커피 준비 상태</figcaption><img src="../references/coffee_state_01.png"></figure></html>'
    (root/'images/gallery_01.html').write_text(gallery,encoding='utf-8')
    print('완성본 재생 페이지를 저장하는 단계 :: ',str(exports/'00_LATEST.html'),flush=True)
