import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_096'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
assets = json.loads((root / 'assets_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
for shot in p['shots']:
    clip = root / shot['clip']
    if clip.exists() and (root / shot['image']).exists() and (root / shot['gif']).exists():
        continue
    atlas = Image.open(root / assets[shot['name']]['path']).convert('RGB')
    col, row = shot['pose'] % 2, shot['pose'] // 2
    photo = atlas.crop((round(atlas.width * col / 2) + 2, round(atlas.height * row / 2) + 2, round(atlas.width * (col + 1) / 2) - 2, round(atlas.height * (row + 1) / 2) - 2))
    base = ImageOps.fit(photo, (720, 1280), method=Image.Resampling.LANCZOS)
    if shot['safe_plate']:
        base = ImageEnhance.Brightness(base.filter(ImageFilter.GaussianBlur(22))).enhance(.40)
        inset = ImageOps.contain(photo, (490, 390), method=Image.Resampling.LANCZOS)
        x, y = round(326.6667 - inset.width / 2), round(480 - inset.height / 2)
        base.paste(inset, (x, y))
        ImageDraw.Draw(base).rectangle((x - 1, y - 1, x + inset.width, y + inset.height), outline=(119, 131, 131), width=1)
    shade = Image.new('RGBA', (720, 1280))
    drawing = ImageDraw.Draw(shade)
    for y in range(1280):
        alpha = 0
        if 195 <= y <= 285:
            alpha = round(85 * max(0, 1 - abs(y - 237) / 48))
        if 655 <= y <= 805:
            alpha = max(alpha, round(110 * max(0, 1 - abs(y - 740) / 86)))
        if alpha:
            drawing.line((0, y, 719, y), fill=(3, 8, 12, alpha))
    base = Image.alpha_composite(base.convert('RGBA'), shade).convert('RGB')
    base.resize((1080, 1920), Image.Resampling.LANCZOS).save(root / shot['image'])
    print('EP11 장면 영상 저장하는 단계 :: ', shot['id'], shot['name'], flush=True)
    process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '720x1280', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)], stdin=subprocess.PIPE)
    for index in range(shot['frames']):
        frame = base.copy()
        draw = ImageDraw.Draw(frame, 'RGBA')
        fraction = index / max(1, shot['frames'] - 1)
        opacity = round(min(1, fraction * 6) * 185)
        color = (186, 203, 194, opacity)
        draw.line((83, 277, 83 + round(165 * min(1, fraction * 2)), 277), fill=color, width=1)
        if shot['graphic'] == 'measurement':
            top, bottom = 318, 640
            current = round(top + (bottom - top) * min(1, fraction * 1.7))
            for x in [164, 455]:
                draw.line((x, top, x, current), fill=color, width=1)
                draw.line((x - 6, top, x + 6, top), fill=color, width=1)
                draw.line((x - 6, current, x + 6, current), fill=color, width=1)
        if shot['graphic'] == 'pixels':
            draw.rectangle((185, 345, 468, 592), fill=(8, 13, 18, 235), outline=color, width=1)
            size = round(8 + 28 * min(1, fraction * 1.6))
            for cell, value in enumerate([125, 165, 151, 112]):
                x = 326 + (cell % 2 - 1) * size
                y = 466 + (cell // 2 - 1) * size
                draw.rectangle((x, y, x + size - 2, y + size - 2), fill=(value, value + 3, value + 2, 255))
            for x, y in [(201, 361), (451, 361), (201, 575), (451, 575)]:
                draw.line((x - 8, y, x + 8, y), fill=color, width=1)
                draw.line((x, y - 8, x, y + 8), fill=color, width=1)
        if shot['graphic'] == 'pressure':
            draw.rectangle((94, 518, 559, 604), fill=(8, 14, 17, 185), outline=(115, 139, 133, 145), width=1)
            points = []
            for x in range(104, 549):
                u = (x - 104) / 445
                wave = math.sin(u * 34 - fraction * 5) * math.exp(-((u - .5) / .23) ** 2) * 23
                points.append((x, round(563 + wave)))
            draw.line(points, fill=(172, 205, 189, 210), width=1)
            scan = 104 + round(445 * fraction)
            draw.line((scan, 524, scan, 596), fill=(193, 214, 203, 130), width=1)
        if shot['graphic'] == 'laser':
            y = round(382 + 183 * fraction)
            draw.line((142, y, 508, y), fill=(221, 117, 79, 105), width=1)
            draw.ellipse((315, y - 3, 321, y + 3), fill=(241, 146, 92, 230))
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError('장면 인코딩 실패: ' + str(shot['id']))
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(clip), '-filter_complex', 'fps=8,scale=270:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[c];[b][c]paletteuse=dither=bayer:bayer_scale=4', '-loop', '0', str(root / shot['gif'])], check=True)
if '--final' not in sys.argv:
    sys.exit(0)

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
Style: Caption,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00090909,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Header,Malgun Gothic,30,&H00D4E2DD,&H000000FF,&H00080808,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,7,125,215,320,1
Style: Fact,Malgun Gothic,28,&H00E0EBE5,&H000000FF,&H00080808,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Title,Malgun Gothic,48,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Credit,Malgun Gothic,21,&H00B8C4BF,&H000000FF,&H00060606,&H80000000,0,0,0,0,100,100,0,0,1,1,1,5,110,210,0,1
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
        events.append((cursor, end, 'Caption', '{\\pos(490,1110)}' + '\\N'.join(part)))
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
for scene in p['scenes']:
    start, end = scene['start'] + .1, scene['end'] - .08
    if scene['id'] == 1:
        events.extend([(start, end, 'Header', '{\\pos(125,320)\\fs23}SCP FOUNDATION'), (start, end, 'Credit', '{\\an7\\pos(125,370)}CLASSIFIED DOCUMENTARY')])
        events.append((.35, 5.5, 'Title', '{\\pos(490,490)\\fad(250,300)}EP.11 — SCP-096\\N{\\fs62}부끄럼쟁이'))
        events.append((.5, 5.5, 'Fact', '{\\pos(490,625)\\fad(250,300)}OBJECT CLASS: EUCLID'))
    else:
        events.append((start, end, 'Header', '{\\fad(100,100)\\fs30}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
        events.append((start, end, 'Credit', '{\\an7\\pos(125,377)\\fs20}EP.11  /  SCP-096  /  CLASSIFIED'))
for shot in p['shots']:
    start, end = shot['start'] + .12, shot['end'] - .1
    events.append((start, end, 'Fact', '{\\pos(490,983)\\fad(120,100)}' + shot['label']))
    if shot.get('illustration_label'):
        events.append((start, end, 'Credit', '{\\an7\\pos(125,424)\\fs20}' + shot['illustration_label']))
    if shot['name'] == 'exposure' and shot['pose'] == 2:
        events.append((start, end, 'Credit', '{\\pos(490,913)\\fs21}시각 정보 분석용 재구성'))
    if shot['name'] == 'behavior' and shot['pose'] == 2:
        events.append((start, end, 'Credit', '{\\pos(490,928)\\fs20}압력 센서 움직임 · 설명용 그래픽'))
    if shot['name'] == 'prevention' and shot['pose'] == 3:
        events.append((start, end, 'Credit', '{\\pos(490,932)\\fs22}확인된 물리적 약점: 불명'))
events.extend([
    (duration - 2.15, duration, 'Title', '{\\pos(490,710)\\fs52\\fad(200,0)}SCP-096 — THE SHY GUY'),
    (duration - 2.15, duration, 'Fact', '{\\pos(490,785)\\fs28}OBJECT CLASS: EUCLID'),
    (duration - 2.15, duration, 'Fact', '{\\pos(490,857)\\fs27}기밀 기록 종료'),
    (duration - 2.15, duration, 'Fact', '{\\pos(490,925)\\fs26}SECURE. CONTAIN. PROTECT.'),
    (duration - 2.15, duration, 'Credit', '{\\pos(490,1190)\\fs18}SCP-096 · Dr Dan / SCP Wiki · CC BY-SA 3.0 · 가상 재연'),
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
final = root / p['deliverables']['final']
graph = '[0:v]scale=1080:1920:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.35,fade=t=out:st=' + str(duration - 2.15) + ':d=0.6,ass=.production/captions_01.ass[base];[1:v]scale=110:110[logo];[base][logo]overlay=x=435:y=500:enable=\'gte(t,' + str(duration - 2.15) + ')\'[v]'
inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png'), '-i', str(root / 'audio/mix_01.wav')]
options = ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-map', '2:a:0', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-crf', '21', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart']
print('EP11 최종 영상 인코딩하는 단계 :: ', duration, flush=True)
subprocess.run(inputs + options + [str(final)], check=True, cwd=str(root))
size = final.stat().st_size
mode = 'CRF 21'
if size > 50000000:
    kbps = int((49000000 * 8 / duration - 128000) / 1000)
    options[options.index('-crf'):options.index('-crf') + 2] = ['-b:v', str(kbps) + 'k', '-maxrate', str(round(kbps * 1.6)) + 'k', '-bufsize', str(kbps * 3) + 'k']
    print('50MB 초과 파일 압축하는 단계 :: ', size, kbps, flush=True)
    subprocess.run(inputs + options + [str(final)], check=True, cwd=str(root))
    size = final.stat().st_size
    mode = 'VBR compression only above limit'
if size > 50000000:
    raise RuntimeError('최대 용량 초과: ' + str(size))
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(final), '-an', '-c:v', 'copy', '-movflags', '+faststart', str(root / p['deliverables']['video_only'])], check=True)
encoding = {'filename': final.name, 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'video_codec': 'H.264 High 4.1', 'audio_codec': 'AAC', 'audio_bitrate_kbps': 128, 'mode': mode, 'file_bytes': size, 'file_MB': round(size / 1000000, 3)}
p['encoding']['actual'] = encoding
(root / '.production/encoding_01.json').write_text(json.dumps(encoding, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP11 완성본 저장하는 단계 :: ', final, encoding['file_MB'], flush=True)
