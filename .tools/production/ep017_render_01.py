import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_017'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height = 720, 1280
mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 15)
small = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 18)
prepared = {}
for shot in p['shots']:
    if (root / shot['image']).exists():
        prepared[shot['name']] = ImageOps.fit(Image.open(root / shot['image']).convert('RGB'), (width, height), method=Image.Resampling.LANCZOS)
missing = []
for shot in p['shots']:
    required = [root / shot['image']] + [root / shot[key] for key in ['mid_image', 'end_image'] if shot.get(key)]
    absent = [path.name for path in required if not path.exists()]
    if absent:
        missing.extend(absent)
        continue
    clip = root / shot['clip']
    if clip.exists():
        continue
    base = prepared[shot['name']]
    states = {key: ImageOps.fit(Image.open(root / shot[key]).convert('RGB'), (width, height), method=Image.Resampling.LANCZOS) for key in ['mid_image', 'end_image'] if shot.get(key)}
    rng = np.random.default_rng(21017 + shot['id'])
    lights = []
    for i in range(230):
        distance = rng.uniform(0, 1)
        lights.append((rng.uniform(82, 580), 438 + (distance ** 1.5) * 260, .55 + distance * 1.1, rng.uniform(.4, 4.3)))
    smoke_centers = {'entity': (269, 620), 'chamber': (320, 590), 'final_entity': (300, 640)}
    screen_quad = [(89, 309), (629, 309), (629, 586), (89, 586)] if shot['name'] == 'control' else [(94, 231), (590, 282), (590, 526), (94, 517)]
    screen_inverse = None
    if shot['name'] in ['control', 'restored']:
        matrix, values = [], []
        for (u, v), (x, y) in zip([(0, 0), (640, 0), (640, 360), (0, 360)], screen_quad):
            matrix.extend([[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]])
            values.extend([u, v])
        screen_inverse = np.linalg.solve(np.array(matrix), np.array(values))
    print('EP21 컷 영상 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        progress = index / max(1, shot['frames'] - 1)
        name = shot['name']
        current = base.copy()
        if states:
            change = .7 if name == 'absorption' else 1.35
            if t >= change + 1.15:
                current = states['end_image'].copy()
            elif t >= change + .65:
                current = Image.blend(states['mid_image'], states['end_image'], (t - change - .65) / .5)
            elif t >= change:
                current = Image.blend(base, states['mid_image'], min(1, (t - change) / .16))
        draw = ImageDraw.Draw(current, 'RGBA')
        if name in ['receiver', 'transmitter']:
            cx, cy = (202, 500) if name == 'receiver' else (306, 485)
            pulse = int(12 + 100 * (math.sin(t * 7.4) > .6))
            draw.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(72, 255, 126, pulse))
            if name == 'receiver':
                points = [(448 + x, 296 + 5 * math.sin(x * .13 - t * 8) + 14 * math.sin(x * .4 - t * 13) * math.exp(-((x - 57 - 19 * math.sin(t)) / 18) ** 2)) for x in range(106)]
                draw.line(points, fill=(105, 222, 154, 180), width=1)
        if name in smoke_centers:
            cx, cy = smoke_centers[name]
            layer = Image.new('RGBA', (width, height))
            ld = ImageDraw.Draw(layer)
            for k in range(12):
                angle = k * 2.399 + t * .11
                x = cx + math.cos(angle) * (47 + 5 * math.sin(t + k))
                y = cy - 25 + math.sin(angle) * 93 - 3 * math.sin(t * .6 + k)
                radius = 7 + k % 4
                ld.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(0, 0, 0, 10))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(7))).convert('RGB')
        if screen_inverse is not None:
            screen = Image.new('RGB', (640, 360), (4, 9, 12))
            sd = ImageDraw.Draw(screen)
            if name == 'control':
                scene_frame = prepared['entity'].crop((130, 340, 450, 760))
                screen.paste(ImageOps.contain(scene_frame, (260, 310)), (50, 25))
                sd = ImageDraw.Draw(screen)
                sd.text((360, 44), 'DARK INTERIOR', font=mono, fill=(174, 210, 201))
                sd.text((360, 77), 'PROBE / READY', font=mono, fill=(164, 193, 187))
                for k in range(4):
                    points = [(360 + x, 140 + k * 39 + 9 * math.sin(x * .15 - t * 3 + k)) for x in range(230)]
                    sd.line(points, fill=(89, 171, 152), width=1)
            elif t < .8:
                sd.text((320, 180), 'SIGNAL LOST', font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 24), fill=(173, 106, 96), anchor='mm')
            elif t < 1.65:
                sd.text((320, 180), '14 SECONDS LATER', font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 22), fill=(188, 198, 197), anchor='mm')
            else:
                screen = ImageOps.fit(prepared['interior'].crop((0, 290, 720, 850)), (640, 360))
                sd = ImageDraw.Draw(screen)
                sd.text((22, 18), 'CONNECTION RESTORED', font=mono, fill=(178, 214, 190))
                if t < 2.05:
                    static = rng.integers(0, 180, (180, 320), dtype=np.uint8)
                    noise = Image.fromarray(static).convert('RGB').resize((640, 360))
                    screen = Image.blend(screen, noise, .35)
            overlay = screen.convert('RGBA').transform((width, height), Image.Transform.PERSPECTIVE, screen_inverse, Image.Resampling.BICUBIC)
            current = Image.alpha_composite(current.convert('RGBA'), overlay).convert('RGB')
        if name in ['interior', 'debris', 'settlement']:
            layer = Image.new('RGBA', (width, height))
            ld = ImageDraw.Draw(layer)
            shift = math.sin(t * .45) * 40
            ld.polygon([(302, 922), (140 + shift, 483), (480 + shift, 469)], fill=(207, 222, 230, 7))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(18))).convert('RGB')
        if name == 'survivors':
            layer = Image.new('RGBA', (width, height))
            ld = ImageDraw.Draw(layer)
            for x, y, stamp in [(272, 622, .6), (185, 580, 1.75), (449, 585, 3.1)]:
                strength = max(0, min(1, (t - stamp) / .22))
                if strength:
                    ld.polygon([(x, y), (x - 20, y + 120), (x + 34, y + 120)], fill=(214, 226, 235, round(19 * strength)))
                    ld.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(239, 245, 255, round(220 * strength)))
            current = Image.alpha_composite(current.convert('RGBA'), layer).convert('RGB')
        if name == 'lights':
            layer = Image.new('RGBA', (width, height))
            ld = ImageDraw.Draw(layer)
            for x, y, radius, stamp in lights:
                strength = max(0, min(1, (t - stamp) / .25))
                if strength:
                    ld.ellipse((x - radius * 3, y - radius * 3, x + radius * 3, y + radius * 3), fill=(188, 213, 230, round(15 * strength)))
                    ld.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(234, 244, 250, round(225 * strength)))
            current = Image.alpha_composite(current.convert('RGBA'), layer).convert('RGB')
        if name == 'last_survivor':
            draw = ImageDraw.Draw(current, 'RGBA')
            for k in range(8):
                x, y = 66 + k * 17, 682 - k * 4
                if math.sin(t * 1.6 + k) > .7:
                    draw.ellipse((x, y, x + 1, y + 1), fill=(224, 235, 242, 165))
            if shot['end'] - shot['start'] - 1.48 < t < shot['end'] - shot['start'] - 1.25:
                static = Image.fromarray(rng.integers(0, 130, (320, 180), dtype=np.uint8)).convert('RGB').resize((width, height))
                current = Image.blend(current, static, .15)
        stable = name in ['metal_test', 'absorption', 'control', 'restored', 'receiver', 'transmitter']
        zoom = 1 if stable else 1.018 + .012 * progress
        if name == 'last_survivor':
            zoom = 1.035 - .025 * progress
        if name in ['deployment', 'absorption']:
            zoom = 1.08 if name == 'deployment' else 1.15
        w, h = width / zoom, height / zoom
        left = max(0, min(width - w, 330 - w / 2 + 3 * progress))
        top = max(0, min(height - h, 580 - h / 2))
        if name in ['deployment', 'absorption']:
            top = height - h
        current = current.transform((width, height), Image.Transform.EXTENT, (left, top, left + w, top + h), Image.Resampling.BICUBIC)
        process.stdin.write(current.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
if '--final' not in sys.argv:
    print('EP21 미완료 이미지 확인하는 단계 :: ', missing, flush=True)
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
events, srt = [], []
for caption in captions:
    rows, row = [], ''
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
black_start = duration - 1.25
events.append((.25, 5.9, 'Title', '{\\pos(490,423)\\fad(150,160)\\fs26}EP.21  |  SCP-017\\N{\\fs42}그림자 인간\\N{\\fs23}SHADOW PERSON  /  KETER'))
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.4, 'Header', '{\\fad(80,150)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    if shot['id'] > 2:
        events.append((shot['start'] + .12, min(shot['end'] - .12, black_start), 'Fact', '{\\pos(490,1010)\\fad(80,100)\\fs25}' + shot['label']))
events.append((black_start, duration, 'Fact', '{\\pos(490,670)\\fs29}RESCUE OPERATION: SUSPENDED\\N{\\fs25}SCP-017 — CONTAINED'))
events.append((black_start, duration, 'Credit', '{\\pos(490,860)\\fs24}SECURE. CONTAIN. PROTECT.'))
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
graph = '[0:v]scale=1080:1920:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.18,fade=t=out:st=' + str(black_start - .03) + ':d=0.03,ass=.production/captions_01.ass[base];[2:v]scale=86:86[logo];[base][logo]overlay=x=447:y=450:enable=\'gte(t,' + str(black_start) + ')\'[v]'
candidate = root / '.production/final_candidate_02.mp4'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-i', str(root / p['active_mix']), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png')]
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-map', '1:a:0', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-crf', '21', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart']
print('EP21 최종 인코딩하는 단계 :: ', duration, flush=True)
subprocess.run(inputs + options + [str(candidate)], check=True, cwd=str(root))
limit = p['encoding']['max_size_bytes']
mode = 'CRF 21'
if candidate.stat().st_size > limit:
    kbps = int((limit * .98 * 8 / duration - 128000) / 1000)
    revised = options.copy()
    revised[revised.index('-crf'):revised.index('-crf') + 2] = ['-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.6)) + 'k', '-bufsize', str(kbps * 3) + 'k']
    revised += ['-passlogfile', str(root / '.production/encode_pass_01')]
    first = revised.copy()
    first[first.index('-map', first.index('-map') + 1):first.index('-map', first.index('-map') + 1) + 2] = []
    subprocess.run(inputs + first + ['-pass', '1', '-an', '-f', 'null', 'NUL'], check=True, cwd=str(root))
    subprocess.run(inputs + revised + ['-pass', '2', str(candidate)], check=True, cwd=str(root))
    mode = 'VBR 2-Pass; initial output exceeded 50MB'
size = candidate.stat().st_size
if size > limit:
    raise RuntimeError('최대 50MB 초과: ' + str(size))
encoding = {'filename': Path(p['deliverables']['final']).name, 'candidate': '.production/final_candidate_02.mp4', 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'video_codec': 'H.264 High 4.1', 'audio_codec': 'AAC', 'audio_bitrate_kbps': 128, 'mode': mode, 'file_bytes': size, 'file_MB': round(size / 1000000, 3), 'maximum_bytes': limit, 'increase_to_fill_size': False}
p['encoding']['actual'] = encoding
(root / '.production/encoding_01.json').write_text(json.dumps(encoding, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP21 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)
