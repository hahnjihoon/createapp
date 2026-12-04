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
root = base / 'scp_document/scp_095'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
stage = sys.argv[1]



if stage == 'plan':
    p['shots'][0].update({'start': 0, 'end': 1, 'frames': 30})
    p['shots'][1].update({'start': 1, 'end': 5, 'frames': 120})
    weights = {1: [.4, .35, .25], 2: [.32, .2, .2, .28], 3: [.35, .32, .33], 4: [.35, .34, .31], 5: [.3, .33, .37], 6: [.38, .28, .34]}
    for scene in p['scenes']:
        shots = [s for s in p['shots'] if s['scene'] == scene['id']]
        cursor = scene['start']
        for index, (shot, weight) in enumerate(zip(shots, weights[scene['id']])):
            end = scene['end'] if index == len(shots) - 1 else cursor + (scene['end'] - scene['start']) * weight
            a, b = round(cursor * 30) / 30, round(end * 30) / 30
            shot.update({'start': a, 'end': b, 'frames': round((b - a) * 30)})
            cursor = end
    body_end = p['body_end']
    p['shots'][-1].update({'start': body_end, 'end': p['duration_seconds'], 'frames': 120})
    Image.new('RGB', (1080, 1920), 'black').save(root / 'references/end_black_01.png')
    by_name = {s['name']: s for s in p['shots']}
    by_name['election_comic'].update({'end_image': 'references/election_1980_01.png', 'change_at': min(3.2, by_name['election_comic']['end'] - by_name['election_comic']['start'] - .8)})
    by_name['city_normal'].update({'end_image': 'images/shot_16_comic_city_01.png', 'change_at': max(1, by_name['city_normal']['end'] - by_name['city_normal']['start'] - 2)})
    p['power_cut'] = next(c['end'] for c in captions if c['scene'] == 5 and c['line'] == 1) + .04
    by_name['city_blackout'].update({'begin_image': 'images/shot_11_city_normal_01.png', 'end_image': 'images/shot_15_city_blackout_01.png', 'change_at': max(.5, p['power_cut'] - by_name['city_blackout']['start'])})
    by_name['comic_city'].update({'end_image': 'images/shot_15_city_blackout_01.png', 'transition': 'compare'})
    by_name['self_reference'].update({'end_image': 'images/shot_18_archive_reader_01.png', 'transition': 'compare'})
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP29 장면과 만화·현실 대응 시간 배치하는 단계 :: ', [(s['id'], s['start'], s['end']) for s in p['shots']], flush=True)

if stage == 'sound':
    sr = 48000
    duration = p['duration_seconds']
    count = round(duration * sr)
    t = np.arange(count, dtype=np.float32) / sr
    left = np.zeros(count, dtype=np.float32); right = np.zeros(count, dtype=np.float32)
    rng = np.random.default_rng(29095)
    for scene in p['scenes']:
        start, end = scene['start'], scene['end']
        a, b = round(start * sr), min(count, round(end * sr))
        local = t[a:b] - start
        envelope = np.minimum(1, local / .65) * np.minimum(1, (end - start - local) / .65)
        frequencies = [36.71, 55, 73.42, 77.78] if scene['id'] in [1, 3, 6] else [32.7, 49, 65.41, 92.5]
        for j, frequency in enumerate(frequencies):
            tone = .013 / (1 + j * .6) * np.sin(2 * np.pi * frequency * local + .15 * np.sin(local * 1.5)) * envelope
            left[a:b] += tone; right[a:b] += tone * .93
    print_segments = [(1, 5), (p['shots'][20]['start'], p['body_end'])]
    for start, end in print_segments:
        for tick in np.arange(start, end, .18):
            a, b = round(tick * sr), min(count, round((tick + .12) * sr))
            local = np.arange(b - a, dtype=np.float32) / sr
            effect = .018 * (np.sin(2 * np.pi * 105 * local) + .3 * np.sin(2 * np.pi * 370 * local)) * np.exp(-local * 28)
            left[a:b] += effect; right[a:b] += effect * .8
    for shot in p['shots']:
        if shot['scene'] in [1, 2, 3, 6] and shot['name'] not in ['thumbnail', 'ending']:
            start = shot['start'] + .12
            a, b = round(start * sr), min(count, round((start + .45) * sr))
            noise = rng.normal(0, .006, b - a).astype(np.float32) * np.sin(np.linspace(0, np.pi, b - a)) ** 2
            left[a:b] += noise; right[a:b] += noise * .65
    for start, end, gain in [(0, 5, .001), (p['scenes'][1]['start'], p['scenes'][1]['end'], .0014), (p['body_end'], duration, .0011)]:
        a, b = round(start * sr), min(count, round(end * sr))
        noise = rng.normal(0, gain, b - a).astype(np.float32)
        left[a:b] += noise; right[a:b] += noise * .85
    for tick in np.arange(p['scenes'][3]['start'], p['power_cut'], .85):
        a, b = round(tick * sr), min(count, round((tick + .07) * sr))
        local = np.arange(b - a, dtype=np.float32) / sr
        effect = .012 * np.sin(2 * np.pi * 1300 * local) * np.exp(-local * 85)
        left[a:b] += effect; right[a:b] += effect * .9
    for start, frequency, gain, length in [(p['scenes'][2]['start'] + .4, 1100, .018, .3), (p['power_cut'] - .12, 42, .055, .12), (p['body_end'] + .05, 32, .035, 2.6)]:
        a, b = round(start * sr), min(count, round((start + length) * sr))
        local = np.arange(b - a, dtype=np.float32) / sr
        effect = gain * np.sin(2 * np.pi * frequency * local) * np.exp(-local * 5 / length)
        left[a:b] += effect; right[a:b] += effect * .9
    for c in captions:
        a, b = max(0, round((c['start'] - .05) * sr)), min(count, round((c['end'] + .12) * sr))
        left[a:b] *= .48; right[a:b] *= .48
    a, b = round(p['power_cut'] * sr), round((p['power_cut'] + .62) * sr)
    left[a:b] = 0; right[a:b] = 0
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as file:
        narration = np.frombuffer(file.readframes(file.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    stereo = np.stack([left + narration, right + narration], axis=1)
    stereo *= np.minimum(1, (duration - t) / .35)[:, None]
    with wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
        output.setnchannels(2);output.setsampwidth(2);output.setframerate(sr);output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    print('EP29 인쇄기·시계·정전 음향 저장하는 단계 :: ', float(np.max(np.abs(stereo))), flush=True)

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
        if shot.get('begin_image'):
            image = root / shot['begin_image']
        zoom = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='1+0.012*on/" + str(max(1, frames - 1)) + "':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=" + str(frames) + ':s=1080x1920:fps=30,setsar=1'
        if shot['name'] in ['thumbnail', 'ending']:
            zoom = 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30'
        command = [ffmpeg, '-y', '-v', 'error', '-loop', '1', '-i', str(image)]
        if shot.get('end_image'):
            command += ['-loop', '1', '-i', str(root / shot['end_image'])]
            if shot.get('transition') == 'compare':
                graph = '[0:v]' + zoom + '[a];[1:v]' + zoom + "[b];[a][b]blend=all_expr='A*(0.5-0.5*cos(2*PI*T/4))+B*(0.5+0.5*cos(2*PI*T/4))',format=yuv420p[v]"
            else:
                graph = '[0:v]' + zoom + '[a];[1:v]' + zoom + '[b];[a][b]xfade=transition=fade:duration=0.5:offset=' + str(shot['change_at']) + ',format=yuv420p[v]'
            command += ['-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[v]']
        else:
            command += ['-vf', zoom]
        command += ['-frames:v', str(frames), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '4', '-movflags', '+faststart', str(clip)]
        print('SCP-18903 화면 인코딩하는 단계 :: ', shot['id'], shot['name'], frames, flush=True)
        subprocess.run(command, check=True)
    if missing:
        print('SCP-18903 이미지 생성 대기하는 단계 :: ', missing, flush=True)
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


    duration = p['duration_seconds']
    body_end = p['body_end']
    events.append((1.05, 4.95, 'Title', r'{\pos(490,700)\fs23}SCP FOUNDATION\NCLASSIFIED DOCUMENTARY\N\N{\fs38}EP.29 — SCP-095\N{\fs31}로니 레이 건의\N원자력 대탐험\N{\fs26}OBJECT CLASS: {\c&H009ED482&}SAFE\N{\c&H00FFFFFF&\fs25}미래는 이미 인쇄되어 있었다'))
    for scene in p['scenes']:
        events.append((scene['start'] + .12, scene['start'] + 2.6, 'Header', str(scene['id']).zfill(2) + ' | ' + scene['title']))
    events.append((5.2, body_end - .4, 'Credit', r'{\an7\pos(125,396)\fs19}원작 기반 · 창작 각색 · AI 재연'))
    for shot in p['shots']:
        if 1 <= shot['scene'] <= 6:
            events.append((shot['start'] + .12, min(body_end - .35, shot['end'] - .12), 'Fact', r'{\pos(490,1040)\fs24}' + shot['label']))
    s = p['shots'][3]
    events.append((s['start'] + .1, s['end'] - .1, 'Result', r'{\pos(490,550)\fs29}출판 연도: 1932년\N출판사: Future Funnies\N확보 수량: 3권'))
    s = p['shots'][8]
    events.append((s['start'] + .1, s['end'] - .1, 'Result', r'{\pos(490,650)\fs33}FUTURE FUNNIES\N\N{\fs27}출판사 등록 기록 없음\N출판 지역 존재 기록 없음\N\N{\fs24}Purple Lake, Ohio'))
    s = p['shots'][11]
    events.append((s['start'] + .1, s['end'] - .1, 'Result', r'{\pos(490,540)\fs27}복원된 페이지 — SCP-095\N\N{\fs31}2027년 12월 17일\N오후 8시 17분\N\N{\fs26}예측 사건 발생까지 72시간'))
    s = p['shots'][14]
    events.append((s['start'] + .1, s['end'] - .1, 'Title', r'{\pos(490,490)\fs31}2027년 12월 17일\N{\fs38}20:16'))
    s = p['shots'][15]
    events.append((s['start'] + .1, s['end'] - .1, 'Title', r'{\pos(490,490)\fs34}20:17\N{\fs27}계획된 일시 정전 실시'))
    s = p['shots'][17]
    events.append((s['start'] + .1, s['end'] - .1, 'Result', r'{\pos(490,570)\fs30\c&H006B77DE&}예측 사건 일치율: 100%\N\N{\fs27}재단 개입 이후\N예언 실현 확인'))
    s = p['shots'][19]
    events.append((s['start'] + .2, s['end'] - .1, 'Result', r'{\pos(490,540)\fs31}다음 이야기는 이미 인쇄되었다.'))
    s = p['shots'][20]
    events.append((max(s['start'] + 1, body_end - 7), body_end - .35, 'Result', r'{\pos(490,640)\fs31}THE NEW MENACE\NDEATH TO MANKIND\N\N{\fs28}새로운 위협\N인류에게 드리운 죽음의 그림자'))
    events.append((body_end, duration, 'Title', r'{\pos(490,620)\fs46}SCP-095'))
    events.append((body_end, duration, 'Title', r'{\pos(490,740)\fs25}THE ATOMIC ADVENTURES OF\NRONNIE RAY-GUN'))
    events.append((body_end, duration, 'Title', r'{\pos(490,840)\fs29}OBJECT CLASS: {\c&H009ED482&}SAFE'))
    events.append((body_end, duration, 'Title', r'{\pos(490,930)\fs29}기밀 기록 종료'))
    events.append((body_end, duration, 'Title', r'{\pos(490,1030)\fs26}SECURE. CONTAIN. PROTECT.'))
    events.append((body_end, duration, 'Title', r'{\pos(490,1110)\fs28}확보. 격리. 보호.'))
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


    duration = p['duration_seconds'];body_end = p['body_end']
    final = root / p['deliverables']['final']
    cap = min(2500, math.floor((50000000 * .96 * 8 / duration - 128000) / 1000))
    graph = '[0:v]fade=t=out:st=' + str(body_end - .3) + ':d=0.3,ass=.production/captions_01.ass[base];[2:v]scale=90:90[logo];[base][logo]overlay=x=445:y=425:enable=between(t\,1.05\,4.95)+gte(t\,' + str(body_end) + ')[out]'
    command = [ffmpeg, '-y', '-v', 'error', '-i', str(sequence), '-i', str(root / 'audio/mix_01.wav'), '-loop', '1', '-i', str(root / 'references/scp_logo_01.png'), '-filter_complex_threads', '1', '-filter_complex', graph, '-map', '[out]', '-map', '1:a:0', '-t', str(duration), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-level:v', '4.1', '-crf', '22', '-maxrate', str(cap) + 'k', '-bufsize', str(cap * 3) + 'k', '-pix_fmt', 'yuv420p', '-threads', '4', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(final)]
    print('EP29 최종 영상 인코딩하는 단계 :: ', final, duration, flush=True)
    subprocess.run(command, cwd=str(root), check=True)
    if final.stat().st_size > 50000000:
        raise RuntimeError('50MB 최대 용량 초과')
    p['encoding']['actual'] = {'file_bytes': final.stat().st_size, 'duration_seconds': duration, 'width': 1080, 'height': 1920, 'fps': 30, 'codec': 'H.264/AAC', 'mode': 'CRF22', 'increase_to_fill_size': False}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('EP29 완성 파일 저장하는 단계 :: ', final.stat().st_size, flush=True)

if stage == 'publish':
    final = root / p['deliverables']['final'];thumbnail = root / p['deliverables']['thumbnail']
    title = 'EP29 SCP-095 로니 레이 건의 원자력 대탐험'
    size = f'{final.stat().st_size / 1000000:.2f} MB'
    duration = p['duration_seconds'];length = str(int(duration // 60)) + '분 ' + str(round(duration % 60, 1)) + '초'
    style = "body{background:#101820;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif;margin:0}main{max-width:1050px;margin:auto;padding:28px}a{color:#baddde}video,.cover{display:block;width:min(100%,340px);height:auto;margin:22px auto}.box{background:#192b36;padding:20px;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px}figure{margin:0}figure img{width:100%}figcaption{font-size:13px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + title + '</h1><p>미래는 이미 인쇄되어 있었다</p><p>' + length + ' · 1080×1920 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" poster="' + thumbnail.name + '" src="' + final.name + '"></video><p><a href="' + final.name + '">완성 영상 MP4</a> · <a href="' + thumbnail.name + '" download>썸네일 PNG</a> · <a href="subtitles_01.srt">한국어 자막</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="' + thumbnail.name + '"><img class="cover" src="' + thumbnail.name + '"></a>'
    body += '<div class="box">시작 첫 1초에는 제공한 썸네일과 동일한 이미지를 표시하고 마지막 4초는 기존 SCP 로고·Safe 녹색 등급의 공통 엔딩으로 구성했습니다. 6개 본 장면은 각각 3·4·3·3·3·3컷입니다. 원문 해설과 기존 한국어 남성 음색을 유지했으며 문장 간 불필요한 공백을 정리해 음성 흐름에 맞춰 장면 시간을 배치했습니다.</div>'
    body += '<div class="box">실사풍 생성 이미지와 흑백 펄프 만화 이미지에 카메라 이동·상태 전환·자막·직접 합성한 음악과 효과음을 결합한 이미지 기반 편집입니다. 역사 보도 장면은 실제 기록 영상이 아닌 재구성이며, 도시 정전과 만화의 일치 및 마지막 연구원의 자기 참조는 같은 장면을 변환한 이미지로 대응시켰습니다.</div>'
    body += '<div class="box">원작 SCP-095의 저자는 Wildt입니다. 1932년 만화와 1980년대 사건은 원작 기반이며, 2027년 그레이포트·병원 정전·연구원의 자기 참조·미확인 인쇄 공장은 주인님 제공 대본의 창작 확장입니다. 실제 미래 예측이나 원작에 기록된 사건으로 소개하지 않습니다.</div><p><a href="../images/gallery_01.html">장면 이미지</a> · <a href="../image_prompts_01.json">내장 image_gen 프롬프트</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">나레이션 대본</a> · <a href="upload_text_01.txt">출처·업로드 문구</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots']:
        if 1 <= shot['scene'] <= 6:
            filename = Path(shot['image']).name
            cards.append('<figure><a href="' + filename + '"><img src="' + filename + '" loading="lazy"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>EP29 장면 이미지</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n영상: ' + final.name + '\n썸네일: ' + thumbnail.name + '\n길이: ' + length + '\n용량: ' + size + '\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
    credits = title + '\n\n원작: SCP-095 / Wildt\nhttps://scp-wiki.wikidot.com/scp-095\nSCP Foundation: https://scp-wiki.wikidot.com/\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n제공 대본·2027년 사건 및 결말의 창작 확장: 주인님\n원작 기반 비공식 창작 각색입니다.\nSCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0\n이미지·썸네일: 내장 image_gen, 기존 로고 원본 합성\n역사 보도 장면은 실제 촬영물이 아닌 재구성입니다.\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +13% / -16Hz\n음악·효과음: 직접 합성\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    (root / 'exports/upload_text_01.txt').write_text(title + '\n미래는 이미 인쇄되어 있었다.\n\n1932년의 만화책. 그리고 그 안에 기록된 미래.\n이 영상은 원작 SCP-095를 바탕으로 2027년 사건을 창작 확장한 비공식 각색입니다.\n\n' + credits + '\n#SCP #SCP095 #로니레이건 #원자력대탐험 #기밀다큐멘터리 #Shorts #Reels\n', encoding='utf-8')
    print('EP29 안내·썸네일 연결 저장하는 단계 :: ', root / 'exports/00_LATEST.html', size, flush=True)
