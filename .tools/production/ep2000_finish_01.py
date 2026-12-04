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
root = base / 'scp_document/scp_2000'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
stage = sys.argv[1]


if stage == 'plan':
    starts = {(c['scene'], c['line']): c['start'] for c in captions}
    cuts = [0, starts[(1, 3)], starts[(1, 4)], 25, 28.8, starts[(2, 3)], 53, starts[(3, 3)], starts[(3, 4)], 80, starts[(4, 2)], starts[(4, 3)], 107, 111, starts[(5, 3)], starts[(5, 5)], 142, 145, 148, max(151, starts[(6, 2)]), 170]
    cuts = [round(t * 30) / 30 for t in cuts]
    if any(b <= a for a, b in zip(cuts, cuts[1:])):
        raise RuntimeError('음성에 맞춘 컷 시간 확인 필요')
    for i, shot in enumerate(p['shots']):
        shot.update({'start': cuts[i], 'end': cuts[i + 1], 'frames': round((cuts[i + 1] - cuts[i]) * 30)})
    p['final_logo_start'] = 167.2
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP22 1부 연결과 컷 시간 배치하는 단계 :: ', cuts, flush=True)

if stage == 'sound':
    sr = 48000
    count = 170 * sr
    t = np.arange(count, dtype=np.float32) / sr
    left = np.zeros(count, dtype=np.float32)
    right = np.zeros(count, dtype=np.float32)
    rng = np.random.default_rng(222000)
    harmonies = [(4, 25, [36.71, 55, 73.42, 110], .018), (25, 53, [43.65, 65.41, 87.31, 130.81], .014), (53, 80, [36.71, 55, 73.42, 146.83], .015), (80, 111, [65.41, 82.41, 98, 130.81, 196], .018), (111, 142, [36.71, 55, 73.42, 77.78], .014), (142, 161, [36.71, 55, 73.42, 110, 146.83], .018), (167, 170, [30.87, 46.25, 61.74], .022)]
    for start, end, frequencies, amplitude in harmonies:
        a, b = round(start * sr), round(end * sr)
        local = t[a:b] - start
        envelope = np.minimum(1, local / 1.2) * np.minimum(1, (end - start - local) / 1.2)
        for j, frequency in enumerate(frequencies):
            gain = amplitude / (1 + j * .6) * (.9 + .1 * np.sin(local * 2.1 + j))
            tone = np.sin(2 * np.pi * frequency * local + .12 * np.sin(local * 1.5))
            for harmonic in [2, 3, 4]:
                tone += .25 / harmonic * np.sin(2 * np.pi * frequency * harmonic * local)
            left[a:b] += tone * gain * envelope
            right[a:b] += tone * gain * envelope * (.94 + .06 * np.sin(local * .5 + j))
    pulses = [(8.2, 1.5, 42, .05), (16, 1.8, 49, .04), (28, .7, 77, .03), (43, .25, 780, .012), (54, .2, 880, .018), (64, .3, 1100, .02), (75, 1, 53, .04), (81, .9, 65, .035), (93, 1.6, 48, .035), (143, 1.2, 42, .045), (146, .7, 58, .04), (150, 1, 39, .045), (167.2, 2.8, 31, .055)]
    pulses += [(v, .3, 57, .018) for v in np.arange(54, 80, 1.5)]
    for start, length, frequency, amplitude in pulses:
        a, b = round(start * sr), min(count, round((start + length) * sr))
        local = np.arange(b - a, dtype=np.float32) / sr
        pulse = amplitude * np.sin(2 * np.pi * frequency * local) * np.exp(-local * 5 / length) * np.minimum(1, local * 120)
        left[a:b] += pulse; right[a:b] += pulse * .9
    for start, end, amplitude in [(0, 9, .002), (25, 53, .0015), (80, 103, .0025), (132, 142, .0017)]:
        a, b = round(start * sr), round(end * sr)
        noise = rng.normal(0, amplitude, b - a).astype(np.float32)
        left[a:b] += noise; right[a:b] += noise * .85
    for c in captions:
        a, b = max(0, round((c['start'] - .06) * sr)), min(count, round((c['end'] + .15) * sr))
        left[a:b] *= .48; right[a:b] *= .48
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as file:
        narration = np.frombuffer(file.readframes(file.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    stereo = np.stack([left + narration, right + narration], axis=1)
    stereo *= np.minimum(1, (170 - t) / .4)[:, None]
    with wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
        output.setnchannels(2); output.setsampwidth(2); output.setframerate(sr)
        output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    print('EP22 재건과 감춰진 과거 음향 저장하는 단계 :: ', float(np.max(np.abs(stereo))), flush=True)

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
        zoom = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='1+0.012*on/" + str(max(1, frames - 1)) + "':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=" + str(frames) + ':s=1080x1920:fps=30,setsar=1'
        command = [ffmpeg, '-y', '-v', 'error', '-loop', '1', '-i', str(image)]
        if shot.get('end_image'):
            command += ['-loop', '1', '-i', str(root / shot['end_image'])]
            graph = '[0:v]' + zoom + '[a];[1:v]' + zoom + '[b];[a][b]xfade=transition=fade:duration=0.5:offset=' + str(shot['change_at']) + ',format=yuv420p[v]'
            command += ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]']
        else:
            command += ['-vf', zoom]
        command += ['-frames:v', str(frames), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)]
        print('EP22 화면 인코딩하는 단계 :: ', shot['id'], shot['name'], frames, flush=True)
        subprocess.run(command, check=True)
    if missing:
        print('EP22 이미지 생성 대기하는 단계 :: ', missing, flush=True)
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
        events.append((scene['start'] + .12, scene['start'] + 3, 'Header', str(scene['id']).zfill(2) + ' | ' + scene['title']))
    events.append((.2, 166.6, 'Credit', r'{\an7\pos(125,396)\fs19}비공식 SCP 창작 · AI 재연'))
    events.append((3.2, 9.2, 'Header', 'EP.22 | 제2부 — 신이 되어버린 인간'))
    for shot in p['shots']:
        events.append((shot['start'] + .12, min(166.5, shot['end'] - .12), 'Fact', r'{\pos(490,1040)\fs25}' + shot['label']))
    events.append((.25, p['shots'][0]['end'] - .15, 'Title', r'{\pos(490,480)\fs31}2080년\N{\fs28}세계 인구: 0명\N{\fs23}EP21 SCP-18902 절멸 기록 이후'))
    s = p['shots'][2]
    events.append((s['start'] + .15, s['end'] - .15, 'Title', r'{\pos(490,650)\fs44}SCP-2000\N{\fs36}DEUS EX MACHINA\N{\fs26}객체 등급: THAUMIEL\N목적: 인류 문명 재건\N\N{\fs29}CYA-009\N{\fs26}비상 복구 절차 개시'))
    events.append((25.1, p['shots'][5]['start'] - .1, 'Title', r'{\pos(490,480)\fs30}인간 복제 장치: 500,000대\N최대 생산량: 하루 100,000명'))
    events.append((p['shots'][5]['start'] + .1, 52.9, 'Title', r'{\pos(490,480)\fs29}2080년 · 절멸 닷새 뒤\N유전자·신경계 데이터 복원 완료\N재단 핵심 인원 복원 성공'))
    s = p['shots'][6]
    events.append((s['start'] + .1, s['end'] - .1, 'Title', r'{\pos(490,480)\fs27}2060년 270억 명 → 2080년 0명\N{\fs25}SCP-18902: 변칙 활동 종료'))
    s = p['shots'][7]
    events.append((s['start'] + .1, s['end'] - .1, 'Result', r'{\pos(490,700)\fs33}LAZARUS-01\N\N{\fs28}복원 기준 연도: 2026년\N복원 대상: 인류 및 문명 전체\N\N{\fs26}실제 시간 역행 없음\N인류 재건 승인'))
    events.append((p['shots'][8]['start'] + .1, 79.9, 'Title', r'{\pos(490,480)\fs28}기술자·의사·건축가·농업 전문가\N첫 재건 인력 지상 투입'))
    phases = [(80.1, p['shots'][10]['start'], '2080년 — 복구 개시'), (p['shots'][10]['start'], p['shots'][11]['start'], '2090년 — 주요 기반시설 복구'), (p['shots'][11]['start'], 101, '2110년 — 국가·산업체계 복원'), (101, 110.9, '2130년 — 문명 재건 완료')]
    for a, b, text in phases:
        if b > a:
            events.append((a, b, 'Title', r'{\pos(490,480)\fs31}인류 재건 프로젝트\N{\fs28}' + text + r'\N{\fs24}약 50년에 걸친 복구'))
    s = p['shots'][14]
    events.append((s['start'] + .1, s['end'] - .1, 'Result', r'{\pos(490,650)\fs32}실제 경과 연도: 2130년\N{\fs30}문명 복원 기준: 2026년\N\N{\fs28}SCP-18902 관련 기록\N접근 권한: LEVEL 5\N\N{\fs25}이전 역사·기존 사건 기록 보존\N역사 연속성 복원 완료'))
    s = p['shots'][15]
    events.append((s['start'] + .1, s['end'] - .1, 'Title', r'{\pos(490,480)\fs33}공식 달력: 2026년\N{\fs25}실제 경과 시간은 2130년 이후'))
    events.append((142.1, 150.9, 'Title', r'{\pos(490,480)\fs31}SCP FOUNDATION\N{\fs25}재단 지휘체계 복원\N변칙 개체 재격리 진행'))
    s = p['shots'][19]
    records_start = max(s['start'] + 2.3, next(c['start'] for c in captions if c['scene'] == 6 and c['line'] == 3))
    events.append((s['start'] + .1, records_start, 'Result', r'{\pos(490,690)\fs28}SCP-18902: 비활성 상태\NLAZARUS-01: 완료\NSCP-2000: 대기 상태\N\N인류 문명 복구 완료\N정상성 유지 절차 재개'))
    events.append((records_start, 166.6, 'Result', r'{\pos(490,690)\fs29}RESTORATION ARCHIVE\N\N{\fs25}LAZARUS-01 / COMPLETE\N\N이전 복구 기록\N[삭제됨] / [기밀]\N[삭제됨] / [기밀]\N[삭제됨] / [기밀]'))
    events.append((167.2, 170, 'Title', r'{\pos(490,790)\fs44}확보. 격리. 보호.\N{\fs27}SECURE. CONTAIN. PROTECT.'))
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
    inputs = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-i', str(root / 'audio/mix_01.wav'), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png')]
    for attempt in range(2):
        options = ['-filter_complex_threads', '1', '-filter_complex', "[0:v]fade=t=in:d=0.18,fade=t=out:st=166.6:d=0.5,ass=.production/captions_01.ass[base];[2:v]scale=100:100[logo];[base][logo]overlay=x=440:y=585:enable='gte(t,167.2)'[out]", '-map', '[out]', '-t', '170', '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-threads', '4', '-b:v', str(kbps) + 'k', '-maxrate', str(kbps * 2) + 'k', '-bufsize', str(kbps * 3) + 'k', '-passlogfile', str(root / '.production/encode_pass_01')]
        print('EP22 최종 2패스 인코딩하는 단계 :: ', attempt + 1, kbps, flush=True)
        subprocess.run(inputs + options + ['-pass', '1', '-an', '-f', 'null', 'NUL'], cwd=str(root), check=True)
        subprocess.run(inputs + options + ['-pass', '2', '-map', '1:a:0', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)], cwd=str(root), check=True)
        if final.stat().st_size <= 50000000:
            break
        kbps = math.floor(kbps * 49000000 / final.stat().st_size)
    if final.stat().st_size > 50000000:
        raise RuntimeError('최대 용량 초과')
    p['encoding']['actual'] = {'file_bytes': final.stat().st_size, 'video_bitrate_kbps': kbps, 'duration_seconds': 170, 'width': 1080, 'height': 1920, 'fps': 30, 'codec': 'H.264/AAC'}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP22 최종 영상 저장하는 단계 :: ', final, final.stat().st_size, flush=True)


if stage == 'publish':
    final = root / p['deliverables']['final']
    size = f'{final.stat().st_size / 1000000:.2f} MB'
    title = 'EP22 SCP-2000 데우스 엑스 마키나 | 제2부 — 신이 되어버린 인간'
    style = "body{margin:0;background:#0b1118;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1050px;margin:auto;padding:28px}a{color:#b9d5d9}video{display:block;width:min(100%,360px);margin:24px auto}.box{padding:20px;background:#15212b;margin:20px 0;border-radius:10px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}figure{margin:0}img{width:100%}figcaption{font-size:13px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + title + '</h1><p>2분 50초 · 1080×1920 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" src="' + final.name + '"></video><p><a href="' + final.name + '">완성 영상</a> · <a href="subtitles_01.srt">한국어 자막</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a> · <a href="../images/gallery_01.html">이미지 20장</a></p>'
    body += '<div class="box">EP21 SCP-18902의 인류 절멸 이후를 잇는 2부입니다. 2080년 잔존 인구 0명에서 시작하며, 기존 생존자는 등장하지 않습니다. 닷새 뒤 첫 복제 인원이 복원되고 약 50년에 걸쳐 문명이 재건됩니다. 실제 시간은 2130년 이후로 흐르지만 공식 달력과 역사 기록은 2026년을 기준으로 재구성됩니다. 시간 역행이나 평행우주 이동은 사용하지 않았습니다.</div>'
    body += '<div class="box">6개 장면 · 20컷(3·3·3·4·3·4). 원문 나레이션을 보존하고 1부와 동일한 한국어 남성 음색을 사용했습니다. 내장 image_gen으로 만든 실사풍 이미지에 안정적인 카메라 이동, 데이터 표시, 동기화 자막과 직접 합성한 음악·효과음을 결합한 이미지 기반 편집본입니다. 모든 문자 정보는 지정 안전영역에 배치했습니다.</div>'
    body += '<div class="box">SCP-173과 SCP-682는 격리구역 및 외부 관측구역으로 표현해 삭제된 과거 영상의 개체 외형을 임의로 바꾸지 않았습니다. 마지막의 과거 복원 기록은 날짜와 사건명을 공개하지 않습니다.</div>'
    body += '<p><a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">나레이션 대본</a> · <a href="../image_prompts_01.json">내장 image_gen 프롬프트</a> · <a href="upload_text_01.txt">업로드 문구·출처</a></p><p>SCP 세계관 기반 비공식 창작 각색. SCP-2000 원작: <a href="https://scp-wiki.wikidot.com/scp-2000">Deus Ex Machina</a>, HammerMaiden · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>. SCP-18902 사건과 2080~2130년 복원 역사는 주인님 제공 창작 대본의 설정입니다.</p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots']:
        name = Path(shot['image']).name
        cards.append('<figure><a href="' + name + '"><img loading="lazy" src="' + name + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>EP22 장면 이미지</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n최종 영상: ' + final.name + '\n2분 50초 / 1080×1920 / 30FPS / H.264 / AAC\n용량: ' + size + '\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
    credits = title + '\n\n기획·창작 대본·SCP-18902 사건 및 복원 역사: 주인님 제공\nSCP 세계관 기반 비공식 창작 각색.\nSCP-2000 — Deus Ex Machina / HammerMaiden\nhttps://scp-wiki.wikidot.com/scp-2000\n세계관: https://scp-wiki.wikidot.com/\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\nSCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0\n이미지: 내장 image_gen으로 생성, 1부 이미지로 시설·도시 연속성 참조\n나레이션: Microsoft Edge TTS, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz\n음악·효과음: 직접 합성\n실사 촬영물이 아닌 생성 이미지 기반 편집 영상입니다.\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    (root / 'exports/upload_text_01.txt').write_text(title + '\n\nEP21 유니버스 26의 인류 절멸 이후, 옐로스톤 지하에서 재건이 시작됩니다.\n시간은 돌아가지 않습니다. 인간과 문명, 기억과 역사가 다시 만들어집니다.\n\n' + credits + '\n#SCP #SCP2000 #DeusExMachina #SCP18902 #기밀다큐멘터리 #Shorts #Reels\n', encoding='utf-8')
    print('EP22 최종 영상 안내 저장하는 단계 :: ', root / 'exports/00_LATEST.html', size, flush=True)
