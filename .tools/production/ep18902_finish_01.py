import html
import json
import math
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_18902'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
stage = sys.argv[1]

if stage == 'plan':
    starts = {}
    for c in captions:
        starts[(c['scene'], c['line'])] = c['start']
    cuts = [0, starts[(1, 3)], starts[(1, 5)], 27, starts[(2, 3)], starts[(2, 4)], 55, starts[(3, 3)], starts[(3, 4)], 83, starts[(4, 2)], starts[(4, 4)], 112, starts[(5, 3)], starts[(5, 6)], 143, starts[(6, 3)], starts[(6, 5)], starts[(6, 6)], 170]
    cuts = [round(value * 30) / 30 for value in cuts]
    for i, shot in enumerate(p['shots']):
        shot.update({'start': cuts[i], 'end': cuts[i + 1], 'frames': round((cuts[i + 1] - cuts[i]) * 30)})
    p['flatline_seconds'] = starts[(5, 8)]
    p['shots'][1]['end_image'] = 'references/mouse_empty_01.png'
    p['shots'][1]['change_at'] = max(2, p['shots'][1]['end'] - p['shots'][1]['start'] - 2.5)
    p['shots'][14]['end_image'] = 'references/extinct_earth_01.png'
    p['shots'][14]['change_at'] = p['flatline_seconds'] + .45 - p['shots'][14]['start']
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP21 음성에 맞춰 화면 배치하는 단계 :: ', [(s['id'], s['start'], s['end']) for s in p['shots']], flush=True)

if stage == 'sound':
    sr = 48000
    count = 170 * sr
    t = np.arange(count, dtype=np.float32) / sr
    rng = np.random.default_rng(2118902)
    left = np.zeros(count, dtype=np.float32)
    right = np.zeros(count, dtype=np.float32)
    harmonies = [(0, 27, [36.71, 55, 73.42, 77.78], .014), (27, 55, [65.41, 82.41, 98, 130.81, 155.56], .012), (55, 83, [36.71, 38.89, 55, 73.42], .019), (83, 112, [32.7, 46.25, 65.41, 69.3], .015), (112, p['flatline_seconds'], [30.87, 46.25, 61.74, 65.41], .020), (159, 170, [36.71, 55, 73.42, 110, 146.83], .018)]
    for start, end, frequencies, amplitude in harmonies:
        a, b = round(start * sr), round(end * sr)
        local = t[a:b] - start
        envelope = np.minimum(1, local / 1.2) * np.minimum(1, (end - start - local) / 1.2)
        for j, frequency in enumerate(frequencies):
            tone = np.sin(2 * np.pi * frequency * local + .15 * np.sin(local * .9 + j))
            shimmer = .2 * np.sin(2 * np.pi * frequency * 2 * local)
            gain = amplitude / (1 + j * .55) * (.8 + .2 * np.sin(local * .45 + j))
            left[a:b] += (tone + shimmer) * envelope * gain
            right[a:b] += (np.sin(2 * np.pi * frequency * local + .07 + j * .05) + shimmer) * envelope * gain
    pulses = [(v, .11, 1100, .023) for v in np.arange(.1, 4, .115)]
    pulses += [(v, .35, 48, .036) for v in np.arange(56, 82, 1.63)]
    pulses += [(v, .4, 43, .045) for v in np.arange(113, p['flatline_seconds'], 1.4)]
    pulses += [(58, .5, 740, .025), (66, .5, 740, .025), (79, .6, 880, .03), (99, 1.2, 72, .045), (156, .2, 990, .018), (157, .3, 1320, .018), (162, 1.9, 42, .06), (164, 1.5, 67, .035)]
    for start, length, frequency, amplitude in pulses:
        a, b = round(start * sr), min(count, round((start + length) * sr))
        local = np.arange(b - a, dtype=np.float32) / sr
        pulse = np.sin(2 * np.pi * frequency * local) * np.exp(-local * 7 / length) * np.minimum(1, local * 180) * amplitude
        left[a:b] += pulse
        right[a:b] += pulse * .92
    for start, end, amplitude in [(0, 4, .004), (55, 83, .003), (83, 112, .0018), (143, 159, .0025)]:
        a, b = round(start * sr), round(end * sr)
        noise = rng.normal(0, amplitude, b - a).astype(np.float32)
        left[a:b] += noise
        right[a:b] += noise * .8
    for start in [143.3, 145.7, 148.4, 150.2]:
        a, b = round(start * sr), round((start + .3) * sr)
        local = np.arange(b - a, dtype=np.float32) / sr
        chirp = .007 * np.sin(2 * np.pi * (1800 * local + 950 * local ** 2)) * np.sin(np.pi * local / .3) ** 2
        left[a:b] += chirp
        right[a:b] += chirp * .7
    for c in captions:
        a, b = max(0, round((c['start'] - .06) * sr)), min(count, round((c['end'] + .15) * sr))
        left[a:b] *= .48
        right[a:b] *= .48
    left[round(p['flatline_seconds'] * sr):143 * sr] = 0
    right[round(p['flatline_seconds'] * sr):143 * sr] = 0
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as source:
        narration = np.frombuffer(source.readframes(source.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    stereo = np.stack([left + narration, right + narration], axis=1)
    stereo *= np.minimum(1, (170 - t) / .38)[:, None]
    with wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
        output.setnchannels(2); output.setsampwidth(2); output.setframerate(sr)
        output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    print('EP21 음악·효과음 저장하는 단계 :: ', p['flatline_seconds'], float(np.max(np.abs(stereo))), flush=True)

if stage == 'render':
    missing = []
    for shot in p['shots']:
        image = root / shot['image']
        if not image.exists() or (shot.get('end_image') and not (root / shot['end_image']).exists()):
            missing.append(shot['id'])
            continue
        clip = root / shot['clip']
        if clip.exists():
            continue
        frames = shot['frames']
        if shot['name'] == 'last_human':
            picture = ImageOps.fit(Image.open(image).convert('RGBA'), (1080, 1920), method=Image.Resampling.LANCZOS)
            earth = ImageOps.fit(Image.open(root / shot['end_image']).convert('RGBA'), (1080, 1920), method=Image.Resampling.LANCZOS)
            matrix, values = [], []
            for (u, v), (xx, yy) in zip([(0, 0), (500, 0), (500, 360), (0, 360)], [(.034, .277), (.563, .296), (.560, .530), (.030, .541)]):
                x, y = xx * 1080, yy * 1920
                matrix.extend([[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]])
                values.extend([u, v])
            coefficients = np.linalg.solve(np.array(matrix), np.array(values))
            process = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '1080x1920', '-framerate', '30', '-i', 'pipe:0', '-frames:v', str(frames), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-threads', '4', str(clip)], stdin=subprocess.PIPE)
            print('EP21 마지막 심박 신호 저장하는 단계 :: ', shot['id'], p['flatline_seconds'], flush=True)
            for index in range(frames):
                local = index / 30
                screen = Image.new('RGBA', (500, 360), (2, 12, 13, 255))
                draw = ImageDraw.Draw(screen)
                points = []
                remaining = p['flatline_seconds'] - shot['start'] - local
                for x in range(500):
                    phase = ((x / 250 - local) % 1.55)
                    amplitude = max(0, min(1, remaining / 4)) if remaining > 0 else 0
                    y = 190 + amplitude * (11 * np.exp(-((phase - .57) / .045) ** 2) - 40 * np.exp(-((phase - .62) / .019) ** 2) + 21 * np.exp(-((phase - .66) / .028) ** 2) - 5 * np.exp(-((phase - .78) / .08) ** 2))
                    points.append((x, y))
                draw.line(points, fill=(58, 221, 151, 255), width=2)
                overlay = screen.transform((1080, 1920), Image.Transform.PERSPECTIVE, coefficients, Image.Resampling.BICUBIC)
                frame = Image.alpha_composite(picture, overlay)
                if local >= shot['change_at']:
                    frame = Image.blend(frame, earth, min(1, (local - shot['change_at']) / .5))
                process.stdin.write(frame.convert('RGB').tobytes())
            process.stdin.close()
            if process.wait() != 0:
                raise RuntimeError('심박 화면 인코딩 오류')
            continue
        zoom = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='1+0.012*on/" + str(max(1, frames - 1)) + "':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=" + str(frames) + ':s=1080x1920:fps=30,setsar=1'
        command = [ffmpeg, '-y', '-v', 'error', '-loop', '1', '-i', str(image)]
        if shot.get('end_image'):
            command += ['-loop', '1', '-i', str(root / shot['end_image'])]
            graph = '[0:v]' + zoom + '[a];[1:v]' + zoom + '[b];[a][b]xfade=transition=fade:duration=0.5:offset=' + str(shot['change_at']) + ',format=yuv420p[v]'
            command += ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]']
        else:
            command += ['-vf', zoom]
        command += ['-frames:v', str(frames), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)]
        print('EP21 화면 인코딩하는 단계 :: ', shot['id'], shot['name'], frames, flush=True)
        subprocess.run(command, check=True)
    if missing:
        print('EP21 이미지 생성 대기하는 단계 :: ', missing, flush=True)
        sys.exit(0)
    events = []
    srt = []
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 42)
    for c in captions:
        words = c['text'].split()
        rows = []
        row = ''
        for word in words:
            candidate = (row + ' ' + word).strip()
            if row and font.getlength(candidate) > 730:
                rows.append(row)
                row = word
            else:
                row = candidate
        if row:
            rows.append(row)
        groups = [rows[i:i + 2] for i in range(0, len(rows), 2)]
        weights = [len(''.join(group)) for group in groups]
        cursor = c['start']
        for group, weight in zip(groups, weights):
            end = cursor + (c['end'] - c['start']) * weight / sum(weights)
            events.append((cursor, end, 'Caption', r'{\pos(490,1150)}' + r'\N'.join(group)))
            stamps = []
            for seconds in [cursor, end]:
                value = round(seconds * 1000)
                h, value = divmod(value, 3600000); m, value = divmod(value, 60000); sec, ms = divmod(value, 1000)
                stamps.append(f'{h:02d}:{m:02d}:{sec:02d},{ms:03d}')
            srt.append(str(len(srt) + 1) + '\n' + stamps[0] + ' --> ' + stamps[1] + '\n' + '\n'.join(group) + '\n')
            cursor = end
    for scene in p['scenes']:
        events.append((scene['start'] + .15, min(scene['end'], scene['start'] + 3.3), 'Header', str(scene['id']).zfill(2) + ' | ' + scene['title']))
    events.append((.25, 169.8, 'Credit', r'{\an7\pos(125,396)\fs19}비공식 SCP 창작 · AI 재연'))
    for shot in p['shots']:
        events.append((shot['start'] + .12, shot['end'] - .12, 'Fact', r'{\pos(490,1040)\fs25}' + shot['label']))
    shot = p['shots'][2]
    events.append((shot['start'] + .2, shot['end'] - .2, 'Title', r'{\pos(490,560)\fad(180,180)\fs44}SCP-18902\N{\fs40}UNIVERSE 26\N{\fs26}객체 등급: APOLLYON\N{\fs26}실험 개시: 2026년'))
    stats = [(p['shots'][1]['start'], p['shots'][1]['end'], '1968년 · 유니버스 25', '8마리 → 2,200마리 → 0마리'), (27.2, 34.7, '2026년', '세계 인구 83억 명'), (34.7, 43.3, '2030년', '세계 인구 100억 명'), (43.3, 54.8, '2040년', '세계 인구 150억 명'), (55.2, 82.8, '2060년 · 임계점 도달', '세계 인구 27,000,000,000명'), (83.2, 111.8, '2065년', '세계 인구 190억 명'), (112.2, p['shots'][13]['start'] - .1, '2070년', '세계 인구 80억 명'), (p['shots'][13]['start'] + .1, p['shots'][14]['start'] - .1, '2075년 · 출생률 0%', '세계 인구 5억 명'), (p['flatline_seconds'], 142.9, '2080년 · 잔존 인구 0명', 'HUMANITY EXTINCT')]
    for start, end, title, value in stats:
        events.append((start, end, 'Title', r'{\pos(490,465)\fs29\fad(100,100)}' + title + r'\N{\fs32}' + value))
    shot = p['shots'][16]
    events.append((shot['start'] + .1, shot['end'] - .1, 'Result', r'{\pos(490,700)\fs29}EXPERIMENT: UNIVERSE 26\N\N{\fs27}실험 대상: 인류\N초기 개체 수: 8,300,000,000\N최대 개체 수: 27,000,000,000\N최종 개체 수: 0\N\N실험 결과: 개체군 절멸\N실험 상태: 종료\N{\fs24}SCP-18902: INACTIVE'))
    shot = p['shots'][18]
    events.append((shot['start'] + .1, 169.9, 'Result', r'{\pos(490,650)\fs28}SCP-18902: INACTIVE\N\N{\fs36}SCP-2000: ONLINE\N{\fs26}객체 등급: THAUMIEL\N\N{\fs34}LAZARUS-01\N{\fs29}인류 재건 절차 개시'))
    events.append((166, 169.9, 'Title', r'{\pos(490,940)\fs33}TO BE CONTINUED\N{\fs29}제2부 — 데우스 엑스 마키나'))
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,42,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Header,Malgun Gothic,28,&H00DEE5DF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,7,125,215,325,1
Style: Fact,Malgun Gothic,27,&H00D5E1DF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,5,110,210,0,1
Style: Title,Malgun Gothic,44,&H00FFFFFF,&H000000FF,&H00060606,&H90000000,-1,0,0,0,100,100,0,0,1,3,1,5,110,210,0,1
Style: Credit,Malgun Gothic,19,&H00BEC9C3,&H000000FF,&H00060606,&H80000000,0,0,0,0,100,100,0,0,1,1,1,5,110,210,0,1
Style: Result,Malgun Gothic,29,&H00D9EEE1,&H000000FF,&H00060606,&HB0000000,-1,0,0,0,100,100,0,0,3,1,1,5,110,210,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for start, end, style, text in events:
        if end <= start:
            continue
        stamps = []
        for seconds in [start, end]:
            value = round(seconds * 100)
            h, value = divmod(value, 360000); m, value = divmod(value, 6000); sec, cs = divmod(value, 100)
            stamps.append(f'{h}:{m:02d}:{sec:02d}.{cs:02d}')
        ass += 'Dialogue: 1,' + stamps[0] + ',' + stamps[1] + ',' + style + ',,0,0,0,,' + text + '\n'
    (root / '.production/captions_01.ass').write_text(ass, encoding='utf-8')
    (root / 'exports/subtitles_01.srt').write_text('\n'.join(srt), encoding='utf-8')
    concat = root / '.production/concat_01.txt'
    concat.write_text('\n'.join("file '" + (root / shot['clip']).as_posix() + "'" for shot in p['shots']), encoding='utf-8')
    sequence = root / '.production/sequence_01.mp4'
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat), '-an', '-c', 'copy', str(sequence)], check=True)
    kbps = 2000
    final = root / p['deliverables']['final']
    inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-i', str(root / 'audio/mix_01.wav')]
    for attempt in range(2):
        options = ['-vf', 'ass=.production/captions_01.ass,fade=t=in:d=0.18,fade=t=out:st=169.65:d=0.35', '-t', '170', '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(kbps * 2) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_01')]
        print('EP21 최종 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, flush=True)
        subprocess.run(inputs + options + ['-pass', '1', '-an', '-f', 'null', 'NUL'], cwd=str(root), check=True)
        subprocess.run(inputs + options + ['-pass', '2', '-map', '0:v:0', '-map', '1:a:0', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)], cwd=str(root), check=True)
        if final.stat().st_size <= 50000000:
            break
        kbps = math.floor(kbps * 49000000 / final.stat().st_size)
    if final.stat().st_size > 50000000:
        raise RuntimeError('최대 용량 초과')
    p['encoding']['actual'] = {'file_bytes': final.stat().st_size, 'video_bitrate_kbps': kbps, 'duration_seconds': 170, 'width': 1080, 'height': 1920, 'fps': 30, 'codec': 'H.264/AAC'}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP21 최종 영상 저장하는 단계 :: ', final, final.stat().st_size, flush=True)

if stage == 'publish':
    final = root / p['deliverables']['final']
    size = f'{final.stat().st_size / 1000000:.2f} MB'
    title = 'EP21 SCP-18902 유니버스 26 | 제1부 — 인류라는 이름의 실험체'
    style = "body{margin:0;background:#0b1118;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1050px;margin:auto;padding:28px}a{color:#b9d5d9}video{display:block;width:min(100%,360px);margin:24px auto}.box{padding:20px;background:#15212b;margin:20px 0;border-radius:10px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}figure{margin:0}img{width:100%}figcaption{font-size:13px}audio{width:100%}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + title + '</h1><p>2분 50초 · 1080×1920 · 30 FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" src="' + final.name + '"></video><p><a href="' + final.name + '">최종 영상 MP4</a> · <a href="subtitles_01.srt">한국어 자막</a> · <a href="narration_01.mp3">남성 나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a> · <a href="../images/gallery_01.html">장면 이미지</a></p>'
    body += '<div class="box">6개 장면 · 19컷(3·3·3·3·3·4컷). 첨부 원문 나레이션을 보존했습니다. 기존 시리즈의 한국어 저음 남성 음색으로 전달하며, 제작 지시문과 등장인물 대화는 읽지 않습니다. 모든 문자 정보는 지정 안전영역에 배치했습니다.</div><div class="box">내장 image_gen으로 새로 생성한 실사풍 이미지에 느린 카메라 이동, 상태 전환, 인구 수치와 동기화 자막을 결합한 영상입니다. 음악과 효과음은 직접 합성했습니다. 완전한 실사 동영상 생성물은 아닙니다.</div><div class="box">SCP 세계관을 바탕으로 한 비공식 창작입니다. 미래 연도·인구 수치와 SCP-18902 설정은 제공된 허구의 대본을 따릅니다. 공식 등록 개체 또는 실제 인구 전망으로 소개하지 않습니다. 세계관: <a href="https://scp-wiki.wikidot.com/">SCP Foundation</a> · <a href="https://scp-wiki.wikidot.com/scp-2000">SCP-2000: Deus Ex Machina</a>, HammerMaiden · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></div><p><a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">나레이션 대본</a> · <a href="../image_prompts_01.json">생성 프롬프트</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots']:
        filename = Path(shot['image']).name
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>EP21 장면 이미지</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n최종 영상: ' + final.name + '\n길이: 2분 50초\n1080×1920 / 30FPS / H.264 / AAC\n용량: ' + size + '\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
    credits = title + '\n\n원문 및 SCP-18902 설정: 주인님 제공 독자 창작\nSCP 세계관 기반의 비공식 창작 영상입니다.\n미래 인구 수치는 극중 설정입니다.\nSCP Foundation: https://scp-wiki.wikidot.com/\nSCP-2000 — Deus Ex Machina / HammerMaiden\nhttps://scp-wiki.wikidot.com/scp-2000\nCC BY-SA 3.0: https://creativecommons.org/licenses/by-sa/3.0/\n이미지: 내장 image_gen\n나레이션: Microsoft Edge TTS, ko-KR-HyunsuMultilingualNeural\n음악·효과음: 직접 합성\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    (root / 'exports/upload_text_01.txt').write_text(title + '\n\n인류는 완벽한 낙원을 얻었습니다. 그리고 그 낙원은 실험장이었습니다.\n\n제2부 — 데우스 엑스 마키나로 이어집니다.\n\n' + credits + '\n#SCP #SCP18902 #Universe26 #SCP2000 #기밀다큐멘터리 #Shorts #Reels\n', encoding='utf-8')
    print('EP21 결과 안내 저장하는 단계 :: ', root / 'exports/00_LATEST.html', size, flush=True)
