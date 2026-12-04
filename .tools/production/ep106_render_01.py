import json
import math
import subprocess
import sys
from pathlib import Path
import imageio_ffmpeg
from PIL import Image,ImageOps,ImageFont,ImageDraw,ImageEnhance

root=Path(__file__).resolve().parents[2]/"scp_document/scp_106"
project=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
assets=json.loads((root/"assets_01.json").read_text(encoding="utf-8"))
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();fps=30
for shot in project["shots"]:
    asset=assets[shot["name"]];path=root/asset["path"]
    if not path.exists():continue
    raw=Image.open(path).convert("RGB");cols,rows=asset["grid"]
    col,row=shot["pose"]%cols,shot["pose"]//cols
    frame=raw.crop((round(raw.width*col/cols),round(raw.height*row/rows),round(raw.width*(col+1)/cols),round(raw.height*(row+1)/rows)))
    base=ImageOps.fit(frame,(720,1280),method=Image.Resampling.LANCZOS)
    if shot.get("diagram")=="containment_16":
        base=ImageEnhance.Brightness(base).enhance(.28);draw=ImageDraw.Draw(base)
        cx,cy=326,480
        for i in range(40):
            inset=i*1.7
            draw.rectangle((cx-122+inset,cy-95+inset,cx+122-inset,cy+95-inset),outline=(158,181,193),width=1)
        number_font=ImageFont.truetype("C:/Windows/Fonts/consolab.ttf",14)
        for i in range(16):
            angle=2*math.pi*i/16-math.pi/2
            x=cx+208*math.cos(angle);y=cy+160*math.sin(angle)
            draw.line((cx+(x-cx)*.6,cy+(y-cy)*.6,x,y),fill=(88,112,126),width=1)
            draw.ellipse((x-15,y-15,x+15,y+15),fill=(190,209,215),outline=(236,242,242),width=1)
            draw.text((x,y),str(i+1),font=number_font,fill=(15,27,35),anchor="mm")
        font=ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf",27)
        draw.text((cx,cy),"40겹",font=font,fill=(239,243,243),anchor="mm")
    if not (root/shot["image"]).exists():base.resize((1080,1920),Image.Resampling.LANCZOS).save(root/shot["image"])
    clip=root/shot["clip"]
    if not clip.exists():
        print("EP12 새 분석 장면 합성하는 단계 :: ",shot["id"],shot["name"],shot["pose"],flush=True)
        process=subprocess.Popen([ffmpeg,"-y","-v","error","-f","rawvideo","-pixel_format","rgb24","-video_size","720x1280","-framerate","30","-i","pipe:0","-vf","scale=1080:1920:flags=lanczos,setsar=1","-frames:v",str(shot["frames"]),"-an","-c:v","libx264","-preset","veryfast","-crf","19","-profile:v","high","-level:v","4.1","-pix_fmt","yuv420p","-g","60","-threads","4","-movflags","+faststart",str(clip)],stdin=subprocess.PIPE)
        buffer=base.tobytes()
        for frame_id in range(shot["frames"]):process.stdin.write(buffer)
        process.stdin.close()
        if process.wait()!=0:raise RuntimeError("장면 합성 실패: "+str(shot["id"]))
    gif=root/shot["gif"]
    if not gif.exists():subprocess.run([ffmpeg,"-y","-v","error","-i",str(clip),"-filter_complex","fps=10,scale=270:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4","-loop","0",str(gif)],check=True)
if "--final" not in sys.argv:sys.exit(0)
missing=[s["clip"] for s in project["shots"] if not (root/s["clip"]).exists()]
if missing:raise RuntimeError("완료되지 않은 장면: "+", ".join(missing))
duration=project["duration_seconds"]
if duration>140:raise RuntimeError("최대 재생 시간 초과: "+str(duration))
captions=json.loads((root/".production/captions_01.json").read_text(encoding="utf-8"))
subtitle_font=ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf",44)
ass="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narration,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Info,Malgun Gothic,27,&H00DCE7EB,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Title,Malgun Gothic,38,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,8,110,210,315,1
Style: End,Malgun Gothic,36,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,1,0,5,110,210,0,1
Style: Credit,Malgun Gothic,22,&H00BCC9D0,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,1,0,5,110,210,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
events=[];srt=[];caption_number=1
for caption in captions:
    rows=[];row=""
    for word in caption["text"].split():
        candidate=(row+" "+word).strip()
        if row and subtitle_font.getlength(candidate)>735:rows.append(row);row=word
        else:row=candidate
    if row:rows.append(row)
    parts=[rows[i:i+2] for i in range(0,len(rows),2)];weights=[len("".join(part)) for part in parts];cursor=caption["start"]
    for part,weight in zip(parts,weights):
        end=cursor+(caption["end"]-caption["start"])*weight/sum(weights)
        events.append((cursor,end,"Narration","{\\an5\\pos(490,1160)}"+"\\N".join(part)))
        stamps=[]
        for seconds in [cursor,end]:
            value=round(seconds*1000);h,value=divmod(value,3600000);m,value=divmod(value,60000);sec,ms=divmod(value,1000)
            stamps.append(f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}")
        srt.append(str(caption_number)+"\n"+stamps[0]+" --> "+stamps[1]+"\n"+"\n".join(part)+"\n");caption_number+=1;cursor=end
reveal=project["title_reveal_seconds"]
events.append((reveal,next(s["end"] for s in project["shots"] if s["name"]=="emergence" and s["pose"]==2),"Title","{\\an8\\pos(490,850)\\fs23\\fad(150,250)}SCP FOUNDATION · CLASSIFIED DOCUMENTARY\\N{\\fs42}EP.12 — SCP-106\\N{\\fs36}늙은이 · {\\fs25}OBJECT CLASS: KETER"))
for scene in project["scenes"][1:]:events.append((scene["start"]+.12,scene["start"]+1.6,"Info","{\\an7\\pos(125,330)\\fs25\\fad(100,200)}"+scene["title"]))
for shot in project["shots"]:
    if shot.get("reconstruction_label") and (shot["scene"]!=1 or shot["end"]<=reveal):events.append((shot["start"]+.1,min(shot["end"]-.1,duration-3.1) if shot["scene"]==10 else shot["end"]-.1,"Credit","{\\an7\\pos(125,395)\\fs21}"+shot["reconstruction_label"]))
    if shot.get("label"):events.append((shot["start"]+.12,shot["end"]-.12,"Info","{\\pos(490,"+str(shot.get("info_y",1000))+")}"+shot["label"]))
for y,size,text in [(790,55,"SCP-106 — THE OLD MAN"),(875,31,"OBJECT CLASS: KETER"),(960,28,"기밀 기록 종료"),(1060,28,"SECURE. CONTAIN. PROTECT."),(1102,24,"확보. 격리. 보호."),(1150,20,"Dr Gears / SCP Wiki · CC BY-SA 3.0")]:events.append((duration-2.4,duration,"End","{\\pos(490,"+str(y)+")\\fs"+str(size)+"\\fad(150,0)}"+text))
for start,end,style,text in events:
    stamps=[]
    for seconds in [start,end]:
        value=round(seconds*100);h,value=divmod(value,360000);m,value=divmod(value,6000);sec,cs=divmod(value,100)
        stamps.append(f"{h}:{m:02d}:{sec:02d}.{cs:02d}")
    ass+="Dialogue: 1,"+stamps[0]+","+stamps[1]+","+style+",,0,0,0,,"+text+"\n"
(root/".production/captions_01.ass").write_text(ass,encoding="utf-8")
(root/"exports/subtitles_01.srt").write_text("\n".join(srt),encoding="utf-8")
concat=root/".production/concat_01.txt"
concat.write_text("\n".join("file '"+(root/s["clip"]).as_posix()+"'\nduration "+str(s["frames"]/30) for s in project["shots"]),encoding="utf-8")
sequence=root/".production/sequence_01.mp4"
subprocess.run([ffmpeg,"-y","-v","error","-f","concat","-safe","0","-i",str(concat),"-an","-c","copy",str(sequence)],check=True)
final_path=root/project["deliverables"]["final"]
graph="[0:v]fade=t=in:st=0:d=0.35,fade=t=out:st="+str(duration-3.1)+":d=0.65,ass=.production/captions_01.ass[base];[1:v]scale=150:150[logo];[base][logo]overlay=x=415:y=550:enable='gte(t,"+str(duration-2.45)+")'[v]"
inputs=[ffmpeg,"-y","-v","error","-i",str(sequence),"-loop","1","-i",str(root/"references/scp_logo_01.png"),"-i",str(root/"audio/mix_01.wav")]
options=["-filter_complex_threads","1","-filter_complex",graph,"-map","[v]","-map","2:a:0","-t",str(duration),"-r","30","-fps_mode","cfr","-c:v","libx264","-preset","fast","-profile:v","high","-level:v","4.1","-pix_fmt","yuv420p","-g","60","-threads","4","-crf",str(project["encoding"]["crf"]),"-maxrate",str(project["encoding"]["max_video_bitrate_kbps"])+"k","-bufsize","4500k","-c:a","aac","-b:a","128k","-ar","48000","-ac","2","-movflags","+faststart"]
print("상한만 적용하여 영상 저장하는 단계 :: ",duration,project["encoding"]["max_size_bytes"],flush=True)
subprocess.run(inputs+options+[str(final_path)],check=True,cwd=str(root))
actual_bytes=final_path.stat().st_size
if actual_bytes>project["encoding"]["max_size_bytes"]:
    options[options.index("-crf")+1]="23";options[options.index("-maxrate")+1]="1900k";options[options.index("-bufsize")+1]="3800k"
    print("50MB 초과분만 압축하는 단계 :: ",actual_bytes,flush=True)
    subprocess.run(inputs+options+[str(final_path)],check=True,cwd=str(root));actual_bytes=final_path.stat().st_size
    if actual_bytes>project["encoding"]["max_size_bytes"]:raise RuntimeError("최대 파일 용량 초과: "+str(actual_bytes))
subprocess.run([ffmpeg,"-y","-v","error","-i",str(final_path),"-an","-c:v","copy","-movflags","+faststart",str(root/project["deliverables"]["video_only"])],check=True)
encoding={"filename":final_path.name,"duration_seconds":duration,"width":1080,"height":1920,"fps":30,"video_codec":"H.264 High 4.1","mode":"CRF VBR with bitrate cap","crf":int(options[options.index("-crf")+1]),"max_video_bitrate_kbps":int(options[options.index("-maxrate")+1][:-1]),"audio_codec":"AAC","audio_bitrate_kbps":128,"max_size_bytes":50000000,"size_is_target":False,"file_bytes":actual_bytes,"file_MB":round(actual_bytes/1000000,3)}
project["encoding"]["actual"]=encoding
(root/".production/encoding_01.json").write_text(json.dumps(encoding,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"project_01.json").write_text(json.dumps(project,ensure_ascii=False,indent=2),encoding="utf-8")
print("EP12 완성본 저장 완료하는 단계 :: ",round(actual_bytes/1000000,2),"MB",str(final_path),flush=True)
