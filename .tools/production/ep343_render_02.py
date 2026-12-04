import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_343'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
small = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 18)
mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 18)
mono_large = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 27)
input_font = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 21)
ui_font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 19)
missing = []
street = Image.open(root / 'references/god_street_layer_01.png').convert('RGBA')
street = street.resize((107, 160), Image.Resampling.LANCZOS)
bird = Image.open(root / 'references/pigeon_layer_01.png').convert('RGBA').resize((128, 85), Image.Resampling.LANCZOS)
car = Image.open(root / 'references/car_layer_01.png').convert('RGBA').resize((240, 104), Image.Resampling.LANCZOS)
for shot in p['shots']:
    path = root / shot['image']
    if not path.exists():
        missing.append(path.name)
        continue
    clip = root / shot['clip']
    if clip.exists():
        continue
    base = ImageOps.fit(Image.open(path).convert('RGB'), (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42))
    if shot['name'] == 'control':
        ImageDraw.Draw(base).text((117, 273), '12:08:00', font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 14), fill=(185, 206, 210), anchor='mm')
    print('EP17 안정된 카메라와 정지 세계 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        t = index / 30
        absolute = shot['start'] + t
        fraction = index / max(1, shot['frames'] - 1)
        current = base
        if shot['name'] == 'prague':
            if t < 1.25:
                current = base.copy()
                current.paste(street, (286 + round(t * 2), 975), street)
            progress = min(1, max(0, (t - 1.3) / 3.0))
            progress = progress * progress * (3 - 2 * progress)
            zoom = 3.5 - 2.5 * progress
            width, height = 720 / zoom, 1280 / zoom
            left, top = (720 - width) / 2, (1280 - height) * (1 - progress)
        else:
            if shot['name'] == 'resumed_city':
                current = base.copy()
                if t < 2.2:
                    current.paste(car, (round(548 + t * 85), 452), car)
                if t < 4.0:
                    current.paste(bird, (round(-135 + t * 235), 210 + round(t * 8)), bird)
            zoom = 1.012 - .012 * fraction if shot['name'] == 'earth' else 1 + .012 * fraction
            width, height = 720 / zoom, 1280 / zoom
            left = max(0, min(720 - width, 326.6667 - width / 2))
            top = max(0, min(1280 - height, 590 - height / 2))
        frame = current.transform((720, 1280), Image.Transform.EXTENT, (left, top, left + width, top + height), Image.Resampling.BICUBIC)
        draw = ImageDraw.Draw(frame, 'RGBA')
        draw.rectangle((0, 715, 719, 807), fill=(3, 8, 13, 65))
        if shot['graphic'] in ['control', 'rooftop']:
            card_top = 480 if shot['name'] == 'rooftop' else 413
            draw.rounded_rectangle((83, card_top, 296, card_top + 186), radius=4, fill=(7, 15, 21, 218), outline=(169, 184, 185, 170), width=1)
            elapsed = min(60, max(0, absolute - p['experiment']['freeze_start'] + 1 / 30))
            minutes = int(elapsed // 60)
            seconds = elapsed - minutes * 60
            timer = str(minutes).zfill(2) + ':' + format(seconds, '05.2f')
            draw.text((190, card_top + 25), 'RESEARCHER WATCH', font=mono, fill=(184, 199, 204, 255), anchor='mm')
            draw.text((190, card_top + 68), timer, font=mono_large, fill=(238, 222, 174, 255), anchor='mm')
            draw.text((190, card_top + 120), 'EXTERNAL CLOCK', font=mono, fill=(167, 181, 188, 255), anchor='mm')
            draw.text((190, card_top + 158), '12:08:00  /  STOP', font=mono, fill=(204, 215, 218, 255), anchor='mm')
            watch_x, watch_y, watch_size = (386, 651, 9) if shot['name'] == 'control' else (253, 427, 6)
            native_timer = str(minutes).zfill(2) + ':' + str(int(seconds)).zfill(2)
            draw.text(((watch_x - left) * zoom, (watch_y - top) * zoom), native_timer, font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', watch_size), fill=(203, 226, 211, 255), anchor='mm')
        if shot['graphic'] == 'records':
            draw.rounded_rectangle((325, 443, 566, 581), radius=4, fill=(6, 17, 25, 210), outline=(113, 157, 173, 190), width=1)
            for row, text in enumerate(['OBSERVATION LOG', 'STATUS: NORMAL', 'ANOMALY: NONE']):
                draw.text((344, 468 + row * 40), text, font=mono, fill=(210, 225, 228, 255), anchor='lm')
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 오류: ' + str(shot['id']))
if '--final' not in sys.argv:
    print('EP17 생성 대기 이미지 확인하는 단계 :: ', missing, flush=True)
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
intro = p['shots'][1]['start'] + .15
events.append((intro, min(intro + 3.8, p['shots'][1]['end'] - .1), 'Title', '{\\pos(490,470)\\fad(150,220)\\fs21}SCP FOUNDATION\\N{\\fs19}CLASSIFIED DOCUMENTARY\\N{\\fs42}EP.17 — SCP-343\\N{\\fs33}신 (God)\\N{\\fs24}OBJECT CLASS: SAFE'))
end_start = duration - 2.4
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.5, 'Header', '{\\fad(100,180)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    a, b = shot['start'] + .12, min(shot['end'] - .1, end_start)
    if shot['name'] != 'chamber':
        events.append((a, b, 'Credit', '{\\an7\\pos(125,388)}' + shot['reconstruction_label']))
    if shot['name'] in ['frozen_coffee', 'frozen_city', 'frozen_sea']:
        events.append((a, b, 'Fact', '{\\pos(490,950)\\fs25}EXPERIMENT 343 · 변칙 현상 발생\\N외부 시간 측정 불가'))
    elif shot['name'] == 'earth':
        events.append((a, b, 'Credit', '{\\pos(490,1010)}현상 설명을 위한 상징적 연출'))
    elif shot['name'] not in ['prague', 'chamber', 'interview', 'portrait', 'return_visit', 'rooftop']:
        events.append((a, b, 'Fact', '{\\pos(490,1010)\\fad(100,120)}' + shot['label']))
events.extend([
    (end_start, duration, 'Title', '{\\pos(490,637)\\fs54\\fad(180,0)}SCP-343 — GOD'),
    (end_start, duration, 'Fact', '{\\pos(490,714)\\fs28}OBJECT CLASS: SAFE'),
    (end_start, duration, 'Title', '{\\pos(490,826)\\fs28}IDENTITY: UNVERIFIED'),
    (end_start, duration, 'Fact', '{\\pos(490,982)\\fs25}SECURE. CONTAIN. PROTECT.'),
    (end_start, duration, 'Credit', '{\\pos(490,1080)\\fs18}SCP-343 · Unknown Author / SCP Wiki · CC BY-SA 3.0'),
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
    print('EP17 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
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
print('EP17 검수용 영상 저장하는 단계 :: ', candidate, encoding['file_MB'], flush=True)
