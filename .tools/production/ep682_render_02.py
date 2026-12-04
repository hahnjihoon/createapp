import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_682'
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
    if not path.exists():
        missing.append(path.name)
        continue
    if shot.get('healed_image') and not (root / shot['healed_image']).exists():
        missing.append(shot['healed_image'])
        continue
    clip = root / shot['clip']
    if clip.exists():
        continue
    base = ImageOps.fit(Image.open(path).convert('RGB'), (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42))
    healed = ImageOps.fit(Image.open(root / shot['healed_image']).convert('RGB'), (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42)) if shot.get('healed_image') else None
    feed_path = root / ('images/shot_08_silence_01.png' if shot['name'] == 'hope' else 'images/shot_13_wall_01.png')
    feed = ImageOps.fit(Image.open(feed_path).convert('RGB'), (202, 122), method=Image.Resampling.LANCZOS, centering=(.45, .42)) if shot['name'] in ['hope', 'observer'] and feed_path.exists() else None
    if shot['name'] in ['hope', 'observer'] and feed is None:
        missing.append(feed_path.name)
        continue
    rng = np.random.default_rng(186820 + shot['id'])
    dust_x = rng.uniform(325, 565, 22)
    dust_y = rng.uniform(400, 650, 22)
    glows = []
    for level in range(10):
        glow = Image.new('RGBA', base.size)
        ImageDraw.Draw(glow).ellipse((480, -100, 850, 190), fill=(208, 25, 13, level * 3))
        glows.append(glow.filter(ImageFilter.GaussianBlur(60)))
    vapor = Image.new('RGBA', (80, 150))
    ImageDraw.Draw(vapor).ellipse((20, 12, 62, 138), fill=(191, 212, 201, 12))
    vapor = vapor.filter(ImageFilter.GaussianBlur(15))
    print('EP18 카메라·기밀 분석 화면 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        fraction = index / max(1, shot['frames'] - 1)
        current = Image.blend(base, healed, min(1, max(0, (fraction - .15) / .65))) if healed is not None else base
        zoom = 1 + .012 * fraction
        width, height = 720 / zoom, 1280 / zoom
        left = max(0, min(720 - width, 326.6667 - width / 2))
        top = max(0, min(1280 - height, 590 - height / 2))
        frame = current.transform((720, 1280), Image.Transform.EXTENT, (left, top, left + width, top + height), Image.Resampling.BICUBIC)
        if shot['scene'] in [5, 6, 7]:
            level = round(4.5 + 4.5 * math.sin(t * 4.8))
            frame = Image.alpha_composite(frame.convert('RGBA'), glows[level]).convert('RGB')
        if shot['motion'] == 'vapor':
            for offset in [0, 1.7, 3.4]:
                y = round(568 - ((t + offset) * 10) % 110)
                frame.paste(vapor, (76 + round(offset * 18), y), vapor)
        draw = ImageDraw.Draw(frame, 'RGBA')
        draw.rectangle((0, 715, 719, 807), fill=(3, 8, 13, 65))
        if shot['motion'] == 'dust':
            for x, y in zip(dust_x, dust_y):
                yy = 425 + (y + t * 18) % 175
                draw.ellipse((x, yy, x + 1, yy + 2), fill=(176, 181, 175, 36))
        if shot['graphic'] == 'telemetry':
            draw.rounded_rectangle((83, 395, 570, 599), radius=5, fill=(6, 17, 23, 218), outline=(115, 153, 162, 180), width=1)
            draw.text((104, 419), 'SCP-682 / RELATIVE TELEMETRY', font=mono, fill=(194, 218, 222, 255), anchor='lm')
            for row, label in enumerate(['THERMAL', 'ACTIVITY', 'REGENERATION']):
                yy = 459 + row * 44
                draw.text((104, yy), label, font=mono, fill=(186, 204, 207, 255), anchor='lm')
                points = [(278 + x, yy + math.sin(x * .1 - t * (2 + row)) * (3 + row * 2)) for x in range(0, 268, 3)]
                draw.line(points, fill=(162, 205, 195, 255), width=2)
        if shot['graphic'] == 'adaptation':
            draw.rounded_rectangle((83, 314, 570, 416), radius=5, fill=(8, 18, 23, 212), outline=(139, 164, 168, 160), width=1)
            for number, text in enumerate(['극단적 재생', '환경 적응', '고등 지능', '강한 생명 혐오']):
                draw.text((105 + number % 2 * 238, 344 + number // 2 * 43), text, font=ui_font, fill=(222, 226, 210, 255), anchor='lm')
        if shot['graphic'] == 'isolation':
            draw.rounded_rectangle((86, 425, 390, 595), radius=5, fill=(7, 17, 23, 208), outline=(139, 162, 170, 160), width=1)
            for row, text in enumerate(['ZERO-LIFE SIMULATION', 'BIO SIGNAL: EXCLUDED', 'SOUND: ISOLATED', 'HEAT: MASKED']):
                draw.text((104, 451 + row * 38), text, font=mono, fill=(211, 222, 219, 255), anchor='lm')
        if shot['graphic'] == 'test_log':
            draw.rounded_rectangle((83, 414, 570, 601), radius=5, fill=(7, 17, 22, 221), outline=(131, 164, 160, 180), width=1)
            draw.text((103, 439), 'TEST LOG 682-Z', font=mono, fill=(215, 226, 210, 255), anchor='lm')
            for row, text in enumerate(['WINDOW: 00:30', 'ACTIVITY: LOW', 'NO AGGRESSION']):
                draw.text((103, 480 + row * 38), text, font=mono, fill=(183, 208, 199, 255), anchor='lm')
            frame.paste(feed, (346, 463))
            draw = ImageDraw.Draw(frame, 'RGBA')
        if shot['graphic'] == 'detection':
            draw.rounded_rectangle((395, 412, 569, 597), radius=4, fill=(21, 14, 18, 221), outline=(186, 86, 70, 190), width=1)
            draw.text((482, 439), 'TARGET LOCK', font=mono, fill=(238, 177, 144, 255), anchor='mm')
            points = [(414 + x, 554 - min(80, (x / 134) ** 3 * (60 + 30 * fraction)) + math.sin(x * .2 - t * 4) * 3) for x in range(0, 136, 3)]
            draw.line(points, fill=(231, 129, 105, 255), width=2)
            draw.text((482, 578), 'ACTIVITY RISING', font=mono, fill=(220, 193, 175, 255), anchor='mm')
        if shot['graphic'] == 'alert':
            draw.rounded_rectangle((354, 399, 570, 607), radius=4, fill=(24, 13, 17, 216), outline=(191, 86, 74, 190), width=1)
            draw.text((462, 422), 'OBSERVATION FEED', font=mono, fill=(236, 187, 167, 255), anchor='mm')
            frame.paste(feed, (361, 447))
            draw = ImageDraw.Draw(frame, 'RGBA')
            draw.text((462, 588), 'LOCKDOWN', font=mono, fill=(238, 184, 165, 255), anchor='mm')
        if shot['graphic'] == 'record':
            draw.rounded_rectangle((83, 408, 570, 602), radius=5, fill=(6, 17, 25, 221), outline=(132, 164, 175, 180), width=1)
            draw.text((104, 434), 'ARCHIVED VOCALIZATION / REVIEW', font=mono, fill=(199, 218, 218, 255), anchor='lm')
            points = [(104 + x, 501 + math.sin(x * .27 + t * 3) * (4 + 18 * math.sin(x * .022) ** 4)) for x in range(0, 445, 2)]
            draw.line(points, fill=(172, 208, 196, 255), width=2)
            draw.text((326, 557), 'LIFE CONFIRMED / AVERSION', font=mono, fill=(220, 211, 179, 255), anchor='mm')
            draw.text((326, 584), '의미 분석용 재구성', font=small, fill=(177, 192, 195, 255), anchor='mm')
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
if '--final' not in sys.argv:
    print('EP18 생성 대기 이미지 확인하는 단계 :: ', missing, flush=True)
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
events.append((.15, 4.0, 'Title', '{\\pos(490,470)\\fad(150,220)\\fs21}SCP FOUNDATION\\N{\\fs19}CLASSIFIED DOCUMENTARY\\N{\\fs42}EP.18 — SCP-682\\N{\\fs33}죽이기 힘든 파충류\\N{\\fs24}OBJECT CLASS: KETER'))
end_start = duration - 2.4
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.5, 'Header', '{\\fad(100,180)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    a, b = shot['start'] + .12, min(shot['end'] - .1, end_start)
    credit_start = max(a, 4.15) if shot['id'] == 1 else a
    events.append((credit_start, b, 'Credit', '{\\an7\\pos(125,388)}' + shot['reconstruction_label']))
    if shot['name'] == 'briefing':
        events.append((a, b, 'Fact', '{\\pos(490,460)\\fs27}ZERO-LIFE SIMULATION'))
    elif shot['name'] not in ['telemetry', 'adaptation', 'empty_lab', 'hope', 'detection', 'observer', 'voice_log']:
        events.append((a, b, 'Fact', '{\\pos(490,1010)\\fad(100,120)}' + shot['label']))
events.extend([
    (end_start, duration, 'Title', '{\\pos(490,637)\\fs58\\fad(180,0)}SCP-682'),
    (end_start, duration, 'Fact', '{\\pos(490,710)\\fs24}HARD-TO-DESTROY REPTILE'),
    (end_start, duration, 'Fact', '{\\pos(490,782)\\fs28}OBJECT CLASS: KETER'),
    (end_start, duration, 'Title', '{\\pos(490,874)\\fs33}실험 결과: 실패'),
    (end_start, duration, 'Fact', '{\\pos(490,982)\\fs25}SECURE. CONTAIN. PROTECT.'),
    (end_start, duration, 'Credit', '{\\pos(490,1080)\\fs17}SCP-682 · Dr Gears & Epic Phail Spy / SCP Wiki · CC BY-SA 3.0'),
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
concat = root / '.production/concat_02.txt'
concat.write_text('\n'.join("file '" + (root / shot['clip']).as_posix() + "'" for shot in p['shots']), encoding='utf-8')
sequence = root / '.production/sequence_02.mp4'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat), '-an', '-c', 'copy', str(sequence)], check=True)
graph = '[0:v]scale=1080:1920:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.2,fade=t=out:st=' + str(end_start - .5) + ':d=1.0,ass=.production/captions_01.ass[base];[1:v]scale=100:100[logo];[base][logo]overlay=x=440:y=470:enable=\'gte(t,' + str(end_start) + ')\'[v]'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png'), '-i', str(root / p['active_mix'])]
limit = p['encoding']['max_size_bytes']
kbps = min(2250, int((limit * .985 * 8 / duration - 128000) / 1000))
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.8)) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_02')]
candidate = root / '.production/final_candidate_02.mp4'
for attempt in range(3):
    print('EP18 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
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
encoding = {'filename': Path(p['deliverables']['final']).name, 'candidate': '.production/final_candidate_02.mp4', 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'video_codec': 'H.264 High 4.1', 'audio_codec': 'AAC', 'audio_bitrate_kbps': 128, 'mode': 'VBR 2-Pass', 'target_video_bitrate_kbps': kbps, 'file_bytes': size, 'file_MB': round(size / 1000000, 3), 'maximum_bytes': limit, 'increase_to_fill_size': False}
p['encoding']['actual'] = encoding
(root / '.production/encoding_02.json').write_text(json.dumps(encoding, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP18 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)
