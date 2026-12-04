from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep18902_finish_01.py').read_text(encoding='utf-8')
source = source.replace('scp_document/scp_18902', 'scp_document/scp_18903').replace('EP21', 'SCP-18903')
start = source.index("if stage == 'plan':")
end = source.index("if stage == 'render':")
replacement = r'''
if stage == 'plan':
    starts = {(c['scene'], c['line']): c['start'] for c in captions}
    cuts = [0, 5.8, 18, starts[(2, 2)], 38, starts[(3, 2)], 58, starts[(4, 2)], starts[(4, 3)], 83, starts[(5, 2)], 106, starts[(6, 3)], 130]
    cuts = [round(value * 30) / 30 for value in cuts]
    for i, shot in enumerate(p['shots']):
        shot.update({'start': cuts[i], 'end': cuts[i + 1], 'frames': round((cuts[i + 1] - cuts[i]) * 30)})
    p['deliverables']['final'] = 'exports/scp_document_ep28_scp18903_01.mp4'
    p['deliverables']['thumbnail'] = 'exports/thumbnail_ep28_scp18903_01.png'
    p['shots'][7]['end_image'] = 'references/shadow_absent_01.png'
    p['shots'][7]['change_at'] = p['shots'][7]['end'] - p['shots'][7]['start'] - 1.2
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('텅 빈 요람 화면 시간 배치하는 단계 :: ', cuts, flush=True)

if stage == 'sound':
    sr = 48000
    count = 130 * sr
    t = np.arange(count, dtype=np.float32) / sr
    left = np.zeros(count, dtype=np.float32); right = np.zeros(count, dtype=np.float32)
    rng = np.random.default_rng(2818903)
    for start, end, frequencies, gain in [(0, 58, [36.71, 55, 73.42, 77.78], .012), (58, 71.5, [30.87, 46.25, 61.74], .018), (83, 125, [36.71, 38.89, 55, 73.42], .013)]:
        a, b = round(start * sr), round(end * sr)
        local = t[a:b] - start
        envelope = np.minimum(1, local / .7) * np.minimum(1, (end - start - local) / .7)
        for j, frequency in enumerate(frequencies):
            tone = np.sin(2 * np.pi * frequency * local + .1 * np.sin(local * 1.3)) * gain / (1 + j * .6) * envelope
            left[a:b] += tone; right[a:b] += tone * .93
    notes = [659.25, 783.99, 739.99, 587.33, 659.25, 523.25]
    for i, start in enumerate([1.2, 4.8, 9.1, 14.0, 20.7, 34.1, 40.1, 48.7, 85, 92.4, 101.0, 109.3, 117.1, 122.0]):
        a, b = round(start * sr), min(count, round((start + 2.5) * sr))
        local = np.arange(b - a, dtype=np.float32) / sr
        frequency = notes[i % len(notes)]
        bell = .009 * (np.sin(2 * np.pi * frequency * local + .002 * frequency * np.sin(local * 3)) + .25 * np.sin(2 * np.pi * frequency * 2.73 * local)) * np.exp(-local * 2.7) * np.minimum(1, local * 160)
        left[a:b] += bell; right[a:b] += bell * .78
    for start, end, gain in [(18, 58, .003), (106, 125, .0018)]:
        a, b = round(start * sr), round(end * sr)
        noise = rng.normal(0, gain, b - a).astype(np.float32)
        left[a:b] += noise; right[a:b] += noise * .82
    for start in np.arange(58.1, 64, 1):
        a, b = round(start * sr), round((start + .05) * sr)
        local = np.arange(b - a, dtype=np.float32) / sr
        tick = .016 * np.sin(2 * np.pi * 1800 * local) * np.exp(-local * 100)
        left[a:b] += tick; right[a:b] += tick * .8
    a, b = round(64.4 * sr), round(71.55 * sr)
    local = np.arange(b - a, dtype=np.float32) / sr
    suction = .018 * np.sin(2 * np.pi * (40 * local + 5 * local ** 2)) * np.minimum(1, local / 2) + rng.normal(0, .006, b - a)
    left[a:b] += suction; right[a:b] += suction * .86
    pcm = subprocess.run([ffmpeg, '-v', 'error', '-i', str(root / 'audio/baby_cry_source_01.ogg'), '-f', 's16le', '-ar', str(sr), '-ac', '1', 'pipe:1'], stdout=subprocess.PIPE, check=True).stdout
    cry = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768
    cry /= max(.01, np.max(np.abs(cry)))
    for start, end, offset, gain in [(.4, 3.3, 3, .045), (18.2, p['shots'][3]['start'], 7, .035), (53.3, 58, 11, .032), (126.1, 129.5, 4, .065)]:
        a, b = round(start * sr), round(end * sr)
        part = cry[round(offset * sr):round(offset * sr) + b - a].copy()
        part *= np.minimum(1, np.arange(len(part)) / (sr * .015))
        left[a:a + len(part)] += part * gain; right[a:a + len(part)] += part * gain * .93
    for c in captions:
        a, b = max(0, round((c['start'] - .05) * sr)), min(count, round((c['end'] + .12) * sr))
        left[a:b] *= .48; right[a:b] *= .48
    left[round(71.57 * sr):83 * sr] = 0; right[round(71.57 * sr):83 * sr] = 0
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as file:
        narration = np.frombuffer(file.readframes(file.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    stereo = np.stack([left + narration, right + narration], axis=1)
    stereo *= np.minimum(1, (130 - t) / .35)[:, None]
    with wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
        output.setnchannels(2); output.setsampwidth(2); output.setframerate(sr); output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    print('울음·오르골·빗소리·정적 저장하는 단계 :: ', float(np.max(np.abs(stereo))), flush=True)

'''
source = source[:start] + replacement + source[end:]
start = source.index("        if shot['name'] == 'last_human':")
end = source.index('        zoom = ', start)
source = source[:start] + source[end:]
start = source.index("    for scene in p['scenes']:")
end = source.index('    ass = ', start)
events = r'''
    for scene in p['scenes']:
        events.append((scene['start'] + .15, scene['start'] + 2.6, 'Header', str(scene['id']).zfill(2) + ' | ' + scene['title']))
    events.append((.2, 125.2, 'Credit', r'{\an7\pos(125,396)\fs19}비공식 SCP 창작 · AI 재연'))
    for shot in p['shots']:
        events.append((shot['start'] + .15, min(125.2, shot['end'] - .15), 'Fact', r'{\pos(490,1040)\fs25}' + shot['label']))
    events.append((5.95, 17.8, 'Title', r'{\pos(490,535)\fs43}SCP-18903\N{\fs38}텅 빈 요람\N{\fs26}OBJECT CLASS: KETER'))
    events.append((8.3, 17.8, 'Fact', r'{\pos(490,950)\fs25}일정한 호흡·심장 박동: 확인 불가'))
    events.append((23.6, 37.8, 'Fact', r'{\pos(490,480)\fs29}사건 기록 18903-A\N{\fs25}최초 접촉 확인'))
    events.append((41.7, 57.8, 'Fact', r'{\pos(490,480)\fs28}인지적 영향 확대\N보호 본능의 비정상적 증폭'))
    events.append((64.5, 71.5, 'Fact', r'{\pos(490,480)\fs28}변칙적 흡입 현상 발생'))
    events.append((71.7, 82.8, 'Fact', r'{\pos(490,480)\fs29}생체 신호 소실'))
    events.append((87.7, 105.8, 'Result', r'{\pos(490,610)\fs28}포식 전 질량 = 포식 후 질량\N\N{\fs26}흡입된 물질의 행방: 불명\N\N{\fs24}미확인 공간 연결 가능성\N분석 가설 · 설명용 재구성'))
    events.append((125.5, 130, 'Title', r'{\pos(490,640)\fs42}SCP-18903\N{\fs31}THE HOLLOW CRADLE\N\N{\fs27}OBJECT CLASS: KETER\N현재 위치: 불명\N격리 상태: 미확보\N\N{\fs24}SECURE. CONTAIN. PROTECT.'))
'''
source = source[:start] + events + source[end:]
start = source.index('    kbps = 2000')
source = source[:start] + r'''
    final = root / p['deliverables']['final']
    graph = '[0:v]fade=t=in:d=0.2,fade=t=out:st=125.2:d=0.25,ass=.production/captions_01.ass[base];[2:v]scale=90:90[logo];[base][logo]overlay=x=445:y=430:enable=gte(t\,125.5)[out]'
    command = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-i', str(root / 'audio/mix_01.wav'), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png'), '-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[out]', '-map', '1:a:0', '-t', '130', '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-crf', '22', '-maxrate', '2500k', '-bufsize', '7500k', '-pix_fmt', 'yuv420p', '-threads', '4', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)]
    print('텅 빈 요람 최종 인코딩하는 단계 :: ', final, flush=True)
    subprocess.run(command, cwd=str(root), check=True)
    if final.stat().st_size > 50000000:
        raise RuntimeError('최대 용량 초과')
    p['encoding']['actual'] = {'file_bytes': final.stat().st_size, 'duration_seconds': 130, 'width': 1080, 'height': 1920, 'fps': 30, 'codec': 'H.264/AAC', 'mode': 'CRF22 / maximum bitrate cap', 'increase_to_fill_size': False}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('텅 빈 요람 완성 파일 저장하는 단계 :: ', final.stat().st_size, flush=True)

if stage == 'publish':
    final = root / p['deliverables']['final']
    thumbnail = root / p['deliverables']['thumbnail']
    title = 'SCP-18903 텅 빈 요람 | THE HOLLOW CRADLE'
    size = f'{final.stat().st_size / 1000000:.2f} MB'
    style = "body{background:#101820;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif;margin:0}main{max-width:1050px;margin:auto;padding:28px}a{color:#baddde}video,.cover{display:block;width:min(100%,340px);height:auto;margin:22px auto}.box{background:#192b36;padding:20px;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px}figure{margin:0}figure img{width:100%}figcaption{font-size:13px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + title + '</h1><p>2분 10초 · 1080×1920 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" poster="' + thumbnail.name + '" src="' + final.name + '"></video><p><a href="' + final.name + '">완성 영상 MP4</a> · <a href="' + thumbnail.name + '" download>썸네일 PNG</a> · <a href="subtitles_01.srt">한국어 자막</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="' + thumbnail.name + '"><img class="cover" src="' + thumbnail.name + '"></a>'
    body += '<div class="box">6개 장면 · 13컷(2·2·2·3·2·2). 제공한 원문 나레이션 19문장을 보존하고 기존 한국어 남성 음색을 사용했습니다. 2026년 교외 주택, 폐쇄된 신생아실, 분석시설과 안개 낀 정류장을 구분했습니다. 신체 노출·실제 수유·직접적인 신체 훼손은 표현하지 않았습니다.</div><div class="box">내장 image_gen으로 생성한 실사풍 이미지에 카메라 이동·상태 전환·그림자 소실·분석 정보와 동기화 자막을 결합한 이미지 기반 편집 영상입니다. 울음은 안아 드는 장면과 포식 직전에 정지하며 마지막 해설이 끝난 뒤 한 차례 다시 들립니다. 오르골·빗소리·시계·저주파 효과는 직접 합성했습니다. 50MB를 채우기 위한 증량은 하지 않았습니다.</div><p><a href="../images/gallery_01.html">장면 이미지</a> · <a href="../image_prompts_01.json">내장 image_gen 프롬프트</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">나레이션 대본</a> · <a href="upload_text_01.txt">출처·업로드 문구</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots']:
        filename = Path(shot['image']).name
        cards.append('<figure><a href="' + filename + '"><img src="' + filename + '" loading="lazy"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>텅 빈 요람 장면 이미지</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n영상: ' + final.name + '\n썸네일: ' + thumbnail.name + '\n길이: 2분 10초\n용량: ' + size + '\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
    credits = title + '\n\n원문·개체 설정·사건: 주인님 제공 독자 창작\nSCP 세계관 기반 비공식 창작이며 공식 위키 등록 개체로 소개하지 않습니다.\n세계관: https://scp-wiki.wikidot.com/\nCC BY-SA 3.0: https://creativecommons.org/licenses/by-sa/3.0/\nSCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0\n이미지·썸네일: 내장 image_gen\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +13% / -16Hz\n울음: Baby long wanting cry / natalie / PDSounds / Public domain\nhttps://commons.wikimedia.org/wiki/File:Baby_long_wanting_cry.ogg\n그 외 음악·효과음: 직접 합성\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    (root / 'exports/upload_text_01.txt').write_text(title + '\n\n보호해 주고 싶었던 작은 존재. 그 선의가 또 다른 포식의 시작이 됩니다.\n\n' + credits + '\n#SCP #SCP18903 #텅빈요람 #TheHollowCradle #기밀다큐멘터리 #공포 #Shorts #Reels\n', encoding='utf-8')
    print('텅 빈 요람 안내와 썸네일 연결하는 단계 :: ', root / 'exports/00_LATEST.html', size, flush=True)
'''
(base / '.tools/production/ep18903_finish_01.py').write_text(source, encoding='utf-8')
print('텅 빈 요람 전용 렌더러 준비하는 단계 :: ', len(source), flush=True)
