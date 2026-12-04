from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep30vs_finish_01.py').read_text(encoding='utf-8').replace('scp_document/shorts/scp_096_vs_682', 'scp_document/shorts/dangerous_information').replace('EP30', 'EP13.5')
start = source.index("if stage == 'artwork':")
end = source.index("if stage == 'render':")
replacement = r'''
if stage == 'artwork':
    image = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (1080, 1920), method=Image.Resampling.LANCZOS)
    logo = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (84, 84), method=Image.Resampling.LANCZOS)
    image.alpha_composite(logo, (490 - logo.width // 2, 300))
    draw = ImageDraw.Draw(image)
    rows = [('SCP 기밀 다큐멘터리', 425, 36, 'white'), ('EP.13.5', 485, 44, 'white'), ('기억할 수 없는 공포', 1125, 55, 'white')]
    for text, y, size, color in rows:
        font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
        while font.getlength(text) > 730:
            size -= 1
            font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
        box = draw.textbbox((490, y), text, font=font, anchor='mm', stroke_width=3)
        assert box[0] >= 100 and box[1] >= 300 and box[2] <= 880 and box[3] <= 1220, (text, box)
        draw.text((490, y), text, font=font, anchor='mm', fill=color, stroke_width=3, stroke_fill='black')
    image.convert('RGB').save(root / p['deliverables']['thumbnail'], optimize=True)
    (root / 'prompts/thumbnail_layout_01.json').write_text(json.dumps({'safe_area': p['safe_area'], 'rows': rows, 'logo': {'x': 448, 'y': 300, 'size': 84}, 'generator': 'built-in image_gen', 'typography': 'exact Korean text composited after generation'}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP13.5 썸네일 저장하는 단계 :: ', p['deliverables']['thumbnail'], flush=True)

if stage == 'sound':
    sr = 48000
    count = round(duration * sr)
    music = np.zeros((count, 2), dtype=np.float32)
    effects = np.zeros((count, 2), dtype=np.float32)
    rng = np.random.default_rng(135055)
    chords = [[73.416, 87.307, 110], [65.406, 82.407, 103.826], [58.270, 73.416, 87.307], [69.296, 82.407, 110]]
    for tick in np.arange(0, body_end, 3.0):
        a, b = round(tick * sr), min(count, round((tick + 3.7) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        envelope = np.minimum(1, t / .7) * np.minimum(1, (len(t) / sr - t) / .9)
        for channel in range(2):
            strings = np.zeros(len(t), dtype=np.float32)
            for frequency in chords[int(tick / 3) % 4]:
                for detune in [-.003, .0028]:
                    phase = 2 * np.pi * frequency * (1 + detune) * t + .015 * np.sin(2 * np.pi * 4.7 * t + channel * .3)
                    for harmonic in range(1, 9):
                        strings += .0025 / harmonic ** 1.2 * np.sin(phase * harmonic + channel * .1)
            music[a:b, channel] += strings * envelope
        drone = .011 * np.sin(2 * np.pi * 36.708 * t) * envelope
        music[a:b] += drone[:, None]
    for tick in np.arange(0, body_end - .7, .70):
        a, b = round(tick * sr), min(count, round((tick + .45) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        tone = .014 * (np.sin(2 * np.pi * 73.416 * t) + .35 * np.sin(2 * np.pi * 146.832 * t)) * np.minimum(1, t / .015) * np.exp(-t * 12)
        music[a:b, 0] += tone
        music[a:b, 1] += tone * .93
    events = []
    for tick in np.arange(1, body_end - 1, .96):
        events.extend([(float(tick), 'heartbeat', .025, .22), (float(tick + .18), 'heartbeat', .017, .18)])
    clock = .6
    while clock < body_end - .8:
        events.append((clock, 'clock', .010, .045))
        clock += float(rng.uniform(.45, 1.24))
    for scene in p['scenes']:
        events.append((scene['start'] + .04, 'static', .014, .32))
    for shot in p['shots']:
        if shot['name'] in ['photo_panic', 'sound', 'shelf_entity', 'notebook', 'reflection']:
            events.append((shot['start'] + .25, 'static', .018, .7))
    last_speech = max(c['end'] for c in json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8')))
    final_beat = max(last_speech + .07, body_end - .56)
    events.extend([(final_beat, 'heartbeat', .105, .22), (final_beat + .16, 'heartbeat', .070, .18)])
    for tick, kind, gain, length in events:
        a, b = round(tick * sr), min(count, round((tick + length) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        if kind == 'heartbeat':
            sound = gain * (np.sin(2 * np.pi * 45 * t) + .32 * np.sin(2 * np.pi * 81 * t)) * np.minimum(1, t / .008) * np.exp(-t * 25)
        elif kind == 'clock':
            sound = gain * (np.sin(2 * np.pi * 1780 * t) + .5 * np.sin(2 * np.pi * 2941 * t)) * np.exp(-t * 160)
        else:
            noise = rng.normal(0, 1, len(t)).astype(np.float32)
            sound = gain * np.convolve(noise, np.ones(7, dtype=np.float32) / 7, mode='same') * np.sin(np.pi * t / length) ** 2
        effects[a:b, 0] += sound
        effects[a:b, 1] += np.roll(sound, 29) * .9
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    duck = np.ones(count, dtype=np.float32)
    for caption in captions:
        a, b = max(0, round((caption['start'] - .07) * sr)), min(count, round((caption['end'] + .12) * sr))
        duck[a:b] = .43
    music *= duck[:, None]
    effects *= np.sqrt(duck)[:, None]
    silence = round((final_beat + .38) * sr)
    music[silence:] = 0
    effects[silence:] = 0
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as file:
        narration = np.frombuffer(file.readframes(file.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    stereo = music + effects + narration[:, None]
    assert np.max(np.abs(stereo)) < .99, np.max(np.abs(stereo))
    for name, data in [('music_01.wav', music), ('effects_01.wav', effects), ('mix_01.wav', stereo)]:
        with wave.open(str(root / 'audio' / name), 'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(sr)
            output.writeframes((data * 32767).astype(np.int16).tobytes())
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    (root / '.production/sound_events_01.json').write_text(json.dumps({'events': events, 'last_speech': last_speech, 'final_heartbeat': final_beat, 'silence_start': silence / sr, 'ending_start': body_end}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP13.5 저음 음악·심장박동·초침·전자 잡음 저장하는 단계 :: ', duration, float(np.max(np.abs(stereo))), flush=True)

'''
source = source[:start] + replacement + source[end:]
start = source.index("                if shot['scene'] >= 5:")
end = source.index('                pipe.stdin.write(canvas.tobytes())', start)
effects = r'''
                if shot['scene'] in [1, 4, 5] and shot['name'] != 'commuter':
                    for x0, y0, speed, alpha, direction, size in particles[:25]:
                        x = (x0 * 410 + t * (1 + speed * 3)) % 410 - 25
                        y = (y0 * 690 - t * (1 + direction * 2)) % 690 - 25
                        draw.ellipse((x, y, x + .6, y + .6), fill=(202, 208, 192, int(6 + alpha * 13)))
                if shot['name'] == 'highway':
                    fog = Image.new('RGBA', (360, 640))
                    fog_draw = ImageDraw.Draw(fog)
                    for particle in particles[:8]:
                        x = 40 + (particle[0] * 260 + t * 3) % 260
                        y = 295 + particle[1] * 50
                        fog_draw.ellipse((x - 55, y - 8, x + 55, y + 8), fill=(172, 190, 198, 7))
                    canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(11)))
                if shot['name'] == 'sound':
                    points = []
                    for x in range(65, 260):
                        y = 157 + 7 * math.sin((x - t * 38) * .26) * math.sin(x * .11 + t * 2)
                        points.append((x, y))
                    draw.line(points, fill=(125, 205, 222, 90), width=1)
                if shot['name'] == 'neural':
                    for i in range(9):
                        phase = (t * .35 + i * .11) % 1
                        x = 80 + phase * 160
                        y = 258 - 16 * math.sin(phase * math.pi * 2 + i * .1)
                        draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(235, 193, 121, 70))
'''
source = source[:start] + effects + source[end:]
source = source.replace('0.014', '0.018')
start = source.index("    for scene in p['scenes']:", source.index("if stage == 'render':"))
end = source.index("    ass = '''", start)
events = r'''
    for scene in p['scenes']:
        title = scene['title'].replace(' – ', r'\N')
        events.append((scene['start'] + .08, min(scene['end'] - .1, scene['start'] + 3.0), 'Header', r'{\pos(125,325)}' + title))
    events.append((.08, min(3.1, body_end), 'Credit', r'{\pos(125,420)\fs24}특별판 EP.13.5 · 위험한 정보들'))
    for shot in p['shots']:
        if 1 <= shot['scene'] <= 6:
            events.append((shot['start'] + .1, shot['end'] - .1, 'Fact', r'{\pos(490,1040)}' + shot['label']))
    shot = next(s for s in p['shots'] if s['name'] == 'four_files')
    for label, y in [('Amnestics · 기억소거제', 656), ('Cognitohazard · 인식재해', 742), ('Infohazard · 정보재해', 828), ('Antimeme · 항밈', 913)]:
        events.append((shot['start'] + .12, shot['end'] - .12, 'Result', r'{\pos(535,' + str(y) + r')\fs28\c&H00101010&\bord0\shad0}' + label))
    for caption in captions:
        if caption['scene'] == 5 and caption['line'] == 4:
            events.append((caption['start'], min(caption['end'] + .5, body_end), 'Result', r'{\pos(490,510)\fs34}대표적 항밈 사례\NSCP-055'))
'''
source = source[:start] + events + source[end:]
start = source.index("    final = root / p['deliverables']['final']", source.index("if stage == 'render':"))
source = source[:start] + r'''
    final = root / p['deliverables']['final']
    target_bytes = p['encoding']['target_bytes']
    bitrate = math.floor((target_bytes * 8 / duration - 128000) / 1000)
    for attempt in range(2):
        for pass_number in [1, 2]:
            command = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence)]
            if pass_number == 2:
                command += ['-i', str(root / 'audio/mix_01.wav')]
            command += ['-vf', graph, '-map', '0:v:0', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-b:v', str(bitrate) + 'k', '-maxrate', str(round(bitrate * 1.7)) + 'k', '-bufsize', str(bitrate * 3) + 'k', '-pass', str(pass_number), '-passlogfile', str(root / '.production/vbr_pass_01'), '-pix_fmt', 'yuv420p', '-threads', '4']
            command += ['-an', '-f', 'null', 'NUL'] if pass_number == 1 else ['-map', '1:a:0', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)]
            print('EP13.5 VBR 2-Pass 인코딩하는 단계 :: ', pass_number, bitrate, duration, flush=True)
            subprocess.run(command, cwd=str(root), check=True)
        if 45000000 <= final.stat().st_size <= 50000000:
            break
        bitrate = math.floor(bitrate * (47500000 / final.stat().st_size))
    assert 45000000 <= final.stat().st_size <= 50000000, final.stat().st_size
    p['encoding']['actual'] = {'file_bytes': final.stat().st_size, 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'codec': 'H.264/AAC', 'video_bitrate_kbps': bitrate, 'audio_bitrate_kbps': 128, 'mode': 'VBR 2-Pass'}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP13.5 완성 영상 저장하는 단계 :: ', final, final.stat().st_size, flush=True)

if stage == 'publish':
    final = root / p['deliverables']['final']
    thumbnail = root / p['deliverables']['thumbnail']
    assert final.exists() and thumbnail.exists()
    title = 'EP.13.5 SCP 기밀 다큐멘터리 | 위험한 정보들'
    size = f'{final.stat().st_size / 1000000:.2f} MB'
    length = f'{int(duration // 60)}분 {round(duration % 60, 1):g}초'
    style = "body{background:#101820;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif;margin:0}main{max-width:1050px;margin:auto;padding:28px}a{color:#baddde}video,.cover{display:block;width:min(100%,340px);height:auto;margin:22px auto}.box{background:#192b36;padding:20px;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px}figure{margin:0}figure img{width:100%}figcaption{font-size:13px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + title + '</h1><p>특별판 · 인간의 기억과 정신을 침식하는 정보</p><p>' + length + ' · 1080×1920 · 30FPS · H.264/AAC · VBR 2-Pass · ' + size + '</p><video controls preload="metadata" poster="' + thumbnail.name + '" src="' + final.name + '"></video><p><a href="' + final.name + '" download>완성 영상 MP4</a> · <a href="' + thumbnail.name + '" download>썸네일 PNG</a> · <a href="subtitles_01.srt">한국어 자막</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="' + thumbnail.name + '"><img class="cover" src="' + thumbnail.name + '" alt="특별판 EP13.5 썸네일"></a>'
    body += '<div class="box">6개 장면·본편 17컷(3·3·3·3·3·2). 제공된 나레이션 25문장 전체를 같은 남성 음성 +13%·-16Hz로 낭독했습니다. 음성 길이에 맞춰 장면을 배치했으며, 마지막 심장박동 후 소리를 끊고 기존 고정 엔딩 3초로 종료합니다.</div>'
    body += '<div class="box">내장 image_gen으로 생성한 실사풍 이미지에 카메라 이동·먼지·안개·음성 파형·신경 신호와 자막을 결합한 이미지 기반 편집입니다. 각 개념의 예시 장면은 제공 대본에 따른 시각적 재연이며, 항밈 장면의 인간형 실루엣은 SCP-055의 외형을 확정한 표현이 아닙니다.</div><p><a href="../images/gallery_01.html">17컷 이미지</a> · <a href="../image_prompts_01.json">내장 image_gen 프롬프트</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">나레이션 대본</a> · <a href="upload_text_01.txt">제목·설명·출처</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots'][:-1]:
        filename = Path(shot['image']).name
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>특별판 EP13.5 · 17컷</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n영상: ' + final.name + '\n썸네일: ' + thumbnail.name + '\n길이: ' + length + '\n용량: ' + size + '\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
    credits = 'SCP 기밀 다큐멘터리 특별판 EP.13.5\n위험한 정보들\n\nSCP-055 / qntm, CptBellman\nhttps://scp-wiki.wikidot.com/scp-055\nGlossary Of Terms / SCP Wiki contributors\nhttps://scp-wiki.wikidot.com/glossary-of-terms\nAntimemetics Division Hub / qntm\nhttps://scp-wiki.wikidot.com/antimemetics-division-hub\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\nSCP Foundation 로고 / Aelanna·far2, CC BY-SA 3.0\n제작 대본: 주인님 제공 원문\n이미지·썸네일 배경: 내장 image_gen\n나레이션: Microsoft Edge TTS, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz\n저음 음악·심장박동·전자 잡음·초침: 직접 합성\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    upload = title + ' Antimeme, Amnestics, Cognitohazard, Infohazard\n인간의 기억과 정신을 침식하는 정보\n\n기억소거제, 인식재해, 정보재해, 항밈. 재단이 관리하는 네 가지 위험 정보 및 기억 통제 개념.\n\n' + credits + '\n#SCP #항밈 #기억소거제 #인식재해 #정보재해 #Antimeme #Amnestics #Cognitohazard #Infohazard #SCP055 #기밀다큐멘터리 #Shorts #Reels\n'
    (root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
    print('EP13.5 영상·썸네일·프롬프트 안내 저장하는 단계 :: ', root / 'exports/00_LATEST.html', size, flush=True)
'''
(base / '.tools/production/ep135_finish_01.py').write_text(source, encoding='utf-8')
print('EP13.5 특별판 편집·2-Pass 제작 스크립트 저장하는 단계 :: ', base / '.tools/production/ep135_finish_01.py', flush=True)
