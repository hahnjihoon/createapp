import asyncio
import json
import re
import subprocess
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6717'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sr = 48000
jobs = []
for scene in p['scenes']:
    for unit in scene['units']:
        if unit['type'] == 'narration':
            jobs.append({'key': 's%02d_l%02d' % (scene['id'], unit['line']), 'text': unit['text'], 'voice': p['voice']['name'], 'rate': p['voice']['rate'], 'pitch': p['voice']['pitch']})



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
            fragments=re.split(r'(?<=[.,!?])\s+',spoken)
            if len(fragments)==1:
                words=spoken.split();middle=max(1,len(words)//2)
                fragments=[' '.join(words[:middle]),' '.join(words[middle:])]
            recovered=[]
            for number,fragment in enumerate(fragments,1):
                piece=root/'.production'/(job['key']+'_fragment_%02d.mp3'%number)
                for attempt in range(10):
                    try:
                        request=edge_tts.Communicate(fragment,job['voice'],rate=job['rate'],pitch=job['pitch'],connect_timeout=12,receive_timeout=24)
                        await asyncio.wait_for(request.save(str(piece)),timeout=38)
                        if piece.stat().st_size<1000:raise RuntimeError('음성 응답 없음')
                        break
                    except Exception:
                        await asyncio.sleep(2+attempt)
                else:
                    raise RuntimeError('음성 생성 실패: '+job['key'])
                pcm=subprocess.run([ffmpeg,'-v','error','-i',str(piece),'-f','s16le','-ar',str(sr),'-ac','1','pipe:1'],stdout=subprocess.PIPE,check=True).stdout
                sample=np.frombuffer(pcm,dtype=np.int16)
                live=np.flatnonzero(np.abs(sample.astype(np.int32))>80)
                sample=sample[max(0,live[0]-2160):min(len(sample),live[-1]+3600)]
                recovered.extend([sample,np.zeros(2400,dtype=np.int16)])
            merged=root/'.production'/(job['key']+'_recovered_01.wav')
            with wave.open(str(merged),'wb') as output:
                output.setnchannels(1);output.setsampwidth(2);output.setframerate(sr);output.writeframes(np.concatenate(recovered).tobytes())
            subprocess.run([ffmpeg,'-y','-v','error','-i',str(merged),'-c:a','libmp3lame','-b:a','160k',str(path)],check=True)
            completed+=1
            print('FIELD FILES 구절별 원문 음성 복구하는 단계 :: ',completed,len(jobs),job['key'],flush=True)

    results = await asyncio.gather(*(generate(job) for job in jobs), return_exceptions=True)
    failures = [str(r) for r in results if isinstance(r, Exception)]
    if failures:
        raise RuntimeError(str(failures))


jobs.append({'key': 'anomaly', 'text': "I don't recognize you.", 'voice': 'en-US-ChristopherNeural', 'rate': '+0%', 'pitch': '-12Hz'})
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
special.append({'type': 'final_report', 'start': round(cursor * 30) / 30, 'end': round(cursor * 30) / 30 + 5})
special.append({'type': 'final_city', 'start': round(cursor * 30) / 30, 'end': round(cursor * 30) / 30 + 2})
special[-2] = {'type': 'final_report', 'start': round(cursor * 30) / 30 + 2.4, 'end': round(cursor * 30) / 30 + 6.4}
body_end = round((cursor + 6.4) * 30) / 30
duration = body_end + 15
if duration >= 1200:
    (root / '.production/candidate_captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
    raise RuntimeError('20-minute maximum exceeded')
(root / '.production/candidate_captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
voice = np.concatenate(pieces)
full = np.zeros(round(duration * sr), dtype=np.float32)
full[:min(len(full), len(voice))] = voice[:len(full)]
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
    output.setnchannels(1); output.setsampwidth(2); output.setframerate(sr)
    output.writeframes((np.clip(full, -.98, .98) * 32767).astype(np.int16).tobytes())
p.update({'duration_seconds': duration, 'body_end': body_end, 'special_segments': special})
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join('SCENE %02d · %s\n\n%s' % (s['id'], s['title'], '\n\n'.join(u['text'] for u in s['units'] if u['type'] == 'narration')) for s in p['scenes']), encoding='utf-8')
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/narration_01.mp3')], check=True)
print('FIELD FILES 원문 음성 배치 완료하는 단계 :: ', duration, len(captions), special, flush=True)
