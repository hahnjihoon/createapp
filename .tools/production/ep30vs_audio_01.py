import json
import subprocess
import time
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/shorts/scp_096_vs_682'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sr = 48000
prepared = []
for scene in p['scenes']:
    records = []
    for index, line in enumerate(scene['lines'], 1):
        source = root / f'audio/s{scene["id"]:02d}_l{index:02d}_source_01.mp3'
        metadata = root / f'.production/s{scene["id"]:02d}_l{index:02d}_boundary_01.jsonl'
        spoken = line
        for original, pronunciation in aliases.items():
            spoken = spoken.replace(original, pronunciation)
        if not source.exists() or source.stat().st_size < 1000 or not metadata.exists():
            for attempt in range(5):
                try:
                    edge_tts.Communicate(spoken, p['voice']['name'], rate=p['voice']['rate'], pitch=p['voice']['pitch'], boundary='WordBoundary').save_sync(str(source), str(metadata))
                    break
                except Exception:
                    if attempt == 4:
                        raise
                    time.sleep(2)
        raw = subprocess.run([ffmpeg, '-v', 'error', '-i', str(source), '-ar', str(sr), '-ac', '1', '-f', 's16le', 'pipe:1'], stdout=subprocess.PIPE, check=True).stdout
        audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
        live = np.flatnonzero(np.abs(audio) > .0025)
        first, last = max(0, live[0] - 2400), min(len(audio), live[-1] + 3840)
        audio = audio[first:last]
        boundaries = [json.loads(v) for v in metadata.read_text(encoding='utf-8').splitlines() if v.strip()]
        records.append({'text': line, 'spoken': spoken, 'audio': audio, 'trim': first / sr, 'boundaries': boundaries})
        print('EP30 문장 음성 생성하는 단계 :: ', scene['id'], index, round(len(audio) / sr, 3), flush=True)
    prepared.append({'scene': scene, 'records': records})
total_speech = sum(sum(len(r['audio']) / sr for r in s['records']) for s in prepared)
print('EP30 전체 낭독 길이 확인하는 단계 :: ', total_speech, flush=True)
minimum = [sum(len(r['audio']) / sr for r in s['records']) + .1 * (len(s['records']) - 1) + .24 for s in prepared]
if sum(minimum) > 156:
    raise RuntimeError('원문 음성 156초 초과: ' + str(sum(minimum)))
sentence_gaps = sum(len(s['records']) - 1 for s in prepared)
shared_pause = (156 - total_speech - 1.9 * len(prepared)) / sentence_gaps
assert .08 <= shared_pause < 1.8, shared_pause
alloc = np.array([sum(len(r['audio']) / sr for r in s['records']) + 1.9 + shared_pause * (len(s['records']) - 1) for s in prepared])
full = np.zeros(160 * sr, dtype=np.float32)
captions = []
timings = []
cursor = 1.0
for item, length in zip(prepared, alloc):
    scene = item['scene']
    scene['start'] = round(cursor * 30) / 30
    scene['end'] = round((cursor + length) * 30) / 30
    speech_duration = sum(len(r['audio']) / sr for r in item['records'])
    pause = (scene['end'] - scene['start'] - speech_duration - 1.9) / max(1, len(item['records']) - 1)
    if pause > 1.8:
        raise RuntimeError('장면 공백 1.8초 초과: ' + str(scene['id']) + ' ' + str(pause))
    position = scene['start'] + .95
    for index, record in enumerate(item['records'], 1):
        raw = subprocess.run([ffmpeg, '-v', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', 'pipe:0', '-af', 'highpass=f=70,lowpass=f=11000,equalizer=f=185:t=q:w=0.9:g=1,loudnorm=I=-17:TP=-2:LRA=7', '-f', 's16le', '-ar', str(sr), '-ac', '1', 'pipe:1'], input=(record['audio'] * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
        voice = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
        start = round(position * sr)
        full[start:start + len(voice)] += voice
        captions.append({'scene': scene['id'], 'line': index, 'start': round(position, 4), 'end': round(position + len(voice) / sr, 4), 'text': record['text'], 'spoken': record['spoken'], 'trim': record['trim'], 'boundaries': record['boundaries']})
        position += len(voice) / sr + pause
    timings.append({'scene': scene['id'], 'start': scene['start'], 'end': scene['end'], 'speech_start': scene['start'] + .95, 'speech_end': captions[-1]['end'], 'sentence_gap': pause, 'tempo_fit': 1.0})
    cursor += length
weights = {1: [.5, .5], 2: [.48, .52], 3: [.30, .40, .30], 4: [.34, .36, .30], 5: [.34, .33, .33], 6: [.30, .30, .40]}
for scene in p['scenes']:
    shots = [s for s in p['shots'] if s['scene'] == scene['id']]
    position = scene['start']
    for index, shot in enumerate(shots):
        end = scene['end'] if index == len(shots) - 1 else round((position + (scene['end'] - scene['start']) * weights[scene['id']][index]) * 30) / 30
        shot.update({'start': position, 'end': end, 'frames': round((end - position) * 30)})
        position = end
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sr)
    output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_01.mp3')], check=True)
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/narration_timing_01.json').write_text(json.dumps(timings, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP30 원문 음성·문장 경계 저장하는 단계 :: ', timings, flush=True)
