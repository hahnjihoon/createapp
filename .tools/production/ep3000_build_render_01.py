from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep682_render_02.py').read_text(encoding='utf-8')
source = source.replace('scp_document/scp_682', 'scp_document/scp_3000').replace('EP18', 'EP19').replace('SCP-682', 'SCP-3000')
for name in ['final_candidate', 'sequence', 'concat', 'encode_pass', 'encoding']:
    source = source.replace(name + '_02', name + '_01')
start = source.index('missing = []')
end = source.index("if '--final' not in sys.argv:")
source = source[:start] + '''missing = []
for shot in p['shots']:
    path = root / shot['image']
    required = [path] + [root / shot[key] for key in ['sketch', 'archive_photo', 'drawing', 'previous_image'] if shot.get(key)]
    absent = [entry.name for entry in required if not entry.exists()]
    if absent:
        missing.extend(absent)
        continue
    clip = root / shot['clip']
    if clip.exists():
        continue
    base = ImageOps.fit(Image.open(path).convert('RGB'), (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42))
    previous = ImageOps.fit(Image.open(root / shot['previous_image']).convert('RGB'), (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42)) if shot.get('previous_image') else None
    sketch = ImageOps.fit(Image.open(root / shot['sketch']).convert('RGB'), (66, 68), method=Image.Resampling.LANCZOS, centering=(.5, .36)) if shot.get('sketch') else None
    archive = ImageOps.fit(Image.open(root / shot['archive_photo']).convert('RGB'), (238, 166), method=Image.Resampling.LANCZOS, centering=(.5, .35)) if shot.get('archive_photo') else None
    large_sketch = ImageOps.fit(Image.open(root / shot['sketch']).convert('RGB'), (139, 166), method=Image.Resampling.LANCZOS, centering=(.5, .36)) if shot.get('archive_photo') else None
    drawing = ImageOps.fit(Image.open(root / shot['drawing']).convert('RGB'), (105, 78), method=Image.Resampling.LANCZOS) if shot.get('drawing') else None
    upper_water = Image.new('RGB', (720, 1280))
    water_draw = ImageDraw.Draw(upper_water)
    for y in range(1280):
        water_draw.line((0, y, 719, y), fill=(3, round(42 - 31 * y / 1280), round(58 - 39 * y / 1280)))
    rng = np.random.default_rng(193000 + shot['id'])
    px = rng.uniform(-50, 770, 100)
    py = rng.uniform(-50, 1330, 100)
    depths = rng.uniform(.2, 1, 100)
    print('EP19 해양·기억·자료 대조 화면 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        fraction = index / max(1, shot['frames'] - 1)
        current = Image.blend(previous, base, min(1, t / shot['dissolve_seconds'])) if previous is not None and t < shot['dissolve_seconds'] else base
        zoom = 1 + .012 * fraction
        width, height = 720 / zoom, 1280 / zoom
        left = max(0, min(720 - width, 326.6667 - width / 2))
        top = max(0, min(1280 - height, 590 - height / 2))
        frame = current.transform((720, 1280), Image.Transform.EXTENT, (left, top, left + width, top + height), Image.Resampling.BICUBIC)
        if shot['name'] == 'descent' and t < 3.0:
            reveal = min(1, max(0, (t - .45) / 2.55))
            water = Image.blend(upper_water, Image.new('RGB', (720, 1280), (0, 3, 8)), min(1, t / 1.8))
            frame = Image.blend(water, frame, reveal)
        draw = ImageDraw.Draw(frame, 'RGBA')
        if shot['motion'] == 'marine_snow':
            for x, y, z in zip(px, py, depths):
                xx = (x + t * z * 2.5) % 760 - 20
                yy = (y - t * z * 4) % 1320 - 20
                draw.ellipse((xx, yy, xx + z * 1.2, yy + z * 1.2), fill=(180, 203, 217, round(9 + z * 26)))
        if shot['motion'] == 'rain':
            for x, y, z in zip(px, py, depths):
                xx = (x + t * z * 18) % 760 - 20
                yy = (y + t * z * 185) % 1320 - 20
                draw.line((xx, yy, xx + z * 2, yy + z * 11), fill=(179, 200, 215, round(7 + z * 16)), width=1)
        if shot['motion'] == 'dust':
            for x, y, z in zip(px[:30], py[:30], depths[:30]):
                xx = (x + t * z * 1.5) % 740 - 10
                yy = (y - t * z * 1.2) % 1300 - 10
                draw.ellipse((xx, yy, xx + 1, yy + 1), fill=(232, 212, 171, round(5 + z * 9)))
        draw.rectangle((0, 715, 719, 807), fill=(3, 8, 13, 65))
        if shot['graphic'] == 'faces':
            draw.rounded_rectangle((83, 238, 570, 341), radius=4, fill=(7, 17, 24, 218), outline=(150, 174, 181, 170), width=1)
            draw.text((326, 251), '기억 대조 · 여섯 명의 동일한 초상', font=small, fill=(217, 224, 210, 255), anchor='mm')
            for person in range(6):
                if t >= person * .3:
                    x = 100 + person * 76
                    frame.paste(sketch, (x, 268))
                    draw = ImageDraw.Draw(frame, 'RGBA')
                    draw.rectangle((x, 320, x + 65, 336), fill=(7, 17, 24, 210))
                    draw.text((x + 33, 328), chr(65 + person), font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 13), fill=(226, 226, 208, 255), anchor='mm')
        if shot['graphic'] == 'match':
            draw.rounded_rectangle((83, 389, 570, 660), radius=5, fill=(15, 19, 22, 223), outline=(173, 166, 140, 180), width=1)
            draw.text((326, 414), '1971 / ARCHIVE MATCH', font=mono, fill=(229, 217, 178, 255), anchor='mm')
            frame.paste(archive, (103, 447))
            frame.paste(large_sketch, (410, 447))
            draw = ImageDraw.Draw(frame, 'RGBA')
            draw.line((353, 528, 396, 528), fill=(197, 208, 182, 255), width=2)
            draw.text((222, 636), '실종 어부 기록', font=small, fill=(212, 218, 205, 255), anchor='mm')
            draw.text((480, 636), '기억 속 초상', font=small, fill=(212, 218, 205, 255), anchor='mm')
        if shot['graphic'] == 'shared_memory':
            draw.rounded_rectangle((264, 400, 389, 552), radius=4, fill=(9, 19, 24, 214), outline=(155, 180, 178, 150), width=1)
            draw.text((326, 418), '공통 기억', font=small, fill=(215, 222, 208, 255), anchor='mm')
            frame.paste(drawing, (274, 439))
            draw = ImageDraw.Draw(frame, 'RGBA')
            draw.text((326, 536), '6명 · 동일 장면', font=ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 15), fill=(215, 222, 208, 255), anchor='mm')
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
''' + source[end:]
start = source.index("duration = p['duration_seconds']")
end = source.index('for start, end, style, text in events:')
events = r'''duration = p['duration_seconds']
events.append((.25, 4.6, 'Title', '{\\pos(490,470)\\fad(160,220)\\fs21}SCP FOUNDATION\\N{\\fs19}CLASSIFIED DOCUMENTARY\\N{\\fs42}EP.19 — SCP-3000\\N{\\fs33}아난타셰샤\\N{\\fs24}OBJECT CLASS: THAUMIEL'))
end_start = duration - 2.4
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.5, 'Header', '{\\fad(100,180)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    a, b = shot['start'] + .12, min(shot['end'] - .1, end_start)
    if shot['id'] == 1:
        a_credit = max(a, 4.75)
    else:
        a_credit = a
    position = '{\\an7\\pos(125,1040)}' if shot['name'] == 'faces' else '{\\an7\\pos(125,388)}'
    label = '기억 속 해안 · 창작 재연' if shot['name'] in ['first_memory', 'second_memory'] else shot['reconstruction_label']
    events.append((a_credit, b, 'Credit', position + label))
    if shot['name'] == 'descent':
        events.append((a, b, 'Fact', '{\\pos(490,1000)\\fs24}추정 길이 600–900km · 전체 미확인\\N머리 약 2.5m · 몸통 일부 약 10m'))
    elif shot['name'] == 'biochem':
        events.append((a, b, 'Fact', '{\\pos(490,1000)\\fs25}CLASS VIII · 기억 손실 및 변질\\NY-909 · 기억소거제 제조에 활용'))
    elif shot['name'] == 'quarantine':
        events.append((a, b, 'Fact', '{\\pos(490,1010)\\fs25}자전적 기억 손실 · 정체성 혼란'))
    elif shot['name'] == 'ward':
        events.append((a, b, 'Fact', '{\\pos(490,1010)\\fs25}기억 축적 가설 · 미확정'))
    elif shot['name'] not in ['faces', 'archive', 'first_memory', 'second_memory', 'last_eye']:
        events.append((a, b, 'Fact', '{\\pos(490,1010)\\fad(100,120)}' + shot['label']))
events.extend([
    (end_start, duration, 'Title', '{\\pos(490,637)\\fs55\\fad(180,0)}SCP-3000'),
    (end_start, duration, 'Fact', '{\\pos(490,710)\\fs26}ANANTASHESHA'),
    (end_start, duration, 'Fact', '{\\pos(490,782)\\fs28}OBJECT CLASS: THAUMIEL'),
    (end_start, duration, 'Title', '{\\pos(490,874)\\fs29}기억 변질의 원리: 불명'),
    (end_start, duration, 'Fact', '{\\pos(490,982)\\fs25}SECURE. CONTAIN. PROTECT.'),
    (end_start, duration, 'Credit', '{\\pos(490,1080)\\fs16}SCP-3000 · A Random Day, djkaktus & Joreth / SCP Wiki · CC BY-SA 3.0'),
])
'''
source = source[:start] + events + source[end:]
(base / '.tools/production/ep3000_render_01.py').write_text(source, encoding='utf-8')
print('EP19 렌더러 저장하는 단계 :: ', len(source), flush=True)
