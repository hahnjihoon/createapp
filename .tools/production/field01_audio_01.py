import asyncio
import json
import re
import subprocess
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_18904'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sr = 48000
jobs = []
for scene in p['scenes']:
    for unit in scene['units']:
        if unit['type'] == 'narration':
            jobs.append({'key': 's%02d_l%02d' % (scene['id'], unit['line']), 'text': unit['text'], 'voice': p['voice']['name'], 'rate': p['voice']['rate'], 'pitch': p['voice']['pitch']})
for key, text, voice, pitch in [('daniel', '오웬!', 'ko-KR-InJoonNeural', '-7Hz'), ('ethan', '문 열지 마십시오!', 'ko-KR-HyunsuMultilingualNeural', '-3Hz'), ('owen', '살려주세요!', 'ko-KR-InJoonNeural', '+6Hz')]:
    jobs.append({'key': key, 'text': text, 'voice': voice, 'rate': '+13%', 'pitch': pitch})


async def main():
    semaphore = asyncio.Semaphore(3)
    completed = 0

    async def generate(job):
        nonlocal completed
        path = root / '.production' / (job['key'] + '_source_01.mp3')
        if path.exists() and path.stat().st_size > 1000:
            completed += 1
            return
        spoken = job['text']
        for original in sorted(aliases, key=len, reverse=True):
            spoken = spoken.replace(original, aliases[original])
        async with semaphore:
            for attempt in range(6):
                try:
                    request = edge_tts.Communicate(spoken, job['voice'], rate=job['rate'], pitch=job['pitch'], connect_timeout=12, receive_timeout=24)
                    await asyncio.wait_for(request.save(str(path)), timeout=38)
                    if not path.exists() or path.stat().st_size < 1000:
                        raise RuntimeError('음성 응답 없음')
                    completed += 1
                    print('FIELD FILES 같은 음색으로 원문 생성하는 단계 :: ', completed, len(jobs), job['key'], flush=True)
                    return
                except Exception as error:
                    print('FIELD FILES 음성 연결 재시도하는 단계 :: ', job['key'], attempt + 1, type(error).__name__, flush=True)
                    await asyncio.sleep(1.5 + attempt)
            raise RuntimeError('음성 생성 실패: ' + job['key'])

    results = await asyncio.gather(*(generate(job) for job in jobs), return_exceptions=True)
    failures = [str(r) for r in results if isinstance(r, Exception)]
    if failures:
        raise RuntimeError(str(failures))


asyncio.run(main())
decoded = {}
for job in jobs:
    path = root / '.production' / (job['key'] + '_source_01.mp3')
    raw = subprocess.run([ffmpeg, '-v', 'error', '-i', str(path), '-f', 's16le', '-ar', str(sr), '-ac', '1', 'pipe:1'], stdout=subprocess.PIPE, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    live = np.flatnonzero(np.abs(audio) > .0025)
    if not len(live):
        raise RuntimeError('무음 응답: ' + job['key'])
    audio = audio[max(0, live[0] - round(.045 * sr)):min(len(audio), live[-1] + round(.075 * sr))]
    rms = np.sqrt(np.mean(audio * audio))
    audio *= min(3.5, .12 / max(.001, rms), .88 / max(.01, float(np.max(np.abs(audio)))))
    decoded[job['key']] = audio
pieces = [np.zeros(round(.24 * sr), dtype=np.float32)]
cursor = .24
captions = []
special = []
for scene in p['scenes']:
    scene['start'] = cursor
    for unit in scene['units']:
        if unit['type'] == 'narration':
            key = 's%02d_l%02d' % (scene['id'], unit['line'])
            audio = decoded[key]
            start, end = cursor, cursor + len(audio) / sr
            captions.append({'scene': scene['id'], 'line': unit['line'], 'start': start, 'end': end, 'text': unit['text']})
            pieces.extend([audio, np.zeros(round(.14 * sr), dtype=np.float32)])
            cursor = end + .14
        else:
            special.append({'scene': scene['id'], 'type': unit['type'], 'start': cursor, 'end': cursor + unit['duration']})
            pieces.append(np.zeros(round(unit['duration'] * sr), dtype=np.float32))
            cursor += unit['duration']
    scene['end'] = cursor
    if scene['id'] == 1:
        special.append({'type': 'opening', 'start': cursor, 'end': cursor + 1.35})
        pieces.append(np.zeros(round(1.35 * sr), dtype=np.float32))
        cursor += 1.35
    pieces.append(np.zeros(round(.12 * sr), dtype=np.float32))
    cursor += .12
body_end = round(cursor * 30) / 30
duration = body_end + 15
if duration < 600:
    raise RuntimeError('원문 자연 낭독이 최소 10분에 미달')
voice = np.concatenate(pieces)
full = np.zeros(round(duration * sr), dtype=np.float32)
full[:min(len(full), len(voice))] = voice[:len(full)]
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
    output.setnchannels(1); output.setsampwidth(2); output.setframerate(sr)
    output.writeframes((np.clip(full, -.98, .98) * 32767).astype(np.int16).tobytes())
for key in ['daniel', 'ethan', 'owen']:
    with wave.open(str(root / 'audio' / (key + '_record_01.wav')), 'wb') as output:
        output.setnchannels(1); output.setsampwidth(2); output.setframerate(sr)
        output.writeframes((decoded[key] * 32767).astype(np.int16).tobytes())
p.update({'duration_seconds': duration, 'body_end': body_end, 'special_segments': special})
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join('SCENE %02d · %s\n\n%s' % (s['id'], s['title'], '\n\n'.join(u['text'] for u in s['units'] if u['type'] == 'narration')) for s in p['scenes']), encoding='utf-8')
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/narration_01.mp3')], check=True)
print('FIELD FILES 원문 음성 배치 완료하는 단계 :: ', duration, len(captions), special, flush=True)
