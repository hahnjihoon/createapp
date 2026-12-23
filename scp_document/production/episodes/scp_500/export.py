import json
import subprocess
import sys
from pathlib import Path
import numpy as np
import av
from PIL import Image

base=Path(__file__).resolve().parents[4]
ep=base/'scp_document/shorts/scp_500'
exports=ep/'exports'
review=ep/'review'
ff=str(base/'.tools/bin/ffmpeg.exe')
video=exports/'SCP500_01.mp4'
edits=json.loads((ep/'timeline/edit.json').read_text(encoding='utf8'))
cues=json.loads((ep/'timeline/captions.json').read_text(encoding='utf8'))
cue_frames=[round((a+b)*15) for a,b,y,line in cues]
ass='ass=exports/SCP500_subtitles_01.ass'
select="select='"+'+'.join(f'eq(n\\,{i})' for i in cue_frames)+"'"
check=subprocess.Popen([ff,'-nostdin','-v','error','-f','lavfi','-i','color=c=0x707070:s=1080x1920:r=30:d=60','-vf',select+','+ass+',format=gray','-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','pipe:1'],cwd=ep,stdout=subprocess.PIPE)
bounds=[]
for frame,cue in zip(cue_frames,cues):
    mask=np.frombuffer(check.stdout.read(1080*1920),dtype='uint8').reshape(1920,1080)
    ys,xs=np.nonzero(np.abs(mask.astype(int)-int(mask[0,0]))>6)
    box=[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1]
    print("한글 자막 경계와 안전 여백을 확인하는 단계 :: ",frame,box,cue[3].replace('\n',' '),flush=True)
    bounds.append({'text':cue[3],'frame':frame,'bbox':box,'center_y':cue[2]})
    assert box[0]>=100 and box[1]>=300 and box[2]<=880 and box[3]<=1220 and box[2]-box[0]<=735
assert check.wait()==0
(review/'caption_bounds.json').write_text(json.dumps(bounds,ensure_ascii=False,indent=2),encoding='utf8')
if '--captions' in sys.argv:
    sys.exit()
frames=0
concat=''
for row in edits:
    shot=row['shot']
    with av.open(str(ep/'work'/f'cut_{shot}.mp4')) as src:
        s=src.streams.video[0]
        assert (row['end']-row['start'])==s.frames and s.average_rate==30 and row['start']==frames
        frames+=s.frames
        concat+=f"file 'cut_{shot}.mp4'\n"
assert frames==1800
(ep/'work/sequence.txt').write_text(concat,encoding='utf8')
title=(exports/'upload_text_01.txt').read_text(encoding='utf8').splitlines()[0]
params=['-map','0:v:0','-vf',"setpts=N/(30*TB),noise=c0s=3:c0f=t+u:enable='lt(t,54.5)',"+ass,'-c:v','libx264','-preset','medium','-threads','10','-profile:v','high','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-g','90','-keyint_min','15','-b:v','6200k','-maxrate','15000k','-bufsize','25000k','-r','30','-fps_mode','cfr','-passlogfile','work/scp500_pass']
if '--review' not in sys.argv:
    for n in (1,2):
        print("가변 비트레이트로 영상을 인코딩하는 단계 :: ",n,flush=True)
        cmd=[ff,'-hide_banner','-nostdin','-y','-f','concat','-safe','0','-i','work/sequence.txt']
        if n==2:
            cmd+=['-i','audio/master.wav']
        cmd+=params+['-pass',str(n)]
        if n==1:
            cmd+=['-an','-f','null','NUL']
        else:
            cmd+=['-map','1:a:0','-c:a','aac','-ar','48000','-ac','2','-b:a','124480','-movflags','+faststart','-metadata','title='+title,'-metadata','comment=Adapted from SCP-500 by snorlison, https://scp-wiki.wikidot.com/scp-500 and SCP-409 by Dr Gears, https://scp-wiki.wikidot.com/scp-409 | SCP logo by Far2 and Aelanna | CC BY-SA 3.0 https://creativecommons.org/licenses/by-sa/3.0/',str(video)]
        with (ep/'work'/f'pass_{n}.log').open('wb') as log:
            subprocess.run(cmd,cwd=ep,stdout=log,stderr=log,check=True)
print("전체 영상과 오디오를 끝까지 디코딩하는 단계 :: ",video.name,flush=True)
subprocess.run([ff,'-nostdin','-xerror','-v','error','-i',str(video),'-map','0:v','-map','0:a','-f','null','NUL'],check=True)
targets={}
for row in edits:
    for which,index in [('start',row['start']),('mid',(row['end']+row['start'])//2),('end',row['end']-1)]:
        targets.setdefault(index,[]).append('cut_'+row['shot']+'_'+which)
for n in [0,30,60,89]:
    targets.setdefault(n,[]).append(f'hook_{n:02}')
for j,n in enumerate(cue_frames,1):
    targets.setdefault(n,[]).append(f'sub_{j:02}')
for n in [735,781,822,900,1025,1150,1270,1636,1663]:
    targets.setdefault(n,[]).append(f'detail_{n}')
with av.open(str(video)) as media:
    v=media.streams.video[0]
    a=media.streams.audio[0]
    assert abs(a.bit_rate-128000)<2500
    facts={'video_codec':v.codec_context.name,'audio_codec':a.codec_context.name,'size':video.stat().st_size,'video_bitrate':v.bit_rate,'audio_bitrate':a.bit_rate,'width':v.width,'height':v.height,'fps':float(v.average_rate),'frames':v.frames,'audio_seconds':float(a.duration*a.time_base),'seconds':float(v.duration*v.time_base),'audio_rate':a.rate,'format':v.codec_context.pix_fmt,'decode_complete':True,'captions':bounds,'frames_for_review':targets}
    assert v.frames==1800 and v.width==1080 and v.height==1920 and v.average_rate==30 and v.codec_context.name=='h264' and a.codec_context.name=='aac' and abs(facts['audio_seconds']-60)<.025 and facts['seconds']==60
    v.thread_type='AUTO'
    v.thread_count=6
    actual=0
    for n,frame in enumerate(media.decode(video=0)):
        actual+=1
        if n not in targets:
            continue
        im=frame.to_image()
        for label in targets[n]:
            if label.startswith('sub_'):
                left,top,right,bottom=bounds[int(label[-2:])-1]['bbox']
                roi=im.crop((60,top-30,930,bottom+30))
                roi.save(review/(label+'.png'))
                assert np.asarray(roi).max()>229
            else:
                im.save(review/(label+'.jpg'),quality=94,subsampling=0)
                im.resize((324,576),Image.Resampling.LANCZOS).save(review/(label+'_small.jpg'),quality=92)
    assert actual==1800
print("최종 영상 규격을 확인하는 단계 :: ",{k:v for k,v in facts.items() if k not in ['captions','frames_for_review']},flush=True)
(review/'output.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2),encoding='utf8')
assert 45000000<=facts['size']<=50000000
