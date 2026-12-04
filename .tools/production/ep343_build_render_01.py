from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep294_render_01.py').read_text(encoding='utf-8')
source = source.replace('scp_document/scp_294', 'scp_document/scp_343').replace('EP16', 'EP17').replace('SCP-294', 'SCP-343')
start = source.index('missing = []')
end = source.index("if '--final' not in sys.argv:")
source = source[:start] + '''missing = []
street = Image.open(root / 'references/god_street_layer_01.png').convert('RGBA')
street = street.resize((107, 160), Image.Resampling.LANCZOS)
bird = Image.open(root / 'references/pigeon_layer_01.png').convert('RGBA').resize((128, 85), Image.Resampling.LANCZOS)
car = Image.open(root / 'references/car_layer_01.png').convert('RGBA').resize((240, 104), Image.Resampling.LANCZOS)
for shot in p['shots']:
    path = root / shot['image']
    if not path.exists():
        missing.append(path.name)
        continue
    clip = root / shot['clip']
    if clip.exists():
        continue
    base = ImageOps.fit(Image.open(path).convert('RGB'), (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42))
    if shot['name'] == 'control':
        ImageDraw.Draw(base).text((117, 273), '12:08:00', font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 14), fill=(185, 206, 210), anchor='mm')
    print('EP17 안정된 카메라와 정지 세계 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        absolute = shot['start'] + t
        fraction = index / max(1, shot['frames'] - 1)
        current = base
        if shot['name'] == 'prague':
            if t < 1.25:
                current = base.copy()
                current.paste(street, (286 + round(t * 2), 975), street)
            progress = min(1, max(0, (t - 1.3) / 3.0))
            progress = progress * progress * (3 - 2 * progress)
            zoom = 3.5 - 2.5 * progress
            width, height = 720 / zoom, 1280 / zoom
            left, top = (720 - width) / 2, (1280 - height) * (1 - progress)
        else:
            if shot['name'] == 'resumed_city':
                current = base.copy()
                if t < 2.2:
                    current.paste(car, (round(548 + t * 85), 452), car)
                if t < 4.0:
                    current.paste(bird, (round(-135 + t * 235), 210 + round(t * 8)), bird)
            zoom = 1.012 - .012 * fraction if shot['name'] == 'earth' else 1 + .012 * fraction
            width, height = 720 / zoom, 1280 / zoom
            left = max(0, min(720 - width, 326.6667 - width / 2))
            top = max(0, min(1280 - height, 590 - height / 2))
        frame = current.transform((720, 1280), Image.Transform.EXTENT, (left, top, left + width, top + height), Image.Resampling.BICUBIC)
        draw = ImageDraw.Draw(frame, 'RGBA')
        draw.rectangle((0, 715, 719, 807), fill=(3, 8, 13, 65))
        if shot['graphic'] in ['control', 'rooftop']:
            card_top = 480 if shot['name'] == 'rooftop' else 413
            draw.rounded_rectangle((83, card_top, 296, card_top + 186), radius=4, fill=(7, 15, 21, 218), outline=(169, 184, 185, 170), width=1)
            elapsed = min(60, max(0, absolute - p['experiment']['freeze_start'] + 1 / 30))
            minutes = int(elapsed // 60)
            seconds = elapsed - minutes * 60
            timer = str(minutes).zfill(2) + ':' + format(seconds, '05.2f')
            draw.text((190, card_top + 25), 'RESEARCHER WATCH', font=mono, fill=(184, 199, 204, 255), anchor='mm')
            draw.text((190, card_top + 68), timer, font=mono_large, fill=(238, 222, 174, 255), anchor='mm')
            draw.text((190, card_top + 120), 'EXTERNAL CLOCK', font=mono, fill=(167, 181, 188, 255), anchor='mm')
            draw.text((190, card_top + 158), '12:08:00  /  STOP', font=mono, fill=(204, 215, 218, 255), anchor='mm')
            watch_x, watch_y, watch_size = (386, 651, 9) if shot['name'] == 'control' else (253, 427, 6)
            native_timer = str(minutes).zfill(2) + ':' + str(int(seconds)).zfill(2)
            draw.text(((watch_x - left) * zoom, (watch_y - top) * zoom), native_timer, font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', watch_size), fill=(203, 226, 211, 255), anchor='mm')
        if shot['graphic'] == 'records':
            draw.rounded_rectangle((325, 443, 566, 581), radius=4, fill=(6, 17, 25, 210), outline=(113, 157, 173, 190), width=1)
            for row, text in enumerate(['OBSERVATION LOG', 'STATUS: NORMAL', 'ANOMALY: NONE']):
                draw.text((344, 468 + row * 40), text, font=mono, fill=(210, 225, 228, 255), anchor='lm')
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
''' + source[end:]
start = source.index("duration = p['duration_seconds']")
end = source.index('for start, end, style, text in events:')
events = r'''duration = p['duration_seconds']
intro = p['shots'][1]['start'] + .15
events.append((intro, min(intro + 3.8, p['shots'][1]['end'] - .1), 'Title', '{\\pos(490,470)\\fad(150,220)\\fs21}SCP FOUNDATION\\N{\\fs19}CLASSIFIED DOCUMENTARY\\N{\\fs42}EP.17 — SCP-343\\N{\\fs33}신 (God)\\N{\\fs24}OBJECT CLASS: SAFE'))
end_start = duration - 2.4
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.5, 'Header', '{\\fad(100,180)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    a, b = shot['start'] + .12, min(shot['end'] - .1, end_start)
    if shot['name'] != 'chamber':
        events.append((a, b, 'Credit', '{\\an7\\pos(125,388)}' + shot['reconstruction_label']))
    if shot['name'] in ['frozen_coffee', 'frozen_city', 'frozen_sea']:
        events.append((a, b, 'Fact', '{\\pos(490,950)\\fs25}EXPERIMENT 343 · 변칙 현상 발생\\N외부 시간 측정 불가'))
    elif shot['name'] == 'earth':
        events.append((a, b, 'Credit', '{\\pos(490,1010)}현상 설명을 위한 상징적 연출'))
    elif shot['name'] not in ['prague', 'chamber', 'interview', 'portrait', 'return_visit', 'rooftop']:
        events.append((a, b, 'Fact', '{\\pos(490,1010)\\fad(100,120)}' + shot['label']))
events.extend([
    (end_start, duration, 'Title', '{\\pos(490,637)\\fs54\\fad(180,0)}SCP-343 — GOD'),
    (end_start, duration, 'Fact', '{\\pos(490,714)\\fs28}OBJECT CLASS: SAFE'),
    (end_start, duration, 'Title', '{\\pos(490,826)\\fs28}IDENTITY: UNVERIFIED'),
    (end_start, duration, 'Fact', '{\\pos(490,982)\\fs25}SECURE. CONTAIN. PROTECT.'),
    (end_start, duration, 'Credit', '{\\pos(490,1080)\\fs18}SCP-343 · Unknown Author / SCP Wiki · CC BY-SA 3.0'),
])
'''
source = source[:start] + events + source[end:]
source = source.replace("str(end_start) + ':d=0.3", "str(end_start - .5) + ':d=1.0")
(base / '.tools/production/ep343_render_01.py').write_text(source, encoding='utf-8')
print('EP17 렌더러 저장하는 단계 :: ', len(source), flush=True)
