import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root=Path(__file__).resolve().parents[2]/"scp_document/scp_008"
project=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
width,height,fps=1080,1920,30
small=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",12)
medium=ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf",18)
large=ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf",25)
for s in project["shots"]:
    if s.get("reuse_image_from") and not (root/s["image"]).exists():
        src=root/next(a["image"] for a in project["shots"] if a["id"]==s["reuse_image_from"])
        if src.exists():
            shutil.copy2(src,root/s["image"])
for shot in project["shots"]:
    image_path=root/shot["image"]
    required=[image_path]+[root/shot[k] for k in ["image_before","image_end"] if shot.get(k)]
    if any(not p.exists() for p in required):
        continue
    number=str(shot["id"]).zfill(2)
    frames=shot["frames"]
    duration=frames/fps
    clip=root/shot["clip"]
    overlay_path=root/".production"/("overlay_"+number+"_01.mov")
    z0=shot.get("viewport_zoom",1.)
    cx,cy=shot.get("viewport_focus",[.5,.5])
    motion=shot["motion"]
    source_id=shot.get("reuse_image_from",shot["id"])
    denominator=max(1,frames-1)
    zoom=str(z0)+"*(1.028-0.028*on/"+str(denominator)+")" if shot["id"]%2==0 else str(z0)+"*(1+0.028*on/"+str(denominator)+")"
    camera="scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,scale=1296:2304:flags=lanczos,zoompan=z='"+zoom+"':x='max(0,min(iw-iw/zoom,iw*"+str(cx)+"-iw/(2*zoom)))':y='max(0,min(ih-ih/zoom,ih*"+str(cy)+"-ih/(2*zoom)))':d="+str(frames)+":s=1080x1920:fps=30,setsar=1,settb=AVTB"
    if not clip.exists():
        print("격리 장면 움직임 저장하는 단계 :: ",number,round(duration,3),flush=True)
        if not overlay_path.exists():
            sw,sh=Image.open(image_path).size
            scale=max(540/sw,960/sh)
            cropx=(sw*scale-540)/2
            cropy=(sh*scale-960)/2
            rng=np.random.default_rng(8000+shot["id"])
            particles=rng.random((35,6))
            pipe=subprocess.Popen([ffmpeg,"-y","-v","error","-f","rawvideo","-pixel_format","rgba","-video_size","540x960","-framerate","15","-i","pipe:0","-c:v","qtrle","-pix_fmt","argb",str(overlay_path)],stdin=subprocess.PIPE)
            for frame in range(math.ceil(frames/2)+1):
                t=frame/15
                progress=min(1,t/duration)
                z=z0*(1.028-.028*progress if shot["id"]%2==0 else 1+.028*progress)
                left=max(0,min(540-540/z,540*cx-270/z))
                top=max(0,min(960-960/z,960*cy-480/z))
                canvas=Image.new("RGBA",(540,960),(0,0,0,0))
                draw=ImageDraw.Draw(canvas)
                for p in particles:
                    x=(p[0]*580+t*(1+p[2]*3))%580-20
                    y=(p[1]*960-t*(1+p[3]*3))%960
                    draw.ellipse((x,y,x+.7,y+.7),fill=(184,215,211,int(9+p[4]*16)))
                lamps=[]
                if source_id==1:
                    lamps=[(.533,.199)]
                elif source_id==4:
                    lamps=[(.816,.125),(.085,.193)]
                elif source_id in [9,10,12,17]:
                    lamps=[(.146,.178)]
                elif source_id in [24,20]:
                    lamps=[(.32,.337),(.68,.337)]
                if motion!="timeline":
                    glow=Image.new("RGBA",(540,960),(0,0,0,0))
                    gd=ImageDraw.Draw(glow)
                    for i,(px,py) in enumerate(lamps):
                        x=(px*sw*scale-cropx-left)*z
                        y=(py*sh*scale-cropy-top)*z
                        pulse=.15+.85*(.5+.5*math.sin(t*2.8+i*1.5))**2
                        radius=42*z
                        gd.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(245,18,12,int(19*pulse)))
                        gd.ellipse((x-8*z,y-8*z,x+8*z,y+8*z),fill=(255,65,45,int(90*pulse)))
                        if motion=="vault":
                            angle=t*1.5+i*math.pi
                            gd.polygon([(x,y),(x+230*math.cos(angle),y+85*math.sin(angle)),(x+230*math.cos(angle+.4),y+85*math.sin(angle+.4))],fill=(245,20,12,int(15*pulse)))
                    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(6)))
                    draw=ImageDraw.Draw(canvas)
                if source_id==1:
                    verts=[(.055,.341),(.162,.342),(.163,.384),(.055,.384)]
                    points=[((px*sw*scale-cropx-left)*z,(py*sh*scale-cropy-top)*z) for px,py in verts]
                    draw.polygon(points,fill=(2,12,9,235))
                    xmin,xmax=min(p[0] for p in points),max(p[0] for p in points)
                    ymin,ymax=min(p[1] for p in points),max(p[1] for p in points)
                    yy=(ymin+ymax)/2
                    draw.line((xmin+1,yy,xmax-1,yy),fill=(125,226,153,220),width=1)
                    xx=xmin+(xmax-xmin)*(t*.45%1)
                    draw.ellipse((xx-1,yy-1,xx+1,yy+1),fill=(199,255,202,230))
                if motion=="cold":
                    fog=Image.new("RGBA",(135,240),(0,0,0,0))
                    fd=ImageDraw.Draw(fog)
                    for p in particles[:12]:
                        x=(p[0]*190+t*(1+p[2]))%190-25
                        y=102+p[1]*48+math.sin(t*.7+p[3]*5)*2
                        fd.ellipse((x-24,y-4,x+24,y+5),fill=(188,220,216,7))
                    canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(6)).resize((540,960)))
                    draw=ImageDraw.Draw(canvas)
                if motion in ["surveillance","rise"]:
                    draw.text((65,168),"008-B / 창작 재연",font=medium,fill=(218,231,220,210),stroke_width=1,stroke_fill=(0,0,0,210))
                    if int(t*2)%2==0:
                        draw.ellipse((65,195,69,199),fill=(231,71,52,210))
                    draw.text((77,190),"REC  "+f"{int(shot['start']+t)//60:02d}:{int(shot['start']+t)%60:02d}",font=small,fill=(214,226,217,210))
                    scan=230+(t*23)%360
                    draw.line((60,scan,438,scan),fill=(186,215,203,13),width=1)
                if motion=="radio":
                    draw.text((245,548),"격리구역 B · 봉쇄 명령",font=medium,anchor="mm",fill=(240,225,209,235),stroke_width=1,stroke_fill=(0,0,0,225))
                if motion=="prion":
                    draw.text((65,170),"프리온 구조 · 개념 재구성",font=medium,fill=(215,232,226,205),stroke_width=1,stroke_fill=(0,0,0,220))
                if shot["id"]==7:
                    draw.text((245,548),"체액 · 노출된 점막",font=medium,anchor="mm",fill=(235,225,209,235),stroke_width=1,stroke_fill=(0,0,0,225))
                if shot["id"]==6:
                    draw.text((245,548),"SCP-500 치료 예외 기록 존재",font=medium,anchor="mm",fill=(215,232,225,215),stroke_width=1,stroke_fill=(0,0,0,220))
                if motion=="timeline":
                    draw.rounded_rectangle((65,211,433,570),radius=5,fill=(5,13,15,215),outline=(128,175,166,130),width=1)
                    draw.text((245,239),"감염 진행 기록",font=large,anchor="mm",fill=(234,240,229,245))
                    labels=[("노출 후 3시간 이내","고열 · 독감 유사 증상"),("이후 진행","심각한 인지 장애"),("첫 증상 약 20시간 후","혼수 · 사망으로 간주"),("장기 기능 정지 이후","신경 · 근육 활동 지속")]
                    phase=min(3,int(progress*4))
                    for i,(a,b) in enumerate(labels):
                        y=282+i*69
                        col=(235,153,125,245) if i==phase else (174,201,189,160)
                        draw.ellipse((84,y-3,91,y+4),fill=col)
                        if i<3:draw.line((87,y+5,87,y+61),fill=(107,142,129,100),width=1)
                        draw.text((105,y),a,font=medium,anchor="lm",fill=col)
                        draw.text((105,y+27),b,font=medium,anchor="lm",fill=(228,236,224,230))
                if shot["id"]==22:
                    draw.rounded_rectangle((80,230,410,354),radius=3,fill=(8,17,19,215),outline=(167,176,157,120))
                    draw.text((245,259),"격리 실패 · 정전",font=medium,anchor="mm",fill=(242,221,205,240))
                    draw.text((245,299),"소각 / 방사선 처리",font=large,anchor="mm",fill=(238,191,159,240))
                    draw.text((245,333),"비상 대응 절차",font=medium,anchor="mm",fill=(199,216,204,220))
                if shot["id"]==24 and t>1:
                    alpha=int(min(1,(t-1)/.6)*235)
                    draw.text((245,242),"SCP-008",font=large,anchor="mm",fill=(241,237,225,alpha),stroke_width=1,stroke_fill=(0,0,0,alpha))
                    draw.text((245,273),"OBJECT CLASS: EUCLID",font=medium,anchor="mm",fill=(232,221,204,alpha),stroke_width=1,stroke_fill=(0,0,0,alpha))
                pipe.stdin.write(canvas.tobytes())
            pipe.stdin.close()
            if pipe.wait()!=0:
                raise RuntimeError("움직임 레이어 저장 실패: "+number)
        inputs=["-i",str(image_path)]
        graph="[0:v]"+camera+"[still];"
        base="[still]"
        idx=1
        if shot.get("image_before"):
            inputs+=["-i",str(root/shot["image_before"])]
            graph+="[1:v]"+camera+"[before];[before][still]xfade=transition=fade:duration=0.9:offset=0.15[changed];"
            base="[changed]";idx=2
        elif shot.get("image_end"):
            inputs+=["-i",str(root/shot["image_end"])]
            graph+="[1:v]"+camera+"[after];[still][after]xfade=transition=fade:duration=0.35:offset="+str(shot.get("change_at",.6))+"[changed];"
            base="[changed]";idx=2
        inputs+=["-i",str(overlay_path)]
        if motion in ["surveillance","rise"]:
            graph+=base+"noise=alls=2:allf=t[graded];";base="[graded]"
        graph+="["+str(idx)+":v]scale=1080:1920:flags=bilinear,format=rgba[fx];"+base+"[fx]overlay=0:0:eof_action=repeat,format=yuv420p[v]"
        subprocess.run([ffmpeg,"-y","-v","error"]+inputs+["-filter_complex_threads","1","-filter_complex",graph,"-map","[v]","-frames:v",str(frames),"-an","-c:v","libx264","-preset","veryfast","-crf","19","-profile:v","high","-level:v","4.1","-pix_fmt","yuv420p","-g","60","-threads","4","-movflags","+faststart",str(clip)],check=True)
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
Dialogue: 2,0:00:00.40,0:00:04.60,Title,,0,0,0,,{\\fad(400,600)}SCP 기밀 다큐멘터리 EP.03\\N{\\fs53}SCP-008 · 좀비 전염병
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
events.append((duration - 2.4, duration, "End", "{\\pos(490,790)\\fs58\\fad(200,0)}SCP-008"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,875)\\fs31\\fad(200,0)}OBJECT CLASS: EUCLID"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,1010)\\fs28\\fad(200,0)}SECURE. CONTAIN. PROTECT."))
events.append((duration - 2.4, duration, "Credit", "{\\pos(490,1150)}SCP-008 · Unknown Author / SCP Wiki\\NCC BY-SA 3.0 · 창작 재연"))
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
    raise RuntimeError("최종 파일 크기 확인 필요: "+str(actual_bytes))
subprocess.run([ffmpeg,"-y","-v","error","-i",str(final_path),"-an","-c:v","copy","-movflags","+faststart",str(root/"exports/video_only_01.mp4")],check=True)
encoding={"filename":final_path.name,"duration_seconds":duration,"width":1080,"height":1920,"fps":30,"video_codec":"H.264 High 4.1","mode":"VBR 2-Pass","target_video_bitrate_kbps":video_kbps,"audio_codec":"AAC","audio_bitrate_kbps":audio_bps/1000,"file_bytes":actual_bytes,"file_MB":round(actual_bytes/1000000,3),"file_MiB":round(actual_bytes/1048576,3)}
(root/".production/encoding_01.json").write_text(json.dumps(encoding,ensure_ascii=False,indent=2),encoding="utf-8")
project["encoding"]["actual"]=encoding
(root/"project_01.json").write_text(json.dumps(project,ensure_ascii=False,indent=2),encoding="utf-8")
print("SCP-008 완성본 저장 완료하는 단계 :: ",round(actual_bytes/1000000,2),"MB",str(final_path),flush=True)



