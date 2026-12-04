captions, details = [], []
full = np.zeros(round(duration * sample_rate), dtype=np.float64)
script = [project['title'], project['subtitle'], '']
for source in sources:
    scene = source['scene']
    shots = [shot for shot in project['shots'] if shot['scene'] == scene['id']]
    records = source['records']
    audio = source['audio']
    if len(shots) != len(records):
        raise RuntimeError('장면 음성과 컷 수 확인 필요: ' + str(scene['id']))
    script.append('SCENE ' + str(scene['id']).zfill(2) + '. ' + scene['title'])
    for i, (shot, record) in enumerate(zip(shots, records)):
        previous = records[i - 1] if i else None
        following = records[i + 1] if i + 1 < len(records) else None
        a = round((previous['end'] + record['start']) / 2 * sample_rate) if previous else 0
        b = round((record['end'] + following['start']) / 2 * sample_rate) if following else len(audio)
        chunk = audio[max(0, a):min(len(audio), b)]
        live = np.flatnonzero(np.abs(chunk) > .0035)
        if len(live):
            chunk = chunk[max(0, live[0] - 1920):min(len(chunk), live[-1] + 3360)]
        available = shot['end'] - shot['start'] - .32 - (1.0 if shot['id'] == 20 else 0)
        tempo = max(1.0, len(chunk) / sample_rate / available)
        if tempo > project['voice']['maximum_tempo_fit']:
            raise RuntimeError('컷 낭독 길이 확인 필요: ' + str(shot['id']) + ' ' + str(tempo))
        effects = 'atempo=' + str(tempo) + ',highpass=f=80,lowpass=f=10500,equalizer=f=185:t=q:w=0.9:g=1.0,loudnorm=I=-17.5:TP=-2:LRA=7'
        raw = subprocess.run([ffmpeg, '-v', 'error', '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', '-i', 'pipe:0', '-af', effects, '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', 'pipe:1'], input=(chunk * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
        voice = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
        start = shot['start'] + .16
        end = start + len(voice) / sample_rate
        cursor = round(start * sample_rate)
        full[cursor:cursor + len(voice)] += voice
        captions.append({'scene': scene['id'], 'line': i + 1, 'shot': shot['id'], 'start': round(start, 3), 'end': round(end, 3), 'text': record['text'], 'type': 'narration'})
        details.append({'shot': shot['id'], 'start': round(start, 3), 'end': round(end, 3), 'tempo_fit': tempo})
        script.extend(['CUT ' + str(shot['id']).zfill(2), record['text'], ''])
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as out:
    out.setnchannels(1)
    out.setsampwidth(2)
    out.setframerate(sample_rate)
    out.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_01.mp3')], check=True)
(root / 'narration_script_01.txt').write_text('\n\n'.join(script), encoding='utf-8')
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/narration_timing_01.json').write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding='utf-8')
project['speech_end'] = details[-1]['end']
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP22 20컷 나레이션 저장하는 단계 :: ', duration, details[-1]['end'], flush=True)
