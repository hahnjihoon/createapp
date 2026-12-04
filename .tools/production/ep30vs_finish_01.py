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
root = base / 'scp_document/shorts/scp_096_vs_682'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
stage = sys.argv[1]
duration = p['duration_seconds']
body_end = p['body_end']

if stage == 'artwork':
    image = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (1080, 1920), method=Image.Resampling.LANCZOS)
    logo = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (84, 84), method=Image.Resampling.LANCZOS)
    image.alpha_composite(logo, (490 - logo.width // 2, 342 - logo.height // 2))
    draw = ImageDraw.Draw(image)
    rows = [('SCP 기밀 다큐멘터리', 410, 32, 'white'), ('EP.30', 460, 35, 'white'), ('SCP-096', 532, 60, 'white'), ('VS', 595, 46, '#ed423c'), ('SCP-682', 658, 60, 'white'), ('멈출 수 없는 자', 1060, 42, 'white'), ('VS', 1115, 32, '#ed423c'), ('죽일 수 없는 자', 1170, 42, 'white')]
    for text, y, size, color in rows:
        font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
        box = draw.textbbox((490, y), text, font=font, anchor='mm', stroke_width=3)
        assert box[0] >= 100 and box[1] >= 300 and box[2] <= 880 and box[3] <= 1220, (text, box)
        draw.text((490, y), text, font=font, anchor='mm', fill=color, stroke_width=3, stroke_fill='black')
    image.convert('RGB').save(root / p['deliverables']['thumbnail'], optimize=True)
    (root / 'prompts/thumbnail_layout_01.json').write_text(json.dumps({'safe_area': p['safe_area'], 'rows': rows, 'logo': {'x': 448, 'y': 300, 'size': 84}, 'first_frame_seconds': 1}, ensure_ascii=False, indent=2), encoding='utf-8')
    ending = Image.new('RGBA', (1080, 1920), 'black')
    logo = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (90, 90), method=Image.Resampling.LANCZOS)
    ending.alpha_composite(logo, (490 - logo.width // 2, 425))
    draw = ImageDraw.Draw(ending)
    for text, y, size in [('SCP FOUNDATION', 620, 40), ('기밀 기록 종료', 840, 36), ('SECURE. CONTAIN. PROTECT.', 1030, 29), ('확보. 격리. 보호.', 1110, 32)]:
        font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
        draw.text((490, y), text, font=font, anchor='mm', fill='white')
    ending.convert('RGB').save(root / 'references/ending_card_01.png')
    print('EP30 썸네일·고정 엔딩 저장하는 단계 :: ', p['deliverables']['thumbnail'], flush=True)

if stage == 'sound':
    sr = 48000
    count = round(duration * sr)
    music = np.zeros((count, 2), dtype=np.float32)
    effects = np.zeros((count, 2), dtype=np.float32)
    rng = np.random.default_rng(30096682)
    chords = [[146.8324, 174.6141, 220], [116.5409, 146.8324, 174.6141], [130.8128, 164.8138, 195.9977], [110, 138.5913, 164.8138]]
    for tick in np.arange(0, body_end, 4.0):
        a, b = round(tick * sr), min(count, round((tick + 4.7) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        chord = chords[int(tick / 4) % 4]
        intensity = .62 if tick < p['scenes'][2]['start'] else 1.0
        env = np.minimum(1, t / .8) * np.minimum(1, (len(t) / sr - t) / 1.15)
        for channel in range(2):
            strings = np.zeros(len(t), dtype=np.float32)
            for frequency in chord:
                for detune in [-.0031, .0027]:
                    phase = 2 * np.pi * frequency * (1 + detune) * t + .012 * np.sin(2 * np.pi * 5.2 * t)
                    for harmonic in range(1, 9):
                        strings += np.sin(harmonic * phase + channel * .12) * (.0022 / harmonic ** 1.25)
            music[a:b, channel] += strings * env * intensity
        for frequency in [chord[0] / 4, chord[0] / 2]:
            tone = .015 * np.sin(2 * np.pi * frequency * t) * env
            music[a:b, 0] += tone
            music[a:b, 1] += tone * .97
    for tick in np.arange(p['scenes'][2]['start'], body_end - 1, .54545):
        a, b = round(tick * sr), min(count, round((tick + .45) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        chord = chords[int(tick / 4) % 4]
        freq = chord[0] * ([.5, 1, .5, 1.5][round(tick / .54545) % 4])
        attack = np.minimum(1, t / .018) * np.exp(-t * 10)
        ostinato = .012 * (np.sin(2 * np.pi * freq * t) + .25 * np.sin(2 * np.pi * freq * 2 * t)) * attack
        music[a:b, 0] += ostinato
        music[a:b, 1] += ostinato * .9
        if round(tick / .54545) % 2 == 0:
            drum = .03 * np.sin(2 * np.pi * (47 * t + 16 * (.05 - .05 * np.exp(-t / .05)))) * np.exp(-t * 10)
            music[a:b] += drum[:, None]
    impact_names = ['charge', 'neck_attack', 'gate_crash', 'wall_throw', 'industrial', 'quarry_exit', 'blocked', 'final_impact']
    sound_events = []
    for shot in p['shots']:
        if shot['name'] in impact_names:
            for position in [.32, .67] if shot['name'] in ['neck_attack', 'industrial'] else [.35]:
                sound_events.append((shot['start'] + (shot['end'] - shot['start']) * position, 'impact', .085, 1.2))
        if shot['name'] in ['trigger', 'charge', 'final_impact']:
            sound_events.append((shot['start'] + .3, 'cry', .038, 1.7))
        if shot['name'] in ['682_acid', 'reversal', 'winner']:
            sound_events.append((min(shot['end'] - 2.2, shot['start'] + 1), 'roar', .05, 2.0))
        if shot['scene'] in [5, 6] and shot['name'] != 'ending':
            a, b = round(shot['start'] * sr), round(shot['end'] * sr)
            noise = rng.normal(0, .0022, b - a).astype(np.float32)
            effects[a:b, 0] += noise
            effects[a:b, 1] += np.roll(noise, 37)
    sound_events.append((body_end + .08, 'end', .065, 2.75))
    for tick, kind, gain, length in sound_events:
        a, b = max(0, round(tick * sr)), min(count, round((tick + length) * sr))
        t = np.arange(b - a, dtype=np.float32) / sr
        noise = rng.normal(0, 1, len(t)).astype(np.float32)
        if kind in ['impact', 'end']:
            tone = np.sin(2 * np.pi * (38 * t + 2 * (1 - np.exp(-t * 15)))) * np.exp(-t * 4)
            crack = np.convolve(noise, np.ones(12, dtype=np.float32) / 12, mode='same') * np.exp(-t * 12)
            sound = gain * (tone + crack * 1.4)
            if kind == 'impact':
                for partial in [217, 343, 619, 1087]:
                    sound += gain * .07 * np.sin(2 * np.pi * partial * t) * np.exp(-t * 8)
        elif kind == 'cry':
            fundamental = 185 + 95 * np.sin(np.minimum(t / length, 1) * np.pi) + 10 * np.sin(t * 31)
            phase = np.cumsum(2 * np.pi * fundamental / sr)
            sound = np.zeros(len(t), dtype=np.float32)
            for harmonic in range(1, 20):
                frequency = 230 * harmonic
                formant = .65 * np.exp(-((frequency - 650) / 250) ** 2) + np.exp(-((frequency - 1250) / 380) ** 2) + .35 * np.exp(-((frequency - 2700) / 500) ** 2)
                sound += np.sin(phase * harmonic) * formant / harmonic ** .65
            sound = np.tanh(sound * 1.4) * gain * np.sin(np.pi * t / length) ** 1.2 * (.72 + .28 * np.sin(t * 22))
        else:
            filtered = np.convolve(noise, np.ones(38, dtype=np.float32) / 38, mode='same')
            sound = gain * (np.sin(2 * np.pi * 46 * t + 1.2 * np.sin(t * 19)) + filtered * 2.8) * np.sin(np.pi * t / length) ** 1.4
        effects[a:b, 0] += sound
        effects[a:b, 1] += np.roll(sound, 61) * .9
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    duck = np.ones(count, dtype=np.float32)
    for caption in captions:
        a, b = max(0, round((caption['start'] - .12) * sr)), min(count, round((caption['end'] + .18) * sr))
        duck[a:b] = .38
    fade = np.ones(count, dtype=np.float32)
    a = round((body_end - .3) * sr)
    fade[a:] = np.linspace(1, 0, count - a)
    music *= (duck * fade)[:, None]
    effects *= np.sqrt(duck)[:, None]
    music[round(body_end * sr):] *= .5
    effects[round((duration - .45) * sr):] *= np.linspace(1, 0, round(.45 * sr))[:, None]
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as source:
        narration = np.frombuffer(source.readframes(source.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    stereo = music + effects + narration[:, None]
    assert np.max(np.abs(stereo)) < 1, np.max(np.abs(stereo))
    for name, data in [('music_01.wav', music), ('effects_01.wav', effects), ('mix_01.wav', stereo)]:
        with wave.open(str(root / 'audio' / name), 'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(sr)
            output.writeframes((data * 32767).astype(np.int16).tobytes())
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    (root / '.production/sound_events_01.json').write_text(json.dumps(sound_events, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP30 오케스트라·충돌·포효 음향 저장하는 단계 :: ', float(np.max(np.abs(stereo))), flush=True)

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
                if shot['scene'] >= 5:
                    for x0, y0, speed, alpha, direction, size in particles:
                        x = (x0 * 430 - t * (13 + speed * 20)) % 430 - 30
                        y = (y0 * 710 + t * (120 + speed * 160)) % 710 - 30
                        draw.line((x, y, x - 2, y + 8 + size * 6), fill=(195, 211, 227, int(10 + alpha * 24)), width=1)
                else:
                    for x0, y0, speed, alpha, direction, size in particles[:45]:
                        x = (x0 * 420 + t * (3 + speed * 7)) % 420 - 30
                        y = (y0 * 700 - t * (1 + direction * 4)) % 700 - 30
                        draw.ellipse((x, y, x + .6 + size * .6, y + .6 + size * .6), fill=(216, 216, 202, int(10 + alpha * 20)))
                if shot['name'] == 'industrial':
                    for particle in particles[:12]:
                        x = 195 + (particle[0] - .5) * 140 + t * (particle[2] - .5) * 20
                        y = 185 + ((particle[1] * 70 + t * (35 + particle[3] * 30)) % 160)
                        draw.line((x, y, x + 1, y + 2), fill=(255, 167, 72, 85), width=1)
                if shot['name'] in ['reversal', 'final_impact']:
                    pulse = math.exp(-((t - length * .45) / .07) ** 2) * 19
                    draw.rectangle((0, 0, 360, 640), fill=(175, 192, 224, round(pulse)))
                if shot['name'] in ['gate_crash', 'wall_throw', 'quarry_exit', 'blocked', 'final_impact']:
                    dust = Image.new('RGBA', (360, 640))
                    dust_draw = ImageDraw.Draw(dust)
                    for particle in particles[:9]:
                        x = 70 + particle[0] * 190 + t * (particle[2] - .5) * 5
                        y = 315 + particle[1] * 40 - t * 1.5
                        dust_draw.ellipse((x - 32, y - 9, x + 32, y + 9), fill=(155, 145, 128, 4))
                    canvas.alpha_composite(dust.filter(ImageFilter.GaussianBlur(9)))
                pipe.stdin.write(canvas.tobytes())
            pipe.stdin.close()
            if pipe.wait():
                raise RuntimeError('환경 효과 인코딩 실패: ' + shot['name'])
        denominator = max(1, frames - 1)
        zoom = "1+0.014*on/" + str(denominator) if shot['id'] % 2 else "1.014-0.014*on/" + str(denominator)
        camera = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='" + zoom + "':x='iw/2-iw/zoom/2':y='ih*0.43-ih/zoom*0.43':d=" + str(frames) + ':s=1080x1920:fps=30,setsar=1'
        graph = '[0:v]' + camera + '[base];[1:v]fps=30,scale=1080:1920[fx];[base][fx]overlay=0:0:shortest=1,format=yuv420p[v]'
        subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(image), '-i', str(overlay), '-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]', '-frames:v', str(frames), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-threads', '4', str(clip)], check=True)
        print('EP30 안정된 카메라·환경 효과 인코딩하는 단계 :: ', shot['id'], shot['name'], flush=True)
    if missing:
        print('EP30 이미지 생성 대기하는 단계 :: ', missing, flush=True)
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
        events.append((scene['start'] + .12, scene['start'] + 2.8, 'Header', r'{\pos(125,325)}' + str(scene['id']).zfill(2) + ' | ' + scene['title'].split(' — ')[0]))
    events.append((1.12, body_end - .35, 'Credit', r'{\pos(125,390)}원작 기반 · 창작 전투·승패 · AI 재연'))
    for shot in p['shots']:
        if 1 <= shot['scene'] <= 6:
            events.append((shot['start'] + .15, shot['end'] - .15, 'Fact', r'{\pos(490,1040)}' + shot['label']))
    for shot_id, lines in [(1, r'SCP-096 — EUCLID\N신장 약 2.38m · 팔 길이 약 1.5m\N추적 능력 · 공격 속도 · 골격 내구성'), (2, r'SCP-682 — KETER\N극단적인 재생 · 신체 적응\N고등 지능'), (3, r'TERMINATION EXPERIMENT\NSCP-096 VS SCP-682'), (11, r'반복 공격 부위 강화\N방어 조직 재생 · 공격 패턴 학습'), (16, r'전투 종료 · 27시간 경과\NSCP-096 — 패배 · 생존\NSCP-682 — 승리\N제거 실험 결과: 실패')]:
        shot = p['shots'][shot_id]
        events.append((shot['start'] + .3, shot['end'] - .3, 'Result', r'{\pos(490,510)}' + lines))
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
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-i', str(root / 'audio/mix_01.wav'), '-vf', graph, '-map', '0:v:0', '-map', '1:a:0', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-crf', '23', '-pix_fmt', 'yuv420p', '-threads', '4', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)], cwd=str(root), check=True)
    if final.stat().st_size > 50000000:
        capped = root / '.production/capped_01.mp4'
        bitrate = math.floor((48000000 * 8 / duration - 128000) / 1000)
        for pass_number in [1, 2]:
            args = [ffmpeg, '-y', '-v', 'error', '-i', str(final), '-map', '0:v:0', '-c:v', 'libx264', '-preset', 'fast', '-b:v', str(bitrate) + 'k', '-pass', str(pass_number), '-passlogfile', str(root / '.production/size_pass_01'), '-pix_fmt', 'yuv420p', '-threads', '4']
            args += ['-an', '-f', 'null', 'NUL'] if pass_number == 1 else ['-map', '0:a:0', '-c:a', 'copy', '-movflags', '+faststart', str(capped)]
            subprocess.run(args, check=True)
        shutil.move(str(capped), str(final))
    assert final.stat().st_size <= 50000000
    print('EP30 완성 영상 저장하는 단계 :: ', final, final.stat().st_size, flush=True)

if stage == 'publish':
    final = root / p['deliverables']['final']
    thumbnail = root / p['deliverables']['thumbnail']
    assert final.exists() and thumbnail.exists()
    title = 'EP.30 SCP-096 VS SCP-682 — 멈출 수 없는 자와 죽일 수 없는 자'
    size = f'{final.stat().st_size / 1000000:.2f} MB'
    length = f'{int(duration // 60)}분 {duration % 60:g}초'
    style = "body{background:#101820;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif;margin:0}main{max-width:1050px;margin:auto;padding:28px}a{color:#baddde}video,.cover{display:block;width:min(100%,340px);height:auto;margin:22px auto}.box{background:#192b36;padding:20px;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px}figure{margin:0}figure img{width:100%}figcaption{font-size:13px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + title + '</h1><p>' + length + ' · 1080×1920 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" poster="' + thumbnail.name + '" src="' + final.name + '"></video><p><a href="' + final.name + '" download>완성 영상 MP4</a> · <a href="' + thumbnail.name + '" download>썸네일 PNG</a> · <a href="subtitles_01.srt">한국어 자막</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="' + thumbnail.name + '"><img class="cover" src="' + thumbnail.name + '" alt="EP30 썸네일"></a>'
    body += '<div class="box">6개 장면·본편 16컷(2·2·3·3·3·3), 시작 썸네일 1초, 마지막 고정 엔딩 3초. 제공된 나레이션 원문을 전부 수록하고 기존 남성 음성 +13%·-16Hz를 유지했습니다. 실사풍 생성 이미지에 안정된 카메라 이동과 먼지·불꽃·빗방울·번개 환경 효과를 결합했습니다.</div>'
    body += '<div class="box">공식 실험 기록의 27시간 충돌과 재접촉 회피 반응을 바탕으로, 전투 장소·세부 과정·신체 적응 방식·최종 승패는 제공 대본대로 창작했습니다. 이 영상에서 SCP-682가 승리하며 SCP-096은 생존합니다.</div><p><a href="../images/gallery_01.html">16컷 이미지</a> · <a href="../image_prompts_01.json">이미지 생성 프롬프트</a> · <a href="../source_script_01.txt">첨부 원문</a> · <a href="../narration_script_01.txt">나레이션 대본</a> · <a href="upload_text_01.txt">제목·설명·출처</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots'][1:-1]:
        filename = Path(shot['image']).name
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>EP30 전투 16컷</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n영상: ' + final.name + '\n썸네일: ' + thumbnail.name + '\n길이: ' + length + '\n용량: ' + size + '\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
    credits = 'SCP 기밀 다큐멘터리 EP.30\nSCP-096 / Dr Dan\nhttps://scp-wiki.wikidot.com/scp-096\nSCP-682 / Dr Gears, Epic Phail Spy\nhttps://scp-wiki.wikidot.com/scp-682\nExperiment Log T-98816-OC108/682 / SCP Wiki contributors\nhttps://scp-wiki.wikidot.com/experiment-log-t-98816-oc108-682\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\nSCP Foundation 로고 / Aelanna·far2, CC BY-SA 3.0\n대본·전투 과정·승패 각색: 주인님 제공 원문\n이미지: 내장 image_gen\n나레이션: Microsoft Edge TTS, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz\n음악·괴생명체 포효·비명·충돌·환경음: 직접 합성\n비공식 팬메이드 창작 각색이며 공식 원작의 확정 승패를 주장하지 않습니다.\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    print('EP30 썸네일·영상 안내 저장하는 단계 :: ', root / 'exports/00_LATEST.html', size, flush=True)
