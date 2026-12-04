import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_173'
p = json.loads((root / 'project_03.json').read_text(encoding='utf-8'))
assets = json.loads((root / 'assets_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
missing = []
for shot in p['shots']:
    path = root / assets[shot['name']]['path']
    if not path.exists():
        missing.append(path.name)
        continue
    clip = root / shot['clip']
    if clip.exists() and (root / shot['image']).exists() and (root / shot['gif']).exists():
        continue
    atlas = Image.open(path).convert('RGB')
    col, row = shot['pose'] % 2, shot['pose'] // 2
    photo = atlas.crop((round(atlas.width * col / 2) + 2, round(atlas.height * row / 2) + 2, round(atlas.width * (col + 1) / 2) - 2, round(atlas.height * (row + 1) / 2) - 2))
    base = ImageOps.fit(photo, (720, 1280), method=Image.Resampling.LANCZOS, centering=(.45, .42))
    shade = Image.new('RGBA', base.size)
    draw = ImageDraw.Draw(shade)
    for y in range(1280):
        alpha = 0
        if 196 < y < 300:
            alpha = round(92 * max(0, 1 - abs(y - 246) / 54))
        if 674 < y < 818:
            alpha = max(alpha, round(126 * max(0, 1 - abs(y - 757) / 88)))
        if alpha:
            draw.line((0, y, 719, y), fill=(3, 8, 12, alpha))
    base = Image.alpha_composite(base.convert('RGBA'), shade).convert('RGB')
    base.resize((1080, 1920), Image.Resampling.LANCZOS).save(root / shot['image'])
    rng = np.random.default_rng(17300 + shot['id'])
    x0, y0 = rng.uniform(-100, 820, 180), rng.uniform(-100, 1380, 180)
    depth = rng.uniform(.25, 1, 180)
    print('EP14 고정 자세 장면 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        frame = base.copy()
        draw = ImageDraw.Draw(frame, 'RGBA')
        t = index / 30
        if shot['motion'] == 'rain':
            xs = (x0 + t * depth * 58) % 820 - 50
            ys = (y0 + t * depth * 490) % 1380 - 50
            for x, y, z in zip(xs, ys, depth):
                draw.line((x, y, x + z * 3, y + z * 16), fill=(197, 216, 226, round(16 + z * 35)), width=1)
        if shot['motion'] == 'intercom':
            alpha = 9 + round(10 * (.5 + .5 * math.sin(t * 6)))
            draw.ellipse((283, 413, 371, 501), fill=(208, 49, 34, alpha))
        if shot['graphic'] == 'sightline':
            opacity = round(95 + 35 * min(1, t * 2))
            for x in [191, 454]:
                draw.line((x, 571, 326, 411), fill=(147, 212, 181, opacity), width=1)
                draw.ellipse((x - 5, 566, x + 5, 576), outline=(200, 227, 213, 180), width=1)
            draw.rectangle((304, 380, 348, 444), outline=(194, 222, 207, 155), width=1)
        if shot.get('blink_out') and index >= shot['frames'] - 7:
            progress = (index - shot['frames'] + 8) / 7
            height = round(640 * progress)
            draw.rectangle((0, 0, 719, height), fill=(0, 0, 0, 255))
            draw.rectangle((0, 1280 - height, 719, 1279), fill=(0, 0, 0, 255))
        if shot.get('cut_out') and index >= shot['frames'] - 4:
            frame = Image.new('RGB', (720, 1280), 'black')
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 실패: ' + str(shot['id']))
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(clip), '-filter_complex', 'fps=8,scale=270:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[c];[b][c]paletteuse=dither=bayer:bayer_scale=4', '-loop', '0', str(root / shot['gif'])], check=True)
if '--final' not in sys.argv:
    print('EP14 생성 대기 이미지 확인하는 단계 :: ', sorted(set(missing)), flush=True)
    sys.exit(0)
if missing:
    raise RuntimeError('미완료 이미지: ' + ', '.join(sorted(set(missing))))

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
Style: Header,Malgun Gothic,28,&H00E2E7E3,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,7,125,215,320,1
Style: Fact,Malgun Gothic,28,&H00D8E5DF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Title,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Credit,Malgun Gothic,21,&H00C3CEC8,&H000000FF,&H00060606,&H80000000,0,0,0,0,100,100,0,0,1,1,1,5,110,210,0,1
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
reveal = next(c['start'] for c in captions if c['text'] == '재단 관리 번호 SCP-173.')
events.extend([
    (reveal, reveal + 3.6, 'Title', '{\\pos(490,850)\\fad(100,200)\\fs24}SCP FOUNDATION · CLASSIFIED DOCUMENTARY\\N{\\fs45}EP.14 — SCP-173\\N{\\fs36}조각상 · THE SCULPTURE'),
    (.15, min(3.3, reveal), 'Credit', '{\\an7\\pos(125,330)}극사실주의 기밀 사건 다큐멘터리'),
])
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 1.8, 'Header', '{\\fad(80,180)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    start, end = shot['start'] + .1, shot['end'] - .08
    if shot.get('reconstruction_label'):
        events.append((start, min(end, p['speech_end']), 'Credit', '{\\an7\\pos(125,388)}' + shot['reconstruction_label']))
    if shot['label']:
        events.append((start, min(end, p['speech_end']), 'Fact', '{\\pos(490,1035)\\fad(80,100)}' + shot['label']))
title_start = duration - 2.1
events.extend([
    (title_start, duration, 'Title', '{\\pos(490,660)\\fs58\\fad(100,0)}SCP-173'),
    (title_start, duration, 'Fact', '{\\pos(490,742)\\fs28}OBJECT CLASS: EUCLID'),
    (title_start, duration, 'Title', '{\\pos(490,829)\\fs32}당신이 눈을 감는 순간, 그것은 움직인다.'),
    (title_start, duration, 'Fact', '{\\pos(490,912)\\fs26}SECURE. CONTAIN. PROTECT.\\N확보. 격리. 보호.'),
    (title_start, duration, 'Credit', '{\\pos(490,1057)\\fs19}SCP-173 · Moto42 / SCP Wiki · CC BY-SA 3.0\\N독자 조각상 디자인 · 지하철 사건 창작 재연'),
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
(root / '.production/captions_03.ass').write_text(ass, encoding='utf-8')
(root / 'exports/subtitles_02.srt').write_text('\n'.join(srt), encoding='utf-8')
concat = root / '.production/concat_02.txt'
concat.write_text('\n'.join("file '" + (root / shot['clip']).as_posix() + "'" for shot in p['shots']), encoding='utf-8')
sequence = root / '.production/sequence_02.mp4'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat), '-an', '-c', 'copy', str(sequence)], check=True)
black_start = p['speech_end'] + .06
graph = '[0:v]scale=1080:1920:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.18,drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable=\'gte(t,' + str(black_start) + ')\',ass=.production/captions_03.ass[base];[1:v]scale=100:100[logo];[base][logo]overlay=x=440:y=480:enable=\'gte(t,' + str(title_start) + ')\'[v]'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png'), '-i', str(root / p['active_mix'])]
limit = p['encoding']['max_size_bytes']
kbps = min(p['encoding']['nominal_video_bitrate_kbps'], int((limit * .985 * 8 / duration - 128000) / 1000))
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.8)) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_02')]
final = root / p['deliverables']['final']
for attempt in range(3):
    print('EP14 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, duration, flush=True)
    subprocess.run(inputs + options + ['-pass', '1', '-an', '-f', 'null', 'NUL'], check=True, cwd=str(root))
    subprocess.run(inputs + options + ['-pass', '2', '-map', '2:a:0', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)], check=True, cwd=str(root))
    size = final.stat().st_size
    if size <= limit:
        break
    kbps = math.floor(kbps * limit * .98 / size)
    options[options.index('-b:v') + 1] = str(kbps) + 'k'
    options[options.index('-maxrate') + 1] = str(round(kbps * 1.8)) + 'k'
    options[options.index('-bufsize') + 1] = str(kbps * 3) + 'k'
else:
    raise RuntimeError('최대 50MB 초과: ' + str(size))
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(final), '-an', '-c:v', 'copy', '-movflags', '+faststart', str(root / p['deliverables']['video_only'])], check=True)
encoding = {'filename': final.name, 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'video_codec': 'H.264 High 4.1', 'audio_codec': 'AAC', 'audio_bitrate_kbps': 128, 'mode': 'VBR 2-Pass', 'target_video_bitrate_kbps': kbps, 'file_bytes': size, 'file_MB': round(size / 1000000, 3), 'maximum_bytes': limit, 'increase_to_fill_size': False}
p['encoding']['actual'] = encoding
(root / '.production/encoding_02.json').write_text(json.dumps(encoding, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_03.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP14 완성본 저장하는 단계 :: ', final, encoding['file_MB'], flush=True)
