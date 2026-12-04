from pathlib import Path

base = Path(__file__).resolve().parents[2]
template = (base / '.tools/production/ep019_render_01.py').read_text(encoding='utf-8')
tail = template[template.index("captions = json.loads"):]
tail = tail.replace('EP22', 'EP24').replace('EP.22', 'EP.24').replace('SCP-019', 'SCP-030').replace('괴물 항아리', '호문쿨루스').replace('THE MONSTER POT', 'THE HOMUNCULUS').replace('KETER', 'SAFE')
tail = tail.replace('black_start = duration - 1', 'black_start = duration + 1')
tail = tail.replace("for scene in p['scenes'][1:]:", "events.append((.2, 5.7, 'Fact', '{\\\\pos(490,1010)\\\\fs24}SCP 기밀 사건 재구성 · 런던 발굴 현장'))\nfor scene in p['scenes'][1:]:")
tail = tail.replace("    events.append((shot['start'] + .12, min(shot['end'] - .12, black_start), 'Fact', '{\\\\pos(490,1010)\\\\fad(80,100)\\\\fs25}' + shot['label']))", "    label = shot['label']\n    if font.getlength(label) * 25 / 44 > 735:\n        pieces = label.split(' · ')\n        label = (' · '.join(pieces[:1]) + '\\\\N' + ' · '.join(pieces[1:])) if len(pieces) > 1 else label\n    events.append((shot['start'] + .12, min(shot['end'] - .12, black_start), 'Fact', '{\\\\pos(490,1010)\\\\fad(80,100)\\\\fs25}' + label))")
prefix = r'''import json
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

'''
(base / '.tools/production/ep030_render_01.py').write_text(prefix + tail, encoding='utf-8')
print('EP24 전용 렌더러 저장하는 단계 :: ', base / '.tools/production/ep030_render_01.py', flush=True)
