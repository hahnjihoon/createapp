import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_294'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
small = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 18)
mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 18)
mono_large = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 27)
input_font = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 21)
ui_font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 19)
missing = []
for shot in p['shots']:
    source = root / shot['image']
    if not source.exists():
        missing.append(source.name)
        continue
    if shot.get('comparison_image') and not (root / shot['comparison_image']).exists():
        missing.append(Path(shot['comparison_image']).name)
        continue
    clip = root / shot['clip']
    if clip.exists():
        continue
    base = ImageOps.fit(Image.open(source).convert('RGB'), (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42))
    shade = Image.new('RGBA', base.size)
    draw = ImageDraw.Draw(shade)
    for y in range(1280):
        alpha = 0
        if 196 < y < 300:
            alpha = round(94 * max(0, 1 - abs(y - 246) / 54))
        if 672 < y < 815:
            alpha = max(alpha, round(128 * max(0, 1 - abs(y - 752) / 88)))
        if alpha:
            draw.line((0, y, 719, y), fill=(3, 8, 13, alpha))
    base = Image.alpha_composite(base.convert('RGBA'), shade).convert('RGB')
    rng = np.random.default_rng(23100 + shot['id'])
    particle_x = rng.uniform(-100, 820, 150)
    particle_y = rng.uniform(-100, 1380, 150)
    depth = rng.uniform(.25, 1, 150)
    earlier = ImageOps.fit(Image.open(root / shot['comparison_image']).convert('RGB'), (160, 214), method=Image.Resampling.LANCZOS, centering=(.46, .46)) if shot.get('comparison_image') else None
    print('EP16 느린 카메라·환경 움직임 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        fraction = index / max(1, shot['frames'] - 1)
        zoom = 1 + .012 * fraction
        width, height = 720 / zoom, 1280 / zoom
        cx, cy = 326.6667, 620
        left, top = cx - width / 2, cy - height / 2
        left = min(720 - width, max(0, left))
        top = min(1280 - height, max(0, top))
        frame = base.transform((720, 1280), Image.Transform.EXTENT, (left, top, left + width, top + height), Image.Resampling.BICUBIC)
        draw = ImageDraw.Draw(frame, 'RGBA')
        if shot['motion'] == 'rain':
            xs = (particle_x + t * depth * 43) % 820 - 50
            ys = (particle_y + t * depth * 360) % 1380 - 50
            for x, y, z in zip(xs, ys, depth):
                draw.line((x, y, x + z * 3, y + z * 14), fill=(195, 214, 228, round(14 + z * 33)), width=1)
        if shot['motion'] == 'dust':
            xs = (particle_x + t * depth * 2) % 760 - 20
            ys = (particle_y - t * depth * 3) % 1320 - 20
            for x, y, z in zip(xs[:55], ys[:55], depth[:55]):
                draw.ellipse((x, y, x + 1, y + 1), fill=(196, 184, 159, round(7 + z * 18)))
        if shot['motion'] == 'snow':
            for px, py, z in zip(particle_x[:100], particle_y[:100], depth[:100]):
                x = 55 + (px + t * z * 18) % 330
                y = 205 + (py + t * z * 20) % 190
                draw.line((x, y, x + z * 2, y + z * 3), fill=(217, 231, 241, round(8 + z * 18)), width=1)
        if shot['graphic'] in ['input_coffee', 'input_venom', 'request', 'liquid_cycle']:
            panel_top = 304 if shot['graphic'] == 'liquid_cycle' else 424
            panel_bottom = 398 if shot['graphic'] == 'liquid_cycle' else 568
            draw.rounded_rectangle((83, panel_top, 570, panel_bottom), radius=5, fill=(8, 17, 22, 212), outline=(169, 183, 182, 180), width=1)
            draw.text((103, panel_top + 21), 'INPUT', font=mono, fill=(186, 194, 185, 255), anchor='lm')
            if shot['graphic'] == 'input_coffee':
                text = 'COFFEE'[:max(1, min(6, int(t * 7) + 1))]
                draw.text((326, 503), text, font=mono_large, fill=(238, 219, 178, 255), anchor='mm')
            elif shot['graphic'] == 'input_venom':
                text = 'SPIDER VENOM'[:max(1, min(12, int(t * 12) + 1))]
                draw.text((326, 503), text, font=mono_large, fill=(222, 197, 153, 255), anchor='mm')
            elif shot['graphic'] == 'liquid_cycle':
                choices = ['WATER', 'MILK', 'TEA', 'BLOOD', 'MERCURY']
                choice = choices[min(4, int(fraction * 5))]
                draw.text((326, 365), choice, font=mono_large, fill=(226, 225, 208, 255), anchor='mm')
            else:
                lines = ['THE LAST DRINK CONSUMED', 'IN SITE-██ TONIGHT']
                typed = max(1, int(t * 17))
                for row, text in enumerate(lines):
                    visible = text[:max(0, min(len(text), typed))]
                    draw.text((103, 491 + row * 36), visible, font=input_font, fill=(237, 222, 183, 255), anchor='lm')
                    typed -= len(text) + 1
        if shot['graphic'] == 'safety':
            draw.rounded_rectangle((91, 329, 560, 594), radius=5, fill=(12, 21, 25, 216), outline=(167, 182, 184, 180), width=1)
            draw.rectangle((91, 329, 560, 371), fill=(113, 43, 39, 225))
            draw.text((326, 350), 'RESTRICTED INPUTS', font=input_font, fill=(242, 230, 222, 255), anchor='mm')
            for row, text in enumerate(['UNAPPROVED TESTS', 'AMBIGUOUS REQUESTS', 'HAZARDOUS LIQUIDS']):
                draw.text((118, 406 + row * 42), text, font=mono, fill=(216, 224, 225, 255), anchor='lm')
            draw.text((326, 558), 'LEVEL 2+  /  GUARDED ACCESS', font=mono, fill=(227, 213, 180, 255), anchor='mm')
        if shot['graphic'] == 'alerts':
            draw.rounded_rectangle((310, 350, 565, 542), radius=4, fill=(18, 16, 19, 220), outline=(173, 81, 70, 200), width=1)
            draw.text((438, 375), 'FACILITY ALERT', font=mono, fill=(237, 183, 160, 255), anchor='mm')
            for row, text in enumerate(['SECTION LOCKDOWN', 'WATER LINE OFFLINE', 'CAFETERIA SEALED']):
                draw.text((326, 418 + row * 45), text, font=mono, fill=(233, 207, 189, 255), anchor='lm')
        if earlier is not None and t >= shot.get('comparison_reveal_offset', 0):
            frame.paste(earlier, (85, 448))
            draw = ImageDraw.Draw(frame, 'RGBA')
            draw.rectangle((84, 447, 246, 663), outline=(179, 189, 183, 230), width=1)
            draw.rectangle((85, 418, 245, 447), fill=(8, 17, 22, 225))
            draw.text((165, 433), '처음 배출된 한 잔', font=ui_font, fill=(236, 226, 197, 255), anchor='mm')
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
if '--final' not in sys.argv:
    print('EP16 생성 대기 이미지 확인하는 단계 :: ', missing, flush=True)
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
reveal = next(c['start'] for c in captions if c['scene'] == 1 and c['line'] == 3)
events.extend([
    (reveal, reveal + 3.0, 'Title', '{\\pos(490,535)\\fad(100,180)\\fs23}SCP FOUNDATION · CLASSIFIED DOCUMENTARY\\N{\\fs44}EP.16 — SCP-294\\N{\\fs35}커피 자판기'),
    (.15, 2.8, 'Credit', '{\\an7\\pos(125,330)}극사실주의 기밀 사건 브리핑'),
])
end_start = duration - 2.4
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.5, 'Header', '{\\fad(100,180)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    start, end = shot['start'] + .12, min(shot['end'] - .1, end_start)
    events.append((start, end, 'Credit', '{\\an7\\pos(125,388)}' + shot['reconstruction_label']))
    if shot['graphic'] not in ['input_coffee', 'input_venom', 'request', 'liquid_cycle', 'alerts'] and shot['name'] not in ['strange_cup', 'mixture']:
        events.append((start, end, 'Fact', '{\\pos(490,1010)\\fad(100,120)}' + shot['label']))
events.extend([
    (end_start, duration, 'Title', '{\\pos(490,637)\\fs58\\fad(120,0)}SCP-294'),
    (end_start, duration, 'Fact', '{\\pos(490,714)\\fs28}OBJECT CLASS: EUCLID'),
    (end_start, duration, 'Title', '{\\pos(490,826)\\fs28}당신이 입력하는 것은 질문이다.\\N하지만 그 기계는 이미 답을\\N알고 있을지도 모른다.'),
    (end_start, duration, 'Fact', '{\\pos(490,982)\\fs25}SECURE. CONTAIN. PROTECT.\\N확보. 격리. 보호.'),
    (end_start, duration, 'Credit', '{\\pos(490,1080)\\fs18}SCP-294 · Arcibi / SCP Wiki · CC BY-SA 3.0'),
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
graph = '[0:v]scale=1080:1920:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.2,fade=t=out:st=' + str(end_start) + ':d=0.3,ass=.production/captions_01.ass[base];[1:v]scale=100:100[logo];[base][logo]overlay=x=440:y=470:enable=\'gte(t,' + str(end_start) + ')\'[v]'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png'), '-i', str(root / p['active_mix'])]
limit = p['encoding']['max_size_bytes']
kbps = min(2250, int((limit * .985 * 8 / duration - 128000) / 1000))
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.8)) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_01')]
candidate = root / '.production/final_candidate_01.mp4'
for attempt in range(3):
    print('EP16 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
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
print('EP16 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)
