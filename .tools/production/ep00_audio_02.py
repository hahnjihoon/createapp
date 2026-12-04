import json
import re
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / "scp_document/spc_000"
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sample_rate = 48000
duration = project["duration_seconds"]
sources = []
for scene in project["scenes"]:
    number = str(scene["id"]).zfill(2)
    source = root / "audio" / ("scene_" + number + "_source_01.mp3")
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(source), "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], check=True, stdout=subprocess.PIPE).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    active = np.flatnonzero(np.abs(audio) > 0.0035)
    first = max(0, active[0] - 2400)
    last = min(len(audio), active[-1] + 4800)
    sources.append({"scene": scene, "audio": audio[first:last], "trim": first / sample_rate})

tempo = sum(len(s["audio"]) / sample_rate for s in sources) / (duration - 3.6 - len(sources) * 0.55)
full = np.zeros(round(sample_rate * duration), dtype=np.float64)
captions = []
details = []
cursor = 0.0
aliases = {"에스씨피 일칠삼": "SCP-173", "에스씨피 공공일": "SCP-001", "모토 포티투": "모토42", "구천 번대": "9000번대", "에스씨피": "SCP"}
for source in sources:
    scene = source["scene"]
    number = str(scene["id"]).zfill(2)
    scene.setdefault("nominal_start", scene["start"])
    scene.setdefault("nominal_end", scene["end"])
    scene["start"] = round(cursor * 30) / 30
    effects = "atempo=" + str(tempo) + ",highpass=f=60,lowpass=f=11000,equalizer=f=150:t=q:w=0.8:g=1.2,loudnorm=I=-18:TP=-2:LRA=8"
    raw = subprocess.run([ffmpeg, "-v", "error", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "-i", "pipe:0", "-af", effects, "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], input=(source["audio"] * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    start = scene["start"] + 0.3
    end = start + len(audio) / sample_rate
    offset = round(start * sample_rate)
    full[offset:offset + len(audio)] += audio
    output_path = root / "audio" / ("scene_" + number + "_02.wav")
    with wave.open(str(output_path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes((audio * 32767).astype(np.int16).tobytes())
    source_srt = root / ".production" / ("scene_" + number + "_source_01.srt")
    line_number = 0
    for block in re.split(r"\n\s*\n", source_srt.read_text(encoding="utf-8").strip()):
        pieces = block.splitlines()
        if len(pieces) < 3 or " --> " not in pieces[1]:
            continue
        values = []
        for stamp in pieces[1].split(" --> "):
            h, m, sec = stamp.replace(",", ".").split(":")
            values.append(int(h) * 3600 + int(m) * 60 + float(sec))
        text = " ".join(pieces[2:])
        for pronunciation, original in aliases.items():
            text = text.replace(pronunciation, original)
        line_number += 1
        caption_start = max(start, start + (values[0] - source["trim"]) / tempo)
        caption_end = min(end, start + (values[1] - source["trim"]) / tempo)
        if caption_end > caption_start:
            captions.append({"scene": scene["id"], "line": line_number, "start": round(caption_start, 3), "end": round(caption_end, 3), "text": text})
    cursor = end + 0.25
    details.append({"scene": scene["id"], "voice": project["voice"]["name"], "pitch": project["voice"]["pitch"], "rate": project["voice"]["rate"], "tempo_fit": round(tempo, 5), "speech_start": start, "speech_end": round(end, 3), "caption_count": line_number, "file": "audio/scene_" + number + "_02.wav"})
    print("장면별 동일한 속도 적용하는 단계 :: ", number, round(start, 3), round(end, 3), flush=True)

for i, scene in enumerate(project["scenes"]):
    scene["end"] = project["scenes"][i + 1]["start"] if i + 1 < len(project["scenes"]) else duration
for i, shot in enumerate(project["shots"]):
    scene = next(s for s in project["scenes"] if s["id"] == shot["scene"])
    if "start_line" in shot:
        candidate = next(c for c in captions if c["scene"] == shot["scene"] and c["line"] == shot["start_line"])
        shot["start"] = round((candidate["start"] - 0.1) * 30) / 30
    else:
        shot["start"] = scene["start"]
for i, shot in enumerate(project["shots"]):
    shot["end"] = project["shots"][i + 1]["start"] if i + 1 < len(project["shots"]) else duration
    shot["frames"] = round((shot["end"] - shot["start"]) * 30)
    if shot["frames"] <= 0:
        raise RuntimeError("장면 시작 시점이 겹칩니다: " + str(shot["id"]))
project["active_narration"] = "audio/narration_02.wav"
project["active_captions"] = ".production/captions_02.json"
project["voice"]["uniform_tempo_fit"] = round(tempo, 5)
project["voice"]["revision"] = "02"
output_path = root / "audio/narration_02.wav"
with wave.open(str(output_path), "wb") as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(output_path), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/narration_02.mp3")], check=True)
(root / ".production/captions_02.json").write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding="utf-8")
(root / ".production/narration_timing_02.json").write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
(root / "project_01.json").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
print("전체 음성 시간 조정 완료하는 단계 :: ", round(tempo, 5), round(cursor, 3), str(output_path), flush=True)
