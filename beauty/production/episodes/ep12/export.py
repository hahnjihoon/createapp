from pathlib import Path
import av
import hashlib
import json
import subprocess

base=Path(__file__).resolve().parents[4]
ep=base/'beauty/shorts/ep12'
ff=str(base/'.tools/bin/ffmpeg.exe')
export=ep/'exports'
out=export/'beauty_ep12_01.mp4'
cuts=json.loads((ep/'timeline/edit.json').read_text(encoding='utf-8'))
cues=json.loads((ep/'timeline/captions.json').read_text(encoding='utf-8'))
assert len({item['clip'] for item in cuts})==len(cuts)==17
assert [c['start'] for c in cuts]+[900]==[0]+[c['end'] for c in cuts]
assert [c[0] for c in cues]+[900]==[0]+[c[1] for c in cues]
command=[ff,'-hide_banner','-v','error','-y','-filter_complex_threads','4']
filters=[]
sources=[]
for i,c in enumerate(cuts):
    src=ep/'motion'/c['clip']
    data=json.loads(src.with_suffix('.json').read_text(encoding='utf-8'))
    assert data['fps']==30
    n=c['end']-c['start']
    start=c['trim']
    assert 30<=n<=60 and 0<=start<=data['frames']-n
    command+=['-threads','1','-i',str(src)]
    film=[f"trim=start_frame={start}:end_frame={start+n}",'setpts=PTS-STARTPTS']
    if c.get('crop'):
        film.append('crop='+c['crop'])
    film.extend(['scale=1080:1920:force_original_aspect_ratio=increase:force_divisible_by=2:flags=lanczos:in_color_matrix=bt601:out_color_matrix=bt709','crop=1080:1920','setsar=1','format=yuv420p'])
    filters.append(f"[{i}:v]"+','.join(film)+f"[c{i}]")
    sources.append(f"[c{i}]")
filters.append(''.join(sources)+f"concat=n={len(cuts)}:v=1:a=0,settb=1/30,setpts=N,unsharp=5:5:0.52:3:3:0,eq=saturation=1.05[body0]")
for j,(a,b,*text) in enumerate(cues):
    command+=['-threads','1','-framerate','30','-i',str(ep/f'work/type_{j:02}.png')]
    filters.append(f"[body{j}][{j+len(cuts)}:v]overlay=0:0:enable='between(n,{a},{b-1})'[body{j+1}]")
command+=['-i',str(ep/'audio/Petal.wav'),'-filter_complex',';'.join(filters),'-map',f'[body{len(cues)}]','-map',f'{len(cuts)+len(cues)}:a',
          '-af','volume=1.6dB,afade=t=out:st=29.90:d=0.10','-c:v','libx264','-crf','15','-preset','medium','-threads','6',
          '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-r','30','-g','60',
          '-c:a','aac','-b:a','224k','-ar','48000','-ac','2','-t','30','-movflags','+faststart','-map_metadata','-1',str(out)]
print("본편을 인코딩하는 단계 :: ",out,flush=True)
subprocess.run(command,cwd=ep,check=True)
subprocess.run([ff,'-v','error','-xerror','-i',str(out),'-map','0','-f','null','-'],check=True)
with av.open(str(out)) as clip:
    assert len(clip.streams.audio)==1 and len(clip.streams.video)==1
    v=clip.streams.video[0]
    a=clip.streams.audio[0]
    info=dict(width=v.width,height=v.height,fps=float(v.average_rate),frames=v.frames,seconds=float(v.duration*v.time_base),
              audio_seconds=float(a.duration*a.time_base),video_codec=v.codec_context.name,audio_codec=a.codec_context.name,
              file_size=out.stat().st_size,decode_complete=True)
    assert (v.width,v.height,v.average_rate,v.frames)==(1080,1920,30,900)
    assert info['seconds']==30 and abs(info['audio_seconds']-30)<0.001
    assert info['video_codec']=='h264' and info['audio_codec']=='aac'
print("최종 파일을 확인하는 단계 :: ",info,flush=True)
frames=[v for c in cuts for v in (c['start'],(c['start']+c['end'])//2,c['end']-1)]
assert len(set(frames))==51 and all(any(a<=f<b for f in frames) for a,b,*_ in cues)
for points,filters,prefix in [
    (frames,'drawbox=x=0:y=0:w=iw:h=288:color=0x377187@0.13:t=fill,drawbox=x=0:y=1248:w=iw:h=672:color=0x377187@0.13:t=fill,drawbox=x=0:y=288:w=90:h=960:color=0x377187@0.13:t=fill,drawbox=x=864:y=288:w=216:h=960:color=0x377187@0.13:t=fill,drawbox=x=90:y=288:w=774:h=960:color=0x85e3ec@0.72:t=3,scale=360:640:flags=lanczos','ui'),
    ([0,30,60,89,114,167,389,438,566,625,721,884],'scale=720:1280:flags=lanczos','detail')]:
    selection='+'.join(f'eq(n,{k})' for k in points)
    subprocess.run([ff,'-loglevel','error','-y','-i',str(out),'-an','-vf',f"select='{selection}',"+filters,'-fps_mode','vfr','-q:v','2','-start_number','0',str(ep/f'review/{prefix}_%02d.jpg')],check=True)
    assert all((ep/f'review/{prefix}_{k:02}.jpg').is_file() for k in range(len(points)))
report=dict(media=info,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),ui_frames=frames,ui_safe_area=[90,288,864,1248],captions=len(cues),
            timeline=cuts,model_reference='beauty/production/model_references/rose_ponytail_01.png',
            music='audio/Petal.wav',narration=False,dialogue=False,images='script/image_prompts.json',motion='script/motion_plan.json',
            generated_motion=[704,1248,30],source='script/episode.md',thumbnail='exports/beauty_ep12_thumbnail_01.png',uploaded=False)
(ep/'production_record.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
