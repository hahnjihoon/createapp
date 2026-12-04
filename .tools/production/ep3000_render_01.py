import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_3000'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
small = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 18)
mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 18)
mono_large = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 27)
input_font = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 21)
ui_font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 19)
missing = []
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
if '--final' not in sys.argv:
    print('EP19 생성 대기 이미지 확인하는 단계 :: ', missing, flush=True)
    sys.exit(0)
if missing:
    raise RuntimeError('미완료 이미지: ' + ', '.join(missing))

captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 44)
ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Header,Malgun Gothic,28,&H00DEE5DF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,7,125,215,320,1
Style: Fact,Malgun Gothic,27,&H00D5E1DF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Title,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Credit,Malgun Gothic,20,&H00BEC9C3,&H000000FF,&H00060606,&H80000000,0,0,0,0,100,100,0,0,1,1,1,5,110,210,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
events = []
srt = []
for caption in captions:
    rows = []
    row = ''
    for word in caption['text'].split():
        candidate = (row + ' ' + word).strip()
        if row and font.getlength(candidate) > 735:
            rows.append(row)
            row = word
        else:
            row = candidate
    if row:
        rows.append(row)
    parts = [rows[i:i + 2] for i in range(0, len(rows), 2)]
    weights = [len(''.join(part)) for part in parts]
    cursor = caption['start']
    for part, weight in zip(parts, weights):
        end = cursor + (caption['end'] - caption['start']) * weight / sum(weights)
        events.append((cursor, end, 'Caption', '{\\pos(490,1140)}' + '\\N'.join(part)))
        stamps = []
        for seconds in [cursor, end]:
            value = round(seconds * 1000)
            h, value = divmod(value, 3600000)
            m, value = divmod(value, 60000)
            sec, ms = divmod(value, 1000)
            stamps.append(f'{h:02d}:{m:02d}:{sec:02d},{ms:03d}')
        srt.append(str(len(srt) + 1) + '\n' + stamps[0] + ' --> ' + stamps[1] + '\n' + '\n'.join(part) + '\n')
        cursor = end
duration = p['duration_seconds']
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
for start, end, style, text in events:
    if end <= start:
        continue
    stamps = []
    for seconds in [start, end]:
        value = round(seconds * 100)
        h, value = divmod(value, 360000)
        m, value = divmod(value, 6000)
        sec, cs = divmod(value, 100)
        stamps.append(f'{h}:{m:02d}:{sec:02d}.{cs:02d}')
    ass += 'Dialogue: 1,' + stamps[0] + ',' + stamps[1] + ',' + style + ',,0,0,0,,' + text + '\n'
(root / '.production/captions_01.ass').write_text(ass, encoding='utf-8')
(root / 'exports/subtitles_01.srt').write_text('\n'.join(srt), encoding='utf-8')
concat = root / '.production/concat_01.txt'
concat.write_text('\n'.join("file '" + (root / shot['clip']).as_posix() + "'" for shot in p['shots']), encoding='utf-8')
sequence = root / '.production/sequence_01.mp4'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat), '-an', '-c', 'copy', str(sequence)], check=True)
graph = '[0:v]scale=1080:1920:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.2,fade=t=out:st=' + str(end_start - .5) + ':d=1.0,ass=.production/captions_01.ass[base];[1:v]scale=100:100[logo];[base][logo]overlay=x=440:y=470:enable=\'gte(t,' + str(end_start) + ')\'[v]'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png'), '-i', str(root / p['active_mix'])]
limit = p['encoding']['max_size_bytes']
kbps = min(2250, int((limit * .985 * 8 / duration - 128000) / 1000))
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.8)) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_01')]
candidate = root / '.production/final_candidate_01.mp4'
for attempt in range(3):
    print('EP19 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
    subprocess.run(inputs + options + ['-pass', '1', '-an', '-f', 'null', 'NUL'], check=True, cwd=str(root))
    subprocess.run(inputs + options + ['-pass', '2', '-map', '2:a:0', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(candidate)], check=True, cwd=str(root))
    size = candidate.stat().st_size
    if size <= limit:
        break
    kbps = math.floor(kbps * limit * .98 / size)
    options[options.index('-b:v') + 1] = str(kbps) + 'k'
    options[options.index('-maxrate') + 1] = str(round(kbps * 1.8)) + 'k'
    options[options.index('-bufsize') + 1] = str(kbps * 3) + 'k'
else:
    raise RuntimeError('최대 50MB 초과: ' + str(size))
encoding = {'filename': Path(p['deliverables']['final']).name, 'candidate': '.production/final_candidate_01.mp4', 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'video_codec': 'H.264 High 4.1', 'audio_codec': 'AAC', 'audio_bitrate_kbps': 128, 'mode': 'VBR 2-Pass', 'target_video_bitrate_kbps': kbps, 'file_bytes': size, 'file_MB': round(size / 1000000, 3), 'maximum_bytes': limit, 'increase_to_fill_size': False}
p['encoding']['actual'] = encoding
(root / '.production/encoding_01.json').write_text(json.dumps(encoding, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP19 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)
