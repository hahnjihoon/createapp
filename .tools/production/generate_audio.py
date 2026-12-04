import json
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / "my_husbands_funeral"
project = json.loads((root / "project.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sample_rate = 48000
timeline = []
full_track = np.zeros(sample_rate * 120, dtype=np.float64)

for scene in project["scenes"]:
    scene_lines = [line for line in project["lines"] if line["scene"] == scene["id"]]
    decoded = []
    for line in scene_lines:
        character = project["characters"][line["speaker"]]
        stem = line["id"] + "_" + line["speaker"]
        mp3 = root / "audio" / "lines" / (stem + ".mp3")
        if not mp3.exists() or mp3.stat().st_size < 1000:
            print("대사 음성 생성하는 단계 :: ", stem, flush=True)
            subprocess.run([sys.executable, "-m", "edge_tts", "--voice", character["voice"], "--rate=" + character["rate"], "--pitch=" + character["pitch"], "--text", line["text"], "--write-media", str(mp3)], check=True)
        effects = "highpass=f=90,lowpass=f=14000"
        if line.get("phone"):
            effects = "highpass=f=400,lowpass=f=3000,volume=1.15"
        raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(mp3), "-af", effects, "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], check=True, stdout=subprocess.PIPE).stdout
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
        active = np.flatnonzero(np.abs(samples) > 0.007)
        if not len(active):
            raise RuntimeError("음성 데이터가 없습니다: " + stem)
        samples = samples[max(0, active[0] - 2400):min(len(samples), active[-1] + 4800)]
        peak = np.max(np.abs(samples))
        samples *= min(1.6, 0.83 / peak)
        decoded.append((line, samples))
    duration = scene["end"] - scene["start"]
    lead = 1.1 if scene["id"] < 5 else 0.3
    tail = 2.2 if scene["id"] < 5 else 2.5
    gap = 0.42 if scene["id"] < 5 else 0.27
    total = sum(len(samples) / sample_rate for _, samples in decoded)
    available = duration - lead - tail - gap * (len(decoded) - 1)
    speed = max(1.0, total / available)
    if speed > 1.0:
        adjusted = []
        for line, samples in decoded:
            raw = subprocess.run([ffmpeg, "-v", "error", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "-i", "pipe:0", "-af", "atempo=" + str(speed), "-f", "s16le", "pipe:1"], input=(samples * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
            adjusted.append((line, np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768))
        decoded = adjusted
    total = sum(len(samples) / sample_rate for _, samples in decoded)
    surplus = max(0, duration - lead - tail - gap * (len(decoded) - 1) - total)
    extra_gap = min(1.3, surplus / max(1, len(decoded) - 1))
    cursor = scene["start"] + lead
    for line, samples in decoded:
        start = round(cursor, 3)
        end = round(start + len(samples) / sample_rate, 3)
        stem = line["id"] + "_" + line["speaker"]
        wav = root / "audio" / "lines" / (stem + ".wav")
        with wave.open(str(wav), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(sample_rate)
            output.writeframes((samples * 32767).astype(np.int16).tobytes())
        offset = round(start * sample_rate)
        full_track[offset:offset + len(samples)] += samples
        timeline.append({**line, "name": project["characters"][line["speaker"]]["name"], "start": start, "end": end, "wav": "audio/lines/" + stem + ".wav", "mp3": "audio/lines/" + stem + ".mp3"})
        cursor = end + gap + extra_gap
    print("장면 음성 배치하는 단계 :: ", scene["id"], round(speed, 3), round(cursor, 2), flush=True)

for scene in project["scenes"]:
    samples = full_track[scene["start"] * sample_rate:scene["end"] * sample_rate]
    wav = root / "audio" / "scenes" / ("scene_" + str(scene["id"]).zfill(2) + ".wav")
    with wave.open(str(wav), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes((np.clip(samples, -1, 1) * 32767).astype(np.int16).tobytes())

wav = root / "audio" / "dialogue_120s.wav"
with wave.open(str(wav), "wb") as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes((np.clip(full_track, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(wav), "-codec:a", "libmp3lame", "-b:a", "192k", str(root / "audio" / "dialogue_120s.mp3")], check=True)
(root / "script" / "edit" / "dialogue_timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
print("전체 음성 저장하는 단계 :: ", str(wav), flush=True)
