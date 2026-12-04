import json
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / "scp_document/spc_000"
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sample_rate = 48000
full = np.zeros(sample_rate * 210, dtype=np.float64)
captions = []
details = []
aliases = {"SCP-173": "에스씨피 일칠삼", "SCP-001": "에스씨피 공공일", "모토42": "모토 포티투", "9000번대": "구천 번대", "SCP": "에스씨피"}
for scene in project["scenes"]:
    number = str(scene["id"]).zfill(2)
    text = " ".join(scene["lines"])
    spoken = text
    for original, pronunciation in aliases.items():
        spoken = spoken.replace(original, pronunciation)
    source = root / "audio" / ("scene_" + number + "_source_01.mp3")
    source_srt = root / ".production" / ("scene_" + number + "_source_01.srt")
    (root / "audio" / ("scene_" + number + "_01.txt")).write_text(text, encoding="utf-8")
    if not source.exists() or source.stat().st_size < 1000:
        print("새 편 나레이션 생성하는 단계 :: ", number, flush=True)
        for attempt in range(3):
            if attempt:
                print("나레이션 연결 재시도하는 단계 :: ", number, attempt + 1, flush=True)
                time.sleep(3)
            result = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", project["voice"]["name"], "--pitch=" + project["voice"]["pitch"], "--rate=" + project["voice"]["rate"], "--text", spoken, "--write-media", str(source), "--write-subtitles", str(source_srt)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode == 0 and source.exists() and source.stat().st_size > 1000 and source_srt.exists() and source_srt.stat().st_size:
                break
            source.unlink(missing_ok=True)
        else:
            raise RuntimeError("나레이션 생성 실패: " + number + " " + result.stderr.decode("utf-8", errors="replace")[-1200:])
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(source), "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], check=True, stdout=subprocess.PIPE).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    active = np.flatnonzero(np.abs(audio) > 0.0035)
    first = max(0, active[0] - 2400)
    last = min(len(audio), active[-1] + 4800)
    audio = audio[first:last]
    available = scene["end"] - scene["start"] - 1.0
    tempo = max(1.0, len(audio) / sample_rate / available)
    effects = "atempo=" + str(tempo) + ",highpass=f=60,lowpass=f=11000,equalizer=f=150:t=q:w=0.8:g=1.2,loudnorm=I=-18:TP=-2:LRA=8"
    raw = subprocess.run([ffmpeg, "-v", "error", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "-i", "pipe:0", "-af", effects, "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], input=(audio * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    duration = len(audio) / sample_rate
    offset = round((scene["start"] + 0.4) * sample_rate)
    full[offset:offset + len(audio)] += audio
    output_path = root / "audio" / ("scene_" + number + "_01.wav")
    with wave.open(str(output_path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes((audio * 32767).astype(np.int16).tobytes())
    blocks = re.split(r"\n\s*\n", source_srt.read_text(encoding="utf-8").strip())
    line_number = 0
    for block in blocks:
        pieces = block.splitlines()
        if len(pieces) < 3 or " --> " not in pieces[1]:
            continue
        values = []
        for stamp in pieces[1].split(" --> "):
            h, m, sec = stamp.replace(",", ".").split(":")
            values.append(int(h) * 3600 + int(m) * 60 + float(sec))
        caption = " ".join(pieces[2:])
        for original, pronunciation in aliases.items():
            caption = caption.replace(pronunciation, original)
        line_number += 1
        start = max(scene["start"] + 0.4, scene["start"] + 0.4 + (values[0] - first / sample_rate) / tempo)
        end = min(scene["end"] - 0.2, scene["start"] + 0.4 + (values[1] - first / sample_rate) / tempo)
        if end > start:
            captions.append({"scene": scene["id"], "line": line_number, "start": round(start, 3), "end": round(end, 3), "text": caption})
    details.append({"scene": scene["id"], "voice": project["voice"]["name"], "pitch": project["voice"]["pitch"], "rate": project["voice"]["rate"], "tempo_fit": round(tempo, 4), "speech_start": scene["start"] + 0.4, "speech_end": round(scene["start"] + 0.4 + duration, 3), "caption_count": line_number, "file": "audio/scene_" + number + "_01.wav"})
    print("장면 나레이션 저장하는 단계 :: ", number, round(duration, 3), round(tempo, 3), flush=True)

output_path = root / "audio/narration_01.wav"
with wave.open(str(output_path), "wb") as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(output_path), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/narration_01.mp3")], check=True)
(root / ".production/captions_01.json").write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding="utf-8")
(root / ".production/narration_timing_01.json").write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
for shot in project["shots"]:
    if "start_line" in shot:
        candidate = next(c for c in captions if c["scene"] == shot["scene"] and c["line"] == shot["start_line"])
        shot["start"] = candidate["start"] - 0.1
for i, shot in enumerate(project["shots"]):
    shot["start"] = round(shot["start"] * 30) / 30
    shot["end"] = round(project["shots"][i + 1]["start"] * 30) / 30 if i + 1 < len(project["shots"]) else 210
    shot["frames"] = round((shot["end"] - shot["start"]) * 30)
    if shot["frames"] <= 0:
        raise RuntimeError("장면 시작 시점이 겹칩니다: " + str(shot["id"]))
(root / "project_01.json").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
print("전체 나레이션 저장하는 단계 :: ", str(output_path), flush=True)
