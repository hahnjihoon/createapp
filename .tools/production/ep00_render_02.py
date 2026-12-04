import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root = Path(__file__).resolve().parents[2] / "scp_document/spc_000"
project = json.loads((root / "project_02.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height, fps = 1080, 1920, 30
small = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 12)
medium = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
large = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 27)
logo = Image.open(root / "references/scp_logo_01.png").convert("RGBA").resize((100, 100), Image.Resampling.LANCZOS)

for shot in project["shots"]:
    image_path = root / shot["image"]
    if not image_path.exists():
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
                if motion in ["mist", "corridor", "specimen"]:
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
                observed = motion in ["observation", "monitor", "lab", "specimen", "corridor", "embers"]
                if observed:
                    for points in [(58, 150, 58, 140, 75, 140), (425, 140, 442, 140, 442, 150), (58, 537, 58, 547, 75, 547), (425, 547, 442, 547, 442, 537)]:
                        draw.line(points, fill=(182, 219, 207, 86), width=1)
                    if shot["start"] + t >= 4.6:
                        draw.text((65, 145), "SCP / OBSERVATION", font=small, fill=(189, 219, 206, 160))
                        if int(t * 2) % 2 == 0:
                            draw.ellipse((426, 145, 430, 149), fill=(230, 98, 66, 175))
                elif shot["scene"] in [2, 3]:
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
                if shot["id"] == 5:
                    draw.text((250, 190), "2007년 6월 22일", font=large, anchor="mm", fill=(255, 250, 234, 245), stroke_width=1, stroke_fill=(0, 0, 0, 240))
                if shot["id"] == 6:
                    draw.text((250, 515), "S. S. Walrus / Moto42", font=medium, anchor="mm", fill=(236, 230, 203, 235), stroke_width=1, stroke_fill=(0, 0, 0, 220))
                if shot["id"] == 8:
                    draw.text((250, 190), "최초의 SCP", font=large, anchor="mm", fill=(243, 237, 214, 235), stroke_width=1, stroke_fill=(0, 0, 0, 220))
                if shot["id"] == 11:
                    draw.text((250, 190), "2008년 1월", font=large, anchor="mm", fill=(255, 250, 234, 245), stroke_width=1, stroke_fill=(0, 0, 0, 240))
                if shot["id"] == 12:
                    draw.text((250, 190), "2008년 7월", font=large, anchor="mm", fill=(255, 250, 234, 245), stroke_width=1, stroke_fill=(0, 0, 0, 240))
                if shot["id"] == 13:
                    canvas.alpha_composite(logo, (200, 295))
                    draw = ImageDraw.Draw(canvas)
                    phase = min(2, int(progress * 3))
                    word = ["SECURE", "CONTAIN", "PROTECT"][phase]
                    korean = ["확보", "격리", "보호"][phase]
                    draw.text((250, 445), word, font=large, anchor="mm", fill=(248, 244, 225, 240), stroke_width=1, stroke_fill=(0, 0, 0, 230))
                    draw.text((250, 485), korean, font=large, anchor="mm", fill=(248, 244, 225, 240), stroke_width=1, stroke_fill=(0, 0, 0, 230))
                if shot["id"] == 17:
                    for i, label in enumerate(["English", "한국어", "日本語", "中文"]):
                        alpha = 225 if progress > i * 0.16 else 0
                        draw.text((250, 425 + i * 26), label, font=medium, anchor="mm", fill=(221, 238, 226, alpha), stroke_width=1, stroke_fill=(0, 0, 0, alpha))
                if shot["id"] == 18:
                    draw.text((250, 510), "공동 창작 · 국제 언어권", font=medium, anchor="mm", fill=(238, 232, 209, 230), stroke_width=1, stroke_fill=(0, 0, 0, 220))
                if shot["id"] == 20:
                    draw.text((250, 510), "SERIES 10 / 9000–9999", font=medium, anchor="mm", fill=(221, 238, 226, 235), stroke_width=1, stroke_fill=(0, 0, 0, 220))
                if shot["id"] == 22:
                    positive = 21 + int(progress * 32)
                    negative = 1 + int(progress * 14)
                    draw.rounded_rectangle((110, 330, 390, 448), radius=7, fill=(10, 18, 17, 205), outline=(147, 183, 171, 100), width=1)
                    draw.text((250, 355), "커뮤니티 평가", font=medium, anchor="mm", fill=(239, 236, 218, 240))
                    draw.text((185, 395), "+" + str(positive), font=large, anchor="mm", fill=(167, 222, 180, 240))
                    draw.text((315, 395), "-" + str(negative), font=large, anchor="mm", fill=(230, 143, 125, 240))
                    draw.text((250, 480), "작품 등록 · 평가 · 유지 및 삭제", font=medium, anchor="mm", fill=(235, 232, 216, 235), stroke_width=1, stroke_fill=(0, 0, 0, 220))
                if shot["id"] == 23:
                    label = "정식 위키 콘텐츠" if progress < 0.5 else "별도 팬 창작물"
                    draw.text((250, 510), label, font=large, anchor="mm", fill=(239, 236, 218, 240), stroke_width=1, stroke_fill=(0, 0, 0, 220))
                if shot["id"] == 24:
                    draw.text((250, 510), "단 하나의 공식 설정은 없습니다", font=medium, anchor="mm", fill=(239, 236, 218, 240), stroke_width=1, stroke_fill=(0, 0, 0, 220))
                if shot["id"] == 28:
                    draw.text((250, 180), "NEXT EPISODE", font=large, anchor="mm", fill=(244, 230, 188, 240), stroke_width=1, stroke_fill=(0, 0, 0, 230))
                    draw.text((250, 220), "SCP-001", font=large, anchor="mm", fill=(255, 246, 223, 245), stroke_width=1, stroke_fill=(0, 0, 0, 230))
                    draw.text((250, 495), "THE GATE GUARDIAN", font=medium, anchor="mm", fill=(255, 242, 212, 240), stroke_width=1, stroke_fill=(0, 0, 0, 230))
                    draw.text((250, 530), "문지기", font=large, anchor="mm", fill=(255, 242, 212, 240), stroke_width=1, stroke_fill=(0, 0, 0, 230))
                pipe.stdin.write(canvas.tobytes())
            pipe.stdin.close()
            if pipe.wait() != 0:
                raise RuntimeError("세로 움직임 레이어 저장 실패: " + number)
        denominator = max(1, frames - 1)
        zoom = "1+0.025*on/" + str(denominator) if shot["id"] % 2 else "1.025-0.025*on/" + str(denominator)
        graph = "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,scale=1296:2304:flags=lanczos,zoompan=z='" + zoom + "':x='iw*0.463-iw/zoom*0.463':y='ih*0.39-ih/zoom*0.39':d=" + str(frames) + ":s=1080x1920:fps=30,setsar=1[base];[1:v]scale=1080:1920:flags=bilinear,format=rgba[fx];[base][fx]overlay=0:0:eof_action=repeat,format=yuv420p[v]"
        subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(image_path), "-i", str(overlay_path), "-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[v]", "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-profile:v", "baseline", "-level:v", "4.0", "-pix_fmt", "yuv420p", "-bf", "0", "-g", "60", "-threads", "4", "-movflags", "+faststart", str(clip)], check=True)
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
Dialogue: 2,0:00:00.40,0:00:04.60,Title,,0,0,0,,{\\fad(400,600)}SCP 기밀 다큐멘터리 EP.00\\N{\\fs53}모든 것의 시작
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
(root / ".production/captions_02.ass").write_text(ass, encoding="utf-8")
(root / "exports/subtitles_02.srt").write_text("\n".join(srt), encoding="utf-8")

music_path = root / "audio/music_02.wav"
if not music_path.exists():
    subprocess.run([ffmpeg, "-y", "-v", "error", "-stream_loop", "-1", "-i", str(root / "references/black_drought_source_01.mp3"), "-t", str(duration), "-af", "loudnorm=I=-29:TP=-6:LRA=8,afade=t=in:st=0:d=3,afade=t=out:st=" + str(duration - 4) + ":d=4", "-ar", "48000", "-ac", "2", str(music_path)], check=True)
mix_path = root / "audio/mix_02.wav"
if not mix_path.exists():
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(root / project.get("active_narration", "audio/narration_01.wav")), "-i", str(music_path), "-filter_complex", "[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.018:ratio=5:attack=15:release=350[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=disabled[a]", "-map", "[a]", "-t", str(duration), "-ar", "48000", "-ac", "2", str(mix_path)], check=True)
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(mix_path), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/mix_02.mp3")], check=True)

concat = root / ".production/concat_02.txt"
concat.write_text("\n".join("file '" + (root / s["clip"]).as_posix() + "'\nduration " + str(s["frames"] / fps) for s in project["shots"]), encoding="utf-8")
sequence = root / ".production/sequence_02.mp4"
subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-an", "-c", "copy", str(sequence)], check=True)
final_path = root / "exports/scp_document_ep00_02.mp4"
graph = "[0:v]fade=t=in:st=0:d=0.6,fade=t=out:st=" + str(duration - 3) + ":d=0.8,ass=.production/captions_02.ass[base];[1:v]scale=180:180[logo];[base][logo]overlay=x=410:y=630:enable='gte(t," + str(duration - 2.2) + ")'[v]"
print("인스타그램 완성본 저장하는 단계 :: ", str(final_path), flush=True)
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(sequence), "-loop", "1", "-i", str(root / "references/scp_logo_01.png"), "-i", str(mix_path), "-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[v]", "-map", "2:a:0", "-t", str(duration), "-r", "30", "-fps_mode", "cfr", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-profile:v", "baseline", "-level:v", "4.0", "-pix_fmt", "yuv420p", "-bf", "0", "-g", "60", "-threads", "4", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(final_path)], check=True, cwd=str(root))
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(final_path), "-an", "-c:v", "copy", "-movflags", "+faststart", str(root / "exports/video_only_02.mp4")], check=True)
print("새 편 저장 완료하는 단계 :: ", str(final_path), flush=True)
