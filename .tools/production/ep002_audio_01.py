import json
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / "scp_document/scp_002"
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sample_rate = 48000
duration = project["duration_seconds"]
aliases = {"SCP-002": "에스씨피 공공이", "60세제곱미터": "육십 세제곱미터", "20미터": "이십 미터", "DNA": "디엔에이", "SCP": "에스씨피"}
sources = []
script = [project["title"], project["subtitle"], "기존 쇼츠·릴스용 남성 나레이터", ""]
for scene in project["scenes"]:
    number = str(scene["id"]).zfill(2)
    lines = scene["lines"]
    text = " ".join(lines)
    script.extend(["SCENE " + number + ". " + scene["title"], "\n\n".join(lines), ""])
    spoken = text
    for original, pronunciation in aliases.items():
        spoken = spoken.replace(original, pronunciation)
    (root / "audio" / ("scene_" + number + "_01.txt")).write_text(text, encoding="utf-8")
    source_path = root / "audio" / ("scene_" + number + "_source_01.mp3")
    source_srt = root / ".production" / ("scene_" + number + "_source_01.srt")
    if not source_path.exists() or source_path.stat().st_size < 1000 or not source_srt.exists() or not source_srt.stat().st_size:
        print("살아있는 방 나레이션 생성하는 단계 :: ", number, flush=True)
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
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(source_path), "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], stdout=subprocess.PIPE, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    active = np.flatnonzero(np.abs(audio) > 0.0035)
    first = max(0, active[0] - 2400)
    last = min(len(audio), active[-1] + 4800)
    boundary_records = []
    for block in re.split(r"\n\s*\n", source_srt.read_text(encoding="utf-8").strip()):
        pieces = block.splitlines()
        if len(pieces) < 3 or " --> " not in pieces[1]:
            continue
        values = []
        for stamp in pieces[1].split(" --> "):
            h, m, sec = stamp.replace(",", ".").split(":")
            values.append(int(h) * 3600 + int(m) * 60 + float(sec) - first / sample_rate)
        boundary_records.append({"start": max(0, values[0]), "end": min((last - first) / sample_rate, values[1]), "spoken": " ".join(pieces[2:])})
    records = []
    if len(boundary_records) == len(lines):
        for line, record in zip(lines, boundary_records):
            records.append({"start": record["start"], "end": record["end"], "text": line})
    else:
        transcript = ""
        for record in boundary_records:
            record["char_start"] = len(transcript)
            transcript += re.sub(r"\W", "", record["spoken"])
            record["char_end"] = len(transcript)
        search_cursor = 0
        for line in lines:
            spoken_line = line
            for original, pronunciation in aliases.items():
                spoken_line = spoken_line.replace(original, pronunciation)
            normalized = re.sub(r"\W", "", spoken_line)
            found = transcript.find(normalized, search_cursor)
            if found < 0:
                raise RuntimeError("문장 경계 정렬 실패: " + number + " " + line)
            times = []
            for position, endpoint in [(found, False), (found + len(normalized), True)]:
                record = next((b for b in boundary_records if b["char_start"] < position <= b["char_end"]), boundary_records[0]) if endpoint else next((b for b in boundary_records if b["char_start"] <= position < b["char_end"]), boundary_records[-1])
                fraction = (position - record["char_start"]) / max(1, record["char_end"] - record["char_start"])
                times.append(record["start"] + fraction * (record["end"] - record["start"]))
            records.append({"start": times[0], "end": times[1], "text": line})
            search_cursor = found + len(normalized)
    sources.append({"scene": scene, "audio": audio[first:last], "records": records})

radio_source = root / "audio/radio_source_01.mp3"
if not radio_source.exists() or radio_source.stat().st_size < 1000:
    print("라디오 목소리 생성하는 단계 :: ", project["radio"]["text"], flush=True)
    for attempt in range(3):
        result = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", project["voice"]["name"], "--pitch=" + project["voice"]["pitch"], "--rate=+3%", "--text", project["radio"]["text"], "--write-media", str(radio_source)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode == 0 and radio_source.exists() and radio_source.stat().st_size > 1000:
            break
        radio_source.unlink(missing_ok=True)
        time.sleep(3)
    else:
        raise RuntimeError("라디오 목소리 생성 실패")
raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(radio_source), "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], stdout=subprocess.PIPE, check=True).stdout
radio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
active = np.flatnonzero(np.abs(radio) > 0.0035)
radio = radio[max(0, active[0] - 2400):min(len(radio), active[-1] + 4800)]
raw = subprocess.run([ffmpeg, "-v", "error", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "-i", "pipe:0", "-af", "highpass=f=350,lowpass=f=2800,aecho=0.7:0.35:135|247:0.18|0.1,loudnorm=I=-21:TP=-3:LRA=6", "-f", "s16le", "-ar", str(sample_rate), "-ac", "1", "pipe:1"], input=(radio * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
radio = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
with wave.open(str(root / "audio/radio_01.wav"), "wb") as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes((radio * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(root / "audio/radio_01.wav"), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/radio_01.mp3")], check=True)
radio_extra = len(radio) / sample_rate + 0.65
dramatic_extra = 0.8
budget = duration - len(sources) * 0.35 - (len(sources) - 1) * 0.35 - 3.0 - radio_extra - dramatic_extra
raw_duration = sum(len(s["audio"]) / sample_rate for s in sources)
tempo = max(1.0, raw_duration / budget)
if tempo > 1.12:
    raise RuntimeError("자연스러운 낭독을 위한 대본 조정 필요: " + str(round(raw_duration, 3)))
boundary_count = sum(len(s["records"]) - 1 for s in sources)
pause_samples = round(max(0, (budget - raw_duration / tempo) / boundary_count) * sample_rate)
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
    inserted_samples = 0
    radio_local_start = None
    for i, (current, following) in enumerate(zip(source["records"][:-1], source["records"][1:])):
        boundary = round((current["end"] + following["start"]) / 2 / tempo * sample_rate)
        boundary = max(previous, min(len(audio), boundary))
        chunks.append(audio[previous:boundary])
        if scene["id"] == 6 and i == 0:
            radio_local_start = boundary / sample_rate + inserted_samples / sample_rate + 0.3
            chunks.extend([np.zeros(round(0.3 * sample_rate)), radio, np.zeros(round(0.35 * sample_rate))])
            inserted_samples += len(radio) + round(0.65 * sample_rate)
        if scene["id"] == 7 and i == 4:
            chunks.append(np.zeros(round(dramatic_extra * sample_rate)))
            inserted_samples += round(dramatic_extra * sample_rate)
        chunks.append(np.zeros(pause_samples))
        inserted_samples += pause_samples
        previous = boundary
    chunks.append(audio[previous:])
    audio = np.concatenate(chunks)
    start = scene["start"] + 0.35
    end = start + len(audio) / sample_rate
    offset = round(start * sample_rate)
    if offset + len(audio) > len(full):
        raise RuntimeError("전체 나레이션이 영상 길이를 초과했습니다.")
    full[offset:offset + len(audio)] += audio
    with wave.open(str(root / "audio" / ("scene_" + number + "_01.wav")), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes((audio * 32767).astype(np.int16).tobytes())
    for i, record in enumerate(source["records"]):
        extra = (radio_extra if scene["id"] == 6 and i >= 1 else 0) + (dramatic_extra if scene["id"] == 7 and i >= 5 else 0)
        captions.append({"scene": scene["id"], "line": i + 1, "start": round(start + record["start"] / tempo + i * pause + extra, 3), "end": round(min(end, start + record["end"] / tempo + i * pause + extra), 3), "text": record["text"], "type": "narration"})
    if radio_local_start is not None:
        project["radio"]["start"] = round(start + radio_local_start, 3)
        project["radio"]["end"] = round(start + radio_local_start + len(radio) / sample_rate, 3)
        captions.append({"scene": 6, "line": 0, "start": project["radio"]["start"], "end": project["radio"]["end"], "text": "[라디오] " + project["radio"]["text"], "type": "radio"})
    cursor = end + 0.35
    details.append({"scene": scene["id"], "voice": project["voice"]["name"], "tempo_fit": round(tempo, 5), "speech_start": start, "speech_end": round(end, 3), "extra_sentence_pause": round(pause, 4), "file": "audio/scene_" + number + "_01.wav"})
    print("장면 음성 저장하는 단계 :: ", number, round(start, 3), round(end, 3), flush=True)
captions.sort(key=lambda c: c["start"])
for i, scene in enumerate(project["scenes"]):
    scene["end"] = project["scenes"][i + 1]["start"] if i + 1 < len(project["scenes"]) else duration
for shot in project["shots"]:
    scene = next(s for s in project["scenes"] if s["id"] == shot["scene"])
    if shot.get("start_mode") == "radio":
        shot["start"] = round((project["radio"]["start"] - 0.2) * 30) / 30
    elif "start_line" in shot:
        candidate = next(c for c in captions if c["scene"] == shot["scene"] and c["line"] == shot["start_line"])
        shot["start"] = round((candidate["start"] - 0.1 + shot.get("start_offset", 0)) * 30) / 30
    else:
        shot["start"] = scene["start"]
for i, shot in enumerate(project["shots"]):
    shot["end"] = project["shots"][i + 1]["start"] if i + 1 < len(project["shots"]) else duration
    shot["frames"] = round((shot["end"] - shot["start"]) * 30)
    if shot["frames"] <= 0:
        raise RuntimeError("장면 시작 시점이 겹칩니다: " + str(shot["id"]))
    if shot.get("end_transition") == "vanish":
        shot["vanish_at"] = max(0.6, shot["end"] - shot["start"] - 0.65)
    if shot.get("end_transition") == "open":
        shot["open_at"] = max(0.5, shot["end"] - shot["start"] - 5.2)
project["active_narration"] = "audio/narration_01.wav"
project["active_captions"] = ".production/captions_01.json"
project["active_script"] = "narration_script_01.txt"
project["voice"]["uniform_tempo_fit"] = round(tempo, 5)
project["voice"]["extra_sentence_pause_seconds"] = round(pause, 4)
with wave.open(str(root / "audio/narration_01.wav"), "wb") as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(root / "audio/narration_01.wav"), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/narration_01.mp3")], check=True)
(root / "narration_script_01.txt").write_text("\n\n".join(script), encoding="utf-8")
(root / ".production/captions_01.json").write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding="utf-8")
(root / ".production/narration_timing_01.json").write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
(root / "project_01.json").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
print("살아있는 방 나레이션 완료하는 단계 :: ", round(raw_duration, 3), round(tempo, 5), round(pause, 4), flush=True)
