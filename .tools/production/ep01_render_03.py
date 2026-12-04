import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root = Path(__file__).resolve().parents[2] / "scp_document/scp_001"
project = json.loads((root / "project_03.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height, fps = 1080, 1920, 30
small = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 12)
medium = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
large = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 27)
logo = Image.open(root / "references/scp_logo_01.png").convert("RGBA").resize((100, 100), Image.Resampling.LANCZOS)

for shot in project["shots"]:
    image_path = root / shot["image"]
    if not image_path.exists() or (shot.get("image_end") and not (root / shot["image_end"]).exists()):
        continue
    number = str(shot["id"]).zfill(2)
    frames = shot["frames"]
    duration = frames / fps
    clip = root / shot["clip"]
    overlay_path = root / ".production" / ("overlay_" + number + "_02.mov")
    if not clip.exists():
        print("세로형 장면 움직임 만드는 단계 :: ", number, round(duration, 3), flush=True)
        if not overlay_path.exists():
            rng = np.random.default_rng(7800 + shot["id"])
            particles = rng.random((65, 6))
            pipe = subprocess.Popen([ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", "540x960", "-framerate", "15", "-i", "pipe:0", "-c:v", "qtrle", "-pix_fmt", "argb", str(overlay_path)], stdin=subprocess.PIPE)
            for frame in range(math.ceil(frames / 2)):
                t = frame / 15
                progress = min(1, t / duration)
                canvas = Image.new("RGBA", (540, 960), (0, 0, 0, 0))
                draw = ImageDraw.Draw(canvas)
                motion = shot["motion"]
                for particle in particles[:40]:
                    x = (particle[0] * 580 + t * (2 + particle[2] * 5)) % 580 - 20
                    y = (particle[1] * 960 - t * (2 + particle[3] * 3)) % 960
                    draw.ellipse((x, y, x + 0.8, y + 0.8), fill=(223, 219, 188, int(12 + particle[4] * 28)))
                if motion == "forest":
                    fog = Image.new("RGBA", (135, 240), (0, 0, 0, 0))
                    fog_draw = ImageDraw.Draw(fog)
                    for particle in particles[:13]:
                        x = (particle[0] * 210 + t * (1 + particle[2] * 2)) % 210 - 35
                        y = 100 + particle[1] * 80 + math.sin(t * 0.6 + particle[2] * 6) * 3
                        fog_draw.ellipse((x - 35, y - 5, x + 35, y + 8), fill=(168, 197, 183, 9))
                    canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(7)).resize((540, 960)))
                    draw = ImageDraw.Draw(canvas)
                if motion == "embers":
                    for particle in particles:
                        x = 80 + particle[0] * 340 + math.sin(t + particle[2] * 8) * 5
                        y = 180 + (particle[1] * 420 - t * (15 + particle[3] * 15)) % 420
                        draw.ellipse((x, y, x + 1.2, y + 1.2), fill=(255, 182, 70, int(55 + particle[4] * 115)))
                observed = motion in ["sand", "probe", "signal", "scope", "monitor", "patmos", "embers"]
                if observed:
                    for points in [(58, 150, 58, 140, 75, 140), (425, 140, 442, 140, 442, 150), (58, 537, 58, 547, 75, 547), (425, 547, 442, 547, 442, 537)]:
                        draw.line(points, fill=(182, 219, 207, 86), width=1)
                    if shot["start"] + t >= 4.6:
                        draw.text((65, 145), "SCP / OBSERVATION", font=small, fill=(189, 219, 206, 160))
                        if int(t * 2) % 2 == 0:
                            draw.ellipse((426, 145, 430, 149), fill=(230, 98, 66, 175))
                elif shot["scene"] == 4:
                    draw.text((65, 145), "자료 재구성", font=medium, fill=(215, 216, 204, 155))
                if motion in ["crt", "monitor", "typing", "voting"]:
                    scan = 240 + (t * 35) % 210
                    draw.line((85, scan, 430, scan), fill=(139, 228, 192, 16), width=1)
                if motion in ["document", "scan", "archive"]:
                    scan = 205 + progress * 315
                    draw.line((75, scan, 425, scan), fill=(231, 221, 175, 17), width=1)
                if motion == "network":
                    for i in range(8):
                        px = 90 + i * 44
                        py = 460 + math.sin(t + i * 0.6) * 9
                        draw.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(139, 211, 186, 125))
                        if i:
                            draw.line((px - 44, 460 + math.sin(t + (i - 1) * 0.6) * 9, px, py), fill=(139, 211, 186, 55), width=1)
                if motion == "typing" and int(t * 2) % 2 == 0:
                    draw.line((375, 460, 375, 471), fill=(187, 231, 204, 140), width=1)
                if motion in ["sand", "probe", "signal", "scope"]:
                    for particle in particles:
                        px = (particle[0] * 600 - t * (22 + particle[2] * 40)) % 600 - 30
                        py = (particle[1] * 1030 + math.sin(t + particle[3] * 6) * 5) % 1030 - 35
                        draw.line((px, py, px + 5, py - 0.8), fill=(214, 192, 149, 28), width=1)
                if motion in ["scope", "probe", "signal"]:
                    cx, cy = 250, 370
                    for points in [(cx - 18, cy, cx - 5, cy), (cx + 5, cy, cx + 18, cy), (cx, cy - 18, cx, cy - 5), (cx, cy + 5, cx, cy + 18)]:
                        draw.line(points, fill=(176, 216, 199, 130), width=1)
                if motion == "probe":
                    vanish = shot["vanish_at"]
                    lost = t >= vanish
                    distance = max(999, round(1480 - 481 * t / vanish))
                    label = "SIGNAL LOST" if lost else f"RANGE {distance:04d} M"
                    draw.rectangle((65, 540, 290, 573), fill=(0, 0, 0, 155))
                    draw.text((76, 547), label, font=medium, fill=(240, 94, 69, 235) if lost else (188, 231, 204, 230))
                    if abs(t - vanish) < 0.08:
                        draw.rectangle((0, 0, 540, 960), fill=(255, 243, 214, 165))
                if motion == "signal":
                    vanish = shot["vanish_at"]
                    active = 100 if t < vanish else 0
                    draw.rectangle((65, 540, 370, 573), fill=(0, 0, 0, 155))
                    draw.text((76, 547), f"ACTIVE UAV {active:03d} / 100", font=medium, fill=(188, 231, 204, 230) if active else (240, 94, 69, 235))
                    if not active:
                        draw.text((250, 370), "SIGNAL LOST", font=large, anchor="mm", fill=(240, 94, 69, 230), stroke_width=1, stroke_fill=(0, 0, 0, 200))
                    if abs(t - vanish) < 0.08:
                        draw.rectangle((0, 0, 540, 960), fill=(255, 243, 214, 165))
                if motion in ["monitor", "patmos"]:
                    scan = 230 + (t * 26) % 230
                    draw.line((85, scan, 430, scan), fill=(132, 224, 183, 24), width=1)
                    if motion == "patmos":
                        draw.rectangle((65, 540, 370, 575), fill=(20, 0, 0, 150))
                        draw.text((76, 547), "PATMOS / STANDBY", font=medium, fill=(243, 145, 117, int(165 + 55 * math.sin(t * 2.5))))
                if motion == "revelation" and 0.44 < progress < 0.7:
                    draw.text((250, 370), "PREPARE", font=large, anchor="mm", fill=(255, 234, 185, int(235 * math.sin((progress - 0.44) / 0.26 * math.pi))), stroke_width=1, stroke_fill=(0, 0, 0, 190))
                pipe.stdin.write(canvas.tobytes())
            pipe.stdin.close()
            if pipe.wait() != 0:
                raise RuntimeError("세로 움직임 레이어 저장 실패: " + number)
        denominator = max(1, frames - 1)
        zoom = "1+0.025*on/" + str(denominator) if shot["id"] % 2 else "1.025-0.025*on/" + str(denominator)
        zoom_filter = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,scale=1296:2304:flags=lanczos,zoompan=z='" + zoom + "':x='iw*0.463-iw/zoom*0.463':y='ih*0.39-ih/zoom*0.39':d=" + str(frames) + ":s=1080x1920:fps=30,setsar=1,settb=AVTB"
        graph = "[0:v]" + zoom_filter + "[base];[1:v]scale=1080:1920:flags=bilinear,format=rgba[fx];"
        args = [ffmpeg, "-y", "-v", "error", "-i", str(image_path), "-i", str(overlay_path)]
        if shot.get("image_end"):
            if not (root / shot["image_end"]).exists():
                raise RuntimeError("소멸 장면 마지막 이미지가 없습니다: " + number)
            args += ["-i", str(root / shot["image_end"])]
            graph = "[0:v]" + zoom_filter + "[before];[2:v]" + zoom_filter + "[after];[before][after]xfade=transition=fade:duration=0.18:offset=" + str(shot["vanish_at"]) + "[base];[1:v]scale=1080:1920:flags=bilinear,format=rgba[fx];"
        if shot["id"] in [4, 5, 15, 16]:
            args += ["-stream_loop", "-1", "-i", str(root / ".production/heat_x_01.mkv"), "-stream_loop", "-1", "-i", str(root / ".production/heat_y_01.mkv")]
            graph += "[2:v]scale=1080:1920,format=gbrp[xmap];[3:v]scale=1080:1920,format=gbrp[ymap];[base]format=gbrp[linear];[linear][xmap][ymap]displace=edge=smear[heated];[heated][fx]overlay=0:0:eof_action=repeat,format=yuv420p[v]"
        else:
            graph += "[base][fx]overlay=0:0:eof_action=repeat,format=yuv420p[v]"
        args += ["-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[v]", "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-profile:v", "baseline", "-level:v", "4.0", "-pix_fmt", "yuv420p", "-bf", "0", "-g", "60", "-threads", "4", "-movflags", "+faststart", str(clip)]
        subprocess.run(args, check=True)
    gif = root / shot["gif"]
    if not gif.exists():
        print("세로형 GIF 저장하는 단계 :: ", number, flush=True)
        subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(clip), "-filter_complex", "fps=10,scale=270:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4", "-loop", "0", str(gif)], check=True)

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
Style: Narration,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,190,0,1
Style: Chapter,Malgun Gothic,34,&H00D3DECF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,7,125,195,330,1
Style: Title,Malgun Gothic,38,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,8,110,190,283,1
Style: End,Malgun Gothic,36,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,1,0,5,110,190,0,1
Style: Credit,Malgun Gothic,22,&H00B9B9B9,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,110,190,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 2,0:00:00.40,0:00:04.60,Title,,0,0,0,,{\\fad(400,600)}SCP 기밀 다큐멘터리 EP.01\\N{\\fs53}SCP-001 · 문지기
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
        events.append((cursor, end, "Narration", "{\\an5\\pos(500,1440)}" + "\\N".join(part)))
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
events.append((duration - 2.05, duration, "End", "{\\pos(500,900)\\fad(250,0)}SECURE. CONTAIN. PROTECT.\\N{\\fs42}확보. 격리. 보호."))
events.append((duration - 2.05, duration, "Credit", "{\\pos(500,1172)}SCP Wiki & authors · CC BY-SA 3.0\\NMusic: Zander Noriega · CC BY 3.0"))
for start, end, style, text in events:
    stamps = []
    for seconds in [start, end]:
        value = round(seconds * 100)
        h, value = divmod(value, 360000)
        m, value = divmod(value, 6000)
        sec, cs = divmod(value, 100)
        stamps.append(f"{h}:{m:02d}:{sec:02d}.{cs:02d}")
    ass += "Dialogue: 1," + stamps[0] + "," + stamps[1] + "," + style + ",,0,0,0,," + text + "\n"
(root / ".production/captions_03.ass").write_text(ass, encoding="utf-8")
(root / "exports/subtitles_03.srt").write_text("\n".join(srt), encoding="utf-8")

mix_path = root / "audio/mix_02.wav"

concat = root / ".production/concat_03.txt"
concat.write_text("\n".join("file '" + (root / s["clip"]).as_posix() + "'\nduration " + str(s["frames"] / fps) for s in project["shots"]), encoding="utf-8")
sequence = root / ".production/sequence_03.mp4"
subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-an", "-c", "copy", str(sequence)], check=True)
final_path = root / "exports/scp_document_ep01_03.mp4"
graph = "[0:v]fade=t=in:st=0:d=0.6,fade=t=out:st=" + str(duration - 3) + ":d=0.8,ass=.production/captions_03.ass[base];[1:v]scale=180:180[logo];[base][logo]overlay=x=410:y=630:enable='gte(t," + str(duration - 2.2) + ")'[v]"
print("인스타그램 완성본 저장하는 단계 :: ", str(final_path), flush=True)
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(sequence), "-loop", "1", "-i", str(root / "references/scp_logo_01.png"), "-i", str(mix_path), "-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[v]", "-map", "2:a:0", "-t", str(duration), "-r", "30", "-fps_mode", "cfr", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-profile:v", "baseline", "-level:v", "4.0", "-pix_fmt", "yuv420p", "-bf", "0", "-g", "60", "-threads", "4", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(final_path)], check=True, cwd=str(root))
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(final_path), "-an", "-c:v", "copy", "-movflags", "+faststart", str(root / "exports/video_only_03.mp4")], check=True)
print("새 편 저장 완료하는 단계 :: ", str(final_path), flush=True)
