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
revised = json.loads((root / ".production/script_lines_03.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sample_rate = 48000
duration = 179
project["duration_seconds"] = duration
project["revision"] = "02"
project["subtitle_anchor"] = {"x": 500, "y": 1440, "from_bottom_pixels": 480}
for shot in project["shots"]:
    shot["clip"] = shot["clip"].replace("_01.mp4", "_02.mp4")
    shot["gif"] = shot["gif"].replace("_01.gif", "_02.gif")
aliases = {"SCP-173": "에스씨피 일칠삼", "SCP-001": "에스씨피 공공일", "모토42": "모토 포티투", "9000번대": "구천 번대", "SCP": "에스씨피"}
sources = []
script = [project["title"], "릴스·쇼츠 공용 나레이션 수정본", ""]
for scene, lines in zip(project["scenes"], revised):
    scene.setdefault("original_lines", scene["lines"])
    scene["lines"] = lines
    number = str(scene["id"]).zfill(2)
    text = " ".join(lines)
    script.extend(["SCENE " + number + ". " + scene["title"], "\n\n".join(lines), ""])
    (root / "audio" / ("scene_" + number + "_04.txt")).write_text(text, encoding="utf-8")
    spoken = text
    for original, pronunciation in aliases.items():
        spoken = spoken.replace(original, pronunciation)
    source_path = root / "audio" / ("scene_" + number + "_source_04.mp3")
    source_srt = root / ".production" / ("scene_" + number + "_source_04.srt")
    if not source_path.exists() or source_path.stat().st_size < 1000 or not source_srt.exists() or not source_srt.stat().st_size:
        print("간결한 나레이션 생성하는 단계 :: ", number, flush=True)
        for attempt in range(3):
            if attempt:
                print("나레이션 연결 재시도하는 단계 :: ", number, attempt + 1, flush=True)
                time.sleep(3)
            result = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", project["voice"]["name"], "--pitch=" + project["voice"]["pitch"], "--rate=" + project["voice"]["rate"], "--text", spoken, "--write-media", str(source_path), "--write-subtitles", str(source_srt)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode == 0 and source_path.exists() and source_path.stat().st_size > 1000 and source_srt.exists() and source_srt.stat().st_size:
                break
            source_path.unlink(missing_ok=True)
        else:
            raise RuntimeError("나레이션 생성 실패: " + number + " " + result.stderr.decode("utf-8", errors="replace")[-1000:])
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(source_path), "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], check=True, stdout=subprocess.PIPE).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    active = np.flatnonzero(np.abs(audio) > 0.0035)
    first = max(0, active[0] - 2400)
    last = min(len(audio), active[-1] + 4800)
    records = []
    for block in re.split(r"\n\s*\n", source_srt.read_text(encoding="utf-8").strip()):
        pieces = block.splitlines()
        if len(pieces) < 3 or " --> " not in pieces[1]:
            continue
        values = []
        for stamp in pieces[1].split(" --> "):
            h, m, sec = stamp.replace(",", ".").split(":")
            values.append(int(h) * 3600 + int(m) * 60 + float(sec) - first / sample_rate)
        records.append({"start": max(0, values[0]), "end": min((last - first) / sample_rate, values[1]), "text": lines[len(records)]})
    if len(records) != len(lines):
        raise RuntimeError("문장 수가 맞지 않습니다: " + number)
    sources.append({"scene": scene, "audio": audio[first:last], "records": records})

budget = duration - len(sources) * 0.35 - (len(sources) - 1) * 0.35 - 3.6
raw_duration = sum(len(s["audio"]) / sample_rate for s in sources)
tempo = max(1.0, raw_duration / budget)
boundary_count = sum(len(s["records"]) - 1 for s in sources)
pause = max(0, (budget - raw_duration / tempo) / boundary_count)
pause_samples = round(pause * sample_rate)
pause = pause_samples / sample_rate
full = np.zeros(round(sample_rate * duration), dtype=np.float64)
captions = []
details = []
cursor = 0.0
for source in sources:
    scene = source["scene"]
    number = str(scene["id"]).zfill(2)
    scene["start"] = round(cursor * 30) / 30
    effects = "atempo=" + str(tempo) + ",highpass=f=60,lowpass=f=11000,equalizer=f=150:t=q:w=0.8:g=1.2,loudnorm=I=-18:TP=-2:LRA=8"
    raw = subprocess.run([ffmpeg, "-v", "error", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "-i", "pipe:0", "-af", effects, "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], input=(source["audio"] * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    chunks = []
    previous = 0
    for current, following in zip(source["records"][:-1], source["records"][1:]):
        boundary = round((current["end"] + following["start"]) / 2 / tempo * sample_rate)
        boundary = max(previous, min(len(audio), boundary))
        chunks.extend([audio[previous:boundary], np.zeros(pause_samples)])
        previous = boundary
    chunks.append(audio[previous:])
    audio = np.concatenate(chunks)
    start = scene["start"] + 0.35
    end = start + len(audio) / sample_rate
    offset = round(start * sample_rate)
    if offset + len(audio) > len(full):
        raise RuntimeError("전체 나레이션이 영상 길이를 초과했습니다.")
    full[offset:offset + len(audio)] += audio
    output_path = root / "audio" / ("scene_" + number + "_04.wav")
    with wave.open(str(output_path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes((audio * 32767).astype(np.int16).tobytes())
    for i, record in enumerate(source["records"]):
        captions.append({"scene": scene["id"], "line": i + 1, "start": round(start + record["start"] / tempo + i * pause, 3), "end": round(min(end, start + record["end"] / tempo + i * pause), 3), "text": record["text"]})
    cursor = end + 0.35
    details.append({"scene": scene["id"], "voice": project["voice"]["name"], "pitch": project["voice"]["pitch"], "rate": project["voice"]["rate"], "tempo_fit": round(tempo, 5), "extra_sentence_pause_seconds": round(pause, 4), "speech_start": start, "speech_end": round(end, 3), "caption_count": len(source["records"]), "file": "audio/scene_" + number + "_04.wav"})
    print("간결한 장면 음성 저장하는 단계 :: ", number, round(start, 3), round(end, 3), flush=True)

for i, scene in enumerate(project["scenes"]):
    scene["end"] = project["scenes"][i + 1]["start"] if i + 1 < len(project["scenes"]) else duration
for shot in project["shots"]:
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
project["active_script"] = "script_03.txt"
project["active_narration"] = "audio/narration_04.wav"
project["active_captions"] = ".production/captions_04.json"
project["voice"]["uniform_tempo_fit"] = round(tempo, 5)
project["voice"]["extra_sentence_pause_seconds"] = round(pause, 4)
project["voice"]["revision"] = "04"
output_path = root / "audio/narration_04.wav"
with wave.open(str(output_path), "wb") as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(output_path), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/narration_04.mp3")], check=True)
(root / "script_03.txt").write_text("\n\n".join(script), encoding="utf-8")
(root / ".production/captions_04.json").write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding="utf-8")
(root / ".production/narration_timing_04.json").write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
(root / "project_02.json").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
print("압축 나레이션 완료하는 단계 :: ", round(raw_duration, 3), round(tempo, 5), round(pause, 4), str(output_path), flush=True)
