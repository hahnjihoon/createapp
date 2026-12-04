import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root=Path(__file__).resolve().parents[2]/"scp_document/scp_049"
project=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
width,height,fps=1080,1920,30
small=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",12)
medium=ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf",18)
large=ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf",25)
for s in project["shots"]:
    if s.get("reuse_image_from") and not (root/s["image"]).exists():
        src=root/"images/shot_01_end_01.png" if s["reuse_image_from"]=="reanimated" else root/"images/bag_closed_01.png" if s["reuse_image_from"]=="closed_bag" else root/next(a["image"] for a in project["shots"] if a["id"]==s["reuse_image_from"])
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
                if motion in ["clinical","document","tools","remote","mirror","bag","self"]:
                    alpha=int(3+2*math.sin(t*2.1)+math.sin(t*4.8))
                    draw.rectangle((0,140,540,650),fill=(28,17,4,max(0,alpha)))
                if motion=="fog":
                    fog=Image.new("RGBA",(135,240),(0,0,0,0))
                    fd=ImageDraw.Draw(fog)
                    for part in particles[:12]:
                        x=(part[0]*190+t*(1+part[2]))%190-25
                        y=135+part[1]*35
                        fd.ellipse((x-28,y-5,x+28,y+5),fill=(161,185,194,7))
                    canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(7)).resize((540,960)))
                    draw=ImageDraw.Draw(canvas)
                labels={5:"발견 경위 · 재구성",6:"신체 구조 · 개념 재구성",7:"과거 실험 · 재구성",8:"과거 실험 · 재구성",9:"수술 기록 · 재구성",10:"SCP-049-2 · 재구성",11:"검사 기록 · 재구성",12:"사건 기록 · 재구성",13:"창작 원격 면담",14:"창작 원격 면담",15:"창작 원격 면담",16:"창작 원격 면담",17:"창작 진료 기록",18:"창작 진료 기록",19:"창작 진료 기록",20:"창작 결말",21:"창작 처방 기록",22:"창작 처방 기록",23:"창작 결말",24:"창작 결말"}
                if shot["id"] in labels:
                    draw.text((65,169),labels[shot["id"]],font=medium,fill=(215,227,226,215),stroke_width=1,stroke_fill=(0,0,0,210))
                if source_id==1 or source_id=="reanimated":
                    vertices=[(.255,.227),(.345,.227),(.345,.265),(.255,.265)]
                    pts=[((px*sw*scale-cropx-left)*z,(py*sh*scale-cropy-top)*z) for px,py in vertices]
                    draw.polygon(pts,fill=(1,9,7,215))
                    x1,x2=min(x for x,y in pts),max(x for x,y in pts);yy=sum(y for x,y in pts)/4
                    draw.line((x1+1,yy,x2-1,yy),fill=(125,217,156,210),width=1)
                    xx=x1+(x2-x1)*(t*.42%1);draw.ellipse((xx-.8,yy-.8,xx+.8,yy+.8),fill=(210,255,215,220))
                if shot["id"]==2:
                    draw.rounded_rectangle((158,498,340,549),radius=3,fill=(16,23,19,175),outline=(188,196,168,110))
                    draw.text((249,524),"치료 완료",font=large,anchor="mm",fill=(227,229,208,240))
                if shot["id"]==8:
                    draw.rounded_rectangle((98,510,410,572),radius=3,fill=(3,13,13,180),outline=(120,154,144,90))
                    draw.text((113,519),"ECG / NO SIGNAL",font=small,fill=(201,218,205,215))
                    draw.line((113,551,394,551),fill=(145,222,159,220),width=1)
                if shot["id"]==10:
                    draw.text((245,547),"SCP-049-2",font=large,anchor="mm",fill=(233,234,212,230),stroke_width=1,stroke_fill=(0,0,0,225))
                if source_id==11:
                    for i in range(3):
                        x=175+i*66
                        y=280+math.sin(t*2+i)*2
                        draw.line((x,y,x+20,y),fill=(144,209,176,90),width=1)
                    if shot["id"]==11:
                        draw.text((245,546),"역병의 실체 미확인",font=medium,anchor="mm",fill=(220,233,221,230),stroke_width=1,stroke_fill=(0,0,0,225))
                if shot["id"]==12:
                    draw.rounded_rectangle((116,480,390,580),radius=4,fill=(8,17,20,190),outline=(157,172,165,100))
                    draw.text((253,508),"Dr. Raymond Hamm",font=medium,anchor="mm",fill=(229,224,208,235))
                    draw.text((253,550),"직접 접촉 · 수술 금지",font=medium,anchor="mm",fill=(227,194,174,240))
                if motion in ["remote","self"]:
                    if int(t*2)%2==0:draw.ellipse((65,196,69,200),fill=(209,89,58,170))
                    draw.text((79,191),"LINK / REC",font=small,fill=(191,211,205,170))
                    scan=230+(t*21)%330
                    draw.line((60,scan,438,scan),fill=(162,198,183,9),width=1)
                if shot["id"]==15:
                    draw.text((245,546),"환자: 미기재",font=medium,anchor="mm",fill=(229,226,208,230),stroke_width=1,stroke_fill=(0,0,0,220))
                if motion=="prescription":
                    draw.rounded_rectangle((83,222,415,576),radius=3,fill=(224,217,195,238),outline=(103,96,72,230),width=2)
                    draw.text((249,254),"최종 처방 기록",font=large,anchor="mm",fill=(35,37,31,245))
                    draw.line((104,280,394,280),fill=(108,104,86,220),width=1)
                    draw.text((110,309),"환자: SCP-049",font=medium,anchor="lm",fill=(38,41,36,245))
                    draw.text((110,357),"증상:",font=medium,anchor="lm",fill=(38,41,36,245))
                    draw.text((110,391),"치료에 대한",font=medium,anchor="lm",fill=(38,41,36,245))
                    draw.text((110,423),"통제 불가능한 집착",font=medium,anchor="lm",fill=(38,41,36,245))
                    draw.line((104,458,394,458),fill=(108,104,86,180),width=1)
                    draw.text((110,487),"처방:",font=medium,anchor="lm",fill=(38,41,36,245))
                    draw.text((249,535),"영구 격리",font=large,anchor="mm",fill=(69,36,30,245))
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
            graph+="[1:v]"+camera+"[after];[still][after]xfade=transition=fade:duration=0.65:offset="+str(shot.get("change_at",.6))+"[changed];"
            base="[changed]";idx=2
        inputs+=["-i",str(overlay_path)]
        if motion in ["wall","blackout"]:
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
Dialogue: 2,0:00:00.40,0:00:04.60,Title,,0,0,0,,{\\fad(400,600)}SCP 기밀 다큐멘터리 EP.05\\N{\\fs53}SCP-049 · 역병 의사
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
events.append((duration - 2.4, duration, "End", "{\\pos(490,790)\\fs58\\fad(200,0)}SCP-049"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,875)\\fs31\\fad(200,0)}OBJECT CLASS: EUCLID"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,1010)\\fs28\\fad(200,0)}SECURE. CONTAIN. PROTECT."))
events.append((duration - 2.4, duration, "Credit", "{\\pos(490,1150)}SCP-049 · Gabriel Jade & djkaktus / SCP Wiki\\NCC BY-SA 3.0 · 창작 재연"))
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
subprocess.run([ffmpeg,"-y","-v","error","-i",str(final_path),"-an","-c:v","copy","-movflags","+faststart",str(root/"exports/video_only_01.mp4")],check=True)
encoding={"filename":final_path.name,"duration_seconds":duration,"width":1080,"height":1920,"fps":30,"video_codec":"H.264 High 4.1","mode":"VBR 2-Pass","target_video_bitrate_kbps":video_kbps,"audio_codec":"AAC","audio_bitrate_kbps":audio_bps/1000,"file_bytes":actual_bytes,"file_MB":round(actual_bytes/1000000,3),"file_MiB":round(actual_bytes/1048576,3)}
(root/".production/encoding_01.json").write_text(json.dumps(encoding,ensure_ascii=False,indent=2),encoding="utf-8")
project["encoding"]["actual"]=encoding
(root/"project_01.json").write_text(json.dumps(project,ensure_ascii=False,indent=2),encoding="utf-8")
print("SCP-049 완성본 저장 완료하는 단계 :: ",round(actual_bytes/1000000,2),"MB",str(final_path),flush=True)







