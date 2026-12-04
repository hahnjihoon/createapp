import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_040'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height = 720, 1280
mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 15)
small = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17)
men = Image.open(root / 'references/men_identity_01.png').convert('RGB')
portraits = [ImageOps.fit(men.crop(box), (112, 110), method=Image.Resampling.LANCZOS) for box in [(120, 35, 460, 450), (535, 35, 910, 450), (1020, 35, 1420, 450)]]
creatures = []
for filename in ['shot_09_alpha_01.png', 'shot_12_beta_01.png', 'shot_15_gamma_01.png']:
    path = root / 'images' / filename
    if path.exists():
        source = Image.open(path).convert('RGB')
        creatures.append(ImageOps.fit(source.crop((0, round(source.height * .28), source.width, round(source.height * .61))), (112, 84), method=Image.Resampling.LANCZOS))
missing = []
for shot in p['shots']:
    required = [root / shot['image']] + [root / shot[key] for key in ['end_image'] if shot.get(key)]
    if shot['name'] in ['dealer', 'identification', 'archive']:
        required.extend(root / 'images' / filename for filename in ['shot_09_alpha_01.png', 'shot_12_beta_01.png', 'shot_15_gamma_01.png'])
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
    portrait = ImageOps.fit(Image.open(root / shot['portrait']).convert('RGB').crop((160, 80, 760, 1147)), (width, height), method=Image.Resampling.LANCZOS) if shot.get('portrait') else None
    if after is not None:
        boxes = {'forty': (130, 220, 580, 745), 'mouse': (110, 325, 630, 770), 'alpha_change': (35, 300, 670, 840), 'beta_change': (30, 310, 680, 830), 'beta': (305, 397, 575, 590), 'gamma_change': (65, 280, 660, 825), 'gamma': (10, 350, 680, 770), 'memory': (40, 280, 680, 800), 'drawing': (80, 210, 650, 815)}
        mask = Image.new('L', (width, height), 0)
        ImageDraw.Draw(mask).rectangle(shot.get('state_box', boxes.get(name, (60, 250, 660, 815))), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(9))
        after = Image.composite(after, frame_base, mask)
    rng = np.random.default_rng(25040 + shot['id'])
    particles = [(rng.uniform(-20, 740), rng.uniform(-20, 1300), rng.uniform(.3, 1)) for _ in range(50)]
    print('EP25 장면과 변형 상태 편집하는 단계 :: ', shot['id'], name, flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '3', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        progress = index / max(1, shot['frames'] - 1)
        current = frame_base.copy()
        if portrait is not None and t >= 3.35:
            current = Image.blend(current, portrait, min(1, (t - 3.35) / .18))
        if after is not None:
            if name == 'beta':
                amount = (.5 + .5 * math.sin(t * 2 * math.pi * 6)) * min(1, max(0, t - .6))
            elif name in ['alpha_change', 'beta_change', 'gamma_change']:
                amount = min(1, max(0, (t - 1) / 3.6))
                amount = amount * amount * (3 - 2 * amount)
            else:
                amount = min(1, max(0, (t - 2.1) / .75))
            current = Image.blend(current, after, amount)
        draw = ImageDraw.Draw(current, 'RGBA')
        if name == 'facility':
            for x, y, z in particles:
                xx, yy = (x + t * z * 15) % 760 - 20, (y + t * z * 260) % 1320 - 20
                draw.line((xx, yy, xx + 2, yy + 16 * z), fill=(178, 204, 217, round(25 * z)), width=1)
        if name in ['director', 'alpha_change', 'alpha', 'guard', 'beta_change', 'beta']:
            layer = Image.new('RGBA', (width, height))
            ld = ImageDraw.Draw(layer)
            ld.ellipse((440, 80, 740, 550), fill=(190, 15, 12, round(3 + 7 * math.sin(t * 3.2) ** 2)))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(35))).convert('RGB')
        if name in ['alpha', 'gamma', 'scanner', 'memory', 'eternal']:
            layer = Image.new('RGBA', (width, height))
            ImageDraw.Draw(layer).ellipse(shot.get('breath_box', (85, 395, 630, 710)), fill=(192, 211, 203, round(1 + 3 * math.sin(t * 1.85) ** 2)))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(18))).convert('RGB')
        if name in ['recovery', 'companions']:
            layer = Image.new('RGBA', (width, height))
            x = 100 + (t / max(1, shot['end'] - shot['start'])) * 440
            ImageDraw.Draw(layer).ellipse((x - 150, 350, x + 150, 850), fill=(206, 224, 227, 10))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(35))).convert('RGB')
        if name == 'classification':
            x0, y0, x1, y1 = shot.get('screen_box', [133, 434, 588, 669])
            screen = Image.new('RGB', (x1 - x0, y1 - y0), (4, 12, 17))
            sd = ImageDraw.Draw(screen)
            sd.text((20, 20), 'SCP-040 / CLASSIFICATION', font=mono, fill=(168, 193, 200))
            for k, (label, value) in enumerate([('객체 등급', 'Anomalous Human'), ('격리 등급', 'Active'), ('위협 등급', 'Yellow')]):
                if t > .35 + k * .75:
                    y = 66 + k * 51
                    sd.text((20, y), label, font=small, fill=(155, 180, 189))
                    sd.text((164, y), value, font=mono, fill=(225, 192, 94) if k == 2 else (201, 219, 220))
            current.paste(screen, (x0, y0))
        if name == 'dealer':
            for k, box in enumerate(shot.get('monitor_boxes', [[100, 435, 318, 613], [334, 435, 554, 613]])):
                x0, y0, x1, y1 = box
                screen = Image.new('RGB', (x1 - x0, y1 - y0), (3, 10, 14))
                screen.paste(ImageOps.fit(creatures[k], (x1 - x0 - 10, y1 - y0 - 35)), (5, 28))
                ImageDraw.Draw(screen).text((7, 7), 'CAM ' + str(k + 1).zfill(2) + ' / LIVE', font=mono, fill=(154, 192, 189))
                current.paste(screen, (x0, y0))
        if name in ['identification', 'archive']:
            panel = Image.new('RGB', (460, 277), (5, 14, 20))
            pd = ImageDraw.Draw(panel)
            pd.text((230, 17), 'DNA / HUMAN ORIGIN' if name == 'identification' else 'LONG-TERM CONTAINMENT', font=mono, fill=(180, 203, 207), anchor='mm')
            for k, title in enumerate(['DIRECTOR', 'SECURITY', 'DEALER']):
                photo = portraits[[0, 2, 1][k]]
                x = 19 + k * 147
                panel.paste(photo, (x, 36))
                panel.paste(creatures[k], (x, 156))
                pd = ImageDraw.Draw(panel)
                pd.text((x + 56, 250), title, font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 12), fill=(168, 192, 198), anchor='mm')
            if t > 1:
                pd.text((230, 269), '3 / 3 MATCH' if name == 'identification' else 'RESTORATION: UNRESOLVED', font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 12), fill=(199, 190, 132), anchor='mm')
            box = shot.get('screen_box', [120, 350, 580, 627])
            current.paste(panel.resize((box[2] - box[0], box[3] - box[1]), Image.Resampling.LANCZOS), (box[0], box[1]))
        if name == 'scanner':
            draw = ImageDraw.Draw(current, 'RGBA')
            y = 398 + (t % 3.7) / 3.7 * 220
            draw.line((145, y, 560, y), fill=(95, 184, 208, 90), width=2)
        if name == 'memory':
            draw = ImageDraw.Draw(current, 'RGBA')
            draw.rounded_rectangle((129, 593, 542, 653), radius=4, fill=(3, 12, 17, 196))
            draw.text((145, 606), 'NEURAL RESPONSE', font=mono, fill=(159, 196, 203, 255))
            draw.line([(146 + x, 636 + (3 if t < 2.1 else 8) * math.sin(x * .07 - t * 5)) for x in range(375)], fill=(88, 175, 190, 235), width=1)
        stable = after is not None or name in ['classification', 'dealer', 'identification', 'archive']
        zoom = 1 if stable else 1.012 + .018 * progress
        if name == 'eternal':
            zoom = 1.01 + .11 * progress
        w, h = width / zoom, height / zoom
        left = max(0, min(width - w, 326 - w / 2))
        top = max(0, min(height - h, 565 - h / 2))
        current = current.transform((width, height), Image.Transform.EXTENT, (left, top, left + w, top + h), Image.Resampling.BICUBIC)
        if name == 'eternal' and t > 6.55:
            current = ImageEnhance.Brightness(current).enhance(max(0, (7 - t) / .45))
        process.stdin.write(current.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
if '--final' not in sys.argv:
    print('EP25 미완료 이미지 확인하는 단계 :: ', missing, flush=True)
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
events.append((.2, 5.7, 'Title', "{\\pos(490,414)\\fad(150,160)\\fs25}EP.25  |  SCP-040\\N{\\fs42}진화의 아이\\N{\\fs23}EVOLUTION'S CHILD"))
events.append((.2, 5.7, 'Fact', '{\\pos(490,1010)\\fs24}변칙 인간 · 기밀 사건 재구성'))
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.4, 'Header', '{\\fad(80,150)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots'][1:]:
    label = shot['label']
    if font.getlength(label) * 25 / 44 > 735:
        pieces = label.split(' · ')
        label = (' · '.join(pieces[:1]) + '\\N' + ' · '.join(pieces[1:])) if len(pieces) > 1 else label
    events.append((shot['start'] + .12, min(shot['end'] - .12, black_start), 'Fact', '{\\pos(490,1010)\\fad(80,100)\\fs25}' + label))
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
    print('EP25 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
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
print('EP25 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)
