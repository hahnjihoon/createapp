import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_030'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height = 720, 1280
mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 15)
small = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17)
missing = []
for shot in p['shots']:
    required = [root / shot['image']] + [root / shot[key] for key in ['end_image'] if shot.get(key)]
    absent = [path.name for path in required if not path.exists()]
    if absent:
        missing.extend(absent)
        continue
    clip = root / shot['clip']
    if clip.exists():
        continue
    frame_base = ImageOps.fit(Image.open(root / shot['image']).convert('RGB'), (width, height), method=Image.Resampling.LANCZOS)
    after = ImageOps.fit(Image.open(root / shot['end_image']).convert('RGB'), (width, height), method=Image.Resampling.LANCZOS) if shot.get('end_image') else None
    name = shot['name']
    rng = np.random.default_rng(24030 + shot['id'])
    particles = [(rng.uniform(40, 660), rng.uniform(280, 1050), rng.uniform(.3, 1)) for _ in range(20)]
    screen_box = shot.get('screen_box', [103, 346, 561, 665])
    print('EP24 장면과 동작 편집하는 단계 :: ', shot['id'], name, flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '3', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        progress = index / max(1, shot['frames'] - 1)
        current = frame_base.copy()
        if after is not None:
            if name == 'awakening':
                current = Image.blend(current, after, min(1, max(0, (t - 1.8) / .8)))
            elif name == 'ariel':
                current = Image.blend(current, after, min(1, max(0, (t - 2.0) / .5)))
            elif name in ['alchemists', 'learning']:
                current = Image.blend(current, after, min(1, max(0, (t - 2.0) / .7)))
            elif name == 'lights_out':
                current = Image.blend(current, after, min(1, max(0, (t - 2.5) / .4)))
        draw = ImageDraw.Draw(current, 'RGBA')
        if name in ['blueprint', 'copies', 'library', 'sealed', 'replication']:
            for x, y, z in particles[:10]:
                xx, yy = x + t * z * 2, y - t * z * 3
                draw.ellipse((xx, yy, xx + 1, yy + 1), fill=(240, 218, 174, int(8 * z)))
        if name in ['alchemists', 'learning', 'copies']:
            warm = Image.new('RGBA', (width, height), (255, 163, 59, round(2 + 2 * math.sin(t * 11) ** 2)))
            current = Image.alpha_composite(current.convert('RGBA'), warm).convert('RGB')
        if name in ['comparison', 'isolated', 'unknown']:
            x0, y0, x1, y1 = screen_box
            sw, sh = x1 - x0, y1 - y0
            screen = Image.new('RGB', (sw, sh), (4, 14, 20))
            sd = ImageDraw.Draw(screen)
            if name == 'comparison':
                sd.text((sw // 2, 20), '030-A  /  NEURAL ARCHITECTURE', font=mono, fill=(168, 199, 208), anchor='mm')
                shift = min(1, max(0, (t - 1.3) / 2.7))
                for side, color in [(0, (204, 164, 107)), (1, (93, 187, 220))]:
                    nodes = [(round(sw * (.12 + col * .14) + (1 - shift) * side * sw * .36), round(sh * (.25 + row * .2))) for col, rows in [(0, 2), (1, 3), (2, 2)] for row in range(rows)]
                    for a, b in [(0, 2), (0, 3), (1, 3), (1, 4), (2, 5), (3, 5), (3, 6), (4, 6), (5, 3)]:
                        sd.line((nodes[a], nodes[b]), fill=color, width=2)
                    for x, y in nodes:
                        sd.ellipse((x - 5, y - 5, x + 5, y + 5), fill=color)
                if shift == 1:
                    sd.text((sw * .75, sh * .7), 'MATCH', font=mono, fill=(170, 220, 183), anchor='mm')
            elif name == 'isolated':
                sd.text((sw // 2, 22), 'ARIEL-01  /  OFFLINE', font=mono, fill=(164, 198, 213), anchor='mm')
                for k in range(5):
                    y = 66 + k * 34
                    sd.line([(20 + x, y + 8 * math.sin(x * .045 - t * 2 + k)) for x in range(sw - 40)], fill=(50, 115 + k * 13, 156), width=1)
                sd.text((sw // 2, sh - 25), 'SYNTHETIC NUMERIC INPUT ONLY', font=mono, fill=(132, 172, 184), anchor='mm')
            else:
                if t < 1.2:
                    for k in range(5):
                        sd.text((30, 42 + k * 42), '0 1 0 0 1 1 0 1 0 1', font=mono, fill=(110, 169, 186))
                else:
                    visible = min(7, int((t - 1.2) / .42) + 1)
                    for row in range(1 if t < 4.4 else 3):
                        for k in range(visible):
                            cx, cy, radius = 38 + k * (sw - 76) / 6, 90 + row * 58, 11
                            color = (119, 203, 236)
                            sides = 3 + k % 4
                            vertices = [(cx + radius * math.cos(j * 2 * math.pi / sides - math.pi / 2), cy + radius * math.sin(j * 2 * math.pi / sides - math.pi / 2)) for j in range(sides)]
                            sd.line(vertices + [vertices[0]], fill=color, width=2)
                            sd.line((cx - radius, cy, cx + radius, cy), fill=color, width=1)
                            sd.line((cx, cy + radius, cx + (k % 3 - 1) * radius, cy + radius + 7), fill=color, width=2)
            current.paste(screen, (x0, y0))
        if name == 'language':
            draw = ImageDraw.Draw(current)
            for center_x, color in [(194, (62, 48, 32)), (494, (115, 199, 230))]:
                for k in range(7):
                    cx, cy, radius = center_x - 74 + k * 24.5, 574, 7
                    sides = 3 + k % 4
                    points = [(cx + radius * math.cos(j * 2 * math.pi / sides - math.pi / 2), cy + radius * math.sin(j * 2 * math.pi / sides - math.pi / 2)) for j in range(sides)]
                    draw.line(points + [points[0]], fill=color, width=2)
                    draw.line((cx - radius, cy, cx + radius, cy), fill=color, width=1)
                    draw.line((cx, cy + radius, cx + (k % 3 - 1) * radius, cy + radius + 5), fill=color, width=1)
        if name == 'replication':
            draw = ImageDraw.Draw(current)
            for k in range(7):
                cx, cy, radius = 204 + k * 23, 550, 7
                sides = 3 + k % 4
                points = [(cx + radius * math.cos(j * 2 * math.pi / sides - math.pi / 2), cy + radius * math.sin(j * 2 * math.pi / sides - math.pi / 2)) for j in range(sides)]
                draw.line(points + [points[0]], fill=(72, 52, 31), width=2)
                draw.line((cx - radius, cy, cx + radius, cy), fill=(72, 52, 31), width=1)
                draw.line((cx, cy + radius, cx + (k % 3 - 1) * radius, cy + radius + 5), fill=(72, 52, 31), width=1)
        if name == 'memory':
            draw = ImageDraw.Draw(current, 'RGBA')
            if t > 2:
                alpha = round(220 * min(1, (t - 2) / .5))
                draw.rounded_rectangle((109, 568, 550, 651), radius=5, fill=(5, 14, 20, alpha))
                draw.text((330, 585), '창조자 정보 접근 불가' if name == 'memory' else '지성의 복제 · 동일한 연결 구조', font=small, fill=(192, 213, 217, alpha), anchor='mm')
                for center_x, color in [(220, (223, 184, 121, alpha)), (447, (115, 199, 230, alpha))]:
                    for k in range(7):
                        cx, cy, radius = center_x - 74 + k * 24.5, 620, 7
                        sides = 3 + k % 4
                        points = [(cx + radius * math.cos(j * 2 * math.pi / sides - math.pi / 2), cy + radius * math.sin(j * 2 * math.pi / sides - math.pi / 2)) for j in range(sides)]
                        draw.line(points + [points[0]], fill=color, width=2)
                        draw.line((cx - radius, cy, cx + radius, cy), fill=color, width=1)
                        draw.line((cx, cy + radius, cx + (k % 3 - 1) * radius, cy + radius + 5), fill=color, width=1)
        if name in ['network', 'datacenter', 'successor', 'global', 'vacuum']:
            layer = Image.new('RGBA', (width, height))
            ld = ImageDraw.Draw(layer)
            for k, (x, y, z) in enumerate(particles):
                if name == 'vacuum':
                    color = (255, 164, 72, round(10 + 15 * math.sin(t * 2 + k) ** 2))
                else:
                    color = (75, 171, 244, round(15 + 25 * math.sin(t * 2 + k) ** 2))
                ld.ellipse((x - 2, y - 2, x + 2, y + 2), fill=color)
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(3))).convert('RGB')
        if name == 'learning':
            draw = ImageDraw.Draw(current, 'RGBA')
            draw.rounded_rectangle((108, 598, 553, 663), radius=4, fill=(17, 12, 7, 180))
            draw.text((330, 621), '입력 → 판단 → 오류 수정 → 학습', font=small, fill=(230, 201, 151, 255), anchor='mm')
            for k in range(4):
                x = 156 + k * 112
                draw.ellipse((x - 3, 647, x + 3, 653), fill=(238, 182, 89, 235 if int(t * 1.5) % 4 == k else 50))
        stable = name in ['comparison', 'isolated', 'unknown', 'language', 'awakening', 'ariel', 'alchemists', 'lights_out']
        zoom = 1 if stable else 1.012 + .022 * progress
        w, h = width / zoom, height / zoom
        left = max(0, min(width - w, 326 - w / 2))
        top = max(0, min(height - h, 570 - h / 2))
        current = current.transform((width, height), Image.Transform.EXTENT, (left, top, left + w, top + h), Image.Resampling.BICUBIC)
        if name == 'lights_out' and t > 2.55:
            current = ImageEnhance.Brightness(current).enhance(max(.025, 1 - (t - 2.55) * 2.5))
        if name == 'successor' and t > 4.8:
            current = ImageEnhance.Brightness(current).enhance(max(.45, 1 - (t - 4.8) * .4))
        process.stdin.write(current.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
if '--final' not in sys.argv:
    print('EP24 미완료 이미지 확인하는 단계 :: ', missing, flush=True)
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
black_start = duration + 1
events.append((.2, 5.7, 'Title', '{\\pos(490,414)\\fad(150,160)\\fs25}EP.24  |  SCP-030\\N{\\fs42}호문쿨루스\\N{\\fs23}THE HOMUNCULUS\\N{\\fs23}OBJECT CLASS: SAFE'))
events.append((.2, 5.7, 'Fact', '{\\pos(490,1010)\\fs24}SCP 기밀 사건 재구성 · 런던 발굴 현장'))
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.4, 'Header', '{\\fad(80,150)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots'][1:]:
    label = shot['label']
    if font.getlength(label) * 25 / 44 > 735:
        pieces = label.split(' · ')
        label = (' · '.join(pieces[:1]) + '\\N' + ' · '.join(pieces[1:])) if len(pieces) > 1 else label
    events.append((shot['start'] + .12, min(shot['end'] - .12, black_start), 'Fact', '{\\pos(490,1010)\\fad(80,100)\\fs25}' + label))
events.append((black_start, duration, 'Title', '{\\pos(490,650)\\fs43}SCP-030\\N{\\fs29}OBJECT CLASS: SAFE'))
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
    print('EP24 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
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
print('EP24 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)
