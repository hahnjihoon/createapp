import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root = Path(__file__).resolve().parents[2] / "scp_document" / "scp_001"
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height, fps = 1280, 720, 24
font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 13)
font_small = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 11)

for axis in ["x", "y"]:
    path = root / ".production" / ("heat_" + axis + "_01.mkv")
    if not path.exists():
        pipe = subprocess.Popen([ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "gray", "-video_size", "640x360", "-framerate", "12", "-i", "pipe:0", "-c:v", "ffv1", "-level", "3", str(path)], stdin=subprocess.PIPE)
        yy, xx = np.mgrid[0:360, 0:640]
        wing = np.exp(-((yy - 125) / 105) ** 4) * (1 - np.exp(-((xx - 320) / 65) ** 8))
        for frame in range(96):
            phase = frame / 12 * 2 * np.pi
            displacement = 128 + wing * (2.2 * np.sin(yy * 0.13 + phase * 2) + 1.4 * np.sin(xx * 0.05 - phase * 3))
            if axis == "y":
                displacement = 128 + wing * (2 * np.sin(xx * 0.085 + phase * 2) + np.sin(yy * 0.035 - phase))
            pipe.stdin.write(np.clip(displacement, 0, 255).astype(np.uint8).tobytes())
        pipe.stdin.close()
        if pipe.wait() != 0:
            raise RuntimeError("열기 효과 저장 실패: " + axis)

for shot in project["shots"]:
    image = root / shot["image"]
    if not image.exists():
        continue
    clip = root / shot["clip"]
    number = str(shot["id"]).zfill(2)
    duration = shot["end"] - shot["start"]
    frames = round(duration * fps)
    motion = shot["motion"]
    overlay = root / ".production" / ("overlay_" + number + "_01.mov")
    if not clip.exists():
        print("장면 움직임 만드는 단계 :: ", number, motion, flush=True)
        if not overlay.exists():
            rng = np.random.default_rng(4100 + shot["id"])
            particles = rng.random((90, 6))
            pipe = subprocess.Popen([ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", "640x360", "-framerate", "12", "-i", "pipe:0", "-c:v", "qtrle", "-pix_fmt", "argb", str(overlay)], stdin=subprocess.PIPE)
            for frame in range(round(duration * 12)):
                t = frame / 12
                progress = t / duration
                canvas = Image.new("RGBA", (640, 360), (0, 0, 0, 0))
                draw = ImageDraw.Draw(canvas)
                if motion in ["scan", "archive", "revelation"]:
                    for particle in particles[:42]:
                        x = (particle[0] * 640 + t * (4 + particle[2] * 9)) % 640
                        y = (particle[1] * 360 - t * (1 + particle[3] * 2)) % 360
                        a = int(20 + particle[4] * 60)
                        draw.ellipse((x, y, x + 1.1, y + 1.1), fill=(255, 221, 176, a))
                    if motion == "scan":
                        x = -65 + progress * 770
                        draw.rectangle((x, 0, x + 45, 360), fill=(214, 231, 211, 8))
                        draw.line((x + 45, 0, x + 45, 360), fill=(202, 224, 204, 32), width=1)
                if motion in ["sand", "probe", "signal", "scope", "embers"]:
                    for particle in particles:
                        x = (particle[0] * 700 - t * (35 + particle[2] * 50)) % 700 - 30
                        y = (particle[1] * 400 + math.sin(t * 1.1 + particle[3] * 6) * 5) % 400 - 20
                        draw.line((x, y, x + 3 + particle[4] * 7, y - 0.6), fill=(208, 186, 145, int(12 + particle[5] * 30)), width=1)
                if motion == "embers":
                    for particle in particles[:40]:
                        x = particle[0] * 640 + math.sin(t * 1.8 + particle[2] * 9) * 7
                        y = (particle[1] * 400 - t * (17 + particle[3] * 28)) % 400 - 20
                        radius = 0.6 + particle[4] * 0.9
                        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(255, 180, 73, int(75 + particle[5] * 125)))
                if motion == "forest":
                    fog = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
                    fog_draw = ImageDraw.Draw(fog)
                    for particle in particles[:12]:
                        x = (particle[0] * 440 + t * (3 + particle[2] * 3)) % 440 - 60
                        y = 70 + particle[1] * 100 + math.sin(t * 0.5 + particle[2] * 6) * 6
                        fog_draw.ellipse((x - 65, y - 10, x + 65, y + 12), fill=(180, 215, 190, 8))
                    canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(12)).resize((640, 360)))
                    draw = ImageDraw.Draw(canvas)
                    for particle in particles[:35]:
                        x = (particle[0] * 640 + math.sin(t * 0.6 + particle[2] * 5) * 12) % 640
                        y = (particle[1] * 360 - t * (2 + particle[3] * 4)) % 360
                        draw.ellipse((x, y, x + 1.3, y + 1.3), fill=(221, 238, 157, int(35 + 65 * (0.5 + 0.5 * math.sin(t * 2 + particle[4] * 9)))))
                observed = motion in ["probe", "signal", "scope", "monitor", "patmos", "embers", "sand"]
                color = (181, 215, 204, 145) if motion != "patmos" else (230, 160, 147, 155)
                if observed:
                    draw.line((18, 34, 18, 18, 42, 18), fill=color, width=1)
                    draw.line((598, 18, 622, 18, 622, 34), fill=color, width=1)
                    draw.line((18, 326, 18, 342, 42, 342), fill=color, width=1)
                    draw.line((598, 342, 622, 342, 622, 326), fill=color, width=1)
                    draw.text((30, 25), "SITE 0 / OBSERVATION", font=font_small, fill=color)
                    seconds = int(shot["start"] + t)
                    draw.text((491, 25), f"00:{seconds // 60:02d}:{seconds % 60:02d}", font=font_small, fill=color)
                    if int(t * 2) % 2 == 0:
                        draw.ellipse((473, 28, 477, 32), fill=(224, 78, 55, 180))
                    if motion in ["scope", "probe", "signal"]:
                        cx, cy = 320, 170
                        draw.line((cx - 18, cy, cx - 5, cy), fill=color)
                        draw.line((cx + 5, cy, cx + 18, cy), fill=color)
                        draw.line((cx, cy - 18, cx, cy - 5), fill=color)
                        draw.line((cx, cy + 5, cx, cy + 18), fill=color)
                if motion == "probe":
                    lost = t >= shot.get("vanish_at", duration * 0.72)
                    distance = max(999, round(1480 - 481 * t / shot.get("vanish_at", duration * 0.72)))
                    caption = "SIGNAL LOST" if lost else f"RANGE {distance:04d} M"
                    draw.rectangle((28, 294, 200, 316), fill=(0, 0, 0, 115))
                    draw.text((36, 298), caption, font=font, fill=(240, 91, 66, 240) if lost else (181, 230, 201, 225))
                    if abs(t - shot.get("vanish_at", duration * 0.72)) < 0.1:
                        draw.rectangle((0, 0, 640, 360), fill=(255, 245, 211, 150))
                    if lost:
                        for row in range(0, 360, 7):
                            draw.line((0, row, 640, row), fill=(210, 225, 221, int(10 + 7 * math.sin(row + frame))), width=1)
                if motion == "signal":
                    active = 100 if t < shot.get("vanish_at", duration * 0.58) else 0
                    caption = f"ACTIVE UAV {active:03d} / 100"
                    draw.rectangle((28, 294, 230, 316), fill=(0, 0, 0, 115))
                    draw.text((36, 298), caption, font=font, fill=(181, 230, 201, 225) if active else (240, 91, 66, 240))
                    if abs(t - shot.get("vanish_at", duration * 0.58)) < 0.1:
                        draw.rectangle((0, 0, 640, 360), fill=(255, 241, 200, 195))
                    if not active:
                        draw.text((234, 176), "SIGNAL LOST", font=font, fill=(235, 100, 69, 235))
                if motion in ["monitor", "patmos"]:
                    scan = 45 + (t * 38) % 215
                    draw.line((145, scan, 487, scan), fill=(111, 220, 173, 22), width=1)
                    if motion == "patmos":
                        alpha = int(130 + 60 * math.sin(t * 2.5))
                        draw.rectangle((30, 291, 240, 317), fill=(30, 0, 0, 120))
                        draw.text((38, 298), "PATMOS / STANDBY", font=font, fill=(243, 143, 115, alpha))
                if motion == "revelation" and 0.44 < progress < 0.7:
                    draw.text((262, 158), "PREPARE", font=font, fill=(255, 235, 183, int(235 * math.sin((progress - 0.44) / 0.26 * math.pi))))
                pipe.stdin.write(canvas.tobytes())
            pipe.stdin.close()
            if pipe.wait() != 0:
                raise RuntimeError("움직임 레이어 저장 실패: " + number)
        denominator = max(1, frames - 1)
        zoom = "1+0.065*on/" + str(denominator) if shot["id"] % 2 else "1.065-0.065*on/" + str(denominator)
        zoom_filter = "scale=1536:864:flags=lanczos,zoompan=z='" + zoom + "':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=" + str(frames) + ":s=1280x720:fps=24,format=gbrp"
        base = "[0:v]" + zoom_filter + "[base];[1:v]scale=1280:720:flags=bilinear,format=rgba[fx];"
        args = [ffmpeg, "-y", "-v", "error", "-i", str(image), "-i", str(overlay)]
        if shot.get("image_end"):
            args += ["-i", str(root / shot["image_end"])]
            base = "[0:v]" + zoom_filter + "[before];[2:v]" + zoom_filter + "[after];[before][after]xfade=transition=fade:duration=0.18:offset=" + str(shot["vanish_at"]) + "[base];[1:v]scale=1280:720:flags=bilinear,format=rgba[fx];"
        if shot["id"] in [4, 5, 15, 16]:
            args += ["-stream_loop", "-1", "-i", str(root / ".production/heat_x_01.mkv"), "-stream_loop", "-1", "-i", str(root / ".production/heat_y_01.mkv")]
            base += "[2:v]scale=1280:720,format=gbrp[xmap];[3:v]scale=1280:720,format=gbrp[ymap];[base][xmap][ymap]displace=edge=smear[heat];[heat][fx]overlay=0:0:shortest=1,format=yuv420p[v]"
        else:
            base += "[base][fx]overlay=0:0:shortest=1,format=yuv420p[v]"
        args += ["-filter_complex_threads", "1", "-filter_complex", base, "-map", "[v]", "-frames:v", str(frames), "-an", "-c:v", "libx264", "-profile:v", "baseline", "-level:v", "3.1", "-preset", "veryfast", "-crf", "19", "-g", "48", "-bf", "0", "-threads", "4", "-movflags", "+faststart", str(clip)]
        subprocess.run(args, check=True)
    gif = root / shot["gif"]
    if not gif.exists():
        print("장면 GIF 저장하는 단계 :: ", number, flush=True)
        subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(clip), "-filter_complex", "fps=10,scale=480:270:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4", "-loop", "0", str(gif)], check=True)

if "--final" not in sys.argv:
    sys.exit(0)
missing = [s["image"] for s in project["shots"] if not (root / s["clip"]).exists()]
if missing:
    raise RuntimeError("완료되지 않은 장면: " + ", ".join(missing))

captions = json.loads((root / ".production/captions_01.json").read_text(encoding="utf-8"))
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narration,Malgun Gothic,29,&H00FFFFFF,&H000000FF,&H00101010,&H70000000,-1,0,0,0,100,100,0,0,1,2,1,2,80,80,43,1
Style: Chapter,Malgun Gothic,26,&H00CAD9D0,&H000000FF,&H00101010,&H80000000,-1,0,0,0,100,100,1,0,1,1,1,7,48,48,96,1
Style: Title,Malgun Gothic,42,&H00FFFFFF,&H000000FF,&H00101010,&H80000000,-1,0,0,0,100,100,1,0,1,2,1,8,50,50,105,1
Style: End,Malgun Gothic,31,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,1,0,5,40,40,0,1
Style: Credit,Malgun Gothic,16,&H00B9B9B9,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,40,40,12,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 2,0:00:00.40,0:00:04.60,Title,,0,0,0,,{\\fad(500,700)}SCP 기밀 다큐멘터리 EP.01\\N{\\fs29}SCP-001 · 문지기
Dialogue: 4,0:02:28.10,0:02:30.00,End,,0,0,0,,{\\pos(640,385)\\fad(300,0)}SECURE. CONTAIN. PROTECT.\\N{\\fs26}확보. 격리. 보호.
Dialogue: 4,0:02:28.10,0:02:30.00,Credit,,0,0,0,,Based on DrClef / SCP Wiki · CC BY-SA 3.0 | Music: Zander Noriega · CC BY 3.0
"""
srt = []
number = 1
events = []
for caption in captions:
    rows = []
    row = ""
    for word in caption["text"].split():
        if row and len(row) + len(word) + 1 > 37:
            rows.append(row)
            row = word
        else:
            row = (row + " " + word).strip()
    if row:
        rows.append(row)
    parts = [rows[i:i + 2] for i in range(0, len(rows), 2)]
    weights = [len("".join(part)) for part in parts]
    cursor = caption["start"]
    for part, weight in zip(parts, weights):
        end = cursor + (caption["end"] - caption["start"]) * weight / sum(weights)
        events.append((cursor, end, "Narration", "\\N".join(part)))
        stamps = []
        for seconds in [cursor, end]:
            value = round(seconds * 1000)
            h, value = divmod(value, 3600000)
            m, value = divmod(value, 60000)
            sec, ms = divmod(value, 1000)
            stamps.append(f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}")
        srt.append(str(number) + "\n" + stamps[0] + " --> " + stamps[1] + "\n" + "\n".join(part) + "\n")
        cursor = end
        number += 1
for scene in project["scenes"][1:]:
    events.append((scene["start"] + 0.2, scene["start"] + 3, "Chapter", "{\\fad(250,550)}" + str(scene["id"]).zfill(2) + "  " + scene["title"]))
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

music = root / "audio/music_01.wav"
if not music.exists():
    subprocess.run([ffmpeg, "-y", "-v", "error", "-stream_loop", "-1", "-i", str(root / "references/black_drought_source_01.mp3"), "-t", "150", "-af", "loudnorm=I=-29:TP=-6:LRA=8,afade=t=in:st=0:d=3,afade=t=out:st=146:d=4", "-ar", "48000", "-ac", "2", str(music)], check=True)
mix = root / "audio/mix_01.wav"
if not mix.exists():
    print("나레이션과 배경음 합치는 단계 :: ", str(mix), flush=True)
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(root / "audio/narration_01.wav"), "-i", str(music), "-filter_complex", "[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.018:ratio=5:attack=15:release=350[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=disabled[a]", "-map", "[a]", "-t", "150", "-ar", "48000", "-ac", "2", str(mix)], check=True)
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(mix), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/mix_01.mp3")], check=True)

concat = root / ".production/concat_01.txt"
concat.write_text("\n".join("file '" + (root / s["clip"]).as_posix() + "'\nduration " + str(s["end"] - s["start"]) for s in project["shots"]), encoding="utf-8")
sequence = root / ".production/sequence_01.mp4"
subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-an", "-c", "copy", str(sequence)], check=True)
final = root / "exports/scp_document_ep01_01.mp4"
print("다큐 완성본 저장하는 단계 :: ", str(final), flush=True)
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(sequence), "-loop", "1", "-i", str(root / "references/scp_logo_01.png"), "-i", str(mix), "-filter_complex_threads", "1", "-filter_complex", "[0:v]fade=t=in:st=0:d=0.7,fade=t=out:st=147.1:d=0.8,ass=.production/captions_01.ass[base];[1:v]scale=128:128[logo];[base][logo]overlay=x=(W-w)/2:y=215:enable='gte(t,148)'[v]", "-map", "[v]", "-map", "2:a:0", "-t", "150", "-r", "24", "-fps_mode", "cfr", "-c:v", "libx264", "-profile:v", "baseline", "-level:v", "3.1", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "19", "-g", "48", "-bf", "0", "-threads", "4", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(final)], check=True, cwd=str(root))
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(final), "-an", "-c:v", "copy", "-movflags", "+faststart", str(root / "exports/video_only_01.mp4")], check=True)
print("전체 저장 완료하는 단계 :: ", str(final), flush=True)
