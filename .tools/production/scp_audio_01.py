import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / "scp_document" / "scp_001"
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sample_rate = 48000
full = np.zeros(sample_rate * 150, dtype=np.float64)
captions = []
details = []
for scene in project["scenes"]:
    number = str(scene["id"]).zfill(2)
    text = " ".join(scene["lines"])
    spoken = text.replace("SCP-001", "에스씨피 공공일").replace("SCP", "에스씨피").replace("300미터", "삼백 미터").replace("1킬로미터", "일 킬로미터").replace("100대", "백 대").replace("24시간", "이십사 시간")
    source = root / "audio" / ("scene_" + number + "_source_01.mp3")
    source_srt = root / ".production" / ("scene_" + number + "_source_01.srt")
    (root / "audio" / ("scene_" + number + "_01.txt")).write_text(text, encoding="utf-8")
    if not source.exists() or source.stat().st_size < 1000:
        print("장면 나레이션 생성하는 단계 :: ", number, flush=True)
        subprocess.run([sys.executable, "-m", "edge_tts", "--voice", project["voice"]["name"], "--pitch=" + project["voice"]["pitch"], "--rate=" + project["voice"]["rate"], "--text", spoken, "--write-media", str(source), "--write-subtitles", str(source_srt)], check=True)
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(source), "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], check=True, stdout=subprocess.PIPE).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    active = np.flatnonzero(np.abs(audio) > 0.0035)
    first = max(0, active[0] - 2400)
    last = min(len(audio), active[-1] + 4800)
    audio = audio[first:last]
    available = scene["end"] - scene["start"] - 1.0
    tempo = max(1.0, len(audio) / sample_rate / available)
    raw = subprocess.run([ffmpeg, "-v", "error", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "-i", "pipe:0", "-af", "atempo=" + str(tempo) + ",highpass=f=65,lowpass=f=12500,loudnorm=I=-18:TP=-2:LRA=8", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], input=(audio * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    duration = len(audio) / sample_rate
    offset = round((scene["start"] + 0.4) * sample_rate)
    full[offset:offset + len(audio)] += audio
    path = root / "audio" / ("scene_" + number + "_01.wav")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes((audio * 32767).astype(np.int16).tobytes())
    blocks = re.split(r"\n\s*\n", source_srt.read_text(encoding="utf-8").strip())
    original_lines = iter(scene["lines"])
    for block in blocks:
        pieces = block.splitlines()
        if len(pieces) < 3 or " --> " not in pieces[1]:
            continue
        values = []
        for stamp in pieces[1].split(" --> "):
            h, m, sec = stamp.replace(",", ".").split(":")
            values.append(int(h) * 3600 + int(m) * 60 + float(sec))
        caption = " ".join(pieces[2:])
        caption = caption.replace("에스씨피 공공일", "SCP-001").replace("에스씨피", "SCP").replace("삼백 미터", "300미터").replace("일 킬로미터", "1킬로미터").replace("백 대", "100대").replace("이십사 시간", "24시간")
        start = max(scene["start"] + 0.4, scene["start"] + 0.4 + (values[0] - first / sample_rate) / tempo)
        end = min(scene["end"] - 0.2, scene["start"] + 0.4 + (values[1] - first / sample_rate) / tempo)
        if end > start:
            captions.append({"scene": scene["id"], "start": round(start, 3), "end": round(end, 3), "text": caption})
    details.append({"scene": scene["id"], "voice": project["voice"]["name"], "tempo_fit": round(tempo, 4), "speech_start": scene["start"] + 0.4, "speech_end": round(scene["start"] + 0.4 + duration, 3), "file": "audio/scene_" + number + "_01.wav"})
    print("장면 나레이션 저장하는 단계 :: ", number, round(duration, 3), round(tempo, 3), flush=True)

path = root / "audio/narration_01.wav"
with wave.open(str(path), "wb") as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(path), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/narration_01.mp3")], check=True)
(root / ".production/captions_01.json").write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding="utf-8")
(root / ".production/narration_timing_01.json").write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
print("전체 나레이션 저장하는 단계 :: ", str(path), flush=True)
