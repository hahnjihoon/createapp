import hashlib
import html
import json
import math
import os
import re
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / os.environ.get('SCP_FIELD_EPISODE_DIR', 'scp_document/video/scp_18906_ep09')
cache = root / '.production'
exports = root / 'exports'
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
episode = project['episode']
W, H, fps = project['width'], project['height'], project['fps']
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
stage = sys.argv[1]
timeline = root / 'timeline_01.json'
video = exports / project['exports']['video']

if stage == 'art':
    photo = Image.open(root / 'references/cover_01.png').convert('RGB')
    cover = ImageOps.fit(photo, (W, H), Image.Resampling.LANCZOS)
    shadow = Image.new('RGBA', (W, H), (6, 14, 19))
    stops = [(0, 175), (1100, 132), (1900, 0), (W - 1, 0)]
    ramp = np.interp(np.arange(W), *zip(*stops)).astype('uint8')
    shadow.putalpha(Image.fromarray(np.tile(ramp[None, :], (H, 1))))
    cover = Image.alpha_composite(cover.convert('RGBA'), shadow).convert('RGB')
    draw = ImageDraw.Draw(cover)
    title_top, title_bottom = project.get('thumbnail_title', ['회복된 자들이', '남긴 것'])
    for line, y, size, color in [
        (f'SCP: FIELD FILES   /   EP.{episode:02d}', 615, 76, '#b9d0da'),
        ('SCP-18906', 956, 158, '#ffffff'),
        (title_top, 1245, 147, '#f1f4f5'),
        (title_bottom, 1435, 147, '#f1f4f5'),
    ]:
        draw.text((205, y), line, anchor='lm', fill=color,
                  font=ImageFont.truetype(font_path, size), stroke_width=1, stroke_fill='#071018')
    cover.save(exports / project['exports']['thumbnail'], optimize=True)

    grain = np.random.default_rng(9).integers(0, 7, size=(H,W), dtype=np.uint8)
    card = Image.fromarray(grain).convert('RGB')
    draw = ImageDraw.Draw(card)
    draw.text((W//2,620), 'SCP: FIELD FILES', anchor='mm',
              font=ImageFont.truetype(font_path,135), fill='#f4f4f4')
    draw.text((W//2,825), project.get('ending_subtitle', '다음 기록에서 계속됩니다.'), anchor='mm',
              font=ImageFont.truetype(font_path,63), fill='#e2e2e2')
    card.save(root / 'references/ending_card_01.png')
    print(f'FIELD FILES {episode}화 썸네일과 엔딩을 만드는 단계 :: ', project['exports']['thumbnail'], flush=True)

if stage not in ('art',):
    timing = json.loads((cache / 'narration_timing_01.json').read_text(encoding='utf-8'))
    total_frames = timing['total_frames']
    body_frames = timing['body_frames']
    length = total_frames/fps

if stage == 'prepare':
    cues = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
    caption_font = ImageFont.truetype(font_path, 94)
    srt = []
    for index, cue in enumerate(cues, 1):
        words = cue['text'].split()
        if caption_font.getlength(cue['text']) <= 2800:
            lines = [cue['text']]
        else:
            splits = []
            for left_count in range(1,len(words)):
                left = ' '.join(words[:left_count])
                right = ' '.join(words[left_count:])
                lw, rw = caption_font.getlength(left), caption_font.getlength(right)
                if max(lw,rw) > 3230:
                    continue
                tail = words[left_count-1]
                cost = abs(lw-rw)
                if tail.endswith(','):
                    cost -= 1080
                elif tail.endswith(('지만','었고','했고','사이','동안','뒤','무렵','때는','다음')):
                    cost -= 470
                elif tail.endswith(('으로','에서','같은','다른','한','두','새','없는','있는','한테')):
                    cost += 410
                if left_count < 3 or len(words)-left_count < 3:
                    cost += 600
                splits.append((cost,left,right))
            assert splits, cue
            _, left, right = min(splits)
            lines = [left,right]
        assert ' '.join(lines) == cue['text']
        cue['lines'] = lines
        stamps = []
        for sec in (cue['start'],cue['end']):
            sec, ms = divmod(round(sec*1000),1000)
            minute, sec = divmod(sec,60)
            hour, minute = divmod(minute,60)
            stamps.append(f'{hour:02d}:{minute:02d}:{sec:02d},{ms:03d}')
        srt.extend([str(index), ' --> '.join(stamps), *lines, ''])
    (exports / 'subtitles_01.srt').write_text('\n'.join(srt)+'\n', encoding='utf-8')
    (cache / 'caption_layout_01.json').write_text(json.dumps(cues,ensure_ascii=False,indent=2), encoding='utf-8')

    starts = [
        (2,4,6),(2,3,5),(2,4,5),(2,3,5),(2,4,6),(2,3,5),(2,3,6),(2,3,5),
        (2,3,5),(2,3,4),(2,3,4),(2,4,5),(2,4,5),(2,3,5),(3,4,6),(2,3,5),
        (3,4,5),(2,3,5),(2,3,5),(2,4,6),(2,3,6),(2,3,5),(2,3,5),(3,4,6),
        (2,4,6),(2,4,5),(2,3,5),(2,3),
    ]
    motion = {'s01_03','s02_03','s02_04','s03_03','s04_02','s06_01','s06_03','s07_01','s07_02',
              's08_02','s16_02','s16_03','s17_01','s17_02','s17_03','s18_02','s20_02',
              's23_01','s23_02','s24_01','s24_02','s25_01','s26_03','s27_03','s28_02'}
    if 'push_shots' in project:
        motion = set(project['push_shots'])
    selection = root / 'prompts/selected_visuals_01.json'
    selected_versions = json.loads(selection.read_text(encoding='utf-8-sig')) if selection.exists() else {}
    plan = []
    for original, actual, triggers in zip(project['scenes'],timing['scenes'],starts):
        sid = original['id']
        scene_cues = [cue for cue in cues if cue['scene']==sid]
        left, right = actual['start_frame'], actual['end_frame']
        cuts = [left]
        if 'cut_before_sentence' in original:
            for point in original['cut_before_sentence']:
                if point == 'after_narration':
                    start = math.ceil(scene_cues[-1]['end']*fps)
                else:
                    start = round(scene_cues[point-1]['start']*fps)
                    assert start/fps >= scene_cues[point-2]['end'], (sid, point)
                assert cuts[-1] < start < right, (sid, point)
                cuts.append(start)
        else:
            for j, number in enumerate(triggers):
                start = round(scene_cues[number-1]['start']*fps)
                cuts.append(min(right-(len(triggers)-j)*75, max(cuts[-1]+75,start)))
        cuts.append(right)
        assert len(cuts)-1 == len(original['pictures'])
        for index,(lo,hi) in enumerate(zip(cuts,cuts[1:]),1):
            sid_name = f's{sid:02d}_{index:02d}'
            action = 'push' if sid_name in motion else 'static'
            if sid_name == 's28_03':
                action = 'fade'
            version = selected_versions.get(sid_name, '01')
            image = f'images/{sid_name}_{version}.png'
            if version != '01':
                assert (root / image).is_file(), image
            plan.append({'id': sid_name, 'scene': sid, 'number': index, 'start_frame':lo,
                         'frames': hi-lo, 'motion':action, 'image': image,
                         'clip': f'clips/{sid_name}_{version}.mp4'})
    plan.append({'id':'ending','scene':0,'number':1,'start_frame':body_frames,
                 'frames':project['ending_seconds']*fps,'motion':'ending',
                 'image':'references/ending_card_01.png','clip':'clips/ending_01.mp4'})
    assert sum(clip['frames'] for clip in plan)==total_frames
    for clip, after in zip(plan, plan[1:]):
        assert clip['start_frame']+clip['frames']==after['start_frame']

    ass_header = [
        '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}',
        'WrapStyle: 2', 'ScaledBorderAndShadow: yes', 'YCbCr Matrix: TV.709', '',
        '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
        'Style: Subtitle,Malgun Gothic,94,&H00FFFFFF,&H00FFFFFF,&H00090909,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,205,205,132,1',
        '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ]
    subs = cache / 'clip_ass'
    subs.mkdir(exist_ok=True)
    for shot in plan:
        if shot['id']=='ending':
            continue
        lo, hi = shot['start_frame']/fps,(shot['start_frame']+shot['frames'])/fps
        events = []
        for cue in cues:
            lower,upper = max(lo,cue['start']),min(hi,cue['end'])
            if lower>=upper:
                continue
            entries = []
            for value in (lower-lo,upper-lo):
                seconds, cents = divmod(round(value*100),100)
                minutes, seconds = divmod(seconds,60)
                hr, minutes = divmod(minutes,60)
                entries.append(f'{hr}:{minutes:02d}:{seconds:02d}.{cents:02d}')
            caption = '\\N'.join(cue['lines'])
            events.append(f'Dialogue: 0,{entries[0]},{entries[1]},Subtitle,,0,0,0,,{caption}')
        (subs / f"{shot['id']}.ass").write_text('\n'.join(ass_header+events)+'\n', encoding='utf-8')
    staged = timeline.with_suffix('.tmp')
    staged.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    staged.replace(timeline)
    print(f'FIELD FILES {episode}화 음성과 컷과 자막을 맞추는 단계 :: ', len(plan)-1,len(cues),round(length,3),flush=True)

if stage == 'sound':
    sr = 48000
    frames = total_frames*sr//fps
    body = body_frames/fps
    score = np.zeros((frames,2),dtype=np.float32)
    chords = [(38,45,53),(34,41,50),(41,48,56),(36,43,51),(43,50,57),(39,46,55)]
    for section,tick in enumerate(np.arange(-3,length-1,8.7)):
        first=max(0,round(tick*sr))
        stop=min(frames,round((tick+12.5)*sr))
        t=np.arange(first,stop,dtype=np.float32)/sr-tick
        chord=chords[section%len(chords)] if tick<body else chords[0]
        envelope=np.sin(np.pi*np.clip(t/12.5,0,1))**1.5 * (.76 + .12*np.cos(tick*.027))
        for channel in range(2):
            signal=np.zeros_like(t)
            for j,note in enumerate(chord):
                f=440*2**((note-69)/12)
                phase=2*np.pi*(f+(channel-.5)*(j+1)*.13)*t
                phase+=.135*np.sin(2*np.pi*(3.7+j*.31)*t+j)
                signal+=(np.sin(phase)+.18*np.sin(phase*2+j))*[.029,.009,.005][j]
            score[first:stop,channel]+=signal*envelope
    for fraction in (.035,.106,.22,.359,.434,.47,.58,.72,.79,.913,.959):
        begin=round(body*fraction*sr)
        t=np.arange(sr*2,dtype=np.float32)/sr
        hit=.027*np.sin(2*np.pi*(53*t-9*t*t))*np.exp(-5.3*t)*np.minimum(1,t*60)
        score[begin:begin+len(hit),0]+=hit
        score[begin:begin+len(hit),1]+=hit*.88
    if project.get('ending_subtitle') == '기록 종료.':
        scene_starts = {scene['scene']: scene['start_frame']/fps for scene in timing['scenes']}
        rng = np.random.default_rng(1890610)
        ambient_cues = [(1, .7, 4.0, 'wind', .020), (4, 2.0, 1.7, 'steps', .025),
                        (11, 1.1, 2.3, 'rock', .027), (12, 3.5, 3.0, 'water', .022),
                        (13, .8, 2.0, 'metal', .021),
                        (28, .0, length-scene_starts[28], 'train', .028)]
        for scene, offset, seconds, kind, strength in ambient_cues:
            begin = round((scene_starts[scene]+offset)*sr)
            stop = min(frames, begin+round(seconds*sr))
            t = np.arange(stop-begin, dtype=np.float32)/sr
            sample_times = np.arange(0, seconds+.14, .04 if kind in ('wind','train') else .012)
            air = np.interp(t, sample_times, rng.normal(0, .53, len(sample_times))).astype(np.float32)
            if kind == 'train':
                rhythm = .64 + .36*np.sin(2*np.pi*5.2*t)**4
                signal = rhythm*(.52*np.sin(2*np.pi*49.2*t)+.25*np.sin(2*np.pi*73.5*t)+.23*air)
                envelope = np.minimum(1, t*1.35)
            elif kind == 'metal':
                signal = (.62*np.sin(2*np.pi*218*t)+.38*np.sin(2*np.pi*341*t))*np.exp(-4.5*t)
                envelope = np.minimum(1,t*55)
            elif kind in ('rock','steps'):
                taps = np.maximum(0,np.sin(2*np.pi*(2.4 if kind=='steps' else 3.1)*t))**6
                signal = taps*(.65*air+.35*np.sin(2*np.pi*46*t))*np.exp(-t*.8)
                envelope = np.sin(np.pi*np.minimum(1,t/seconds))
            else:
                signal = air*(.66+.34*np.sin(2*np.pi*2.1*t))
                envelope = np.sin(np.pi*np.minimum(1,t/seconds))**1.3
            score[begin:stop,0]+=signal*envelope*strength
            score[begin:stop,1]+=signal*envelope*strength*.87
    with wave.open(str(root/'audio/narration_01.wav'),'rb') as narration:
        assert narration.getnframes()==frames and narration.getnchannels()==1
        voice=np.frombuffer(narration.readframes(frames),dtype='<i2').astype(np.float32)/32768
    power=np.sqrt(np.mean(voice[:len(voice)//480*480].reshape(-1,480)**2,axis=1))
    smooth=np.convolve(np.clip(power*18,0,1),np.ones(45)/45,'same')
    for begin in range(0,frames,sr*30):
        end=min(frames,begin+sr*30)
        samples=np.arange(begin,end,dtype=np.float64)
        duck=np.interp(samples/480,np.arange(len(smooth)),smooth).astype(np.float32)
        out=np.clip((frames-samples)/(sr*2),0,1).astype(np.float32)
        score[begin:end]*=((1-.68*duck)*out)[:,None]
    mix=score+voice[:,None]
    mix*=min(1,.91/float(np.max(np.abs(mix))))
    with wave.open(str(root/'audio/mix_01.wav'),'wb') as track:
        track.setnchannels(2)
        track.setsampwidth(2)
        track.setframerate(sr)
        track.writeframes((mix*32767).astype('<i2').tobytes())
    subprocess.run([ff,'-v','error','-nostdin','-y','-i',str(root/'audio/mix_01.wav'),
                    '-c:a','libmp3lame','-b:a','192k',str(exports/'audio_mix_01.mp3')], check=True)
    print(f'FIELD FILES {episode}화 저음 음악과 나레이션을 섞는 단계 :: ', round(length,3),flush=True)

if stage in ('clips','mux','verify','publish'):
    plan=json.loads(timeline.read_text(encoding='utf-8'))

if stage=='clips':
    selected=set(sys.argv[2:]) or {shot['id'] for shot in plan}
    pending=[shot for shot in plan if shot['id'] in selected and (root/shot['image']).is_file()
             and not (root/shot['clip']).is_file()]

    def render(shot):
        source=root/shot['image']
        destination=root/shot['clip']
        temp=destination.with_suffix('.tmp.mp4')
        with Image.open(source) as image:
            assert abs(image.width/image.height-W/H)<.012, (shot['id'],image.size)
        frames=shot['frames']
        action=shot['motion']
        normalize=f'scale={W}:{H}:force_original_aspect_ratio=increase:out_color_matrix=bt709:flags=lanczos,crop={W}:{H}'
        if action=='push':
            ease=f'(1-cos(PI*on/{frames-1}))/2'
            effects=('scale=4608:2592:force_original_aspect_ratio=increase:out_color_matrix=bt709:flags=lanczos,'
                     'crop=4608:2592'
                     f",zoompan=z='1.003+.025*{ease}':x='iw/2*(1-1/zoom)':y='ih*.47*(1-1/zoom)'"
                     f':d={frames}:s={W}x{H}:fps={fps}')
        else:
            effects=normalize+f',tpad=stop_mode=clone:stop={frames-1}'
        if action=='ending':
            effects+=f',fade=t=in:s=0:n={2*fps},fade=t=out:s={frames-2*fps}:n={2*fps-1}'
        else:
            if action=='fade':
                effects+=f',fade=t=out:s={frames-24}:n=23'
            effects+=f",ass=.production/clip_ass/{shot['id']}.ass"
        filters=effects+',setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
        cmd=[ff,'-nostdin','-y','-v','error','-filter_threads','1','-threads','2','-framerate',str(fps),'-i',str(source),
             '-vf',filters,'-frames:v',str(frames),'-an']
        end_opts=['-profile:v','high','-level:v','5.1','-bf','0','-g','150','-video_track_timescale','15360',
                  '-pix_fmt','yuv420p',str(temp)]
        gpu=['-c:v','h264_nvenc','-preset','p2','-tune','hq','-rc','vbr','-cq','19','-b:v','0','-rc-lookahead','0']
        result=subprocess.run(cmd+gpu+end_opts,cwd=root,capture_output=True)
        if result.returncode:
            software=['-c:v','libx264','-preset','veryfast','-crf','19','-threads','4']
            subprocess.run(cmd+software+end_opts,cwd=root,check=True)
        temp.replace(destination)
        print(f'FIELD FILES {episode}화 4K 컷을 내보내는 단계 :: ',shot['id'],frames,flush=True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(render,pending))

if stage=='mux':
    assert all((root/shot['clip']).is_file() for shot in plan)
    concat=['ffconcat version 1.0']
    for shot in plan:
        concat.extend([f"file '../{shot['clip']}'", f"duration {shot['frames']/fps:.9f}"])
    (cache/'clips_01.ffconcat').write_text('\n'.join(concat)+'\n',encoding='utf-8')
    candidate=cache/f'ep{episode:02d}_candidate_01.mp4'
    subprocess.run([ff,'-nostdin','-v','error','-y','-f','concat','-safe','0','-i','.production/clips_01.ffconcat',
                    '-i','audio/mix_01.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k',
                    '-ar','48000','-t',f'{length:.8f}','-movflags','+faststart',str(candidate)],cwd=root,check=True)
    candidate.replace(video)
    print(f'FIELD FILES {episode}화 완성 영상과 음향을 연결하는 단계 :: ',video,video.stat().st_size,flush=True)

if stage=='verify':
    cues=json.loads((cache/'caption_layout_01.json').read_text(encoding='utf-8'))
    inspection=cache/'video_review'
    inspection.mkdir(exist_ok=True)
    sample_frames=sorted({frame for shot in plan for frame in (
        shot['start_frame'],shot['start_frame']+shot['frames']//2,shot['start_frame']+shot['frames']-1)}
        | {min(total_frames-1,round((cue['start']+cue['end'])*fps*.5)) for cue in cues})
    pick='+'.join(f'eq(n,{n})' for n in sample_frames)
    review=cache/'decode_01.log'
    with review.open('w',encoding='utf-8') as log:
        subprocess.run([ff,'-nostdin','-hide_banner','-nostats','-y','-xerror','-err_detect','explode',
                        '-threads','6','-i',str(video),'-filter_complex_threads','3',
                        '-filter_complex',f"[0:v]split[all][frames];[frames]select='{pick}',scale=960:540[shots]",
                        '-map','[all]','-map','0:a:0','-f','null','-',
                        '-map','[shots]','-fps_mode','vfr','-q:v','3',str(inspection/'%04d.jpg')],
                        stdout=log,stderr=log,check=True)
    report=review.read_text(encoding='utf-8')
    count=int(re.findall(r'frame=\s*(\d+)',report)[-1])
    assert count==total_frames and len(list(inspection.glob('*.jpg')))==len(sample_frames)
    assert re.search(r'Stream.*Video: h264.*3840x2160.*30 fps',report) and 'Audio: aac' in report
    assert plan[-1]['frames']==15*fps and len(plan)==112 and len(cues)==timing['sentence_count']
    assert timing['voice']==project['voice'] and timing['speed_processing']==1.0
    recognition=json.loads((cache/'speech_review_01.json').read_text(encoding='utf-8'))
    assert len(recognition['scenes'])==len(project['scenes']) and recognition['longest_quiet_seconds']<2
    correctness={'episode':episode,'duration_seconds':length,'body_seconds':body_frames/fps,
                 'script_runtime_seconds':project['source_duration'],'ending_seconds':project['ending_seconds'],
                 'video_bytes':video.stat().st_size,'frames':count,'decoded_video_and_audio':True,
                 'narration_cues':len(cues),'style':'3840×2160 30FPS H.264/AAC',
                 'images':len(plan)-1,'voice':timing['voice'],'tempo_processing':timing['speed_processing'],
                 'scene_count':len(project['scenes']),'source_sha256':project['source_sha256'],
                 'sampled_frames':len(sample_frames),'caption_mode':'burned-in Korean and separate SRT',
                 'sound_review':{'direct_listening':False,'locally_transcribed_scenes':len(recognition['scenes']),
                                 'mean_asr_similarity':recognition['mean_similarity'],
                                 'longest_quiet_seconds':recognition['longest_quiet_seconds']}}
    (inspection/'selected_frames_01.json').write_text(json.dumps(sample_frames),encoding='utf-8')
    (root/'production_record_01.json').write_text(json.dumps(correctness,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'FIELD FILES {episode}화 완성 파일을 검사하는 단계 :: ',count,len(sample_frames),round(length,3),flush=True)

if stage=='publish':
    record=json.loads((root/'production_record_01.json').read_text(encoding='utf-8'))
    title=html.escape(project['title'])
    rounded=round(record['duration_seconds'])
    display=f'{rounded//60}분 {rounded%60:02d}초 · 3840×2160 · 30 FPS · H.264/AAC · 한글 자막'
    wide=project['exports']['thumbnail']
    links=[(video.name,'영상 MP4'),(wide,'가로 썸네일 PNG'),('subtitles_01.srt','동기화 자막 SRT'),
           ('narration_01.mp3','나레이션 MP3'),('audio_mix_01.mp3','음향 믹스 MP3'),
           ('../source_script_01.txt','제공 원문'),('../narration_script_01.txt','낭독·자막 원고'),
           ('../narration_delivery_01.txt','호흡을 표시한 발화 원고'),('../timeline_01.json','컷별 타임라인'),
           ('../prompts/image_prompts_01.json','이미지 생성 프롬프트'),('../production_record_01.json','제작 및 검수 기록')]
    for href,_ in links:
        assert (exports/href).is_file(), href
    nav=''.join(f'<a href="{path}">{label}</a>' for path,label in links)
    content=('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1">'
             f'<title>{title}</title><style>'
             'body{margin:0;background:#10161b;color:#eff3f6;font:16px/1.6 "Malgun Gothic",sans-serif}'
             'main{max-width:1040px;margin:auto;padding:24px}h1{line-height:1.25;margin-top:14px}'
             'video,img{width:100%;height:auto;display:block}video{background:#090b0e}'
             'nav{margin:20px 0;display:flex;gap:16px;flex-wrap:wrap}a{color:#c1d9ee}'
             'figure{max-width:500px;margin:18px 0}.meta{color:#bfccd5}'
             f'</style></head><body><main><h1>{title}</h1><p class="meta">{display}</p>'
             f'<video controls preload="metadata" playsinline src="{video.name}" poster="{wide}"></video>'
             f'<nav>{nav}</nav><figure><a href="{wide}" download><img src="{wide}" alt="EP.{episode:02d} 가로 썸네일"></a></figure>'
             '</main></body></html>')
    (exports/'00_LATEST.html').write_text(content,encoding='utf-8')
    (exports/'00_LATEST.txt').write_text(f"{project['title']}\n{display}\n{video.name}\n{wide}\n",encoding='utf-8')
    print(f'FIELD FILES {episode}화 재생 페이지를 연결하는 단계 :: ', exports/'00_LATEST.html',flush=True)
