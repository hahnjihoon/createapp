import csv
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

root = Path(__file__).resolve().parents[2] / "my_husbands_funeral"
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
project = json.loads((root / "project.json").read_text(encoding="utf-8"))
timeline = json.loads((root / "script/edit/dialogue_timeline.json").read_text(encoding="utf-8"))
fps = project["fps"]
shots = project["shots"]
for shot in shots:
    if "start_line" in shot:
        shot["start"] = next(line["start"] for line in timeline if line["id"] == shot["start_line"]) - 0.1
    shot["start_frame"] = round(shot["start"] * fps)
for index, shot in enumerate(shots):
    shot["end_frame"] = shots[index + 1]["start_frame"] if index + 1 < len(shots) else fps * 120
    shot["frames"] = shot["end_frame"] - shot["start_frame"]
    shot["start"] = shot["start_frame"] / fps
    shot["end"] = shot["end_frame"] / fps
    shot["duration"] = shot["frames"] / fps
    shot["image"] = "images/" + shot["id"] + "_" + shot["name"] + ".png"
    shot["clip"] = "clips/" + shot["id"] + "_" + shot["name"] + ".mp4"
    shot["gif"] = "clips/" + shot["id"] + "_" + shot["name"] + ".gif"

(root / "script/edit/shot_timeline.json").write_text(json.dumps(shots, ensure_ascii=False, indent=2), encoding="utf-8")
with (root / "script/edit/shot_order.csv").open("w", encoding="utf-8-sig", newline="") as output:
    writer = csv.writer(output)
    writer.writerow(["순서", "장면", "시작초", "종료초", "길이초", "이미지", "영상", "움짤"])
    for shot in shots:
        writer.writerow([shot["id"], shot["scene"], round(shot["start"], 3), round(shot["end"], 3), round(shot["duration"], 3), shot["image"], shot["clip"], shot["gif"]])

ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Dialogue,Malgun Gothic,50,&H00FFFFFF,&H000000FF,&H00141414,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,72,72,150,1
Style: Title,Malgun Gothic,76,&H00FFFFFF,&H000000FF,&H00202020,&H90000000,-1,0,0,0,100,100,1,0,1,2,2,8,40,40,90,1
Style: Ending,Malgun Gothic,52,&H00FFFFFF,&H000000FF,&H00141414,&H80000000,-1,0,0,0,100,100,1,0,1,3,1,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 2,0:00:00.00,0:00:04.00,Title,,0,0,0,,{\\fad(500,600)}내 남편의 장례식
Dialogue: 3,0:01:58.60,0:02:00.00,Ending,,0,0,0,,{\\fad(250,0)}― 다음 화에 계속 ―
"""
srt = []
cue_number = 1
for line in timeline:
    rows = []
    row = ""
    for word in line["text"].split():
        if row and len(row) + len(word) + 1 > 19:
            rows.append(row)
            row = word
        else:
            row = (row + " " + word).strip()
    if row:
        rows.append(row)
    parts = [rows[index:index + 2] for index in range(0, len(rows), 2)]
    counts = [len("".join(part).replace(" ", "")) for part in parts]
    start = line["start"]
    for part, count in zip(parts, counts):
        end = start + (line["end"] - line["start"]) * count / sum(counts)
        subtitle_end = min(end + (0.18 if part is parts[-1] else 0), 118.15)
        start_ms = round(start * 1000)
        end_ms = round(subtitle_end * 1000)
        times = []
        ass_times = []
        for milliseconds in [start_ms, end_ms]:
            hours, remaining = divmod(milliseconds, 3600000)
            minutes, remaining = divmod(remaining, 60000)
            seconds, remainder = divmod(remaining, 1000)
            times.append(f"{hours:02d}:{minutes:02d}:{seconds:02d},{remainder:03d}")
            ass_times.append(f"{hours}:{minutes:02d}:{seconds:02d}.{remainder // 10:02d}")
        text = "\n".join(part)
        srt.append(str(cue_number) + "\n" + times[0] + " --> " + times[1] + "\n" + line["name"] + ": " + text + "\n")
        ass_text = "{\\fs30\\c&HBDD9E5&}" + line["name"] + "{\\r}\\N" + "\\N".join(part)
        ass += "Dialogue: 1," + ass_times[0] + "," + ass_times[1] + ",Dialogue,,0,0,0,," + ass_text + "\n"
        start = end
        cue_number += 1
(root / "exports/03_subtitles_ko.srt").write_text("\n".join(srt), encoding="utf-8")
(root / "script/edit/captions.ass").write_text(ass, encoding="utf-8")

for index, shot in enumerate(shots):
    image = root / shot["image"]
    if not image.exists():
        continue
    clip = root / shot["clip"]
    if not clip.exists():
        frames = shot["frames"]
        denominator = max(1, frames - 1)
        if index % 3 == 0:
            zoom = "1+0.065*on/" + str(denominator)
            x = "iw/2-iw/zoom/2"
            y = "ih/2-ih/zoom/2"
        elif index % 3 == 1:
            zoom = "1.065-0.065*on/" + str(denominator)
            x = "iw/2-iw/zoom/2"
            y = "ih/2-ih/zoom/2"
        else:
            zoom = "1.05"
            x = "(iw-iw/zoom)*on/" + str(denominator)
            y = "ih/2-ih/zoom/2"
        vf = "scale=2160:3840:flags=lanczos,zoompan=z='" + zoom + "':x='" + x + "':y='" + y + "':d=" + str(frames) + ":s=1080x1920:fps=" + str(fps) + ",setsar=1,format=yuv420p"
        print("장면 영상 저장하는 단계 :: ", shot["id"], round(shot["duration"], 3), flush=True)
        subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(image), "-vf", vf, "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-threads", "4", "-movflags", "+faststart", str(clip)], check=True)
    gif = root / shot["gif"]
    if not gif.exists():
        print("장면 움짤 저장하는 단계 :: ", shot["id"], flush=True)
        subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(clip), "-filter_complex", "fps=6,scale=270:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4", "-loop", "0", str(gif)], check=True)

if "--final" in sys.argv:
    missing = [shot["image"] for shot in shots if not (root / shot["image"]).exists()]
    if missing:
        raise RuntimeError("장면 이미지가 부족합니다: " + ", ".join(missing))
    concat = root / "script/edit/concat.txt"
    concat.write_text("\n".join("file '" + (root / shot["clip"]).as_posix() + "'" for shot in shots), encoding="utf-8")
    silent = root / "exports/02_video_only_120s.mp4"
    subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", "-an", "-movflags", "+faststart", str(silent)], check=True)
    final = root / "exports/01_final_120s.mp4"
    print("자막과 음성 합치는 단계 :: ", str(final), flush=True)
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(silent), "-i", str(root / "audio/dialogue_120s.wav"), "-vf", "fade=t=in:st=0:d=0.45,fade=t=out:st=119.15:d=0.5,ass=script/edit/captions.ass", "-map", "0:v:0", "-map", "1:a:0", "-t", "120", "-c:v", "libx264", "-crf", "19", "-preset", "fast", "-threads", "4", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-metadata", "title=내 남편의 장례식", "-metadata", "comment=생성 이미지에 카메라 이동을 적용한 모션 슬라이드와 한국어 합성 음성", str(final)], check=True, cwd=str(root))
    print("완성본 저장하는 단계 :: ", str(final), flush=True)
