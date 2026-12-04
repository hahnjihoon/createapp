import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root = Path(__file__).resolve().parents[2] / "scp_document/scp_002"
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height, fps = 1080, 1920, 30
small = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 12)
medium = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 18)
large = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 25)

for shot in project["shots"]:
    image_path = root / shot["image"]
    needed = [image_path] + [root / shot[k] for k in ["image_before", "image_end"] if shot.get(k)]
    if any(not p.exists() for p in needed):
        continue
    number = str(shot["id"]).zfill(2)
    frames = shot["frames"]
    duration = frames / fps
    clip = root / shot["clip"]
    overlay_path = root / ".production" / ("overlay_" + number + "_01.mov")
    z0 = shot.get("viewport_zoom", 1.0)
    cx, cy = shot.get("viewport_focus", [0.5, 0.5])
    denominator = max(1, frames - 1)
    zoom = str(z0) + "*(1.025-0.025*on/" + str(denominator) + ")" if shot["id"] % 2 == 0 else str(z0) + "*(1+0.025*on/" + str(denominator) + ")"
    camera = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,scale=1296:2304:flags=lanczos,zoompan=z='" + zoom + "':x='max(0,min(iw-iw/zoom,iw*" + str(cx) + "-iw/(2*zoom)))':y='max(0,min(ih-ih/zoom,ih*" + str(cy) + "-ih/(2*zoom)))':d=" + str(frames) + ":s=1080x1920:fps=30,setsar=1,settb=AVTB"
    if not clip.exists():
        print("장면 움직임 저장하는 단계 :: ", number, round(duration, 3), flush=True)
        if not overlay_path.exists():
            source_width, source_height = Image.open(image_path).size
            source_scale = max(540 / source_width, 960 / source_height)
            crop_x = (source_width * source_scale - 540) / 2
            crop_y = (source_height * source_scale - 960) / 2
            rng = np.random.default_rng(20000 + shot["id"])
            particles = rng.random((45, 6))
            pipe = subprocess.Popen([ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", "540x960", "-framerate", "15", "-i", "pipe:0", "-c:v", "qtrle", "-pix_fmt", "argb", str(overlay_path)], stdin=subprocess.PIPE)
            for frame in range(math.ceil(frames / 2) + 1):
                t = frame / 15
                progress = min(1, t / duration)
                z = z0 * (1.025 - 0.025 * progress if shot["id"] % 2 == 0 else 1 + 0.025 * progress)
                left = max(0, min(540 - 540 / z, 540 * cx - 270 / z))
                top = max(0, min(960 - 960 / z, 960 * cy - 480 / z))
                canvas = Image.new("RGBA", (540, 960), (0, 0, 0, 0))
                draw = ImageDraw.Draw(canvas)
                motion = shot["motion"]
                for p in particles:
                    x = (p[0] * 580 + t * (2 + p[2] * 4)) % 580 - 20
                    y = (p[1] * 960 - t * (1 + p[3] * 4)) % 960
                    draw.ellipse((x, y, x + 0.8, y + 0.8), fill=(219, 212, 188, int(10 + p[4] * 20)))
                if motion in ["pulse", "power", "door", "breath"]:
                    alpha = int(3 + 3 * math.sin(t * 1.8))
                    draw.rectangle((0, 160, 540, 650), fill=(12, 3, 2, alpha))
                source_id = shot.get("reuse_image_from", shot["id"])
                if source_id == 1:
                    vertices = [(.723,.373),(.833,.370),(.836,.431),(.722,.438)]
                    polygon = [((px * source_width * source_scale - crop_x - left) * z, (py * source_height * source_scale - crop_y - top) * z) for px, py in vertices]
                    mask = Image.new("L", (540, 960), 0)
                    ImageDraw.Draw(mask).polygon(polygon, fill=170)
                    noise = rng.integers(25, 220, (240,135), dtype=np.uint8)
                    crt = Image.fromarray(noise).resize((540,960), Image.Resampling.NEAREST).convert("RGBA")
                    crt.putalpha(mask)
                    canvas.alpha_composite(crt)
                    draw = ImageDraw.Draw(canvas)
                    if motion == "radio":
                        rx = (.30 * source_width * source_scale - crop_x - left) * z
                        ry = (.43 * source_height * source_scale - crop_y - top) * z
                        radius = 7 * z
                        draw.ellipse((rx-radius,ry-radius,rx+radius,ry+radius),fill=(245,160,45,int(22 + 22*abs(math.sin(t*11)))))
                if source_id == 17 and shot["id"] != 18:
                    pts = [(.455,.354),(.932,.353),(.930,.502),(.454,.502)]
                    polygon = [((px*source_width*source_scale-crop_x-left)*z,(py*source_height*source_scale-crop_y-top)*z) for px,py in pts]
                    draw.polygon(polygon,fill=(6,17,17,210))
                    min_x,max_x = min(p[0] for p in polygon),max(p[0] for p in polygon)
                    min_y,max_y = min(p[1] for p in polygon),max(p[1] for p in polygon)
                    label = "NO RESPONSE" if shot["id"] == 19 else "HUMAN DNA"
                    draw.text(((min_x+max_x)/2,min_y+8*z),label,font=small,anchor="mt",fill=(188,224,202,240))
                    for row in range(3):
                        points=[]
                        for k in range(90):
                            px = min_x+8*z+(max_x-min_x-16*z)*k/89
                            amp = 0 if shot["id"] == 19 else math.sin(k*.42+t*3+row*2)*5*z + math.sin(k*.95-t*5)*2*z
                            py = min_y+(max_y-min_y)*(.42+row*.20)+amp
                            points.append((px,py))
                        draw.line(points, fill=(109,204,153,220),width=1)
                if motion == "archive":
                    draw.text((65,170),"기록 영상 · 재구성",font=medium,fill=(235,235,225,210),stroke_width=1,stroke_fill=(0,0,0,200))
                    for k in range(4):
                        x = int((particles[k,0]*540+t*5*(k+1))%540)
                        draw.line((x,150,x,660),fill=(225,220,207,10),width=1)
                    when = shot.get("vanish_at",duration-0.65)
                    if when-.08<t<when+.05:
                        draw.rectangle((0,0,540,960),fill=(220,220,210,145))
                if motion == "surveillance":
                    draw.text((65,170),"감시 재연  /  SCP-002",font=small,fill=(203,219,206,200),stroke_width=1,stroke_fill=(0,0,0,180))
                    if int(t*2)%2==0:
                        draw.ellipse((65,191,69,195),fill=(223,72,55,200))
                    draw.text((76,187),"REC  "+f"{int(shot['start']+t)//60:02d}:{int(shot['start']+t)%60:02d}",font=small,fill=(211,222,213,200))
                    scan = 230+(t*32)%350
                    draw.line((58,scan,440,scan),fill=(194,217,204,15),width=1)
                    if shot["id"] == 24 and t>duration-.18:
                        a=rng.integers(15,220,(240,135),dtype=np.uint8)
                        glitch=Image.fromarray(a).resize((540,960)).convert("RGBA")
                        glitch.putalpha(180)
                        canvas.alpha_composite(glitch)
                if shot["id"] == 20:
                    draw.text((245,540),"서로 다른 인간의 유전자",font=medium,anchor="mm",fill=(231,240,233,225),stroke_width=1,stroke_fill=(0,0,0,225))
                if shot["id"] == 12:
                    draw.text((245,540),"외부 창문 없음",font=medium,anchor="mm",fill=(232,235,219,220),stroke_width=1,stroke_fill=(0,0,0,225))
                pipe.stdin.write(canvas.tobytes())
            pipe.stdin.close()
            if pipe.wait()!=0:
                raise RuntimeError("움직임 레이어 저장 실패: "+number)
        inputs=["-i",str(image_path)]
        graph="[0:v]"+camera+"[still];"
        base="[still]"
        next_index=1
        if shot.get("image_before"):
            inputs+=["-i",str(root/shot["image_before"])]
            graph+="[1:v]"+camera+"[before];[before][still]xfade=transition=fade:duration=0.85:offset=0.2[changed];"
            base="[changed]"
            next_index=2
        elif shot.get("image_end"):
            inputs+=["-i",str(root/shot["image_end"])]
            transition_at=shot.get("open_at",shot.get("vanish_at",duration-.65))
            graph+="[1:v]"+camera+"[after];[still][after]xfade=transition=fade:duration="+("0.6" if shot.get("end_transition")=="open" else "0.18")+":offset="+str(transition_at)+"[changed];"
            base="[changed]"
            next_index=2
        inputs+=["-i",str(overlay_path)]
        if motion=="archive":
            graph+=base+"hue=s=0,noise=alls=3:allf=t[graded];"
            base="[graded]"
        graph+="["+str(next_index)+":v]scale=1080:1920:flags=bilinear,format=rgba[fx];"+base+"[fx]overlay=0:0:eof_action=repeat,format=yuv420p[v]"
        subprocess.run([ffmpeg,"-y","-v","error"]+inputs+["-filter_complex_threads","1","-filter_complex",graph,"-map","[v]","-frames:v",str(frames),"-an","-c:v","libx264","-preset","veryfast","-crf","20","-profile:v","baseline","-level:v","4.0","-pix_fmt","yuv420p","-bf","0","-g","60","-threads","4","-movflags","+faststart",str(clip)],check=True)
    gif=root/shot["gif"]
    if not gif.exists():
        print("움짤 저장하는 단계 :: ",number,flush=True)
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
Dialogue: 2,0:00:00.40,0:00:04.60,Title,,0,0,0,,{\\fad(400,600)}SCP 기밀 다큐멘터리 EP.02\\N{\\fs53}SCP-002 · 살아있는 방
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
events.append((duration - 2.4, duration, "End", "{\\pos(490,790)\\fs58\\fad(200,0)}SCP-002"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,875)\\fs31\\fad(200,0)}OBJECT CLASS: EUCLID"))
events.append((duration - 2.4, duration, "End", "{\\pos(490,1010)\\fs28\\fad(200,0)}SECURE. CONTAIN. PROTECT."))
events.append((duration - 2.4, duration, "Credit", "{\\pos(490,1150)}SCP-002 · Unknown Author / SCP Wiki\\NCC BY-SA 3.0 · 창작 재연"))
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
final_path = root / "exports/scp_document_ep02_01.mp4"
graph = "[0:v]fade=t=in:st=0:d=0.6,fade=t=out:st=" + str(duration - 3.2) + ":d=0.7,ass=.production/captions_01.ass[base];[1:v]scale=150:150[logo];[base][logo]overlay=x=415:y=550:enable='gte(t," + str(duration - 2.5) + ")'[v]"
print("인스타그램 완성본 저장하는 단계 :: ", str(final_path), flush=True)
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(sequence), "-loop", "1", "-i", str(root / "references/scp_logo_01.png"), "-i", str(mix_path), "-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[v]", "-map", "2:a:0", "-t", str(duration), "-r", "30", "-fps_mode", "cfr", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-profile:v", "baseline", "-level:v", "4.0", "-pix_fmt", "yuv420p", "-bf", "0", "-g", "60", "-threads", "4", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(final_path)], check=True, cwd=str(root))
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(final_path), "-an", "-c:v", "copy", "-movflags", "+faststart", str(root / "exports/video_only_01.mp4")], check=True)
print("새 편 저장 완료하는 단계 :: ", str(final_path), flush=True)


