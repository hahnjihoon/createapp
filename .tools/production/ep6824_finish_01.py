import html
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_6824'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
stage = sys.argv[1]
duration = p['duration_seconds']
body_end = p['body_end']



if stage == 'artwork':
    image = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (1080, 1920), method=Image.Resampling.LANCZOS)
    logo = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (84, 84), method=Image.Resampling.LANCZOS)
    image.alpha_composite(logo, (490 - logo.width // 2, 300))
    draw = ImageDraw.Draw(image)
    rows = [('SCP 기밀 다큐멘터리', 410, 33, 'white'), ('EP.31', 463, 35, 'white'), ('SCP-6824', 527, 62, 'white'), ('늑대인간', 1100, 61, 'white'), ('보름달은 언제나 다시 떠오른다.', 1180, 29, 'white')]
    for text, y, size, color in rows:
        font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
        while font.getlength(text) > 730:
            size -= 1
            font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
        box = draw.textbbox((490, y), text, font=font, anchor='mm', stroke_width=3)
        assert box[0] >= 100 and box[1] >= 300 and box[2] <= 880 and box[3] <= 1220, (text, box)
        draw.text((490, y), text, font=font, anchor='mm', fill=color, stroke_width=3, stroke_fill='black')
    image.convert('RGB').save(root / p['deliverables']['thumbnail'], optimize=True)
    (root / 'prompts/thumbnail_layout_01.json').write_text(json.dumps({'safe_area': p['safe_area'], 'rows': rows, 'logo': {'x': 448, 'y': 300, 'size': 84}, 'generator': 'built-in image_gen'}, ensure_ascii=False, indent=2), encoding='utf-8')
    ending = Image.new('RGBA', (1080, 1920), 'black')
    logo = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (90, 90), method=Image.Resampling.LANCZOS)
    ending.alpha_composite(logo, (490 - logo.width // 2, 425))
    draw = ImageDraw.Draw(ending)
    for text, y, size in [('SCP-6824', 620, 50), ('OBJECT CLASS: THAUMIEL', 755, 30), ('보름달은 언제나 다시 떠오른다.', 900, 34), ('SECURE. CONTAIN. PROTECT.', 1030, 29), ('확보. 격리. 보호.', 1110, 32)]:
        font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
        while font.getlength(text) > 730:
            size -= 1
            font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
        box = draw.textbbox((490, y), text, font=font, anchor='mm')
        assert box[0] >= 100 and box[1] >= 300 and box[2] <= 880 and box[3] <= 1220, (text, box)
        draw.text((490, y), text, font=font, anchor='mm', fill='white')
    ending.convert('RGB').save(root / 'references/ending_card_01.png')
    print('EP31 썸네일·Thaumiel 엔딩 저장하는 단계 :: ', p['deliverables']['thumbnail'], flush=True)

if stage == 'sound':
    sr = 48000
    count = round(duration * sr)
    music = np.zeros((count, 2), dtype=np.float32)
    effects = np.zeros((count, 2), dtype=np.float32)
    rng = np.random.default_rng(316824)
    chords = [[36.708, 55, 73.416], [32.703, 49, 65.406], [34.648, 51.913, 69.296], [36.708, 58.270, 73.416]]
    for tick in np.arange(0, duration, 4):
        a, b = round(tick * sr), min(count, round((tick + 4.6) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        env = np.minimum(1, t / .65) * np.minimum(1, (len(t) / sr - t) / .8)
        for channel in range(2):
            tone = np.zeros(len(t), dtype=np.float32)
            for frequency in chords[int(tick / 4) % 4]:
                phase = 2 * np.pi * frequency * (1 + channel * .0007) * t + .07 * np.sin(t * .7)
                tone += .011 * np.sin(phase) + .003 * np.sin(phase * 2) + .0015 * np.sin(phase * 3)
            music[a:b, channel] += tone * env
    events = []
    for tick in np.arange(.6, body_end - .6, .85):
        events.extend([(float(tick), 'heart', .026, .22), (float(tick + .18), 'heart', .018, .18)])
    for shot in p['shots']:
        if shot['scene'] in [1, 3, 7]:
            a, b = round(shot['start'] * sr), min(count, round(shot['end'] * sr))
            t = np.arange(b - a, dtype=np.float32) / sr
            noise = rng.normal(0, 1, len(t)).astype(np.float32)
            wind = np.convolve(noise, np.ones(43, dtype=np.float32) / 43, mode='same') * (.014 + .006 * np.sin(t * .6))
            effects[a:b, 0] += wind
            effects[a:b, 1] += np.roll(wind, 67) * .92
        if shot['name'] in ['full_change', 'training_damage', 'breach', 'scent']:
            a, b = round(shot['start'] * sr), round(shot['end'] * sr)
            t = np.arange(b - a, dtype=np.float32) / sr
            noise = rng.normal(0, 1, len(t)).astype(np.float32)
            breath = np.convolve(noise, np.ones(19, dtype=np.float32) / 19, mode='same') * .025 * np.maximum(0, np.sin(t * 2.1)) ** 2
            effects[a:b, 0] += breath
            effects[a:b, 1] += breath * .9
        if shot['scene'] == 6:
            a, b = round(shot['start'] * sr), round(shot['end'] * sr)
            t = np.arange(b - a, dtype=np.float32) / sr
            phase = np.cumsum(2 * np.pi * (650 + 120 * np.sin(t * 3.2)) / sr)
            siren = .008 * np.sin(phase) * (.6 + .4 * np.sin(t * 6))
            effects[a:b] += siren[:, None]
        if shot['name'] in ['snow_crash', 'retreat', 'scent']:
            events.append((shot['start'] + .35, 'radio', .035, .6))
        if shot['name'] in ['partial_change', 'full_change', 'breach']:
            events.append((shot['start'] + .4, 'metal', .070, .85))
        if shot['name'] == 'first_silhouette':
            events.append((shot['start'] + .25, 'growl', .044, 1.6))
    for tick in [1.2, 1.78, 2.34, 2.83]:
        events.append((tick, 'footstep', .045, .19))
    events.append((body_end + .08, 'end', .05, 2.1))
    for tick, kind, gain, length in events:
        a, b = round(tick * sr), min(count, round((tick + length) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        noise = rng.normal(0, 1, len(t)).astype(np.float32)
        if kind == 'heart':
            sound = gain * (np.sin(2 * np.pi * 43 * t) + .3 * np.sin(2 * np.pi * 79 * t)) * np.minimum(1, t / .008) * np.exp(-t * 25)
        elif kind in ['metal', 'end', 'footstep']:
            sound = gain * (np.sin(2 * np.pi * 39 * t) + .7 * np.convolve(noise, np.ones(11, dtype=np.float32) / 11, mode='same')) * np.exp(-t * (7 if kind != 'footstep' else 30))
            if kind == 'metal':
                for frequency in [213, 347, 671, 1129]:
                    sound += gain * .08 * np.sin(2 * np.pi * frequency * t) * np.exp(-t * 8)
        elif kind == 'growl':
            sound = gain * (np.sin(2 * np.pi * 73 * t + .6 * np.sin(t * 28)) + np.convolve(noise, np.ones(24, dtype=np.float32) / 24, mode='same')) * np.sin(np.pi * t / length) ** 1.3
        else:
            sound = gain * np.convolve(noise, np.ones(5, dtype=np.float32) / 5, mode='same') * np.sin(np.pi * t / length) ** 2
        effects[a:b, 0] += sound
        effects[a:b, 1] += np.roll(sound, 47) * .91
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    duck = np.ones(count, dtype=np.float32)
    for caption in captions:
        a, b = max(0, round((caption['start'] - .08) * sr)), min(count, round((caption['end'] + .14) * sr))
        duck[a:b] = .37
    music *= duck[:, None]
    effects *= np.sqrt(duck)[:, None]
    a = round((body_end - .3) * sr)
    music[a:] *= np.linspace(1, 0, count - a)[:, None]
    a = round((duration - .5) * sr)
    effects[a:] *= np.linspace(1, 0, count - a)[:, None]
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as file:
        narration = np.frombuffer(file.readframes(file.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    stereo = music + effects + narration[:, None]
    assert np.max(np.abs(stereo)) < .99, np.max(np.abs(stereo))
    for name, data in [('music_01.wav', music), ('effects_01.wav', effects), ('mix_01.wav', stereo)]:
        with wave.open(str(root / 'audio' / name), 'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(sr)
            output.writeframes((data * 32767).astype(np.int16).tobytes())
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    (root / '.production/sound_events_01.json').write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP31 드론·바람·숨소리·경보 음향 저장하는 단계 :: ', duration, float(np.max(np.abs(stereo))), flush=True)

if stage == 'render':
    missing = []
    for shot in p['shots']:
        image = root / shot['image']
        clip = root / shot['clip']
        if not image.exists():
            missing.append(shot['id'])
            continue
        if clip.exists():
            continue
        frames = shot['frames']
        length = frames / 30
        if shot['name'] in ['thumbnail', 'ending']:
            subprocess.run([ffmpeg, '-y', '-v', 'error', '-loop', '1', '-i', str(image), '-t', str(length), '-vf', 'scale=1080:1920,setsar=1,fps=30', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-threads', '4', str(clip)], check=True)
            continue
        overlay = root / f'.production/fx_{shot["id"]:02d}_01.mov'
        if not overlay.exists():
            rng = np.random.default_rng(3000 + shot['id'])
            particles = rng.random((80, 6))
            pipe = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgba', '-video_size', '360x640', '-framerate', '12', '-i', 'pipe:0', '-c:v', 'qtrle', str(overlay)], stdin=subprocess.PIPE)
            for frame in range(math.ceil(length * 12) + 1):
                t = frame / 12
                canvas = Image.new('RGBA', (360, 640))
                draw = ImageDraw.Draw(canvas)


                if shot['name'] in ['moon_forest', 'forest_evidence', 'first_silhouette', 'pack']:
                    fog = Image.new('RGBA', (360, 640))
                    fog_draw = ImageDraw.Draw(fog)
                    for particle in particles[:9]:
                        x = (particle[0] * 430 + t * 3) % 430 - 30
                        y = 295 + particle[1] * 85
                        fog_draw.ellipse((x - 55, y - 7, x + 55, y + 7), fill=(148, 174, 191, 5))
                    canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(12)))
                if shot['scene'] == 3:
                    for x0, y0, speed, alpha, direction, size in particles[:40]:
                        x = (x0 * 410 + t * (2 + direction * 5)) % 410 - 25
                        y = (y0 * 700 + t * (3 + speed * 8)) % 700 - 30
                        draw.ellipse((x, y, x + .7, y + .7), fill=(218, 230, 239, int(7 + alpha * 24)))
                if shot['scene'] in [4, 5]:
                    for x0, y0, speed, alpha, direction, size in particles[:12]:
                        x = (x0 * 410 + t * (1 + speed * 2)) % 410 - 25
                        y = (y0 * 690 - t * (1 + direction)) % 690 - 25
                        draw.ellipse((x, y, x + .5, y + .5), fill=(201, 211, 207, int(4 + alpha * 9)))
                if shot['scene'] == 6:
                    pulse = int(5 + 4 * (1 + math.sin(t * 2.4)))
                    draw.rectangle((0, 0, 24, 640), fill=(196, 12, 8, pulse))
                    draw.rectangle((338, 0, 360, 640), fill=(196, 12, 8, pulse))
                if shot['name'] == 'breach':
                    for particle in particles[:10]:
                        x = 82 + (particle[0] - .5) * 40 + t * (particle[2] - .5) * 9
                        y = 245 + ((particle[1] * 60 + t * (25 + particle[3] * 30)) % 90)
                        draw.line((x, y, x + 1, y + 2), fill=(242, 157, 62, 55), width=1)
                pipe.stdin.write(canvas.tobytes())
            pipe.stdin.close()
            if pipe.wait():
                raise RuntimeError('환경 효과 인코딩 실패: ' + shot['name'])
        denominator = max(1, frames - 1)
        zoom = "1+0.018*on/" + str(denominator) if shot['id'] % 2 else "1.014-0.018*on/" + str(denominator)
        camera = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='" + zoom + "':x='iw/2-iw/zoom/2':y='ih*0.43-ih/zoom*0.43':d=" + str(frames) + ':s=1080x1920:fps=30,setsar=1'
        graph = '[0:v]' + camera + '[base];[1:v]fps=30,scale=1080:1920[fx];[base][fx]overlay=0:0:shortest=1,format=yuv420p[v]'
        subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(image), '-i', str(overlay), '-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-frames:v', str(frames), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-threads', '4', str(clip)], check=True)
        print('EP31 안정된 카메라·환경 효과 인코딩하는 단계 :: ', shot['id'], shot['name'], flush=True)
    if missing:
        print('EP31 이미지 생성 대기하는 단계 :: ', missing, flush=True)
        sys.exit(0)
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 42)
    events = []
    srt = []
    caption_bounds = []
    for caption in captions:
        rows = []
        row = ''
        for word in caption['text'].split():
            candidate = (row + ' ' + word).strip()
            if row and font.getlength(candidate) > 725:
                rows.append(row)
                row = word
            else:
                row = candidate
        rows.append(row)
        groups = [rows[i:i + 2] for i in range(0, len(rows), 2)]
        transcript = ''
        boundaries = []
        for record in caption['boundaries']:
            text = re.sub(r'\W', '', record['text'])
            boundaries.append({'first': len(transcript), 'last': len(transcript) + len(text), 'start': record['offset'] / 10000000, 'end': (record['offset'] + record['duration']) / 10000000})
            transcript += text
        search = 0
        for group in groups:
            spoken = ' '.join(group)
            for original, pronunciation in aliases.items():
                spoken = spoken.replace(original, pronunciation)
            normalized = re.sub(r'\W', '', spoken)
            found = transcript.find(normalized, search)
            if found < 0:
                raise RuntimeError('자막 단어 경계 확인 필요: ' + spoken + ' / ' + transcript)
            first = next(b for b in boundaries if b['first'] <= found < b['last'])
            last = next(b for b in boundaries if b['first'] < found + len(normalized) <= b['last'])
            start = max(caption['start'], caption['start'] + first['start'] - caption['trim'])
            end = min(caption['end'], caption['start'] + last['end'] - caption['trim'] + .06)
            assert end > start
            events.append((start, end, 'Caption', r'{\pos(490,1150)}' + r'\N'.join(group)))
            stamps = []
            for seconds in [start, end]:
                value = round(seconds * 1000)
                h, value = divmod(value, 3600000)
                m, value = divmod(value, 60000)
                sec, ms = divmod(value, 1000)
                stamps.append(f'{h:02d}:{m:02d}:{sec:02d},{ms:03d}')
            srt.append(str(len(srt) + 1) + '\n' + stamps[0] + ' --> ' + stamps[1] + '\n' + '\n'.join(group) + '\n')
            for row in group:
                assert font.getlength(row) <= 725
            caption_bounds.append({'start': start, 'end': end, 'text': group, 'scene': caption['scene']})
            search = found + len(normalized)


    for scene in p['scenes']:
        events.append((scene['start'] + .08, min(scene['end'] - .1, scene['start'] + 3.0), 'Header', r'{\pos(125,325)}' + scene['title']))
    events.append((.08, min(3.1, body_end), 'Credit', r'{\pos(125,420)\fs24}EP.31 · SCP-6824 · Music of the Night'))
    for shot in p['shots']:
        if 1 <= shot['scene'] <= 7:
            events.append((shot['start'] + .1, shot['end'] - .1, 'Fact', r'{\pos(490,1040)}' + shot['label']))
    scene = p['scenes'][2]
    events.append((scene['start'] + .08, scene['end'] - .08, 'Credit', r'{\pos(125,420)\fs20}최초 발견 장면 · 다큐멘터리 재연'))
    shot = next(s for s in p['shots'] if s['name'] == 'genetics')
    events.append((shot['start'] + .1, shot['end'] - .1, 'Result', r'{\an7\pos(264,538)\p1\c&H251000&\bord0\shad0}m 0 0 l 550 0 550 345 0 345 0 0'))
    events.append((shot['start'] + .1, shot['end'] - .1, 'Result', r'{\pos(539,565)\fs22}염색체 분석 · CHROMOSOME 10'))
    for number in range(1, 24):
        column, row = (number - 1) % 6, (number - 1) // 6
        x, y = 313 + column * 84, 605 + row * 65
        color = '4655E2' if number == 10 else 'C9B8A7'
        drawing = r'{\an7\pos(' + str(x) + ',' + str(y) + r')\p1\c&H00' + color + r'&\bord0\shad0}m 0 0 l 9 0 13 18 9 37 0 37 4 18 0 0 m 19 0 l 28 0 32 18 28 37 19 37 23 18 19 0'
        events.append((shot['start'] + .1, shot['end'] - .1, 'Result', drawing))
        label = 'XY' if number == 23 else str(number)
        events.append((shot['start'] + .1, shot['end'] - .1, 'Result', r'{\pos(' + str(x + 16) + ',' + str(y + 52) + r')\fs19}' + label))
    shot = next(s for s in p['shots'] if s['name'] == 'medical_files')
    events.append((shot['start'] + .1, shot['end'] - .1, 'Result', r'{\pos(490,530)\fs29}우성 유전 변칙\N사춘기 이후 발현\N매월 보름달 변신'))
    shot = next(s for s in p['shots'] if s['name'] == 'silver_rounds')
    events.append((shot['start'] + .1, shot['end'] - .1, 'Result', r'{\pos(490,510)\fs27}은에 의한 손상\N동종 개체에 의한 손상\N정상적인 속도로 치유'))
    shot = next(s for s in p['shots'] if s['name'] == 'predator_eye')
    events.append((shot['start'] + .1, shot['end'] - .1, 'Result', r'{\pos(275,900)\fs21\c&H00191919&\bord0\shad0}SCP-6824\N{\fs15}THAUMIEL'))
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,42,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Header,Malgun Gothic,27,&H00DEE5DF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,7,125,215,325,1
Style: Fact,Malgun Gothic,27,&H00D5E1DF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Credit,Malgun Gothic,19,&H00BEC9C3,&H000000FF,&H00060606,&H80000000,0,0,0,0,100,100,0,0,1,1,1,7,125,215,0,1
Style: Result,Malgun Gothic,28,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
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
    (root / '.production/subtitle_timing_01.json').write_text(json.dumps(caption_bounds, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / 'exports/subtitles_01.srt').write_text('\n'.join(srt), encoding='utf-8')
    concat = root / '.production/concat_01.txt'
    concat.write_text('\n'.join("file '" + (root / shot['clip']).as_posix() + "'" for shot in p['shots']), encoding='utf-8')
    sequence = root / '.production/sequence_01.mp4'
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat), '-an', '-c', 'copy', str(sequence)], check=True)
    graph = 'fade=t=out:st=' + str(body_end - .3) + ":d=0.3:enable='lt(t," + str(body_end) + ")',ass=.production/captions_01.ass"

    final = root / p['deliverables']['final']
    target_bytes = p['encoding']['target_bytes']
    bitrate = math.floor((target_bytes * 8 / duration - 128000) / 1000)
    for attempt in range(2):
        for pass_number in [1, 2]:
            command = [ffmpeg, '-y', '-nostdin', '-v', 'error', '-i', str(sequence)]
            if pass_number == 2:
                command += ['-i', str(root / 'audio/mix_01.wav')]
            command += ['-vf', graph, '-filter_threads', '1', '-map', '0:v:0', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-b:v', str(bitrate) + 'k', '-maxrate', str(round(bitrate * 1.7)) + 'k', '-bufsize', str(bitrate * 3) + 'k', '-pass', str(pass_number), '-passlogfile', str(root / '.production/vbr_pass_01'), '-pix_fmt', 'yuv420p', '-threads', '4']
            command += ['-an', '-f', 'null', 'NUL'] if pass_number == 1 else ['-map', '1:a:0', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)]
            print('EP31 VBR 2-Pass 인코딩하는 단계 :: ', pass_number, bitrate, duration, flush=True)
            subprocess.run(command, cwd=str(root), check=True)
        if 45000000 <= final.stat().st_size <= 50000000:
            break
        bitrate = math.floor(bitrate * (p['encoding']['target_bytes'] / final.stat().st_size))
    assert 45000000 <= final.stat().st_size <= 50000000, final.stat().st_size
    p['encoding']['actual'] = {'file_bytes': final.stat().st_size, 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'codec': 'H.264/AAC', 'video_bitrate_kbps': bitrate, 'audio_bitrate_kbps': 128, 'mode': 'VBR 2-Pass'}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP31 완성 영상 저장하는 단계 :: ', final, final.stat().st_size, flush=True)


if stage == 'publish':
    final = root / p['deliverables']['final']
    thumbnail = root / p['deliverables']['thumbnail']
    assert final.exists() and thumbnail.exists()
    title = 'EP.31 SCP-6824 늑대인간 — Music of the Night'
    size = f'{final.stat().st_size / 1000000:.2f} MB'
    length = f'{int(duration // 60)}분 {round(duration % 60, 1):g}초'
    style = "body{background:#101820;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif;margin:0}main{max-width:1050px;margin:auto;padding:28px}a{color:#baddde}video,.cover{display:block;width:min(100%,340px);height:auto;margin:22px auto}.box{background:#192b36;padding:20px;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px}figure{margin:0}figure img{width:100%}figcaption{font-size:13px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + title + '</h1><p>보름달 아래, 인간은 사냥하는 짐승으로 바뀐다</p><p>' + length + ' · 1080×1920 · 30FPS · H.264/AAC · VBR 2-Pass · ' + size + '</p><video controls preload="metadata" poster="' + thumbnail.name + '" src="' + final.name + '"></video><p><a href="' + final.name + '" download>완성 영상 MP4</a> · <a href="' + thumbnail.name + '" download>썸네일 PNG</a> · <a href="subtitles_01.srt">한국어 자막</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="' + thumbnail.name + '"><img class="cover" src="' + thumbnail.name + '" alt="EP31 늑대인간 썸네일"></a>'
    body += '<div class="box">7개 장면·본편 20컷(3·3·3·3·3·3·2). 나레이션 원문 35문장을 같은 남성 음성 +13%·-16Hz로 낭독하고 실제 음성 길이에 맞춰 편집했습니다. 마지막 나레이션 이후 Thaumiel 등급과 지정 문구를 표시하는 엔딩 4초로 종료합니다.</div>'
    body += '<div class="box">내장 image_gen으로 생성한 실사 이미지에 안정된 카메라 이동, 안개·눈·경보등·금속 파편과 동기화 자막을 결합한 이미지 기반 편집입니다. 직접적인 고어를 줄이고 변신·재생·추적 공포를 중심으로 구성했습니다. 은탄환 장전 동작은 생성 도구 제한으로 정적인 증거 사진으로 대체했습니다.</div>'
    body += '<div class="box">원작의 객체 등급은 Thaumiel입니다. 우성 유전·10번 염색체·사춘기 이후 발현·보름달 및 성체의 자발적 변신·재생·은과 동종 개체의 손상·이성 상실은 원작 설정을 따릅니다. 최초 발견·교통사고·생존자 진술은 제공 대본의 재연 설정입니다.</div><p><a href="../images/gallery_01.html">20컷 이미지</a> · <a href="../image_prompts_01.json">내장 image_gen 프롬프트</a> · <a href="../source_script_01.txt">첨부 원문</a> · <a href="../narration_script_01.txt">나레이션 대본</a> · <a href="upload_text_01.txt">제목·설명·출처</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots'][:-1]:
        filename = Path(shot['image']).name
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>EP31 · 20컷</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n영상: ' + final.name + '\n썸네일: ' + thumbnail.name + '\n길이: ' + length + '\n용량: ' + size + '\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
    credits = 'SCP 기밀 다큐멘터리 EP.31\nSCP-6824 / Music of the Night / stormbreath\nhttps://scp-wiki.wikidot.com/scp-6824\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\nSCP Foundation 로고 / Aelanna·far2, CC BY-SA 3.0\n제작 대본: 주인님 제공 원문\n최초 발견·교통사고·생존자 진술: 제공 대본에 따른 다큐멘터리 재연\n이미지·썸네일 배경: 내장 image_gen\n나레이션: Microsoft Edge TTS, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz\n드론·심장박동·바람·숨소리·무전 잡음·경보: 직접 합성\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    print('EP31 영상·썸네일·프롬프트 안내 저장하는 단계 :: ', root / 'exports/00_LATEST.html', size, flush=True)
