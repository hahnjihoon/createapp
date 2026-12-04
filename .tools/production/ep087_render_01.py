import json
import subprocess
import sys
from pathlib import Path
import imageio_ffmpeg
from PIL import Image,ImageOps,ImageFont,ImageDraw

root=Path(__file__).resolve().parents[2]/"scp_document/scp_087"
project=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
assets=json.loads((root/"assets_01.json").read_text(encoding="utf-8"))
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();fps=30
for shot in project["shots"]:
    asset=assets[shot["name"]];path=root/asset["path"]
    if not path.exists():continue
    raw=Image.open(path).convert("RGB");cols,rows=asset["grid"]
    if asset["type"]=="comparison":
        base=Image.new("RGB",(720,1280))
        for side,pose in enumerate(asset["poses"]):
            col,row=pose%cols,pose//cols
            frame=raw.crop((round(raw.width*col/cols),round(raw.height*row/rows),round(raw.width*(col+1)/cols),round(raw.height*(row+1)/rows)))
            base.paste(ImageOps.fit(frame,(360,1280),method=Image.Resampling.LANCZOS),(side*360,0))
        ImageDraw.Draw(base).line((360,0,360,1280),fill=(139,145,145),width=2)
    else:
        col,row=shot["pose"]%cols,shot["pose"]//cols
        frame=raw.crop((round(raw.width*col/cols),round(raw.height*row/rows),round(raw.width*(col+1)/cols),round(raw.height*(row+1)/rows)))
        base=ImageOps.fit(frame,(720,1280),method=Image.Resampling.LANCZOS)
    clip=root/shot["clip"]
    if not (root/shot["image"]).exists():base.resize((1080,1920),Image.Resampling.LANCZOS).save(root/shot["image"])
    if not clip.exists():
        print("EP10 새 장면 합성하는 단계 :: ",shot["id"],shot["name"],shot["pose"],flush=True)
        process=subprocess.Popen([ffmpeg,"-y","-v","error","-f","rawvideo","-pixel_format","rgb24","-video_size","720x1280","-framerate","30","-i","pipe:0","-vf","scale=1080:1920:flags=lanczos,setsar=1","-frames:v",str(shot["frames"]),"-an","-c:v","libx264","-preset","veryfast","-crf","19","-profile:v","high","-level:v","4.1","-pix_fmt","yuv420p","-g","60","-threads","4","-movflags","+faststart",str(clip)],stdin=subprocess.PIPE)
        buffer=base.tobytes()
        for frame_id in range(shot["frames"]):process.stdin.write(buffer)
        process.stdin.close()
        if process.wait()!=0:raise RuntimeError("장면 합성 실패: "+str(shot["id"]))
    gif=root/shot["gif"]
    if not gif.exists():
        subprocess.run([ffmpeg,"-y","-v","error","-i",str(clip),"-filter_complex","fps=10,scale=270:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4","-loop","0",str(gif)],check=True)
if "--final" not in sys.argv:sys.exit(0)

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
Dialogue: 2,0:00:00.40,0:00:04.60,Title,,0,0,0,,{\\fad(400,600)}SCP 기밀 다큐멘터리 EP.10\\N{\\fs46}SCP-087 · 끝없는 계단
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
    events.append((scene["start"]+.12,scene["start"]+1.8,"Chapter","{\\fs26\\fad(100,250)}"+str(scene["id"]).zfill(2)+" | "+scene["title"]))
duration = project["duration_seconds"]
events.append((.4,2.4,"Credit","{\\an7\\pos(125,455)\\fs22}공식 탐사 기록의 가상 재연"))
for shot in project["shots"]:
    if shot.get("illustration_label"):
        events.append((shot["start"]+.1,shot["end"]-.1,"Credit","{\\an7\\pos(125,390)\\fs23}"+shot["illustration_label"]))
    if shot.get("label"):
        events.append((shot["start"]+.12,shot["end"]-.12,"Credit","{\\pos(490,1160)\\fs27\\bord2}"+shot["label"]))
    if shot.get("comparison_labels"):
        for x,label in zip([265,760],shot["comparison_labels"]):
            events.append((shot["start"]+.1,shot["end"]-.1,"End","{\\pos("+str(x)+",470)\\fs28\\bord2}"+label))

events.append((duration - 2.4, duration, "End", "{\\pos(490,790)\\fs58\\fad(200,0)}SCP-087"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,875)\\fs31\\fad(200,0)}OBJECT CLASS: EUCLID"))
events.append((duration - 2.4, duration, "Credit", "{\\pos(490,960)\\fs26}EXPLORATION PROHIBITED\\N탐사 금지"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,1060)\\fs28\\fad(200,0)}SECURE. CONTAIN. PROTECT."))
events.append((duration - 2.4, duration, "End", "{\\pos(490,1102)\\fs24\\fad(200,0)}확보. 격리. 보호."))
events.append((duration - 2.4, duration, "Credit", "{\\pos(490,1150)}SCP-087 · Zaeyde / SCP Wiki\\NCC BY-SA 3.0 · 가상 재연"))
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
print("SCP-087 완성본 저장 완료하는 단계 :: ",round(actual_bytes/1000000,2),"MB",str(final_path),flush=True)















