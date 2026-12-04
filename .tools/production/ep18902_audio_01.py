import json
import shutil
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / "scp_document/scp_18902"
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sample_rate = 48000
duration = project["duration_seconds"]
aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
sources = []
script = [project["title"], project["subtitle"], "낮고 침착한 남성 나레이터 · 절제된 긴박감", ""]
for scene in project["scenes"]:
    number = str(scene["id"]).zfill(2)
    lines = scene["lines"]
    if not lines:
        sources.append({"scene": scene, "audio": np.zeros(0), "records": []})
        continue
    text = " ".join(lines)
    script.extend(["SCENE " + number + ". " + scene["title"], "\n\n".join(lines), ""])
    spoken = text
    for original, pronunciation in aliases.items():
        spoken = spoken.replace(original, pronunciation)
    (root / "audio" / ("scene_" + number + "_01.txt")).write_text(text, encoding="utf-8")
    source_path = root / "audio" / ("scene_" + number + "_source_01.mp3")
    source_srt = root / ".production" / ("scene_" + number + "_source_01.srt")
    if not source_path.exists() or source_path.stat().st_size < 1000 or not source_srt.exists() or not source_srt.stat().st_size:
        print("SCP-18902 나레이션 생성하는 단계 :: ", number, flush=True)
        for attempt in range(6):
            if attempt:
                print("나레이션 연결 재시도하는 단계 :: ", number, attempt + 1, flush=True)
                time.sleep(3)
            result = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", project["voice"]["name"], "--pitch=" + project["voice"]["pitch"], "--rate=" + project["voice"]["rate"], "--text", spoken, "--write-media", str(source_path), "--write-subtitles", str(source_srt)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode == 0 and source_path.exists() and source_path.stat().st_size > 1000 and source_srt.exists() and source_srt.stat().st_size:
                break
            source_path.unlink(missing_ok=True)
        else:
            print("응답 없는 구간을 문장별로 생성하는 단계 :: ", number, flush=True)
            pieces_audio=[]
            subtitles=[]
            line_cursor=0.0
            for part_index,line in enumerate(lines):
                part_spoken=line
                for original,pronunciation in aliases.items():
                    part_spoken=part_spoken.replace(original,pronunciation)
                part_path=root/".production"/("fallback_s"+number+"_l"+str(part_index+1).zfill(2)+"_01.mp3")
                if not part_path.exists() or part_path.stat().st_size<1000:
                    for part_attempt in range(3):
                        result=subprocess.run([sys.executable,"-m","edge_tts","--voice",project["voice"]["name"],"--pitch="+project["voice"]["pitch"],"--rate="+project["voice"]["rate"],"--text",part_spoken,"--write-media",str(part_path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                        if result.returncode==0 and part_path.exists() and part_path.stat().st_size>1000:
                            break
                        part_path.unlink(missing_ok=True)
                        time.sleep(2)
                    else:
                        raise RuntimeError("문장 음성 생성 실패: "+number+" "+str(part_index+1))
                pcm=subprocess.run([ffmpeg,"-v","error","-i",str(part_path),"-f","s16le","-ar",str(sample_rate),"-ac","1","pipe:1"],stdout=subprocess.PIPE,check=True).stdout
                part_audio=np.frombuffer(pcm,dtype=np.int16).astype(np.float64)/32768
                live=np.flatnonzero(np.abs(part_audio)>.0035)
                part_audio=part_audio[max(0,live[0]-2400):min(len(part_audio),live[-1]+4800)]
                end_time=line_cursor+len(part_audio)/sample_rate
                stamps=[]
                for seconds in [line_cursor+.025,end_time-.025]:
                    value=round(seconds*1000)
                    h,value=divmod(value,3600000);m,value=divmod(value,60000);sec,ms=divmod(value,1000)
                    stamps.append(f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}")
                subtitles.append(str(part_index+1)+"\n"+stamps[0]+" --> "+stamps[1]+"\n"+part_spoken+"\n")
                pieces_audio.append(part_audio)
                line_cursor=end_time
            recovered=root/".production"/("scene_"+number+"_recovered_01.wav")
            with wave.open(str(recovered),"wb") as output:
                output.setnchannels(1);output.setsampwidth(2);output.setframerate(sample_rate)
                output.writeframes((np.concatenate(pieces_audio)*32767).astype(np.int16).tobytes())
            subprocess.run([ffmpeg,"-y","-v","error","-i",str(recovered),"-c:a","libmp3lame","-b:a","192k",str(source_path)],check=True)
            source_srt.write_text("\n".join(subtitles),encoding="utf-8")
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

captions = []
timings = []
full = np.zeros(round(duration * sample_rate), dtype=np.float64)
for source in sources:
    scene = source['scene']
    number = str(scene['id']).zfill(2)
    audio = source['audio']
    available = scene['end'] - scene['start'] - .5
    natural_seconds = len(audio) / sample_rate
    tempo = max(1.0, natural_seconds / available)
    if tempo > 1.16:
        raise RuntimeError('자연스러운 속도를 위한 음성 조정 필요: ' + number + ' ' + str(tempo))
    effects = 'atempo=' + str(tempo) + ',highpass=f=80,lowpass=f=10500,equalizer=f=185:t=q:w=0.9:g=1.0,loudnorm=I=-17:TP=-2:LRA=7'
    raw = subprocess.run([ffmpeg, '-v', 'error', '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', '-i', 'pipe:0', '-af', effects, '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', 'pipe:1'], input=(audio * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    voice = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    start = scene['start'] + .18
    a = round(start * sample_rate)
    full[a:a + len(voice)] += voice
    for j, record in enumerate(source['records'], 1):
        captions.append({'scene': scene['id'], 'line': j, 'start': round(start + record['start'] / tempo, 3), 'end': round(min(start + len(voice) / sample_rate, start + record['end'] / tempo), 3), 'text': record['text']})
    timings.append({'scene': scene['id'], 'speech_start': start, 'speech_end': start + len(voice) / sample_rate, 'tempo_fit': tempo, 'natural_seconds': natural_seconds})
    with wave.open(str(root / 'audio' / ('scene_' + number + '_01.wav')), 'wb') as output:
        output.setnchannels(1); output.setsampwidth(2); output.setframerate(sample_rate)
        output.writeframes((voice * 32767).astype(np.int16).tobytes())
    print('EP21 장면 음성 저장하는 단계 :: ', number, timings[-1], flush=True)
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
    output.setnchannels(1); output.setsampwidth(2); output.setframerate(sample_rate)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_01.mp3')], check=True)
(root / 'narration_script_01.txt').write_text('\n\n'.join(script), encoding='utf-8')
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/narration_timing_01.json').write_text(json.dumps(timings, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP21 원문 나레이션 완료하는 단계 :: ', duration, len(captions), flush=True)
