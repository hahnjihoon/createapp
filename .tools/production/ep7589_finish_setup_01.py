from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep6824_finish_01.py').read_text(encoding='utf-8')
source = source.replace('scp_document/shorts/scp_6824', 'scp_document/shorts/scp_7589').replace('EP31', 'EP32').replace('EP.31', 'EP.32').replace('SCP-6824', 'SCP-7589').replace('THAUMIEL', 'KETER').replace('Thaumiel', 'Keter')
source = source.replace("('늑대인간', 1100, 61, 'white'), ('보름달은 언제나 다시 떠오른다.', 1180, 29, 'white')", "('뱀파이어', 1100, 61, 'white'), ('수백 년 동안 죽은 채 살아온 인간', 1180, 29, 'white')")
source = source.replace('보름달은 언제나 다시 떠오른다.', '피에 대한 갈망이 사라져도 괴물은 남는다.')
source = source.replace('1.014-0.018*on/', '1.024-0.014*on/')
start = source.index("if stage == 'sound':")
end = source.index("if stage == 'render':")
sound = r'''
if stage == 'sound':
    sr = 48000
    count = round(duration * sr)
    music = np.zeros((count, 2), dtype=np.float32)
    effects = np.zeros((count, 2), dtype=np.float32)
    rng = np.random.default_rng(327589)
    notes = [73.416, 110, 146.832, 110, 69.296, 103.826, 138.592, 103.826, 65.406, 98, 130.813, 98, 69.296, 103.826, 138.592, 82.407]
    for index, tick in enumerate(np.arange(0, body_end, .43)):
        a, b = round(tick * sr), min(count, round((tick + .6) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        env = np.minimum(1, t / .045) * np.minimum(1, (len(t) / sr - t) / .16)
        phase = 2 * np.pi * notes[index % len(notes)] * t + .014 * np.sin(2 * np.pi * 5.2 * t)
        cello = np.zeros(len(t), dtype=np.float32)
        for harmonic in range(1, 13):
            cello += np.sin(phase * harmonic) * (.019 / harmonic ** 1.3)
        cello += rng.normal(0, .0008, len(t)).astype(np.float32)
        music[a:b, 0] += cello * env
        music[a:b, 1] += cello * env * .94
    events = []
    for tick in np.arange(.5, body_end - .7, .79):
        events.extend([(float(tick), 'heart', .020, .22), (float(tick + .17), 'heart', .012, .18)])
    for shot in p['shots'][:-1]:
        a, b = round(shot['start'] * sr), round(shot['end'] * sr)
        t = np.arange(b - a, dtype=np.float32) / sr
        if shot['name'] in ['moon_castle', 'medieval_village', 'stone_throne', 'bat_balcony']:
            noise = rng.normal(0, 1, len(t)).astype(np.float32)
            wind = np.convolve(noise, np.ones(43, dtype=np.float32) / 43, mode='same') * .018
            effects[a:b, 0] += wind
            effects[a:b, 1] += np.roll(wind, 47) * .92
        if shot['name'] in ['moon_castle', 'medieval_village', 'stone_throne']:
            events.append((shot['start'] + .15, 'bell', .035, min(5.0, shot['end'] - shot['start'])))
        if shot['name'] in ['moon_castle', 'bat_balcony']:
            events.append((shot['start'] + .6, 'wings', .025, 1.7))
        if shot['name'] in ['iron_strength', 'blood_trigger', 'lab_aftermath']:
            events.append((shot['start'] + .3, 'metal', .045, .95))
        if shot['name'] == 'lab_aftermath':
            alarm = .006 * np.sin(np.cumsum(2 * np.pi * (650 + 100 * np.sin(t * 3)) / sr))
            effects[a:b] += alarm[:, None]
    events.append((body_end + .08, 'end', .045, 2.1))
    for tick, kind, gain, length in events:
        a, b = round(tick * sr), min(count, round((tick + length) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        noise = rng.normal(0, 1, len(t)).astype(np.float32)
        if kind == 'heart':
            sound = gain * (np.sin(2 * np.pi * 43 * t) + .3 * np.sin(2 * np.pi * 79 * t)) * np.minimum(1, t / .008) * np.exp(-t * 25)
        elif kind == 'bell':
            sound = np.zeros(len(t), dtype=np.float32)
            for ratio, weight in [(1, 1), (2.01, .45), (2.75, .28), (4.07, .16), (5.43, .1)]:
                sound += gain * weight * np.sin(2 * np.pi * 220 * ratio * t) * np.exp(-t * (.85 + ratio * .12))
            sound *= np.minimum(1, t / .007)
        elif kind == 'wings':
            sound = gain * np.convolve(noise, np.ones(7, dtype=np.float32) / 7, mode='same') * np.maximum(0, np.sin(t * 2 * np.pi * 7)) ** 5 * np.minimum(1, t / .1) * np.minimum(1, (length - t) / .2)
        else:
            sound = gain * (np.sin(2 * np.pi * 39 * t) + .6 * np.convolve(noise, np.ones(11, dtype=np.float32) / 11, mode='same')) * np.exp(-t * 7)
            if kind == 'metal':
                for frequency in [213, 347, 671, 1129]:
                    sound += gain * .12 * np.sin(2 * np.pi * frequency * t) * np.exp(-t * 5)
        effects[a:b, 0] += sound
        effects[a:b, 1] += sound * .94
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as inp:
        narration = np.frombuffer(inp.readframes(inp.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    active = np.abs(narration) > .007
    duck = np.convolve(active.astype(np.float32)[::480], np.ones(31, dtype=np.float32) / 31, mode='same')
    duck = np.interp(np.arange(count) / 480, np.arange(len(duck)), duck)
    music *= (1 - .58 * duck)[:, None]
    effects *= (1 - .25 * duck)[:, None]
    fade = np.minimum(1, np.maximum(0, duration - np.arange(count) / sr) / .7)
    music *= fade[:, None]
    effects *= fade[:, None]
    stereo = music + effects + narration[:, None]
    assert np.max(np.abs(stereo)) < .99, np.max(np.abs(stereo))
    for name, data in [('music_01.wav', music), ('effects_01.wav', effects), ('mix_01.wav', stereo)]:
        with wave.open(str(root / 'audio' / name), 'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(sr)
            output.writeframes((data * 32767).astype(np.int16).tobytes())
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    (root / '.production/sound_events_01.json').write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP32 첼로·종소리·박쥐·심장박동·금속 음향 저장하는 단계 :: ', duration, float(np.max(np.abs(stereo))), flush=True)

'''
source = source[:start] + sound + source[end:]
start = source.index("                if shot['name'] in ['moon_forest'")
end = source.index('                pipe.stdin.write(canvas.tobytes())', start)
fx = r'''
                if shot['name'] in ['moon_castle', 'medieval_village', 'stone_throne', 'bat_balcony']:
                    fog = Image.new('RGBA', (360, 640))
                    fog_draw = ImageDraw.Draw(fog)
                    for particle in particles[:9]:
                        x = (particle[0] * 430 + t * 3) % 430 - 30
                        y = 295 + particle[1] * 85
                        fog_draw.ellipse((x - 55, y - 7, x + 55, y + 7), fill=(148, 174, 191, 5))
                    canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(12)))
                if shot['name'] in ['bat_balcony', 'foundation_contact']:
                    for x0, y0, speed, alpha, direction, size in particles[:40]:
                        x = (x0 * 410 - t * 20) % 410 - 25
                        y = (y0 * 700 + t * (50 + speed * 50)) % 700 - 30
                        draw.line((x, y, x - 1, y + 5), fill=(218, 230, 239, int(5 + alpha * 16)), width=1)
                if shot['name'] in ['castle_mirror', 'solitary_dining']:
                    draw.ellipse((0, 150, 75, 480), fill=(220, 117, 29, int(2 + 2 * (1 + math.sin(t * 3.3)))))
                if shot['name'] == 'lab_aftermath':
                    pulse = int(5 + 4 * (1 + math.sin(t * 2.4)))
                    draw.rectangle((0, 0, 24, 640), fill=(196, 12, 8, pulse))
                    draw.rectangle((338, 0, 360, 640), fill=(196, 12, 8, pulse))
'''
source = source[:start] + fx + source[end:]
start = source.index("    scene = p['scenes'][2]", source.index("if stage == 'render':"))
end = source.index("    ass = '''[Script Info]", start)
source = source[:start] + source[end:]
source = source.replace('Music of the Night', 'A Cure for Dracula')
source = source.replace("last['end'] - caption['trim'] + .06", "last['end'] - caption['trim']")
source = source[:source.index("if stage == 'publish':")]
source += r'''
if stage == 'publish':
    final = root / p['deliverables']['final']
    thumbnail = root / p['deliverables']['thumbnail']
    assert final.exists() and thumbnail.exists()
    title = 'EP.32 SCP-7589 뱀파이어 — A Cure for Dracula'
    size = f'{final.stat().st_size / 1000000:.2f} MB'
    length = f'{int(duration // 60)}분 {round(duration % 60, 1):g}초'
    style = "body{background:#101820;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif;margin:0}main{max-width:1050px;margin:auto;padding:28px}a{color:#baddde}video,.cover{display:block;width:min(100%,340px);height:auto;margin:22px auto}.box{background:#192b36;padding:20px;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px}figure{margin:0}figure img{width:100%}figcaption{font-size:13px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + title + '</h1><p>수백 년 동안 죽은 채 살아온 인간</p><p>' + length + ' · 1080×1920 · 30FPS · H.264/AAC · VBR 2-Pass · ' + size + '</p><video controls preload="metadata" poster="' + thumbnail.name + '" src="' + final.name + '"></video><p><a href="' + final.name + '" download>완성 영상 MP4</a> · <a href="' + thumbnail.name + '" download>썸네일 PNG</a> · <a href="subtitles_01.srt">한국어 자막</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="' + thumbnail.name + '"><img class="cover" src="' + thumbnail.name + '" alt="EP32 뱀파이어 썸네일"></a>'
    body += '<div class="box">7개 장면·본편 20컷(3·3·3·3·3·3·2). 첨부 나레이션 34문장을 같은 남성 음성 +13%·-16Hz로 모두 보존하고 실제 음성에 맞춰 자막과 컷을 동기화했습니다. 지정 안전영역 안에 제목·자막·엔딩을 배치했습니다.</div>'
    body += '<div class="box">내장 image_gen 실사 이미지, 안정된 카메라 이동, 안개·빗방울·촛불·경보등 효과. 첼로·교회 종소리·박쥐 날갯짓·심장박동·금속성 마찰음은 직접 합성했습니다. 화면 일렁임·메쉬 왜곡·카메라 떨림 없이 편집했습니다.</div>'
    body += '<p><a href="../images/gallery_01.html">20컷 이미지</a> · <a href="../image_prompts_01.json">이미지 생성 프롬프트</a> · <a href="../source_script_01.txt">첨부 원문</a> · <a href="../narration_script_01.txt">나레이션 대본</a> · <a href="upload_text_01.txt">유튜브 제목·설명</a></p><p>원작: <a href="https://scp-wiki.wikidot.com/scp-7589">SCP-7589 — XHAWK77X</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots'][:-1]:
        filename = Path(shot['image']).name
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>EP32 · 20컷</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n영상: ' + final.name + '\n썸네일: ' + thumbnail.name + '\n길이: ' + length + '\n용량: ' + size + '\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
    credits = 'SCP 기밀 다큐멘터리 EP.32\nSCP-7589 / A Cure for Dracula / XHAWK77X\nhttps://scp-wiki.wikidot.com/scp-7589\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\nSCP Foundation 로고 / Aelanna·far2, CC BY-SA 3.0\n제작 대본: 주인님 제공 원문\n외형·고성·마을·도시·재연 영상: 창작 연출\n이미지·썸네일 배경: 내장 image_gen\n나레이션: Microsoft Edge TTS, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz\n첼로·교회 종소리·박쥐·심장박동·금속·경보: 직접 합성\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    print('EP32 영상·썸네일·프롬프트 안내 저장하는 단계 :: ', root / 'exports/00_LATEST.html', size, flush=True)
'''
(base / '.tools/production/ep7589_finish_01.py').write_text(source, encoding='utf-8')
print('EP32 엔딩·효과·인코딩 준비하는 단계 :: ', len(source), flush=True)
