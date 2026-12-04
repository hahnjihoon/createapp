import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_016'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
assets = json.loads((root / 'assets_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
number_font = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 32)
small_font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 19)
missing = []
for shot in p['shots']:
    source = root / assets[shot['name']]['path']
    if not source.exists():
        missing.append(source.name)
        continue
    clip = root / shot['clip']
    if clip.exists() and (root / shot['image']).exists() and (root / shot['gif']).exists():
        continue
    raw = Image.open(source).convert('RGB')
    col, row = shot['pose'] % 2, shot['pose'] // 2
    photo = raw.crop((round(raw.width * col / 2) + 2, round(raw.height * row / 2) + 2, round(raw.width * (col + 1) / 2) - 2, round(raw.height * (row + 1) / 2) - 2))
    base = ImageOps.fit(photo, (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42))
    overlay = Image.new('RGBA', base.size)
    d = ImageDraw.Draw(overlay)
    for y in range(1280):
        opacity = 0
        if 196 < y < 300:
            opacity = round(90 * max(0, 1 - abs(y - 246) / 54))
        if 672 < y < 817:
            opacity = max(opacity, round(122 * max(0, 1 - abs(y - 758) / 90)))
        if opacity:
            d.line((0, y, 719, y), fill=(3, 8, 15, opacity))
    base = Image.alpha_composite(base.convert('RGBA'), overlay).convert('RGB')
    base.resize((1080, 1920), Image.Resampling.LANCZOS).save(root / shot['image'])
    rng = np.random.default_rng(16000 + shot['id'])
    count = 820 if shot['motion'] == 'blizzard' else 260 if shot['motion'] in ['snow', 'water'] else 115
    particle_x = rng.uniform(-300, 1020, count)
    particle_y = rng.uniform(-300, 1580, count)
    depth = rng.uniform(.15, 1, count)
    phases = rng.uniform(0, math.tau, count)
    print('EP13 국소 움직임 장면 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        frame = base.copy()
        draw = ImageDraw.Draw(frame, 'RGBA')
        t = index / 30
        fraction = index / max(1, shot['frames'] - 1)
        motion = shot['motion']
        if motion in ['snow', 'blizzard', 'water', 'dust', 'ice', 'micro']:
            if motion in ['snow', 'blizzard']:
                speed = 430 if motion == 'blizzard' else 88
                xs = (particle_x + t * speed * depth) % 820 - 50
                ys = (particle_y + t * (70 if motion == 'blizzard' else 38) * depth) % 1380 - 50
                for x, y, z in zip(xs, ys, depth):
                    length = 2 + z * (17 if motion == 'blizzard' else 4)
                    draw.line((x, y, x + length, y + length * .23), fill=(225, 238, 245, round(23 + z * 62)), width=1 if z < .7 else 2)
            elif motion == 'water':
                xs = (particle_x + t * depth * 7 + np.sin(t * .6 + phases) * 2) % 780 - 30
                ys = (particle_y - t * depth * 18) % 1340 - 30
                for x, y, z in zip(xs, ys, depth):
                    radius = .4 + z * 1.1
                    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(174, 212, 231, round(18 + z * 62)))
                glow = round(5 + 2 * math.sin(t * .7))
                draw.polygon([(540, 260), (80, 860), (660, 1000)], fill=(107, 164, 190, glow))
            else:
                xs = (particle_x + t * depth * 9) % 760 - 20
                ys = (particle_y - t * depth * (9 if motion == 'micro' else 4)) % 1320 - 20
                for x, y, z in zip(xs, ys, depth):
                    draw.ellipse((x, y, x + 1, y + 1), fill=(180, 194, 198, round(10 + z * 28)))
        if motion == 'signal':
            for stripe in range(3):
                y = round((320 + stripe * 86 + t * 15) % 550 + 210)
                draw.line((170, y, 500, y), fill=(172, 191, 190, 12), width=1)
        if shot['graphic'] == 'dna':
            for step in range(20):
                y = 375 + step * 11
                angle = step * .38 + t * 1.4
                x1, x2 = 326 + math.cos(angle) * 73, 326 - math.cos(angle) * 73
                draw.line((x1, y, x2, y), fill=(125, 189, 207, 105), width=1)
                draw.ellipse((x1 - 2, y - 2, x1 + 2, y + 2), fill=(164, 212, 228, 165))
                draw.ellipse((x2 - 2, y - 2, x2 + 2, y + 2), fill=(203, 163, 129, 165))
        if shot['graphic'] == 'infection':
            draw.rounded_rectangle((105, 395, 548, 581), radius=4, fill=(6, 17, 24, 220), outline=(163, 187, 196, 170), width=1)
            count_infected = min(32, 1 + round(fraction * 55))
            for cell in range(32):
                x, y = 132 + cell % 8 * 50, 440 + cell // 8 * 28
                draw.rectangle((x, y, x + 21, y + 13), fill=(204, 133, 100, 225) if cell < count_infected else (63, 82, 92, 190))
            draw.text((326, 415), '기지 인원 32명', font=small_font, fill=(236, 240, 241, 255), anchor='mm')
            draw.text((326, 566), str(count_infected) + ' / 32', font=number_font, fill=(241, 225, 209, 255), anchor='mm')
        if shot['graphic'] == 'sonar':
            cx, cy = 326, 490
            draw.ellipse((cx - 115, cy - 115, cx + 115, cy + 115), fill=(4, 17, 23, 130), outline=(113, 178, 180, 100), width=1)
            angle = t * 1.4
            draw.line((cx, cy, cx + math.cos(angle) * 115, cy + math.sin(angle) * 115), fill=(155, 219, 198, 180), width=1)
            for dx, dy in [(-35, -24), (51, 33), (15, -72)]:
                pulse = 90 + round(70 * (.5 + .5 * math.sin(t * 3 + dx)))
                draw.ellipse((cx + dx - 3, cy + dy - 3, cx + dx + 3, cy + dy + 3), fill=(164, 229, 201, pulse))
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(clip), '-filter_complex', 'fps=8,scale=270:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[c];[b][c]paletteuse=dither=bayer:bayer_scale=4', '-loop', '0', str(root / shot['gif'])], check=True)
if '--final' not in sys.argv:
    print('EP13 생성 대기 이미지 확인하는 단계 :: ', sorted(set(missing)), flush=True)
    sys.exit(0)
if missing:
    raise RuntimeError('미완료 이미지: ' + ', '.join(sorted(set(missing))))

captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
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
Style: Header,Malgun Gothic,28,&H00E5E8DD,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,7,125,215,320,1
Style: Fact,Malgun Gothic,28,&H00D8E6E7,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Title,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Credit,Malgun Gothic,21,&H00C5CEC9,&H000000FF,&H00060606,&H80000000,0,0,0,0,100,100,0,0,1,1,1,5,110,210,0,1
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
        events.append((cursor, end, 'Caption', '{\\pos(490,1150)}' + '\\N'.join(part)))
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
reveal = next(c['start'] for c in captions if c['text'] == '재단 관리 번호 SCP-016.')
events.extend([
    (reveal, reveal + 4, 'Title', '{\\pos(490,850)\\fad(100,200)\\fs24}SCP FOUNDATION · CLASSIFIED DOCUMENTARY\\N{\\fs43}EP.13 — SCP-016\\N{\\fs35}의식이 있는 미생물'),
    (.15, min(2.5, reveal), 'Credit', '{\\an7\\pos(125,330)}극사실주의 기밀 생물체 다큐멘터리'),
])
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 1.8, 'Header', '{\\fad(80,180)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    start, end = shot['start'] + .1, shot['end'] - .08
    if shot.get('reconstruction_label'):
        events.append((start, end, 'Credit', '{\\an7\\pos(125,388)}' + shot['reconstruction_label']))
    if shot['label']:
        events.append((start, end, 'Fact', '{\\pos(490,1035)\\fad(80,100)}' + shot['label']))
events.extend([
    (duration - 2.8, duration, 'Title', '{\\pos(490,660)\\fs58\\fad(150,0)}SCP-016'),
    (duration - 2.8, duration, 'Fact', '{\\pos(490,742)\\fs28}OBJECT CLASS: KETER'),
    (duration - 2.8, duration, 'Title', '{\\pos(490,829)\\fs34}생존했지만, 더 이상 인간이 아니다.'),
    (duration - 2.8, duration, 'Fact', '{\\pos(490,912)\\fs26}SECURE. CONTAIN. PROTECT.\\N확보. 격리. 보호.'),
    (duration - 2.8, duration, 'Credit', '{\\pos(490,1057)\\fs19}SCP-016 · DrClef / SCP Wiki · CC BY-SA 3.0\\N남극 사건 · 제공 대본 기반 창작 재연'),
])
for start, end, style, text in events:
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
graph = '[0:v]scale=1080:1920:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.18,fade=t=out:st=' + str(duration - 2.8) + ':d=0.55,ass=.production/captions_01.ass[base];[1:v]scale=100:100[logo];[base][logo]overlay=x=440:y=480:enable=\'gte(t,' + str(duration - 2.8) + ')\'[v]'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png'), '-i', str(root / 'audio/mix_01.wav')]
target = p['encoding']['target_size_bytes']
kbps = int((target * .99 * 8 / duration - 128000) / 1000)
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.8)) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_01')]
final = root / p['deliverables']['final']
for attempt in range(3):
    print('EP13 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
    subprocess.run(inputs + options + ['-pass', '1', '-an', '-f', 'null', 'NUL'], check=True, cwd=str(root))
    subprocess.run(inputs + options + ['-pass', '2', '-map', '2:a:0', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)], check=True, cwd=str(root))
    size = final.stat().st_size
    if 45000000 <= size <= 55000000:
        break
    kbps = round(kbps * target / size)
    options[options.index('-b:v') + 1] = str(kbps) + 'k'
    options[options.index('-maxrate') + 1] = str(round(kbps * 1.8)) + 'k'
    options[options.index('-bufsize') + 1] = str(kbps * 3) + 'k'
else:
    raise RuntimeError('45~55MB 범위 확인 필요: ' + str(size))
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(final), '-an', '-c:v', 'copy', '-movflags', '+faststart', str(root / p['deliverables']['video_only'])], check=True)
encoding = {'filename': final.name, 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'video_codec': 'H.264 High 4.1', 'audio_codec': 'AAC', 'audio_bitrate_kbps': 128, 'mode': 'VBR 2-Pass', 'target_video_bitrate_kbps': kbps, 'file_bytes': size, 'file_MB': round(size / 1000000, 3)}
p['encoding']['actual'] = encoding
(root / '.production/encoding_01.json').write_text(json.dumps(encoding, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP13 완성본 저장하는 단계 :: ', final, encoding['file_MB'], flush=True)
