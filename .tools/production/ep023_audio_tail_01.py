captions, details, pieces = [], [], []
cursor = 0.0
script = [project['title'], project['subtitle'], project['tagline'], '']
holds = {1: .6, 3: .6, 6: .7, 9: .9, 10: .6, 11: .9, 12: .6, 15: .7, 16: 1.25, 18: .9, 20: .65, 22: 2.3}
for source in sources:
    scene = source['scene']
    shots = [shot for shot in project['shots'] if shot['scene'] == scene['id']]
    records = source['records']
    audio = source['audio']
    if len(shots) != len(records):
        raise RuntimeError('장면 음성과 컷 수 확인 필요: ' + str(scene['id']))
    scene['start'] = round(cursor * 30) / 30
    script.append('SCENE ' + str(scene['id']).zfill(2) + '. ' + scene['title'])
    for i, (shot, record) in enumerate(zip(shots, records)):
        previous = records[i - 1] if i else None
        following = records[i + 1] if i + 1 < len(records) else None
        a = round((previous['end'] + record['start']) / 2 * sample_rate) if previous else 0
        b = round((record['end'] + following['start']) / 2 * sample_rate) if following else len(audio)
        chunk = audio[max(0, a):min(len(audio), b)]
        live = np.flatnonzero(np.abs(chunk) > .0035)
        if len(live):
            chunk = chunk[max(0, live[0] - 2400):min(len(chunk), live[-1] + 4320)]
        effects = 'highpass=f=80,lowpass=f=10500,equalizer=f=185:t=q:w=0.9:g=1.0,loudnorm=I=-17.5:TP=-2:LRA=7'
        raw = subprocess.run([ffmpeg, '-v', 'error', '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', '-i', 'pipe:0', '-af', effects, '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', 'pipe:1'], input=(chunk * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
        voice = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
        head = .16
        tail = holds.get(shot['id'], .38)
        frames = math.ceil((head + len(voice) / sample_rate + tail) * 30)
        length = frames / 30
        shot['start'] = round(cursor, 6)
        shot['end'] = round(cursor + length, 6)
        shot['frames'] = frames
        begin = cursor + head
        end = begin + len(voice) / sample_rate
        captions.append({'scene': scene['id'], 'line': i + 1, 'shot': shot['id'], 'start': round(begin, 3), 'end': round(end, 3), 'text': record['text'], 'type': 'narration'})
        details.append({'shot': shot['id'], 'start': round(begin, 3), 'end': round(end, 3), 'tempo_fit': 1.0, 'frames': frames})
        block = np.zeros(round(length * sample_rate), dtype=np.float64)
        start_sample = round(head * sample_rate)
        block[start_sample:start_sample + len(voice)] += voice
        pieces.append(block)
        script.extend(['CUT ' + str(shot['id']).zfill(2), record['text'], ''])
        cursor += length
    scene['end'] = round(cursor, 6)
duration = round(cursor * 30) / 30
if duration > 170:
    raise RuntimeError('자연스러운 낭독 기준으로 재생 길이 확인 필요: ' + str(duration))
full = np.concatenate(pieces)
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as out:
    out.setnchannels(1)
    out.setsampwidth(2)
    out.setframerate(sample_rate)
    out.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_01.mp3')], check=True)
(root / 'narration_script_01.txt').write_text('\n\n'.join(script), encoding='utf-8')
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/narration_timing_01.json').write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding='utf-8')
project['duration_seconds'] = duration
project['speech_end'] = details[-1]['end']
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP23 자연스러운 22컷 나레이션 저장하는 단계 :: ', duration, details[-1]['end'], flush=True)
