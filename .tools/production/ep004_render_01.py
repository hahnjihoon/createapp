import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps

root=Path(__file__).resolve().parents[2]/"scp_document/scp_004"
project=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
assets=json.loads((root/"assets_01.json").read_text(encoding="utf-8"))
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
width,height,fps=1080,1920,30
work_w,work_h=720,1280
small=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",16)
medium=ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf",24)
large=ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf",32)
for name,asset in assets.items():
    path=root/asset["path"]
    if not path.exists():
        continue
    if asset["type"]=="atlas":
        folder=root/".production"/("frames_"+name+"_01")
        folder.mkdir(exist_ok=True)
        image=Image.open(path).convert("RGB")
        asset["frames"]=[]
        for idx in range(4):
            col=idx%asset["columns"]
            row=idx//asset["columns"]
            box=(round(image.width*col/asset["columns"]),round(image.height*row/asset["rows"]),round(image.width*(col+1)/asset["columns"]),round(image.height*(row+1)/asset["rows"]))
            frame_path=folder/("pose_"+str(idx).zfill(2)+"_01.png")
            if not frame_path.exists():
                frame=ImageOps.fit(image.crop(box),(540,960),method=Image.Resampling.LANCZOS)
                frame.save(frame_path)
            asset["frames"].append(frame_path)
for shot in project["shots"]:
    asset=assets.get(shot["name"])
    if not asset or not (root/asset["path"]).exists():
        continue
    if asset["type"]=="atlas" and not asset.get("frames"):
        continue
    if shot["motion"]=="montage" and (not assets["phone_answer"].get("frames") or not assets["boy_disappears"].get("frames")):
        continue
    number=str(shot["id"]).zfill(2)
    clip=root/shot["clip"]
    frames=shot["frames"]
    duration=frames/fps
    source_frames=asset.get("frames")
    if shot["id"]==33 and source_frames:
        source_frames=[source_frames[j] for j in [0,0,1,2]]
    elif shot["id"]==34 and source_frames:
        source_frames=[source_frames[j] for j in [2,3,3,3]]
    elif shot["id"]==37 and source_frames:
        source_frames=[source_frames[3]]*4
    source_path=source_frames[0] if source_frames else root/asset["path"]
    still=ImageOps.fit(Image.open(source_path).convert("RGB"),(work_w,work_h),method=Image.Resampling.LANCZOS)
    if shot["motion"]=="montage":
        montage_paths=[assets["boy_disappears"]["frames"][0],assets["phone_answer"]["frames"][3],root/assets["future_city"]["path"]]
        montage=[ImageOps.fit(Image.open(p).convert("RGB"),(work_w,work_h),method=Image.Resampling.LANCZOS) for p in montage_paths]
        still=montage[0]
    if not (root/shot["image"]).exists():
        still.resize((1080,1920),Image.Resampling.LANCZOS).save(root/shot["image"])
    if not clip.exists():
        print("동작 장면 합성하는 단계 :: ",number,shot["name"],round(duration,3),flush=True)
        motion=shot["motion"]
        video_reader=None
        if source_frames and len(set(map(str,source_frames)))>1:
            motion_path=root/".production"/("motion_"+number+"_01.mp4")
            if shot["id"]==7 and (root/".production/boys_motion_preview_01.mp4").exists() and not motion_path.exists():
                shutil.copy2(root/".production/boys_motion_preview_01.mp4",motion_path)
            if not motion_path.exists():
                folder=root/".production"/("motion_source_"+number+"_01")
                folder.mkdir(exist_ok=True)
                for i,j in enumerate([0,0,1,2,3,3,3]):
                    shutil.copy2(source_frames[j],folder/("frame_"+str(i).zfill(2)+".png"))
                interval=duration/3
                graph="minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none,trim=start="+str(interval)+":duration="+str(duration)+",setpts=PTS-STARTPTS"
                subprocess.run([ffmpeg,"-y","-v","error","-framerate",str(3/duration),"-i",str(folder/"frame_%02d.png"),"-vf",graph,"-frames:v",str(frames),"-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-threads","4",str(motion_path)],check=True)
            video_reader=imageio_ffmpeg.read_frames(str(motion_path),pix_fmt="rgb24")
            meta=next(video_reader)
            source_size=tuple(meta["size"])
        rng=np.random.default_rng(4000+shot["id"])
        particles=rng.random((220,6))
        pipe=subprocess.Popen([ffmpeg,"-y","-v","error","-f","rawvideo","-pixel_format","rgb24","-video_size",str(work_w)+"x"+str(work_h),"-framerate","30","-i","pipe:0","-vf","scale=1080:1920:flags=lanczos,setsar=1","-frames:v",str(frames),"-an","-c:v","libx264","-preset","veryfast","-crf","19","-profile:v","high","-level:v","4.1","-pix_fmt","yuv420p","-g","60","-threads","4","-movflags","+faststart",str(clip)],stdin=subprocess.PIPE)
        last_frame=still
        scene=next(s for s in project["scenes"] if s["id"]==shot["scene"])
        for frame_id in range(frames):
            t=frame_id/fps
            progress=frame_id/max(1,frames-1)
            absolute=shot["start"]+t
            canvas=still.copy()
            if video_reader is not None:
                try:
                    raw=next(video_reader)
                    canvas=Image.frombytes("RGB",source_size,raw).resize((work_w,work_h),Image.Resampling.LANCZOS)
                    last_frame=canvas
                except StopIteration:
                    canvas=last_frame.copy()
            elif motion=="montage":
                canvas=montage[min(2,int(progress*3))].copy()
            elif motion in ["collapse","float","water","distort","creature","vision","sky_reveal","city_lights","landscape","headlights","void","appear"]:
                mesh=[]
                for gy in range(12):
                    y0=round(work_h*gy/12);y1=round(work_h*(gy+1)/12)
                    for gx in range(8):
                        x0=round(work_w*gx/8);x1=round(work_w*(gx+1)/8)
                        coords=[]
                        for xx,yy in [(x0,y0),(x0,y1),(x1,y1),(x1,y0)]:
                            nx=xx/work_w;ny=yy/work_h
                            dx=0.;dy=0.
                            if motion=="collapse":
                                mask=math.exp(-((nx-.5)**2/.18+(ny-.34)**2/.16))
                                dx=5*math.sin(t*7+ny*13)*mask
                                dy=14*progress*progress*mask+2*math.sin(t*9)
                            elif motion=="float":
                                mask=math.exp(-((nx-.5)**2/.22+(ny-.38)**2/.045))
                                dy=10*math.sin(t*1.2+nx*5)*mask
                                dx=2*math.sin(t+ny*3)
                            elif motion=="water":
                                mask=math.exp(-((nx-.62)**2/.14+(ny-.42)**2/.19))
                                dx=11*math.sin(ny*35-t*3.5)*mask
                                dy=5*math.cos(nx*19+t*3)*mask
                            elif motion=="distort":
                                dx=20*math.sin(ny*10-t*1.4)*math.sin(math.pi*nx)
                                dy=12*math.sin(nx*13+t*1.5)*math.sin(math.pi*ny)
                            elif motion in ["creature","sky_reveal"]:
                                dx=4*math.sin(t*.9+ny*7)*math.sin(math.pi*nx)
                                dy=4*math.cos(t*.7+nx*6)*math.sin(math.pi*ny)
                            elif motion=="vision":
                                mask=math.exp(-((nx-.5)**2/.12+(ny-.4)**2/.07))
                                dx=3*math.sin(t*12+ny*25)*mask
                                dy=2*math.cos(t*9+nx*25)*mask
                            else:
                                dx=.8*math.sin(t*.9+ny*5)
                                dy=.6*math.cos(t*.6+nx*5)
                            coords.extend([max(0,min(work_w,xx+dx)),max(0,min(work_h,yy+dy))])
                        mesh.append(((x0,y0,x1,y1),tuple(coords)))
                canvas=canvas.transform((work_w,work_h),Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
            if motion=="sky_reveal":
                zoom=1.10
                view=canvas.resize((round(work_w*zoom),round(work_h*zoom)),Image.Resampling.LANCZOS)
                left=round((view.width-work_w)*.44)
                top=round((view.height-work_h)*(1-progress))
                canvas=view.crop((left,top,left+work_w,top+work_h))
            if motion=="blackout":
                flicker=max(.018,.18*(1-progress)**4)+.006*math.sin(t*9)
                canvas=ImageEnhance.Brightness(canvas).enhance(flicker)
            if motion=="knocks":
                impulse=sum(math.exp(-((absolute-x)/.06)**2) for x in [162.05,162.65,163.25])
                shift=round(3*impulse*math.sin(t*60))
                if shift:
                    enlarged=canvas.resize((work_w+10,work_h+10),Image.Resampling.BICUBIC)
                    canvas=enlarged.crop((5+shift,5,5+shift+work_w,5+work_h))
            overlay=Image.new("RGBA",(work_w,work_h),(0,0,0,0))
            draw=ImageDraw.Draw(overlay)
            if motion in ["collapse","snow","float","headlights","convoy","frames","landscape","door","knocks"]:
                for j,p in enumerate(particles):
                    if motion=="snow":
                        x=(p[0]*work_w+t*(90+p[2]*100))%work_w
                        y=(p[1]*work_h+t*(140+p[3]*180))%work_h
                        r=1+p[4]*1.5
                        draw.line((x,y,x+5,y+3),fill=(221,231,235,int(35+p[5]*110)),width=max(1,round(r)))
                    else:
                        x=(p[0]*work_w+t*(2+p[2]*12))%work_w
                        y=(p[1]*work_h-t*(3+p[3]*14))%work_h
                        if motion=="collapse":y=(p[1]*work_h+t*(18+p[3]*50))%work_h
                        draw.ellipse((x,y,x+1,y+1),fill=(201,191,164,int(10+p[5]*25)))
            if motion in ["creature","sky_reveal","void","headlights","collapse"]:
                fog=Image.new("RGBA",(180,320),(0,0,0,0));fd=ImageDraw.Draw(fog)
                for j,p in enumerate(particles[:18]):
                    x=(p[0]*230+t*(2+p[2]*5))%230-25
                    y=90+p[1]*120+math.sin(t*.5+j)*4
                    col=(80,108,86,12) if motion in ["creature","sky_reveal","void"] else (146,151,142,13)
                    fd.ellipse((x-32,y-8,x+32,y+8),fill=col)
                overlay.alpha_composite(fog.filter(ImageFilter.GaussianBlur(6)).resize((work_w,work_h),Image.Resampling.BILINEAR))
                draw=ImageDraw.Draw(overlay)
            if motion=="headlights":
                for x in [.37,.57]:
                    origin=(work_w*x,work_h*.49)
                    swing=math.sin(t*.9)*work_w*.16
                    draw.polygon([origin,(work_w*.1+swing,work_h*.85),(work_w*.55+swing,work_h*.85)],fill=(244,230,171,14))
            if motion in ["orbits","vision"]:
                for j,p in enumerate(particles[:100]):
                    ang=p[0]*math.tau+t*(.14+p[4]*.25)*(1 if j%2 else -1)
                    radius=25+p[1]*work_w*.48
                    x=work_w*.46+math.cos(ang)*radius
                    y=work_h*.41+math.sin(ang)*radius*.6
                    draw.ellipse((x,y,x+1+p[2]*2,y+1+p[2]*2),fill=(177,211,218,int(55+p[3]*150)))
            if motion=="clock":
                center=(work_w*.445,work_h*.401)
                direction=1 if progress<.48 else -1
                angle=(t*5 if direction==1 else duration*.48*5-(t-duration*.48)*7)-math.pi/2
                for scale,ang,color,stroke in [(.22,angle,(225,218,180,245),3),(.16,angle/12,(42,42,34,255),8),(.24,angle*3,(158,44,31,245),2)]:
                    end=(center[0]+math.cos(ang)*work_w*scale,center[1]+math.sin(ang)*work_w*scale)
                    draw.line((center,end),fill=color,width=stroke)
                draw.ellipse((center[0]-7,center[1]-7,center[0]+7,center[1]+7),fill=(52,52,44,255))
            reveal=4.8 if scene["id"]==1 else 2.8
            if absolute>=scene["start"]+reveal:
                label="창작 미래 재연" if scene["id"] in [1,7,8] else "창작 차원 재연" if scene["id"]==3 else "목격 증언 · 재구성" if scene["id"]==4 else "사건 기록 · 재구성"
                draw.text((87,225),label,font=medium,fill=(219,229,226,220),stroke_width=1,stroke_fill=(0,0,0,225))
            if shot["id"]==6:
                draw.text((work_w*.45,work_h*.59),"1949.07",font=large,anchor="mm",fill=(235,231,204,245),stroke_width=2,stroke_fill=(0,0,0,230))
            if shot["id"]==22:
                year=[1949,1970,1990,2020][min(3,int(progress*4))]
                draw.text((work_w*.45,work_h*.59),str(year),font=large,anchor="mm",fill=(235,231,204,245),stroke_width=2,stroke_fill=(0,0,0,230))
            if shot["id"]==25:
                draw.text((work_w*.45,work_h*.55),"1949년 기록 / 최신 검사",font=medium,anchor="mm",fill=(232,229,212,235),stroke_width=2,stroke_fill=(0,0,0,225))
            if motion=="simulation":
                for j,(x,y) in enumerate([(.35,.35),(.48,.43),(.57,.36),(.42,.5)]):
                    radius=7+(t*25+j*17)%55
                    alpha=round(120*(1-radius/65))
                    draw.ellipse((work_w*x-radius,work_h*y-radius,work_w*x+radius,work_h*y+radius),outline=(219,102,70,alpha),width=2)
                draw.text((work_w*.45,work_h*.59),"가상 문명 붕괴 시뮬레이션",font=medium,anchor="mm",fill=(225,215,193,230),stroke_width=2,stroke_fill=(0,0,0,230))
            if motion=="transmission":
                draw.rounded_rectangle((85,660,565,785),radius=5,fill=(2,10,13,205),outline=(114,161,154,110))
                draw.text((325,690),"창작 통신 기록 / 신원 미확인",font=medium,anchor="mm",fill=(208,223,211,245))
                draw.text((325,741),"2049.07.02",font=large,anchor="mm",fill=(237,226,180,250))
                points=[(90+x,815+math.sin(x*.11-t*18)*math.sin(x*.031+t*4)*13) for x in range(470)]
                draw.line(points,fill=(125,195,158,180),width=2)
            canvas=Image.alpha_composite(canvas.convert("RGBA"),overlay).convert("RGB")
            if shot["id"]==5 and progress>.88:
                canvas=Image.blend(canvas,Image.new("RGB",canvas.size,"white"),min(.92,(progress-.88)/.12*.92))
            pipe.stdin.write(canvas.tobytes())
        pipe.stdin.close()
        if pipe.wait()!=0:raise RuntimeError("장면 합성 실패: "+number)
        if video_reader is not None:video_reader.close()
    gif=root/shot["gif"]
    if not gif.exists():
        print("장면 움짤 저장하는 단계 :: ",number,flush=True)
        subprocess.run([ffmpeg,"-y","-v","error","-i",str(clip),"-filter_complex","fps=10,scale=270:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4","-loop","0",str(gif)],check=True)

if "--final" not in sys.argv:
    sys.exit(0)
missing = [s["clip"] for s in project["shots"] if not (root / s["clip"]).exists()]
if missing:
    raise RuntimeError("완료되지 않은 장면: " + ", ".join(missing))

captions = json.loads((root / project.get("active_captions", ".production/captions_01.json")).read_text(encoding="utf-8"))
subtitle_font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 44)
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narration,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Chapter,Malgun Gothic,34,&H00D3DECF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,7,125,215,330,1
Style: Title,Malgun Gothic,38,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,8,110,210,323,1
Style: End,Malgun Gothic,36,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,1,0,5,110,210,0,1
Style: Credit,Malgun Gothic,22,&H00B9B9B9,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,110,210,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 2,0:00:00.40,0:00:04.60,Title,,0,0,0,,{\\fad(400,600)}SCP 기밀 다큐멘터리 EP.02.5\\N{\\fs42}SCP-004 · 12개의 녹슨 열쇠와 문
"""
events = []
srt = []
caption_number = 1
for caption in captions:
    rows = []
    row = ""
    for word in caption["text"].split():
        candidate = (row + " " + word).strip()
        if row and subtitle_font.getlength(candidate) > 735:
            rows.append(row)
            row = word
        else:
            row = candidate
    if row:
        rows.append(row)
    parts = [rows[i:i + 2] for i in range(0, len(rows), 2)]
    weights = [len("".join(part)) for part in parts]
    cursor = caption["start"]
    for part, weight in zip(parts, weights):
        end = cursor + (caption["end"] - caption["start"]) * weight / sum(weights)
        events.append((cursor, end, "Narration", "{\\an5\\pos(490,1440)}" + "\\N".join(part)))
        stamps = []
        for seconds in [cursor, end]:
            value = round(seconds * 1000)
            h, value = divmod(value, 3600000)
            m, value = divmod(value, 60000)
            sec, ms = divmod(value, 1000)
            stamps.append(f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}")
        srt.append(str(caption_number) + "\n" + stamps[0] + " --> " + stamps[1] + "\n" + "\n".join(part) + "\n")
        caption_number += 1
        cursor = end
for scene in project["scenes"][1:]:
    events.append((scene["start"] + 0.15, scene["start"] + 2.5, "Chapter", "{\\fad(200,450)}" + str(scene["id"]).zfill(2) + "  " + scene["title"]))
duration = project["duration_seconds"]
events.append((duration - 2.4, duration, "End", "{\\pos(490,790)\\fs58\\fad(200,0)}SCP-004"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,875)\\fs31\\fad(200,0)}OBJECT CLASS: EUCLID"))
events.append((duration - 2.4, duration, "Credit", "{\\pos(490,960)\\fs26}문 너머의 시간은\\N누구를 기다리는가."))
events.append((duration - 2.4, duration, "End", "{\\pos(490,1060)\\fs28\\fad(200,0)}SECURE. CONTAIN. PROTECT."))
events.append((duration - 2.4, duration, "End", "{\\pos(490,1102)\\fs24\\fad(200,0)}확보. 격리. 보호."))
events.append((duration - 2.4, duration, "Credit", "{\\pos(490,1150)}SCP-004 · deusprogrammer / SCP Wiki\\NCC BY-SA 3.0 · 창작 재연"))
for start, end, style, text in events:
    stamps = []
    for seconds in [start, end]:
        value = round(seconds * 100)
        h, value = divmod(value, 360000)
        m, value = divmod(value, 6000)
        sec, cs = divmod(value, 100)
        stamps.append(f"{h}:{m:02d}:{sec:02d}.{cs:02d}")
    ass += "Dialogue: 1," + stamps[0] + "," + stamps[1] + "," + style + ",,0,0,0,," + text + "\n"
(root / ".production/captions_01.ass").write_text(ass, encoding="utf-8")
(root / "exports/subtitles_01.srt").write_text("\n".join(srt), encoding="utf-8")

mix_path = root / "audio/mix_01.wav"

concat = root / ".production/concat_01.txt"
concat.write_text("\n".join("file '" + (root / s["clip"]).as_posix() + "'\nduration " + str(s["frames"] / fps) for s in project["shots"]), encoding="utf-8")
sequence = root / ".production/sequence_01.mp4"
subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-an", "-c", "copy", str(sequence)], check=True)
final_path=root/project["deliverables"]["final"]
graph="[0:v]fade=t=in:st=0:d=0.5,fade=t=out:st="+str(duration-3.2)+":d=0.7,ass=.production/captions_01.ass[base];[1:v]scale=150:150[logo];[base][logo]overlay=x=415:y=550:enable='gte(t,"+str(duration-2.5)+")'[v]"
target_bytes=project["encoding"]["target_size_bytes"]
audio_bps=project["encoding"]["audio_bitrate_kbps"]*1000
video_kbps=int((target_bytes*.995*8/duration-audio_bps)/1000)
passlog=root/".production/encode_pass_01"
inputs=[ffmpeg,"-y","-v","error","-i",str(sequence),"-loop","1","-i",str(root/"references/scp_logo_01.png"),"-i",str(mix_path)]
video_options=["-filter_complex_threads","1","-filter_complex",graph,"-map","[v]","-t",str(duration),"-r","30","-fps_mode","cfr","-c:v","libx264","-preset","fast","-profile:v","high","-level:v","4.1","-pix_fmt","yuv420p","-g","60","-threads","4","-b:v",str(video_kbps)+"k","-maxrate",str(round(video_kbps*1.8))+"k","-bufsize",str(video_kbps*3)+"k","-passlogfile",str(passlog)]
print("50MB 2패스 영상 분석하는 단계 :: ",video_kbps,"kbps",flush=True)
subprocess.run(inputs+video_options+["-pass","1","-an","-f","null","NUL"],check=True,cwd=str(root))
print("50MB 완성본 저장하는 단계 :: ",str(final_path),flush=True)
subprocess.run(inputs+video_options+["-pass","2","-map","2:a:0","-c:a","aac","-b:a",str(audio_bps),"-ar","48000","-ac","2","-movflags","+faststart",str(final_path)],check=True,cwd=str(root))
actual_bytes=final_path.stat().st_size
if not project["encoding"]["min_size_bytes"]<=actual_bytes<=project["encoding"]["max_size_bytes"]:
    video_kbps=round(video_kbps*target_bytes/actual_bytes)
    video_options[video_options.index("-b:v")+1]=str(video_kbps)+"k"
    print("목표 용량으로 재인코딩하는 단계 :: ",video_kbps,flush=True)
    subprocess.run(inputs+video_options+["-pass","1","-an","-f","null","NUL"],check=True,cwd=str(root))
    subprocess.run(inputs+video_options+["-pass","2","-map","2:a:0","-c:a","aac","-b:a",str(audio_bps),"-ar","48000","-ac","2","-movflags","+faststart",str(final_path)],check=True,cwd=str(root))
    actual_bytes=final_path.stat().st_size
    if not project["encoding"]["min_size_bytes"]<=actual_bytes<=project["encoding"]["max_size_bytes"]:
        raise RuntimeError("최종 파일 크기 확인 필요: "+str(actual_bytes))
subprocess.run([ffmpeg,"-y","-v","error","-i",str(final_path),"-an","-c:v","copy","-movflags","+faststart",str(root/project["deliverables"]["video_only"])],check=True)
encoding={"filename":final_path.name,"duration_seconds":duration,"width":1080,"height":1920,"fps":30,"video_codec":"H.264 High 4.1","mode":"VBR 2-Pass","target_video_bitrate_kbps":video_kbps,"audio_codec":"AAC","audio_bitrate_kbps":audio_bps/1000,"file_bytes":actual_bytes,"file_MB":round(actual_bytes/1000000,3),"file_MiB":round(actual_bytes/1048576,3)}
(root/".production/encoding_01.json").write_text(json.dumps(encoding,ensure_ascii=False,indent=2),encoding="utf-8")
project["encoding"]["actual"]=encoding
(root/"project_01.json").write_text(json.dumps(project,ensure_ascii=False,indent=2),encoding="utf-8")
print("SCP-004 완성본 저장 완료하는 단계 :: ",round(actual_bytes/1000000,2),"MB",str(final_path),flush=True)















