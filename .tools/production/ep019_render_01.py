import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_019'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height = 720, 1280
mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 17)
small = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 18)
prepared = {}
for shot in p['shots']:
    if shot['name'] in ['swarm', 'engraving']:
        shot['clip'] = shot['clip'].replace('_01.mp4', '_02.mp4')
    if shot['name'] in ['specimens', 'pattern', 'inside_room', 'swarm', 'observer']:
        revised = shot['image'].replace('_01.png', '_02.png')
        if (root / revised).exists():
            shot['image'] = revised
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
    rng = np.random.default_rng(22019 + shot['id'])
    particles = [(rng.uniform(60, 650), rng.uniform(760, 1120), rng.uniform(.3, 1)) for _ in range(15)]
    image_array = np.asarray(base)
    black_pixels = Image.fromarray(((image_array.max(axis=2) < 35) * 255).astype(np.uint8))
    grid_y, grid_x = np.mgrid[0:height, 0:width]
    propagation = grid_y / height + .3 * (1 - grid_x / width)
    screen_inverse = None
    quads = {
        'control': [(114, 354), (597, 354), (597, 600), (114, 600)],
        'analysis': [(195, 315), (657, 285), (657, 554), (195, 552)],
        'emergency': [(116, 347), (563, 347), (563, 583), (116, 583)],
    }
    if shot['name'] in quads:
        matrix, values = [], []
        for (u, v), (x, y) in zip([(0, 0), (640, 0), (640, 360), (0, 360)], quads[shot['name']]):
            matrix.extend([[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]])
            values.extend([u, v])
        screen_inverse = np.linalg.solve(np.array(matrix), np.array(values))
    thermal = ImageOps.colorize(ImageOps.grayscale(base), black=(13, 7, 48), mid=(152, 29, 83), white=(255, 237, 119))
    print('EP22 컷 영상 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        progress = index / max(1, shot['frames'] - 1)
        name = shot['name']
        current = base.copy()
        if name == 'emergence':
            current = Image.blend(base, states['end_image'], min(1, max(0, (t - 1.9) / .45)))
        elif name == 'ceramic':
            amount = min(1, max(0, (t - .6) / 5.1))
            mask = Image.fromarray((np.clip((amount * 1.65 - propagation) / .16, 0, 1) * 255).astype(np.uint8))
            current = Image.composite(states['end_image'], base, mask)
        elif name == 'contraction':
            if t < 3.6:
                current = Image.blend(base, states['mid_image'], min(1, max(0, (t - .8) / 2.8)))
            else:
                current = Image.blend(states['mid_image'], states['end_image'], min(1, (t - 3.6) / 2.2))
        elif name == 'engraving':
            current = Image.blend(base, states['end_image'], min(1, max(0, (t - 4.4) / 2.4)))
        elif name == 'observer':
            current = Image.blend(base, states['end_image'], min(1, max(0, (t - 8.5) / .38)))
        if name == 'resistance' and t < 2.0:
            current = Image.blend(thermal, base, min(1, max(0, (t - 1.3) / .7)))
            ImageDraw.Draw(current).text((97, 265), 'THERMAL / VISIBLE', font=mono, fill=(224, 229, 215))
        if name == 'incineration':
            layer = Image.new('RGBA', (width, height))
            draw = ImageDraw.Draw(layer)
            intensity = int(8 + 5 * math.sin(t * 11) ** 2)
            draw.ellipse((20, 440, 660, 1080), fill=(255, 104, 28, intensity))
            for x, y, depth in particles:
                xx = x + 3 * math.sin(t * 2 + y)
                yy = 820 - ((t * 33 * depth + y) % 210)
                draw.ellipse((xx, yy, xx + 1, yy + 2), fill=(255, 169, 57, round(45 * depth)))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(.6))).convert('RGB')
        if name in ['pot_hero', 'emergence', 'shards']:
            layer = Image.new('RGBA', (width, height))
            draw = ImageDraw.Draw(layer)
            for x, y, depth in particles[:8]:
                xx = (x + t * depth * 8) % 720
                yy = 827 + (y % 120)
                draw.ellipse((xx - 27, yy - 5, xx + 35, yy + 5), fill=(215, 229, 233, round(5 * depth)))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(13))).convert('RGB')
        if name == 'evacuation':
            layer = Image.new('RGBA', (width, height))
            draw = ImageDraw.Draw(layer)
            draw.ellipse((100, 182, 196, 303), fill=(255, 18, 12, round(25 * math.sin(t * 4.6) ** 2)))
            draw.ellipse((358, 346, 408, 401), fill=(255, 18, 12, round(20 * math.sin(t * 4.6) ** 2)))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(12))).convert('RGB')
        if screen_inverse is not None:
            screen = Image.new('RGB', (640, 360), (5, 13, 19))
            sd = ImageDraw.Draw(screen)
            if name == 'control':
                view = ImageOps.contain(prepared['emergence'], (350, 320))
                screen.paste(view, (44, 22))
                sd = ImageDraw.Draw(screen)
                sd.text((330, 49), 'SCP-019 / LIVE', font=mono, fill=(189, 219, 211))
                sd.text((330, 93), 'ACTIVITY: LOW', font=mono, fill=(166, 198, 190))
                sd.text((330, 133), 'TEMPERATURE: 0 C', font=mono, fill=(166, 198, 190))
                for k in range(4):
                    y = 200 + k * 30
                    sd.line([(330 + x, y + 5 * math.sin(x * .15 - t * 3 + k)) for x in range(255)], fill=(76, 144, 139), width=1)
            elif name == 'emergency':
                if t < .75:
                    sd.text((320, 180), 'SIGNAL LOST', font=mono, fill=(178, 124, 91), anchor='mm')
                else:
                    view = ImageOps.contain(prepared['inside_room'], (560, 330))
                    screen.paste(view, ((640 - view.width) // 2, 15))
                    sd = ImageDraw.Draw(screen)
                    sd.text((15, 16), 'WIRELESS / RESTORED', font=mono, fill=(181, 215, 190))
                    if t < 1.25:
                        noise = Image.fromarray(rng.integers(0, 155, (180, 320), dtype=np.uint8)).convert('RGB').resize((640, 360))
                        screen = Image.blend(screen, noise, .28)
            else:
                sd.text((159, 26), '격리실 구조', font=small, fill=(188, 221, 235), anchor='mm')
                sd.text((480, 26), '도자기 문양', font=small, fill=(226, 179, 128), anchor='mm')
                room = [(56, 118), (221, 118), (270, 174), (270, 294), (107, 294), (56, 236), (56, 118)]
                sd.line(room, fill=(126, 187, 218), width=3)
                sd.line([(56, 118), (107, 174), (270, 174)], fill=(126, 187, 218), width=2)
                sd.line([(107, 174), (107, 294)], fill=(126, 187, 218), width=2)
                for k in range(5):
                    sd.line((110 + k * 31, 285, 62 + k * 31, 232), fill=(52, 92, 119), width=1)
                shift = min(1, max(0, (t - 2.4) / 1.6))
                offset = 333 * (1 - shift)
                for inset in [0, 16, 32]:
                    sd.rectangle((offset + 70 + inset, 130 + inset, offset + 248 - inset, 287 - inset), outline=(211, 151, 94), width=2)
                sd.line((offset + 70, 130, offset + 248, 287), fill=(211, 151, 94), width=2)
                sd.line((offset + 248, 130, offset + 70, 287), fill=(211, 151, 94), width=2)
                if shift > .95:
                    sd.text((476, 188), '공간 구조 일치', font=small, fill=(174, 216, 173), anchor='mm')
            overlay = screen.convert('RGBA').transform((width, height), Image.Transform.PERSPECTIVE, screen_inverse, Image.Resampling.BICUBIC)
            overlay.putalpha(ImageChops.multiply(overlay.getchannel('A'), black_pixels))
            current = Image.alpha_composite(current.convert('RGBA'), overlay).convert('RGB')
        stable = name in ['emergence', 'ceramic', 'contraction', 'engraving', 'control', 'analysis', 'emergency']
        zoom = 1 if stable else 1.012 + .012 * progress
        if name == 'observer':
            zoom = 1.11 - .10 * progress
        if name == 'pattern':
            zoom = 1.07
        if name == 'swarm':
            zoom = 1.05
        if name == 'engraving':
            camera = min(1, max(0, (t - 3.0) / 5.0))
            zoom = 1 + camera
        w, h = width / zoom, height / zoom
        left = max(0, min(width - w, 330 - w / 2 + progress * 3))
        top = max(0, min(height - h, 570 - h / 2))
        if name in ['pattern', 'swarm']:
            top = height - h
        if name == 'engraving':
            left = width - w
            top = 375 * camera
        current = current.transform((width, height), Image.Transform.EXTENT, (left, top, left + w, top + h), Image.Resampling.BICUBIC)
        process.stdin.write(current.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
if '--final' not in sys.argv:
    print('EP22 미완료 이미지 확인하는 단계 :: ', missing, flush=True)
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
black_start = duration - 1
events.append((.2, 5.7, 'Title', '{\\pos(490,414)\\fad(150,160)\\fs25}EP.22  |  SCP-019\\N{\\fs42}괴물 항아리\\N{\\fs23}THE MONSTER POT\\N{\\fs23}OBJECT CLASS: KETER'))
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.4, 'Header', '{\\fad(80,150)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots'][1:]:
    events.append((shot['start'] + .12, min(shot['end'] - .12, black_start), 'Fact', '{\\pos(490,1010)\\fad(80,100)\\fs25}' + shot['label']))
events.append((black_start, duration, 'Title', '{\\pos(490,650)\\fs43}SCP-019\\N{\\fs29}OBJECT CLASS: KETER'))
events.append((black_start, duration, 'Credit', '{\\pos(490,850)\\fs24}SECURE. CONTAIN. PROTECT.'))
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
candidate = root / '.production/final_candidate_01.mp4'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-i', str(root / p['active_mix']), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png')]
limit = p['encoding']['max_size_bytes']
kbps = p['encoding']['nominal_video_bitrate_kbps']
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.8)) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_01')]
for attempt in range(3):
    print('EP22 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
    subprocess.run(inputs + options + ['-pass', '1', '-an', '-f', 'null', 'NUL'], check=True, cwd=str(root))
    subprocess.run(inputs + options + ['-pass', '2', '-map', '1:a:0', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(candidate)], check=True, cwd=str(root))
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
print('EP22 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)
