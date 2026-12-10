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
root=base/'scp_document/video/scp_1861_ep12'
cache=root/'.production'
exports=root/'exports'
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
ff=str(base/'.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
font_path='C:/Windows/Fonts/malgunbd.ttf'
fps=30
sr=48000
timing_path=cache/'timeline_01.json'
if timing_path.exists():
    timing=json.loads(timing_path.read_text(encoding='utf-8'))

if args.stage=='prepare':
    cursor=.30
    cues=[]
    gains=[]
    for i,u in enumerate(p['utterances']):
        metadata=json.loads((root/u['take']).with_suffix('.json').read_text(encoding='utf-8'))
        assert metadata['spoken']==u['spoken'],u['id']
        probe=subprocess.run([ff,'-nostdin','-hide_banner','-i',str(root/u['take']),'-af','loudnorm=I=-20:TP=-2:LRA=9:print_format=json','-f','null','-'],check=True,capture_output=True)
        meter=json.JSONDecoder().raw_decode('{'+probe.stderr.decode('utf-8',errors='replace').rsplit('{',1)[1])[0]
        filt='loudnorm=I=-20:TP=-2:LRA=9:linear=true'
        filt+=f":measured_I={meter['input_i']}:measured_TP={meter['input_tp']}:measured_LRA={meter['input_lra']}:measured_thresh={meter['input_thresh']}:offset={meter['target_offset']}"
        result=subprocess.run([ff,'-v','error','-i',str(root/u['take']),'-af',filt,'-f','f32le','-ac','1','-ar',str(sr),'pipe:1'],check=True,capture_output=True)
        a=np.frombuffer(result.stdout,dtype='<f4').copy()
        assert len(a) and np.isfinite(a).all()
        np.save(cache/f"utterance_{u['id']:03d}_48k_01.npy",a)
        duration=len(a)/sr
        cues.append(dict(u,start=round(cursor,6),end=round(cursor+duration,6),duration=duration))
        gains.append({'id':u['id'],'input_lufs':meter['input_i'],'target_lufs':-20,'normalization':'two-pass loudnorm','speed':1.0,'pitch_change':0})
        following=p['utterances'][i+1] if i+1<len(p['utterances']) else None
        gap=.34 if following and following['shot']==u['shot'] else .48
        cursor+=duration+gap
        print('12화 문장 음량과 시각을 정리하는 단계 :: ',u['id'],round(duration,2),flush=True)
    body_frames=math.ceil((cues[-1]['end']+.75)*fps)
    shots=[]
    start_frame=0
    for s in p['shots']:
        members=[c for c in cues if c['shot']==s['id']]
        following=next((c for c in cues if c['shot']==s['id']+1),None)
        end_frame=round((members[-1]['end']+following['start'])/2*fps) if following else body_frames
        shots.append(dict(s,start_frame=start_frame,end_frame=end_frame,frames=end_frame-start_frame,start=start_frame/fps,end=end_frame/fps,duration=(end_frame-start_frame)/fps,camera='locked; no crop or artificial motion'))
        start_frame=end_frame
    timing={'fps':fps,'sample_rate':sr,'body_frames':body_frames,'ending_frames':180,'total_frames':body_frames+180,'duration':(body_frames+180)/fps,'cues':cues,'shots':shots,'audio_gains':gains}
    timing_path.write_text(json.dumps(timing,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    p['timing_file']='.production/timeline_01.json'
    p['actual_duration_seconds']=timing['duration']
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    review_path=cache/'speech_review_01.json'
    review={r['id']:r for r in json.loads(review_path.read_text(encoding='utf-8'))['utterances']} if review_path.exists() else {}
    captions=[]
    for u in cues:
        text=re.sub('[^가-힣A-Za-z0-9 ]','',u['text'])
        text=re.sub(' +',' ',text).strip()
        width=1660
        size=38
        font=ImageFont.truetype(font_path,size)
        lines=[text]
        if font.getlength(text)>width:
            choices=[]
            words=text.split()
            for split in range(1,len(words)):
                left=' '.join(words[:split]);right=' '.join(words[split:])
                a=font.getlength(left);b=font.getlength(right)
                if max(a,b)>width:
                    continue
                penalty=abs(a-b)
                if words[split-1] in ('그','그의','한','같은','대한','모든','이','수','할','할수','않은','입은','받은','있던','했던','남은','보인'):
                    penalty+=700
                if words[split-1].endswith(('때','뒤','동안','뒤에도','때도','지만','는데','자','에도','에서','으로','하면','으므로','때문에')):
                    penalty-=150
                choices.append((penalty,left,right))
            if choices:
                _,left,right=min(choices)
                lines=[left,right]
            else:
                while font.getlength(text)>width:
                    size-=1;font=ImageFont.truetype(font_path,size)
        assert size>=29 and len(lines)<=2,(u['id'],text)
        start=u['start']+.03
        end=u['end']+.06
        r=review.get(u['id'])
        if r and r['words'] and r['similarity']>.88:
            start=max(u['start']+.02,u['start']+r['words'][0]['start']-.04)
            end=min(u['end']+.06,u['start']+r['words'][-1]['end']+.20)
        captions.append({'utterance':u['id'],'shot':u['shot'],'start':start,'end':end,'lines':lines,'font_size':size,'x':960,'bottom':1070 if u['shot'] in (3,13) else 1050,'max_width':width})
    (cache/'captions_01.json').write_text(json.dumps(captions,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,38,&H00FFFFFF,&H00FFFFFF,&H00000000,&H70000000,-1,0,0,0,100,100,0,0,1,2.4,0.7,2,90,90,30,1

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
        ass+=f"Dialogue: 0,{stamps[0]},{stamps[1]},Caption,,0,0,0,,{{\\an2\\pos({c['x']},{c['bottom']})\\fs{c['font_size']}}}{text}\n"
        stamps=[]
        for sec in (c['start'],c['end']):
            v=round(sec*1000)
            stamps.append(f'{v//3600000:02d}:{v//60000%60:02d}:{v//1000%60:02d},{v%1000:03d}')
        srt.append(f"{i}\n{stamps[0]} --> {stamps[1]}\n"+'\n'.join(c['lines'])+'\n')
    (cache/'captions_01.ass').write_text(ass,encoding='utf-8')
    (exports/'subtitles_01.srt').write_text('\n'.join(srt),encoding='utf-8')
    print('12화 발화 기준 타임라인을 구성하는 단계 :: ',round(timing['duration'],2),flush=True)

if args.stage=='sound':
    n=timing['total_frames']*(sr//fps)
    narration=np.zeros((n,2),dtype=np.float32)
    for u in timing['cues']:
        a=np.load(cache/f"utterance_{u['id']:03d}_48k_01.npy")
        begin=round(u['start']*sr)
        narration[begin:begin+len(a),0]+=a
        narration[begin:begin+len(a),1]+=a
    ambience=np.zeros_like(narration)
    rng=np.random.default_rng(1861)
    for s in timing['shots']:
        begin=round(s['start']*sr);length=round(s['duration']*sr)
        t=np.arange(length,dtype=np.float32)/sr
        window=np.minimum(t/.7,1)*np.clip((s['duration']-t)/.7,0,1)
        rain=np.convolve(rng.normal(0,1,length+31).astype(np.float32),np.ones(32,dtype=np.float32)/32,mode='valid')
        underwater=s['id'] in (15,16,17,18)
        calm=s['id'] in (10,22,24)
        level=.002 if underwater else .003 if calm else .006
        bed=rain*level
        bed+=(np.sin(2*np.pi*49.0*t)+.37*np.sin(2*np.pi*73.51*t))*(.00065 if underwater else .00035)
        bed*=window
        ambience[begin:begin+length,0]+=bed
        ambience[begin:begin+length,1]+=np.roll(bed,197)*.96
        if s['id'] in (2,8,13,18):
            bell=np.sin(2*np.pi*233*t)*np.exp(-t/1.2)*.0012
            ambience[begin:begin+length]+=bell[:,None]
    s=next(s for s in timing['shots'] if s['id']==21)
    begin=round((s['start']+.2)*sr)
    t=np.arange(round(2.1*sr),dtype=np.float32)/sr
    water=np.convolve(rng.normal(0,1,len(t)+13).astype(np.float32),np.ones(14,dtype=np.float32)/14,mode='valid')*.008*np.sin(np.pi*t/2.1)**2
    ambience[begin:begin+len(t)]+=water[:,None]
    end_start=timing['body_frames']*(sr//fps)
    tail=n-end_start
    ambience[end_start:]+=np.column_stack((np.linspace(.0002,0,tail),np.linspace(.0002,0,tail)))
    mix=narration+ambience
    peak=float(np.max(np.abs(mix)))
    if peak>.94:
        mix*=.94/peak
    for filename,data in (('narration_01.wav',narration),('mix_01.wav',mix)):
        with wave.open(str(root/'audio'/filename),'wb') as w:
            w.setparams((2,2,sr,0,'NONE','not compressed'))
            for offset in range(0,len(data),sr*30):
                w.writeframes((np.clip(data[offset:offset+sr*30],-1,1)*32767).astype('<i2').tobytes())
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
    (cache/'sound_01.json').write_text(json.dumps({'speed_processing':1.0,'pitch_processing':0,'distinct_voices':1,'mix_peak_before_mastering':peak,'voice_rms':float(np.sqrt(np.mean(narration**2))),'bed_rms':float(np.sqrt(np.mean(ambience**2))),'loudness':loudness,'direct_audio_listening':False},indent=2)+'\n',encoding='utf-8')
    print('12화 나레이션과 조용한 환경음을 합치는 단계 :: ',round(timing['duration'],2),flush=True)

if args.stage=='art':
    thumb=Image.open(root/'references/thumbnail_background_01.png').convert('RGB')
    draw=ImageDraw.Draw(thumb)
    entries=[('SCP 현장 기밀 다큐멘터리',105,85,40,'white'),('EP.12',1660,85,48,'#f1d09b'),('SCP-1861',100,165,112,'white'),('구조를 거절해야',100,650,94,'white'),('하는 밤',105,770,128,'#edba79')]
    bounds=[]
    for text,x,y,size,color in entries:
        font=ImageFont.truetype(font_path,size)
        draw.text((x,y),text,font=font,fill=color,stroke_width=5,stroke_fill='#111519',anchor='lt')
        bounds.append({'text':text,'bbox':draw.textbbox((x,y),text,font=font,stroke_width=5,anchor='lt')})
    thumb.save(exports/p['exports']['thumbnail'])
    ending=Image.new('RGB',(1920,1080),'black')
    logo=Image.open(root/'references/scp_logo_01.png').convert('RGBA').resize((136,136),Image.Resampling.LANCZOS)
    ending.paste(logo,(892,140),logo)
    draw=ImageDraw.Draw(ending)
    for text,y,size,color in [('SCP-1861',320,72,'white'),('THE CREW OF THE HMS WINTERSHEIMER',435,36,'white'),('OBJECT CLASS: KETER',545,48,'#d95c5c'),('SECURE. CONTAIN. PROTECT.',745,36,'white'),('확보. 격리. 보호.',820,34,'white')]:
        draw.text((960,y),text,font=ImageFont.truetype(font_path,size),fill=color,anchor='mt')
    ending.save(root/'images/ending_01.png')
    (cache/'art_bounds_01.json').write_text(json.dumps(bounds,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('12화 가로 썸네일과 엔딩을 구성하는 단계 :: ',p['exports']['thumbnail'],flush=True)

if args.stage=='clips':
    shots=timing['shots']+[{'id':25,'image':'images/ending_01.png','clip':'clips/ending_01.mp4','duration':6,'frames':180}]
    for s in shots:
        if args.shot is not None and s['id']!=args.shot:
            continue
        filters='format=yuv420p,setsar=1'
        if s['id']==1:filters+=',fade=t=in:st=0:d=0.30'
        if s['id']==24:filters+=f",fade=t=out:st={s['duration']-.65:.6f}:d=0.65"
        if s['id']==25:filters+=',fade=t=in:st=0:d=0.4,fade=t=out:st=5.2:d=0.8'
        command=[ff,'-nostdin','-y','-v','error','-threads','4','-filter_threads','2','-loop','1','-framerate','30','-i',str(root/s['image']),'-vf',filters,'-an','-frames:v',str(s['frames']),'-r','30','-fps_mode','cfr','-c:v','h264_nvenc','-preset','p4','-tune','hq','-rc','constqp','-qp','17','-bf','0','-g','60','-pix_fmt','yuv420p',str(root/s['clip'])]
        subprocess.run(command,check=True,cwd=root)
        print('12화 안정된 장면을 인코딩하는 단계 :: ',s['id'],round(s['duration'],2),flush=True)
    concat='ffconcat version 1.0\n'+''.join("file '"+str((root/s['clip']).resolve()).replace('\\','/')+"'\n" for s in shots)
    (cache/'clips_01.ffconcat').write_text(concat,encoding='utf-8')

if args.stage=='mux':
    video=exports/p['exports']['video']
    command=[ff,'-nostdin','-y','-hide_banner','-threads','5','-filter_threads','3','-f','concat','-safe','0','-i',str(cache/'clips_01.ffconcat'),'-i',str(root/'audio/mix_01.wav'),'-vf','ass=.production/captions_01.ass','-map','0:v:0','-map','1:a:0','-frames:v',str(timing['total_frames']),'-r','30','-fps_mode','cfr','-c:v','h264_nvenc','-preset','p6','-tune','hq','-rc','vbr','-cq','18','-b:v','0','-maxrate','8000k','-bufsize','16000k','-multipass','fullres','-profile:v','high','-level:v','4.1','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart','-metadata','title='+p['title'],str(video)]
    with (cache/'encode_01.log').open('w',encoding='utf-8') as log:
        subprocess.run(command,cwd=root,check=True,stdout=log,stderr=log)
    p['encoding']={'encoder':'h264_nvenc p6 HQ VBR CQ18 full-resolution multipass','maximum_video_kbps':8000,'audio':'AAC192kbps stereo48kHz','size_padding':False,'post_synthesis_speed':1.0,'actual_bytes':video.stat().st_size}
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('12화 최종 영상과 자막을 결합하는 단계 :: ',video.stat().st_size,flush=True)

if args.stage=='verify':
    video=exports/p['exports']['video']
    info=subprocess.run([ff,'-hide_banner','-i',str(video)],capture_output=True).stderr.decode('utf-8',errors='replace')
    assert re.search(r'Video: h264[^\n]*1920x1080[^\n]*30 fps',info),info
    assert re.search(r'Audio: aac[^\n]*48000 Hz, stereo',info),info
    (cache/'media_info_01.txt').write_text(info,encoding='utf-8')
    decode=subprocess.run([ff,'-v','error','-i',str(video),'-progress','pipe:1','-f','null','-'],capture_output=True)
    assert decode.returncode==0 and not decode.stderr,decode.stderr.decode(errors='replace')
    frames=int(re.findall(rb'frame=(\d+)',decode.stdout)[-1])
    assert frames==timing['total_frames'],frames
    assert hashlib.sha256((root/'source_script_01.txt').read_bytes()).hexdigest()==p['source_sha256']
    assert p['audio_speed_processing']==1.0
    assert timing['duration']>=600
    captions=json.loads((cache/'captions_01.json').read_text(encoding='utf-8'))
    assert len(captions)==len(p['utterances'])
    for c in captions:
        assert len(c['lines'])<=2 and c['end']>c['start']
        assert all(re.fullmatch('[가-힣A-Za-z0-9 ]+',line) for line in c['lines'])
    review_dir=cache/'composition_frames_01'
    review_dir.mkdir(exist_ok=True)
    samples=[]
    for s in timing['shots']+[{'id':25,'start':timing['body_frames']/fps,'duration':6}]:
        for label,offset in (('start',.12),('middle',s['duration']/2),('end',s['duration']-.12)):
            second=s['start']+offset
            if label=='middle' and s['id']<=24:
                options=[c for c in captions if c['shot']==s['id']]
                if not any(c['start']<=second<=c['end'] for c in options):
                    nearest=min(options,key=lambda c:abs((c['start']+c['end'])/2-second))
                    second=(nearest['start']+nearest['end'])/2
            target=review_dir/f"shot_{s['id']:02d}_{label}.png"
            subprocess.run([ff,'-v','error','-y','-ss',str(second),'-i',str(video),'-frames:v','1',str(target)],check=True)
            samples.append({'shot':s['id'],'position':label,'second':second,'file':target.relative_to(root).as_posix()})
    report={'video_decode_errors':0,'audio_decode_errors':0,'bytes':video.stat().st_size,'duration':timing['duration'],'resolution':[1920,1080],'fps':30,'scenes':12,'story_cuts':24,'utterances':len(p['utterances']),'voices':1,'independent_of_episode11':True,'caption_punctuation':0,'source_unchanged':True,'audio_speed_processing':1.0,'direct_audio_listening':False,'composition_frames':samples,'individual_visual_review':'pending'}
    (cache/'verification_01.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('12화 영상 전체 오류와 개별 검수 프레임을 확인하는 단계 :: ',len(samples),flush=True)

if args.stage=='publish':
    report=json.loads((cache/'verification_01.json').read_text(encoding='utf-8'))
    assert report['individual_visual_review']=='complete'
    video=p['exports']['video'];thumb=p['exports']['thumbnail']
    seconds=round(timing['duration'])
    mb=(exports/video).stat().st_size/1_000_000
    title=html.escape(p['title'])
    page=f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>body{{background:#101419;color:#eee;font:16px/1.75 "Malgun Gothic",sans-serif;margin:0}}main{{max-width:1280px;margin:auto;padding:28px}}h1{{font-size:27px}}a{{color:#efc58b}}video,.thumb{{width:100%;height:auto}}.links a{{display:inline-block;margin:0 22px 10px 0}}.box{{background:#1a2229;padding:18px;border-radius:10px;margin:22px 0}}</style></head><body><main><h1>{title}</h1><p>구조를 거절해야 하는 밤 · 11화와 이어지지 않는 독립 사건</p><p>{seconds//60}분 {seconds%60:02d}초 · 1920×1080 · 30FPS · H.264/AAC · {mb:.2f}MB</p><video controls preload="metadata" poster="{thumb}" src="{video}"></video><p class="links"><a href="{video}" download>완성 영상 MP4</a><a href="{thumb}" download>썸네일 PNG</a><a href="upload_text_01.txt">유튜브 제목과 설명</a><a href="subtitles_01.srt" download>한국어 자막 SRT</a><a href="narration_01.mp3">나레이션 MP3</a><a href="audio_mix_01.mp3">전체 음향 MP3</a></p><a href="{thumb}"><img class="thumb" src="{thumb}" alt="SCP1861 구조를 거절해야 하는 밤 썸네일"></a><p class="links"><a href="../narration_script_01.txt">발화 대본</a><a href="../source_script_01.txt">원본 구성안</a><a href="../images/gallery_01.html">본편 장면 이미지</a><a href="../prompts/generation_manifest_01.json">이미지 프롬프트와 제작 기록</a><a href="../credits_01.txt">원작과 출처</a></p><div class="box">승인된 중후한 남성 기준 음성을 로컬 Qwen3-TTS로 복제했습니다. 문장마다 별도 파일로 녹음하고 지정 쉼표에는 완전한 어절 경계에서 짧은 쉼을 유지했습니다. 합성 후 음성 속도와 높이를 변경하지 않았습니다.</div><div class="box">검수: 문장별 자동 음성 인식과 파형·음량을 확인했습니다. 본편 이미지와 각 컷의 시작·중간·끝 프레임을 개별 확인하고 완성 MP4 전체를 디코딩했습니다. 직접 청취에 의한 자연스러움 검수는 수행하지 않았습니다.</div><p>원작 <a href="https://scp-wiki.wikidot.com/scp-1861">SCP-1861</a> · PeppersGhost · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></main></body></html>'''
    (exports/'00_LATEST.html').write_text(page,encoding='utf-8')
    description='붉은 비 속에서 나타난 잠수함은 사람들을 구조하겠다고 했습니다.\n몇 달 뒤 돌아온 남자는 자신의 이름과 암호를 기억했지만 헬멧을 벗지 못했습니다.\n\n#SCP #SCP1861 #SCP재단 #미스터리 #공포 #기밀기록\n'
    (exports/'upload_text_01.txt').write_text(p['title']+'\n\n'+description,encoding='utf-8')
    credits='SCP-1861 — The Crew of the HMS Wintersheimer\n원작 PeppersGhost\nhttps://scp-wiki.wikidot.com/scp-1861\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n이 영상도 동일한 CC BY-SA 3.0 라이선스의 각색물입니다\n\n11화 SCP1983 사건과 연결되지 않는 독립 사건입니다\n붉은 비 잠수함 승무원 두 피험자와 반년 뒤 재회 잠수함 침수 잠수복 액체 세계 헬멧 제거 및 검체 결과는 원작 기록을 각색했습니다\n에단과 노라의 현장 배치 영국식 호숫가 마을 및 개별 행동은 영상의 창작 재연입니다\n다른 세계가 우리 세계의 미래인지 복귀한 주체가 원래 피험자인지는 미해결로 유지했습니다\n원작 페이지 사진을 재사용하지 않았습니다\n장면과 썸네일 배경 내장 image_gen\n음성 로컬 Qwen3-TTS 1.7B Base 승인 남성 화자 복제\n문장별 녹음 쉼표 구절별 쉼 합성 후 속도 처리1.0 음높이 처리0\n환경음 자체 로컬 합성 빗소리 저음 기계음 물소리\nSCP 로고 Aelanna far2\n'
    (root/'credits_01.txt').write_text(credits,encoding='utf-8')
    gallery='<!doctype html><html lang="ko"><meta charset="utf-8"><title>12화 SCP1861 장면 이미지</title><style>body{background:#111820;color:white;font:18px sans-serif}img{width:min(100%,760px)}figure{display:inline-block;vertical-align:top;margin:12px}</style><h1>EP.12 SCP1861 본편24컷</h1>'
    for s in p['shots']:
        name=Path(s['image']).name
        gallery+=f'<figure><figcaption>SCENE {s["scene"]:02d} · CUT {s["cut"]:02d}</figcaption><a href="{name}"><img src="{name}" loading="lazy"></a></figure>'
    (root/'images/gallery_01.html').write_text(gallery+'</html>',encoding='utf-8')
    print('12화 최종 재생 페이지와 업로드 문구를 저장하는 단계 :: ',str(exports/'00_LATEST.html'),flush=True)
