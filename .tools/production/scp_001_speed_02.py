import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg

root = Path(__file__).resolve().parents[2] / "scp_document/scp_001"
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
speed = 1.1
print("기존 편 속도 조정하는 단계 :: ", speed, flush=True)
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(root / "exports/scp_document_ep01_01.mp4"), "-filter_complex", "[0:v]setpts=(PTS-STARTPTS)/1.1,fps=24[v];[0:a]atempo=1.1,asetpts=PTS-STARTPTS[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "baseline", "-level:v", "3.1", "-pix_fmt", "yuv420p", "-crf", "20", "-threads", "4", "-bf", "0", "-g", "48", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(root / "exports/scp_document_ep01_02.mp4")], check=True)
for stem in ["narration", "mix"]:
    output = root / "audio" / (stem + "_02.wav")
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(root / "audio" / (stem + "_01.wav")), "-af", "atempo=1.1", "-ar", "48000", str(output)], check=True)
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(output), "-c:a", "libmp3lame", "-b:a", "192k", str(output.with_suffix(".mp3"))], check=True)
subtitles = (root / "exports/subtitles_01.srt").read_text(encoding="utf-8")
for match in reversed(list(re.finditer(r"\d\d:\d\d:\d\d,\d\d\d", subtitles))):
    stamp = match.group()
    h, m, seconds = stamp.replace(",", ".").split(":")
    value = round((int(h) * 3600 + int(m) * 60 + float(seconds)) / speed * 1000)
    hh, value = divmod(value, 3600000)
    mm, value = divmod(value, 60000)
    ss, ms = divmod(value, 1000)
    subtitles = subtitles[:match.start()] + f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}" + subtitles[match.end():]
(root / "exports/subtitles_02.srt").write_text(subtitles, encoding="utf-8")
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
project["revision"] = "02"
project["playback_speed"] = speed
project["duration_seconds"] = 150 / speed
project["source_version"] = "01"
project["source_duration_seconds"] = 150
for scene in project["scenes"]:
    scene["start"] /= speed
    scene["end"] /= speed
for shot in project["shots"]:
    shot["start"] /= speed
    shot["end"] /= speed
project["deliverables"] = {"final": "exports/scp_document_ep01_02.mp4", "narration": "audio/narration_02.mp3", "audio_mix": "audio/mix_02.mp3", "subtitles": "exports/subtitles_02.srt"}
(root / "project_02.json").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
(root / "index_02.txt").write_text("SCP-001 문지기 — 10% 빠른 두 번째 버전\n\n완성본: exports/scp_document_ep01_02.mp4\n기존 목소리의 음높이를 유지하고 화면·음성·자막을 함께 1.1배속으로 조정했습니다.\n첫 번째 버전과 원본 이미지·GIF는 그대로 보존했습니다.\n", encoding="utf-8")
print("기존 편 두 번째 버전 저장하는 단계 :: ", str(root / "exports/scp_document_ep01_02.mp4"), flush=True)
