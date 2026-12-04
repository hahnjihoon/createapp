import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_023'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
width, height = 720, 1280
mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 16)
small = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 18)
prepared, atlases = {}, {}
motion_names = ['walking', 'sprint', 'phasing', 'control_run', 'leap', 'basement', 'seasons', 'last_sighting']
for shot in p['shots']:
    if shot['name'] in ['sprint', 'phasing', 'leap', 'basement', 'last_sighting']:
        shot['clip'] = shot['clip'].replace('_01.mp4', '_02.mp4')
    prepared[shot['name']] = ImageOps.fit(Image.open(root / shot['image']).convert('RGB'), (width, height), method=Image.Resampling.LANCZOS)
    if shot['name'] in motion_names:
        atlas_path = 'references/' + shot['name'] + '_motion_01.png'
        shot['motion_atlas'] = atlas_path
        atlas = Image.open(root / atlas_path).convert('RGB')
        states = []
        for tile in range(4):
            x0, x1 = tile % 2 * (atlas.width // 2), (tile % 2 + 1) * (atlas.width // 2)
            y0, y1 = tile // 2 * (atlas.height // 2), (tile // 2 + 1) * (atlas.height // 2)
            state = atlas.crop((x0 + 1, y0 + 1, x1 - 1, y1 - 1))
            rows = np.asarray(state).mean(axis=(1, 2))
            valid = np.flatnonzero(rows > 5)
            if len(valid):
                state = state.crop((0, int(valid[0]), state.width, int(valid[-1]) + 1))
            centering = (1.0, .5) if shot['name'] == 'sprint' else (.5, .5)
            states.append(ImageOps.fit(state, (width, height), method=Image.Resampling.LANCZOS, centering=centering))
        atlases[shot['name']] = states
empty_cctv = ImageOps.fit(Image.open(root / 'references/cctv_empty_01.png').convert('RGB'), (width, height), method=Image.Resampling.LANCZOS)
after = ImageOps.fit(Image.open(root / 'references/anniversary_after_01.png').convert('RGB'), (width, height), method=Image.Resampling.LANCZOS)
face = Image.open(root / 'references/face_reference_01.png').convert('RGB').crop((100, 90, 850, 1090))
screen_quad_sources = [
    [(51, 335), (280, 350), (280, 522), (51, 514)],
    [(301, 351), (500, 362), (500, 527), (301, 522)],
    [(520, 364), (700, 375), (700, 535), (520, 528)],
    [(51, 547), (280, 548), (280, 724), (51, 731)],
    [(301, 549), (500, 549), (500, 718), (301, 724)],
    [(520, 548), (700, 548), (700, 710), (520, 718)],
]
quad_sources = screen_quad_sources + [[(287, 417), (706, 301), (706, 812), (287, 773)]]
warped_faces = []
for qi, source_quad in enumerate(quad_sources):
    quad = [(x * width / 941, y * height / 1672) for x, y in source_quad]
    sw, sh = (320, 240) if qi < 6 else (360, 420)
    portrait = ImageOps.fit(face, (sw, sh), method=Image.Resampling.LANCZOS, centering=(.5, .36))
    if qi < 6:
        portrait = ImageEnhance.Color(portrait).enhance(.65)
        portrait = ImageEnhance.Brightness(portrait).enhance(.85)
    matrix, values = [], []
    for (u, v), (x, y) in zip([(0, 0), (sw, 0), (sw, sh), (0, sh)], quad):
        matrix.extend([[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]])
        values.extend([u, v])
    inverse = np.linalg.solve(np.array(matrix), np.array(values))
    overlay = portrait.convert('RGBA').transform((width, height), Image.Transform.PERSPECTIVE, inverse, Image.Resampling.BICUBIC)
    mask = Image.new('L', (width, height))
    ImageDraw.Draw(mask).polygon(quad, fill=255)
    if qi < 6:
        black = Image.fromarray(((np.asarray(prepared['surveillance']).max(axis=2) < 55) * 255).astype(np.uint8))
        mask = ImageChops.multiply(mask, black)
    else:
        mask = mask.filter(ImageFilter.GaussianBlur(2))
    overlay.putalpha(mask)
    warped_faces.append(overlay)
exposure_face = Image.new('RGBA', (width, height))
portrait = ImageOps.fit(face, (200, 310), method=Image.Resampling.LANCZOS)
alpha = Image.new('L', portrait.size)
ImageDraw.Draw(alpha).ellipse((6, 7, 194, 305), fill=130)
alpha = alpha.filter(ImageFilter.GaussianBlur(19))
portrait = portrait.convert('RGBA')
portrait.putalpha(alpha)
exposure_face.alpha_composite(portrait, (300, 225))
p['visual_policy']['motion_method'] = '내장 imagegen 동작·상태 키프레임을 시간순으로 편집'
for shot in p['shots']:
    clip = root / shot['clip']
    if clip.exists():
        continue
    base = prepared[shot['name']]
    name = shot['name']
    length = shot['frames'] / 30
    rng = np.random.default_rng(23023 + shot['id'])
    particles = [(rng.uniform(20, 700), rng.uniform(400, 1200), rng.uniform(.3, 1)) for _ in range(30)]
    print('EP23 컷 영상 저장하는 단계 :: ', shot['id'], name, flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        progress = index / max(1, shot['frames'] - 1)
        current = base.copy()
        if name in atlases:
            states = atlases[name]
            if name in ['walking', 'control_run', 'sprint']:
                intro = 1.0 if name == 'sprint' else .0
                cycle = 1.5 if name == 'walking' else .76
                if t >= intro:
                    phase = ((t - intro) / cycle * 4) % 4
                    state = int(phase)
                    blend = min(1, (phase - state) / .22)
                    current = Image.blend(states[(state - 1) % 4], states[state], blend)
            else:
                if name == 'leap':
                    phase = np.interp(t, [.0, .65, 1.6, 2.65, 3.1, length], [0, 0, 1, 2, 3, 3])
                elif name == 'phasing':
                    phase = np.interp(t, [.0, .65, 1.5, 2.5, 3.4, length], [0, 0, 1, 2, 3, 3])
                elif name == 'basement':
                    phase = np.interp(t, [.0, 1.3, 1.9, 2.7, 3.4, length], [0, 0, 1, 2, 3, 3])
                elif name == 'last_sighting':
                    phase = np.interp(t, [.0, length * .37, length * .50, length * .65, length - 1.4, length], [0, 0, 1, 2, 3, 3])
                else:
                    phase = min(3, max(0, progress * 3.7 - .15))
                state = min(2, int(phase))
                amount = float(phase - state)
                if name != 'seasons':
                    amount = min(1, max(0, (amount - .90) / .10))
                current = Image.blend(states[state], states[state + 1], amount)
        if name == 'cctv':
            current = Image.blend(empty_cctv, base, min(1, max(0, (t - .66) / .1)))
            if .58 < t < .78:
                static = Image.fromarray(rng.integers(0, 120, (320, 180), dtype=np.uint8)).convert('RGB').resize((width, height))
                current = Image.blend(current, static, .3)
            d = ImageDraw.Draw(current)
            d.text((90, 260), 'CAM 04 / CROSS CORRIDOR', font=mono, fill=(168, 188, 180))
            d.text((90, 286), '02:13:' + str(10 + int(t)).zfill(2), font=mono, fill=(168, 188, 180))
        if name == 'surveillance':
            current = current.convert('RGBA')
            for k, portrait in enumerate(warped_faces[:6]):
                amount = min(1, max(0, (t - .55 - k * .35) / .22))
                if amount > 0:
                    overlay = portrait.copy()
                    overlay.putalpha(overlay.getchannel('A').point(lambda value: round(value * amount)))
                    current = Image.alpha_composite(current, overlay)
            current = current.convert('RGB')
        if name == 'reflections':
            amount = min(.66, max(0, (t - .9) / 3) * .66)
            overlay = warped_faces[6].copy()
            overlay.putalpha(overlay.getchannel('A').point(lambda value: round(value * amount)))
            current = Image.alpha_composite(current.convert('RGBA'), overlay).convert('RGB')
            glint = Image.new('RGBA', (width, height))
            gd = ImageDraw.Draw(glint)
            for x, y in [(586, 369), (608, 369)]:
                gd.ellipse((x - 3, y - 2, x + 3, y + 2), fill=(216, 93, 31, round(amount * 120)))
            current = Image.alpha_composite(current.convert('RGBA'), glint.filter(ImageFilter.GaussianBlur(1))).convert('RGB')
        if name == 'exposure':
            amount = min(1, max(0, (t - .2) / .8))
            overlay = exposure_face.copy()
            overlay.putalpha(overlay.getchannel('A').point(lambda value: round(value * amount)))
            current = Image.alpha_composite(current.convert('RGBA'), overlay).convert('RGB')
            if t >= length - .65:
                current = ImageEnhance.Brightness(base).enhance(.025)
        if name == 'countdown':
            marks = Image.new('RGBA', (width, height))
            md = ImageDraw.Draw(marks)
            for day in range(364):
                group, remainder = divmod(day, 5)
                row, column = divmod(group, 8)
                x, y = 394 + column * 28, 188 + row * 22
                if remainder < 4:
                    md.line((x + remainder * 5, y + (day % 3), x + remainder * 5 - 1, y + 15), fill=(44, 46, 44, 125), width=1)
                else:
                    md.line((x - 2, y + 13, x + 18, y + 2), fill=(39, 42, 40, 130), width=1)
            current = Image.alpha_composite(current.convert('RGBA'), marks).convert('RGB')
        if name == 'anniversary':
            death = length - 1.2
            current = Image.blend(base, after, min(1, max(0, (t - death) / .14)))
            d = ImageDraw.Draw(current)
            cx, cy, radius = 380, 352, 28
            for tick in range(12):
                angle = tick * math.pi / 6 - math.pi / 2
                d.line((cx + math.cos(angle) * radius * .86, cy + math.sin(angle) * radius * .86, cx + math.cos(angle) * radius, cy + math.sin(angle) * radius), fill=(36, 44, 46), width=2)
            for clock_value, reach, stroke in [(2 + 17 / 60, 16, 3), (17 / 5, 24, 2)]:
                angle = clock_value * math.pi / 6 - math.pi / 2
                d.line((cx, cy, cx + reach * math.cos(angle), cy + reach * math.sin(angle)), fill=(19, 27, 30), width=stroke)
            angle = (min(t, death) - death) * math.pi / 30 - math.pi / 2
            d.line((cx, cy, cx + 25 * math.cos(angle), cy + 25 * math.sin(angle)), fill=(113, 47, 35), width=1)
            d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=(25, 32, 34))
        if name in ['phasing', 'walking', 'leap', 'control_run', 'sprint', 'basement']:
            layer = Image.new('RGBA', (width, height))
            d = ImageDraw.Draw(layer)
            active = math.exp(-((t - 2.7) / .5) ** 2) if name == 'leap' else .3
            if name == 'phasing':
                active = math.exp(-((t - 2.1) / 1.0) ** 2)
            for x, y, depth in particles:
                xx = (x + t * 24 * depth) % width
                yy = 1000 - ((y + t * (37 if name == 'phasing' else 18) * depth) % 155)
                color = (242, 135, 53) if name == 'phasing' else (168, 182, 184)
                d.ellipse((xx, yy, xx + 1.5, yy + 2), fill=color + (round(75 * active * depth),))
            current = Image.alpha_composite(current.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(.5))).convert('RGB')
        if name == 'prison':
            rain = Image.new('RGBA', (width, height))
            d = ImageDraw.Draw(rain)
            for k in range(80):
                x = (k * 79 - t * 80) % width
                y = (k * 119 + t * 920) % height
                d.line((x, y, x - 9, y + 35), fill=(195, 210, 217, 40), width=1)
            current = Image.alpha_composite(current.convert('RGBA'), rain).convert('RGB')
            if .65 < t < .76:
                current = ImageEnhance.Brightness(current).enhance(1.32)
        stable = name in motion_names + ['cctv', 'surveillance', 'reflections', 'exposure', 'anniversary']
        zoom = 1 if stable else 1.012 + .022 * progress
        if name == 'prison':
            zoom = 1 + .12 * progress
        if name == 'countdown':
            zoom = 1.25 - .24 * progress
        if name == 'last_sighting':
            zoom = 1 + .025 * progress
        w, h = width / zoom, height / zoom
        left = max(0, min(width - w, 360 - w / 2))
        top = max(0, min(height - h, (390 if name == 'countdown' else 640) - h / 2))
        if zoom != 1:
            current = current.transform((width, height), Image.Transform.EXTENT, (left, top, left + w, top + h), Image.Resampling.BICUBIC)
        process.stdin.write(current.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
if '--final' not in sys.argv:
    sys.exit(0)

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
events.append((.2, 6.7, 'Title', '{\\pos(490,414)\\fad(150,160)\\fs25}EP.23  |  SCP-023\\N{\\fs42}검은 마견\\N{\\fs23}BLACK SHUCK\\N{\\fs23}OBJECT CLASS: EUCLID'))
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.4, 'Header', '{\\fad(80,150)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots'][1:]:
    if shot['name'] != 'last_sighting':
        events.append((shot['start'] + .12, shot['end'] - .12, 'Fact', '{\\pos(490,1010)\\fad(80,100)\\fs25}' + shot['label']))
events.append((duration - 1.35, duration, 'Title', '{\\pos(490,680)\\fad(120,0)\\fs43}SCP-023\\N{\\fs31}시선을 마주치지 마십시오.'))
events.append((duration - 1.35, duration, 'Credit', '{\\pos(490,850)\\fs22}SECURE. CONTAIN. PROTECT.'))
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
graph = '[0:v]scale=1080:1920:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.18,ass=.production/captions_01.ass[base];[2:v]scale=74:74[logo];[base][logo]overlay=x=453:y=475:enable=\'gte(t,' + str(duration - 1.35) + ')\'[v]'
candidate = root / '.production/final_candidate_01.mp4'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-i', str(root / p['active_mix']), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png')]
limit = p['encoding']['max_size_bytes']
kbps = p['encoding']['nominal_video_bitrate_kbps']
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.8)) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_01')]
for attempt in range(3):
    print('EP23 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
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
print('EP23 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)

