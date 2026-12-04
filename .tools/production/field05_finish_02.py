import html
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6824'
p = json.loads((root / 'project_02.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
ff = str(root / '.production/tools/ffmpeg-win-x86_64-v7.1.exe')
W, H = 3840, 2160
captions = json.loads((root / '.production/captions_02.json').read_text(encoding='utf-8'))

if stage == 'prepare':
    old = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    photos = [s for s in old['shots'] if s['type'] == 'photo']
    cmap = {(c['scene'], c['line']): c for c in captions}
    shots = []
    for scene in p['scenes']:
        sid = scene['id']
        start = 0 if sid == 1 else scene['start']
        end = p['scenes'][sid]['start'] if sid < 13 else p['duration_seconds']
        local = []
        for photo in [s for s in photos if s['scene'] == sid]:
            anchor = photo['line']
            if photo['name'] == 'next_phase_terminal':
                anchor = 6.8
            if photo['name'] == 'observer_red_eyes':
                anchor = 8.7
            if photo['name'] == 'covered_body_tracks':
                anchor = 2.75
            c = cmap[(sid, int(anchor))]
            cue = c['start'] + (anchor % 1) * (c['end'] - c['start'])
            local.append({'scene': sid, 'name': photo['name'], 'type': 'photo', 'image': photo['image'], 'cue': cue, 'source_image_tool': 'built-in image_gen / original EP05'})
        local.sort(key=lambda x: x['cue'])
        boundaries = [start] + [x['cue'] for x in local[1:]] + [end]
        minimum = 1.9 if sid in [7, 8, 9] else 2.1
        for i in range(1, len(boundaries) - 1):
            boundaries[i] = max(boundaries[i], boundaries[i - 1] + minimum)
        for i in range(len(boundaries) - 2, 0, -1):
            boundaries[i] = min(boundaries[i], boundaries[i + 1] - minimum)
        maximum = 4.1 if sid in [7, 8, 9] else 6.8
        for i, photo in enumerate(local):
            a, b = round(boundaries[i] * 30), round(boundaries[i + 1] * 30)
            count = max(1, math.ceil((b - a) / 30 / maximum))
            for part in range(count):
                first = a + round((b - a) * part / count)
                last = a + round((b - a) * (part + 1) / count)
                item = dict(photo)
                item.update({'id': len(shots), 'start': first / 30, 'end': last / 30, 'frames': last - first, 'crop_scale': 1 if part % 2 == 0 else 1.10, 'source_name': photo['name']})
                if part:
                    item['name'] += '_detail_' + str(part)
                shots.append(item)
    for a, b in zip(shots, shots[1:]):
        if abs(a['end'] - b['start']) > .001:
            raise RuntimeError('장면 사이 공백: ' + a['name'])
    if sum(s['frames'] for s in shots) != round(p['duration_seconds'] * 30):
        raise RuntimeError('장면 프레임 수 오류')
    p['shots'] = shots
    frames = root / '.production/frames_02'
    frames.mkdir(exist_ok=True)
    concat = ['ffconcat version 1.0']
    review = Image.new('RGB', (1600, math.ceil(len(shots) / 5) * 202), '#101820')
    draw = ImageDraw.Draw(review)
    font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 14)
    for shot in shots:
        source = root / shot['image']
        im = ImageOps.fit(Image.open(source).convert('RGB'), (2560, 1440), method=Image.Resampling.LANCZOS)
        if shot['crop_scale'] > 1:
            margin_x = round(2560 * (1 - 1 / shot['crop_scale']) / 2)
            margin_y = round(1440 * (1 - 1 / shot['crop_scale']) / 2)
            im = im.crop((margin_x, margin_y, 2560 - margin_x, 1440 - margin_y)).resize((2560, 1440), Image.Resampling.LANCZOS)
        target = frames / f"{shot['id']:03d}.jpg"
        im.save(target, quality=96, subsampling=0)
        concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30', 'duration %.9f' % (shot['frames'] / 30)])
        x, y = (shot['id'] % 5) * 320, (shot['id'] // 5) * 202
        review.paste(im.resize((320, 180), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + 3, y + 182), f"{shot['start']:.1f}s / {shot['name'][:28]}", font=font, fill='white')
    review.save(root / '.production/contact_revision_02.jpg', quality=90)
    concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30'])
    (root / '.production/images_02.ffconcat').write_text('\n'.join(concat) + '\n', encoding='utf-8')
    events = []
    caption_font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 84)
    for c in captions:
        rows, row = [], ''
        for word in c['text'].split():
            candidate = (row + ' ' + word).strip()
            if row and caption_font.getlength(candidate) > 3000:
                rows.append(row)
                row = word
            else:
                row = candidate
        if row:
            rows.append(row)
        groups = [rows[i:i + 2] for i in range(0, len(rows), 2)]
        weights = [len(''.join(g)) for g in groups]
        cursor = c['start']
        for group, weight in zip(groups, weights):
            stop = cursor + (c['end'] - c['start']) * weight / sum(weights)
            events.append((cursor, stop, 'Spoken' if c['speaker'] != 'NARRATOR' else 'Caption', r'{\pos(1920,1940)}' + r'\N'.join(group)))
            cursor = stop
    events.append((.3, 4.8, 'Brand', r'{\pos(220,160)\fad(180,280)}SCP: FIELD FILES  ·  EP.05\NSCP-6824  |  늑대인간'))
    fact_cues = [((2, 4), 'NORA ELLIS'), ((5, 3), '10번 염색체 · 선천성 우성 형질'), ((5, 8), 'SCP-6824'), ((9, 15), 'SCP FOUNDATION'), ((10, 11), 'MTF OMEGA-4'), ((11, 6), 'OBJECT CLASS : THAUMIEL'), ((11, 12), 'O5-2')]
    for key, text in fact_cues:
        c = cmap[key]
        events.append((c['start'], min(c['start'] + 3.5, c['end'] + .6), 'Fact', r'{\pos(230,260)\fad(120,180)}' + text))
    events.append((p['body_end'] + .3, p['duration_seconds'] - .15, 'Brand', r'{\pos(230,170)\fad(200,250)}SCP: FIELD FILES  ·  EP.05\N기밀 기록 종료'))
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,84,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
Style: Spoken,Malgun Gothic,90,&H00DAF2FF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
Style: Fact,Malgun Gothic,58,&H00DAD6BB,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,7,220,220,180,1
Style: Brand,Malgun Gothic,62,&H00FFFFFF,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,7,220,220,180,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    srt = []
    for start, end, style, text in sorted(events):
        stamps, longstamps = [], []
        for seconds in [start, end]:
            value = round(seconds * 100)
            hh, value = divmod(value, 360000)
            mm, value = divmod(value, 6000)
            ss, cs = divmod(value, 100)
            stamps.append(f'{hh}:{mm:02d}:{ss:02d}.{cs:02d}')
            value = round(seconds * 1000)
            hh, value = divmod(value, 3600000)
            mm, value = divmod(value, 60000)
            ss, ms = divmod(value, 1000)
            longstamps.append(f'{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}')
        ass += 'Dialogue: 1,' + ','.join(stamps) + ',' + style + ',,0,0,0,,' + text + '\n'
        if style in ['Caption', 'Spoken']:
            clean = re.sub(r'\{[^}]*\}', '', text).replace(r'\N', '\n')
            srt.append(str(len(srt) + 1) + '\n' + ' --> '.join(longstamps) + '\n' + clean + '\n')
    (root / '.production/captions_02.ass').write_text(ass, encoding='utf-8')
    (root / 'exports/subtitles_02.srt').write_text('\n'.join(srt), encoding='utf-8')
    shutil.copy2(root / 'exports/thumbnail_field_ep05_scp6824_01.png', root / p['deliverables']['thumbnail'])
    (root / 'project_02.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 5화 실사 장면과 자막 준비하는 단계 :: ', len(shots), p['duration_seconds'], flush=True)

if stage in ['preview', 'render']:
    output = root / ('.production/preview_revision_02.mp4' if stage == 'preview' else p['deliverables']['final'])
    duration = 12 if stage == 'preview' else p['duration_seconds']
    filters = "fps=30,scale=3880:2182:flags=lanczos,crop=3840:2160:x='20+12*sin(t/9)':y='11+7*sin(t/11)',setsar=1,ass=.production/captions_02.ass"
    common = [ff, '-y', '-v', 'warning', '-threads', '4', '-filter_threads', '4', '-f', 'concat', '-safe', '0', '-i', str(root / '.production/images_02.ffconcat'), '-i', str(root / 'audio/mix_02.wav'), '-vf', filters, '-t', str(duration), '-r', '30', '-fps_mode', 'cfr']
    tail = ['-pix_fmt', 'yuv420p', '-g', '150', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-progress', str(root / ('.production/preview_progress_02.txt' if stage == 'preview' else '.production/render_progress_02.txt')), '-stats_period', '3', str(output)]
    encoder = p.get('render_encoder', 'h264_nvenc')
    options = ['-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '20', '-b:v', '0', '-profile:v', 'high', '-level:v', '5.1', '-rc-lookahead', '0'] if encoder == 'h264_nvenc' else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-profile:v', 'high', '-level:v', '5.1', '-threads', '8']
    print('FIELD FILES 5화 수정본 인코딩하는 단계 :: ', stage, duration, encoder, flush=True)
    result = subprocess.run(common + options + tail, cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode and encoder == 'h264_nvenc':
        print('FIELD FILES 5화 소프트웨어 인코딩으로 전환하는 단계 :: ', result.stderr[-1400:], flush=True)
        encoder = 'libx264'
        options = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-profile:v', 'high', '-level:v', '5.1', '-threads', '8']
        result = subprocess.run(common + options + tail, cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (root / ('.production/preview_encode_02.log' if stage == 'preview' else '.production/render_encode_02.log')).write_text(result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(result.stderr[-5000:])
    p['render_encoder'] = encoder
    p['encoding']['encoder'] = encoder
    p['encoding']['quality'] = 'CQ20 / p4' if encoder == 'h264_nvenc' else 'CRF20 / veryfast'
    if stage == 'render':
        p['encoding']['actual_bytes'] = output.stat().st_size
    (root / 'project_02.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 5화 수정본 저장하는 단계 :: ', stage, output.stat().st_size, flush=True)

if stage == 'verify':
    video = root / p['deliverables']['final']
    metadata = subprocess.run([ff, '-hide_banner', '-i', str(video), '-t', '0', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if metadata.returncode:
        raise RuntimeError(metadata.stderr)
    video_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Video:' in x)
    audio_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Audio:' in x)
    measured = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', metadata.stderr)
    duration = int(measured[1]) * 3600 + int(measured[2]) * 60 + float(measured[3])
    if abs(duration - p['duration_seconds']) > .1 or duration <= 600 or '3840x2160' not in video_line or '30 fps' not in video_line or 'h264' not in video_line or 'aac' not in audio_line:
        raise RuntimeError('영상 규격 오류: ' + metadata.stderr)
    if any(s['type'] != 'photo' for s in p['shots']) or any(re.search(r'\d+세', c['text']) for c in captions):
        raise RuntimeError('제거 대상 화면 또는 나이 소개 확인 필요')
    gap = max(b['start'] - a['end'] for a, b in zip(captions, captions[1:]))
    if gap >= 2:
        raise RuntimeError('나레이션 사이 긴 공백')
    with wave.open(str(root / 'audio/narration_02.wav'), 'rb') as spoken:
        samples = np.frombuffer(spoken.readframes(spoken.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    block = 4800
    rms = np.array([np.sqrt(np.mean(samples[i:i + block] ** 2)) for i in range(0, round(p['body_end'] * 48000), block)])
    quiet_runs = []
    run = 0
    for quiet in rms < .002:
        run = run + 1 if quiet else 0
        quiet_runs.append(run)
    max_quiet = max(quiet_runs) * .1
    if max_quiet >= 2:
        raise RuntimeError('실제 음성 내 긴 무음 확인 필요: ' + str(max_quiet))
    decode = subprocess.run([ff, '-nostdin', '-v', 'error', '-xerror', '-threads', '4', '-filter_threads', '4', '-i', str(video), '-vf', 'blackdetect=d=0.15:pix_th=0.06:pic_th=0.98,metadata=mode=print:file=.production/blackdetect_02.txt', '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-', '-progress', str(root / '.production/verification_progress_02.txt'), '-stats_period', '3'], cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (root / '.production/decode_error_02.log').write_text(decode.stderr, encoding='utf-8')
    if decode.returncode:
        raise RuntimeError(decode.stderr)
    progress = (root / '.production/verification_progress_02.txt').read_text(encoding='utf-8')
    decoded_frames = int(re.findall(r'(?m)^frame=(\d+)', progress)[-1])
    if decoded_frames != round(duration * 30):
        raise RuntimeError('프레임 수 오류: ' + str(decoded_frames))
    review = Image.new('RGB', (1920, 2160), '#101820')
    targets = ['moon_montana', 'nora_turns', 'joint_chromosome_display', 'transform_06_muzzle', 'ethan_pulls_clear', 'nora_hits_emergency', 'collar_scp_reveal', 'observer_red_eyes']
    for index, name in enumerate(targets):
        shot = next(s for s in p['shots'] if s['source_name'] == name)
        stamp = (shot['start'] + shot['end']) / 2
        if name == 'nora_hits_emergency':
            c = next(c for c in captions if c['speaker'] == 'NORA ELLIS')
            stamp = (c['start'] + c['end']) / 2
        frame = root / f'.production/review_02_{index:02d}.jpg'
        subprocess.run([ff, '-y', '-v', 'error', '-ss', str(stamp), '-i', str(video), '-frames:v', '1', '-vf', 'scale=960:540', '-q:v', '2', str(frame)], check=True)
        review.paste(Image.open(frame), ((index % 2) * 960, (index // 2) * 540))
    review.save(root / '.production/final_review_02.jpg', quality=94)
    black_metadata = (root / '.production/blackdetect_02.txt').read_text(encoding='utf-8')
    black_starts = [float(x) for x in re.findall(r'lavfi.black_start=([0-9.]+)', black_metadata)]
    if black_starts:
        raise RuntimeError('검정 화면 검출 구간 확인 필요: ' + str(black_starts))
    record = {'revision': '02', 'duration_seconds': duration, 'shots': len(p['shots']), 'photo_only': True, 'fullscreen_text_cards': 0, 'detected_black_segments': len(black_starts), 'age_introductions': 0, 'voice': p['voice'], 'direct_dialogue_lines': sum(c['speaker'] != 'NARRATOR' for c in captions), 'maximum_narration_spacing_seconds': gap, 'maximum_measured_quiet_seconds': max_quiet, 'full_decode_exit_code': decode.returncode, 'decoded_frames': decoded_frames, 'video_stream': video_line, 'audio_stream': audio_line, 'source_script_preserved': (root / 'source_script_01.txt').exists(), 'revision_changes': p['revision_changes'], 'previous_export_preserved': (root / 'exports/scp_field_files_ep05_scp6824_01.mp4').exists(), 'video_bytes': video.stat().st_size}
    (root / '.production/production_record_02.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 5화 수정본 전체 오류 확인하는 단계 :: ', record, flush=True)

if stage == 'publish':
    record = json.loads((root / '.production/production_record_02.json').read_text(encoding='utf-8'))
    if record['full_decode_exit_code'] != 0:
        raise RuntimeError('영상 오류 확인 필요')
    video = root / p['deliverables']['final']
    thumb = root / p['deliverables']['thumbnail']
    portrait = root / p['deliverables']['vertical_thumbnail']
    if not video.exists() or Image.open(thumb).size != (3840, 2160) or Image.open(portrait).size != (1080, 1920):
        raise RuntimeError('영상 또는 필수 썸네일 확인 필요')
    seconds = round(p['duration_seconds'])
    runtime = f'{seconds // 60}분 {seconds % 60:02d}초'
    title = p['title'] + ' — ' + p['subtitle'] + ' · 수정본 02'
    size = f'{video.stat().st_size / 1000000:.2f} MB'
    style = "body{margin:0;background:#0d161b;color:#ecf0ef;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1240px;margin:auto;padding:28px}a{color:#c9b5e2}video,.cover{width:100%;height:auto}.box{background:#18232f;padding:20px;margin:24px 0}.portrait{max-width:360px;width:100%}"
    body = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(title) + '</title><style>' + style + '</style></head><body><main><h1>' + html.escape(title) + '</h1><p>' + html.escape(p['tagline']) + '</p><p>' + runtime + ' · 3840×2160 · 16:9 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" poster="' + thumb.name + '" src="' + video.name + '"></video><p><a href="' + video.name + '" download>수정 영상 MP4</a> · <a href="' + thumb.name + '" download>4K 썸네일 PNG</a> · <a href="' + portrait.name + '" download>세로 썸네일 PNG</a> · <a href="subtitles_02.srt" download>한국어 자막 SRT</a> · <a href="upload_text_02.txt">업로드 정보</a> · <a href="audio_mix_02.mp3">전체 음향</a> · <a href="narration_02.mp3">나레이션</a></p><div class="box">검정 설명 화면과 파트 구분 화면을 모두 제거했습니다. 실사 장면으로 이야기를 연결하고, 불필요한 나이 소개와 반복 해설을 정리했습니다. 지원 부대 교체와 후반 복선을 보강했으며 노라의 직접 대사 한 줄을 추가했습니다. 기존 남성 음색을 유지하고 +17% 속도로 편집했습니다.</div><a href="' + thumb.name + '"><img class="cover" src="' + thumb.name + '" alt="5화 가로 썸네일"></a><p><a href="' + portrait.name + '"><img class="portrait" src="' + portrait.name + '" alt="5화 세로 썸네일"></a></p><p><a href="../narration_script_02.txt">수정 나레이션 대본</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../credits_02.txt">출처 및 라이선스</a></p></main></body></html>'
    body = body.replace('</main>', '<p>세로 썸네일: 내장 image_gen · <a href="../prompts/thumbnail_prompt_02.json">최종 프롬프트와 제작 기록</a></p></main>')
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n' + runtime + ' · ' + size + '\n' + video.name + '\n', encoding='utf-8')
    credits = (root / 'credits_01.txt').read_text(encoding='utf-8').replace('/ +13% /', '/ +17% /').replace('기존 고정 엔딩: common_01 / ending_sound_01.wav', '마무리 음향: common_01 / ending_sound_01.wav 일부 사용')
    credits += '\n수정본 02: 주인님 요청에 따른 대본 보강·재편집\n노라 직접 대사: Microsoft Edge TTS / ko-KR-SunHiNeural / +15% / -2Hz\n기존 내장 image_gen 실사 이미지 재사용\n'
    (root / 'credits_02.txt').write_text(credits, encoding='utf-8')
    upload = (root / 'exports/upload_text_01.txt').read_text(encoding='utf-8').split('\n챕터\n', 1)[0]
    chapters = []
    for s in p['scenes']:
        stamp = 0 if s['id'] == 1 else round(s['start'])
        chapters.append(f'{stamp // 60:02d}:{stamp % 60:02d} ' + s['title'])
    (root / 'exports/upload_text_02.txt').write_text(upload + '\n\n챕터\n' + '\n'.join(chapters) + '\n\n추가 제작 출처\n' + credits, encoding='utf-8')
    print('FIELD FILES 5화 수정본 보기 페이지 갱신하는 단계 :: ', runtime, video, flush=True)
