import hashlib
import html
import json
import math
import re
import struct
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_7589_vs_6824'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
W, H = 3840, 2160
fonts = {size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size) for size in [48, 56, 62, 64, 72, 80, 84, 96, 110, 128, 168, 192]}
captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))

if stage in ['prepare_available', 'prepare']:
    approved = {x['name'] for x in json.loads((root / '.production/image_reviews_01.json').read_text(encoding='utf-8'))['images'] if x.get('approved')}
    card = Image.new('RGBA', (W, H), 'black')
    mark = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (280, 280), method=Image.Resampling.LANCZOS)
    card.alpha_composite(mark, (1920 - mark.width // 2, 300))
    d = ImageDraw.Draw(card)
    for text, y, size in [('SCP-7589 × SCP-6824', 740, 128), ('BLOOD WAR', 950, 96), ('OBJECT CLASS : KETER / THAUMIEL', 1170, 72), ('기밀 기록 종료', 1380, 64), ('SECURE. CONTAIN. PROTECT.', 1570, 64), ('확보. 격리. 보호.', 1720, 64)]:
        if text.startswith('OBJECT CLASS'):
            x = 1920 - fonts[size].getlength(text) / 2
            for part, color in [('OBJECT CLASS : ', 'white'), ('KETER', '#e65c61'), (' / ', 'white'), ('THAUMIEL', '#b39ae8')]:
                d.text((x, y), part, font=fonts[size], fill=color, anchor='lm')
                x += fonts[size].getlength(part)
        else:
            d.text((1920, y), text, font=fonts[size], fill='white', anchor='mm')
    card.convert('RGB').save(root / 'references/ending_card_01.png')
    events = []
    for c in captions:
        rows, row = [], ''
        for word in c['text'].split():
            candidate = (row + ' ' + word).strip()
            if row and fonts[84].getlength(candidate) > 3000:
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
            events.append((cursor, stop, 'Caption', r'{\pos(1920,2030)}' + r'\N'.join(group)))
            cursor = stop
    events.append((.3, 5.5, 'Brand', r'{\pos(220,160)\fad(180,280)}SCP: FIELD FILES · EP.07\NSCP-7589 VS SCP-6824 | 피의 전쟁 : 인간의 반격'))
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,84,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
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
        if style == 'Caption':
            clean = re.sub(r'\{[^}]*\}', '', text).replace(r'\N', '\n')
            srt.append(str(len(srt) + 1) + '\n' + ' --> '.join(longstamps) + '\n' + clean + '\n')
    (root / '.production/captions_01.ass').write_text(ass, encoding='utf-8')
    (root / 'exports/subtitles_01.srt').write_text('\n'.join(srt), encoding='utf-8')
    frames = root / '.production/frames'
    frames.mkdir(exist_ok=True)
    concat = ['ffconcat version 1.0']
    records = []
    for shot in p['shots']:
        source = root / shot['image']
        if not source.exists():
            if stage == 'prepare_available':
                continue
            raise RuntimeError('장면 이미지 누락: ' + str(source))
        if shot['type'] == 'photo' and shot['name'] not in approved:
            raise RuntimeError('개별 이미지 검수 누락: ' + shot['name'])
        im = Image.open(source).convert('RGB')
        if abs(im.width / im.height - W / H) > .004:
            raise RuntimeError('원본 가로세로 비율 확인 필요: ' + shot['name'])
        size = (min(W, round(im.width * min(W / im.width, H / im.height))), min(H, round(im.height * min(W / im.width, H / im.height))))
        if W - size[0] > 8 or H - size[1] > 8:
            raise RuntimeError('영상 여백 확인 필요: ' + shot['name'])
        target = frames / f"{shot['id']:03d}.jpg"
        canvas = Image.new('RGB', (W, H), 'black')
        offset = ((W - size[0]) // 2, (H - size[1]) // 2)
        canvas.paste(im.resize(size, Image.Resampling.LANCZOS), offset)
        canvas.save(target, quality=96, subsampling=0)
        records.append({'name': shot['name'], 'source': shot['image'], 'source_size': list(im.size), 'scaled_size': list(size), 'offset': list(offset), 'source_crop': False, 'body_outpainting': False, 'camera': 'locked_full_frame', 'rounding_border_only': True})
        concat.extend(["file 'frames/" + target.name + "'", 'duration %.9f' % (shot['frames'] / 30)])
    if records:
        concat.append("file 'frames/" + target.name + "'")
    suffix = '' if stage == 'prepare' else '_available'
    (root / ('.production/images' + suffix + '_01.ffconcat')).write_text('\n'.join(concat) + '\n', encoding='utf-8')
    (root / '.production/framing_record_01.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 7화 원본 구도와 자막 준비하는 단계 :: ', len(records), flush=True)

if stage == 'thumbnail':
    background = root / 'references/thumbnail_background_01.png'
    approved = {x['name'] for x in json.loads((root / '.production/image_reviews_01.json').read_text(encoding='utf-8'))['images'] if x.get('approved')}
    if 'thumbnail_background' not in approved:
        raise RuntimeError('썸네일 배경 검수 필요')
    im = Image.open(background).convert('RGB')
    factor = min(W / im.width, H / im.height)
    size = (round(im.width * factor), round(im.height * factor))
    if W - size[0] > 8 or H - size[1] > 8:
        raise RuntimeError('썸네일 비율 확인 필요')
    canvas = Image.new('RGBA', (W, H), 'black')
    canvas.alpha_composite(im.resize(size, Image.Resampling.LANCZOS).convert('RGBA'), ((W - size[0]) // 2, (H - size[1]) // 2))
    shade = np.zeros((H, 1, 4), dtype=np.uint8)
    shade[:, 0, 3] = np.clip((np.arange(H) - 1120) / 850 * 225, 0, 225).astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(shade).resize((W, H)))
    d = ImageDraw.Draw(canvas)
    for text, y, size, color in [('SCP: FIELD FILES · EP.07', 1450, 80, 'white'), ('뱀파이어 VS 늑대인간', 1695, 168, '#f5ece6'), ('피의 전쟁 : 인간의 반격', 1930, 96, '#e5b99e')]:
        d.text((1920, y), text, font=fonts[size], fill=color, stroke_width=5, stroke_fill='#090c13', anchor='mm')
    mark = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (170, 170), method=Image.Resampling.LANCZOS)
    canvas.alpha_composite(mark, (120, 100))
    canvas.convert('RGB').save(root / p['deliverables']['thumbnail'])
    print('FIELD FILES 7화 썸네일 저장하는 단계 :: ', p['deliverables']['thumbnail'], flush=True)

if stage == 'render':
    output = root / p['deliverables']['final']
    if output.exists():
        raise RuntimeError('기존 완성본 덮어쓰기 금지: ' + str(output))
    common = [ff, '-nostdin', '-y', '-hide_banner', '-threads', '4', '-filter_threads', '4', '-f', 'concat', '-safe', '0', '-i', str(root / '.production/images_01.ffconcat'), '-i', str(root / 'audio/mix_01.wav'), '-t', '840', '-vf', "format=yuv420p,fps=30,setsar=1,ass=.production/captions_01.ass,noise=alls=1:allf=t+u:enable='gte(t,825)'", '-map', '0:v:0', '-map', '1:a:0']
    tail = ['-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-g', '150', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-progress', str(root / '.production/render_progress_01.txt'), '-stats_period', '3', str(output)]
    encoder = 'h264_nvenc'
    options = ['-c:v', encoder, '-preset', 'p1', '-tune', 'hq', '-rc', 'vbr', '-cq', '19', '-b:v', '0', '-profile:v', 'high', '-level:v', '5.1', '-rc-lookahead', '0']
    print('FIELD FILES 7화 영상 인코딩하는 단계 :: ', output, flush=True)
    with (root / '.production/render_01.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(common + options + tail, cwd=root, stdout=log, stderr=log)
    if result.returncode:
        encoder = 'libx264'
        options = ['-c:v', encoder, '-preset', 'veryfast', '-crf', '19', '-profile:v', 'high', '-level:v', '5.1', '-threads', '8']
        with (root / '.production/render_fallback_01.log').open('w', encoding='utf-8') as log:
            result = subprocess.run(common + options + tail, cwd=root, stdout=log, stderr=log)
    if result.returncode:
        raise RuntimeError('영상 인코딩 오류: 렌더 로그 확인 필요')
    p['encoding'] = {'encoder': encoder, 'quality': 'CQ19 / p1' if encoder == 'h264_nvenc' else 'CRF19 / veryfast', 'codec': 'H.264/AAC', 'source_crop': False, 'camera': 'locked_full_frame'}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 7화 영상 인코딩 마치는 단계 :: ', output.stat().st_size, flush=True)

if stage == 'preview':
    output = root / '.production/layout_preview_01.mp4'
    with (root / '.production/layout_preview_01.log').open('w', encoding='utf-8') as log:
        result = subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-threads', '4', '-filter_threads', '4', '-f', 'concat', '-safe', '0', '-i', str(root / '.production/images_available_01.ffconcat'), '-i', str(root / 'audio/mix_01.wav'), '-t', '20', '-vf', 'fps=30,setsar=1,ass=.production/captions_01.ass,scale=1920:1080', '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'h264_nvenc', '-preset', 'p4', '-cq', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', str(output)], cwd=root, stdout=log, stderr=log)
    if result.returncode:
        raise RuntimeError('자막 구도 미리보기 인코딩 오류')
    for index, stamp in enumerate([3, 10]):
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-ss', str(stamp), '-i', str(output), '-frames:v', '1', str(root / f'.production/layout_review_{index:02d}_01.png')], check=True)
    print('FIELD FILES 7화 자막 구도 확인하는 단계 :: ', output, flush=True)

if stage == 'verify':
    video = root / p['deliverables']['final']
    metadata = subprocess.run([ff, '-hide_banner', '-i', str(video), '-t', '0', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if metadata.returncode:
        raise RuntimeError(metadata.stderr)
    video_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Video:' in x)
    audio_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Audio:' in x)
    measured = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', metadata.stderr)
    duration = int(measured[1]) * 3600 + int(measured[2]) * 60 + float(measured[3])
    if abs(duration - 840) > .05 or '3840x2160' not in video_line or '30 fps' not in video_line or 'h264' not in video_line or 'aac' not in audio_line:
        raise RuntimeError('영상 규격 오류: ' + metadata.stderr)
    tracks = {}
    stack = [(0, video.stat().st_size, None)]
    with video.open('rb') as stream:
        while stack:
            pos, limit, track = stack.pop()
            while pos + 8 <= limit:
                stream.seek(pos)
                size, kind = struct.unpack('>I4s', stream.read(8))
                header = 8
                if size == 1:
                    size = struct.unpack('>Q', stream.read(8))[0]
                    header = 16
                if size == 0:
                    size = limit - pos
                if size < header or pos + size > limit:
                    raise RuntimeError('MP4 구조 오류')
                current = track
                if kind == b'trak':
                    current = pos
                    tracks[current] = {}
                if kind in [b'moov', b'trak', b'mdia', b'minf', b'stbl']:
                    stack.append((pos + header, pos + size, current))
                elif kind == b'hdlr' and current is not None:
                    stream.seek(pos + header + 8)
                    tracks[current]['handler'] = stream.read(4).decode('ascii')
                elif kind == b'stsz' and current is not None:
                    stream.seek(pos + header + 8)
                    tracks[current]['samples'] = struct.unpack('>I', stream.read(4))[0]
                pos += size
    actual_frames = next(x['samples'] for x in tracks.values() if x.get('handler') == 'vide')
    if actual_frames != 25200:
        raise RuntimeError('완성 MP4 프레임 수 오류: ' + str(actual_frames))
    source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
    parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
    originals = []
    for i in range(1, len(parts), 3):
        if int(parts[i]) > 12:
            continue
        narration = parts[i + 2].split('[나레이션]', 1)[1].split('[음향]', 1)[0].strip()
        originals.extend(' '.join(t.split()) for t in re.split(r'\n\s*\n', narration) if t.strip())
    if originals != [c['text'] for c in captions] or any(c['speaker'] != 'NARRATOR' for c in captions):
        raise RuntimeError('제공 나레이션 순서 또는 내용 확인 필요')
    if hashlib.sha256((root / 'source_script_01.txt').read_bytes()).hexdigest() != p['source_sha256']:
        raise RuntimeError('원문 파일 변경')
    photos = [s for s in p['shots'] if s['type'] == 'photo']
    hashes = [hashlib.sha256((root / s['image']).read_bytes()).hexdigest() for s in photos]
    if len(set(hashes)) != len(photos) or len(photos) != p['cut_policy']['story_cuts']:
        raise RuntimeError('장면 누락 또는 이미지 반복 사용 확인 필요')
    approved = {x['name'] for x in json.loads((root / '.production/image_reviews_01.json').read_text(encoding='utf-8'))['images'] if x.get('approved')}
    if any(s['name'] not in approved for s in photos):
        raise RuntimeError('원본 개별 검수 기록 누락')
    if [s['name'] for s in p['shots'] if s['type'] != 'photo'] != ['ending'] or p['shots'][-1]['frames'] != 450:
        raise RuntimeError('고정 엔딩 확인 필요')
    if sum(s['frames'] for s in p['shots']) != 25200:
        raise RuntimeError('프레임 합계 오류')
    for a, b in zip(p['shots'], p['shots'][1:]):
        if abs(a['end'] - b['start']) > .001:
            raise RuntimeError('장면 사이 공백')
    gap = max(b['start'] - a['end'] for a, b in zip(captions, captions[1:]))
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as spoken:
        samples = np.frombuffer(spoken.readframes(spoken.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    run = longest = 0
    for i in range(0, 825 * 48000, 4800):
        quiet = float(np.sqrt(np.mean(samples[i:i + 4800] ** 2))) < .002
        run = run + 1 if quiet else 0
        longest = max(longest, run)
    if gap >= 2 or longest * .1 >= 2:
        raise RuntimeError('긴 나레이션 공백 확인 필요')
    review_dir = root / '.production/encoded_frames'
    review_dir.mkdir(exist_ok=True)
    targets, cursor = [], 0
    for s in p['shots']:
        for phase, offset in [('start', 6), ('middle', s['frames'] // 2), ('end', s['frames'] - 7)]:
            targets.append({'name': s['name'], 'shot_id': s['id'], 'phase': phase, 'frame': cursor + offset})
        cursor += s['frames']
    select = '+'.join('eq(n,%d)' % t['frame'] for t in targets)
    filters = "blackdetect=d=0.15:pix_th=0.06:pic_th=0.98,metadata=mode=print:file=.production/blackdetect_01.txt,select='" + select + "',scale=960:540"
    with (root / '.production/decode_error_01.log').open('w', encoding='utf-8') as log:
        result = subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-xerror', '-threads', '4', '-filter_threads', '4', '-i', str(video), '-filter_complex', '[0:v]' + filters + '[review]', '-map', '[review]', '-fps_mode', 'vfr', '-q:v', '2', str(review_dir / '%04d.jpg'), '-map', '0:a:0', '-f', 'null', '-', '-progress', str(root / '.production/verification_progress_01.txt'), '-stats_period', '3'], cwd=root, stdout=log, stderr=log)
    if result.returncode:
        raise RuntimeError('완성 영상 전체 디코딩 오류')
    black_metadata = (root / '.production/blackdetect_01.txt').read_text(encoding='utf-8')
    black_starts = [float(x) for x in re.findall(r'lavfi.black_start=([0-9.]+)', black_metadata)]
    if any(x < 824.95 for x in black_starts):
        raise RuntimeError('본편 검정 화면 검출: ' + str(black_starts))
    if len(list(review_dir.glob('*.jpg'))) != len(targets):
        raise RuntimeError('장면 시작·중간·끝 프레임 추출 누락')
    comparisons = []
    outliers = []
    for index, t in enumerate(targets, 1):
        ref = Image.open(root / f".production/frames/{t['shot_id']:03d}.jpg").convert('RGB').resize((960, 540), Image.Resampling.LANCZOS)
        actual = Image.open(review_dir / f'{index:04d}.jpg').convert('RGB')
        a, b = np.asarray(ref, dtype=np.float32), np.asarray(actual, dtype=np.float32)
        mask = np.zeros((540, 960), dtype=bool)
        mask[100:450, 10:950] = True
        rmse = float(np.sqrt(np.mean((a[mask] - b[mask]) ** 2)))
        mae = float(np.mean(np.abs(a[mask] - b[mask])))
        row = {**t, 'file': str((review_dir / f'{index:04d}.jpg').relative_to(root)), 'comparison': 'decoded pixels versus approved uncropped full frame; subtitle and brand regions excluded', 'rmse': rmse, 'mae': mae, 'content_preserved': rmse < 14 and mae < 9}
        comparisons.append(row)
        if not row['content_preserved']:
            outliers.append(row)
    (root / '.production/encoded_frame_reviews_01.json').write_text(json.dumps({'method': 'Each cut start, middle and end decoded from final MP4 and compared against approved full-frame image; review visual outliers and complex action frames separately.', 'frames': comparisons, 'outliers': outliers}, ensure_ascii=False, indent=2), encoding='utf-8')
    if outliers:
        raise RuntimeError('완성 프레임 구도 확인 필요: ' + str([(x['name'], x['phase'], x['rmse']) for x in outliers]))
    selected = ['ethan_hanging', 'climb_to_deck', 'ethan_column_impact', 'crypt_mirror', 'impact_aftermath', 'medical_recovery', 'ending']
    chosen = [x for x in comparisons if x['phase'] == 'middle' and (any(s in x['name'] for s in selected))]
    board = Image.new('RGB', (1920, max(1, math.ceil(len(chosen) / 2)) * 540), '#0a1018')
    for i, row in enumerate(chosen):
        board.paste(Image.open(root / row['file']), ((i % 2) * 960, (i // 2) * 540))
    board.save(root / '.production/final_review_01.jpg', quality=94)
    thumbnail = Image.open(root / p['deliverables']['thumbnail'])
    if thumbnail.size != (3840, 2160):
        raise RuntimeError('썸네일 규격 오류')
    record = {'episode': '07', 'duration_seconds': duration, 'shots': len(p['shots']), 'unique_story_images': len(photos), 'original_narration_units': len(originals), 'originals_preserved_in_order': True, 'source_preserved_exactly': True, 'dialogue_units': 0, 'ending_seconds': 15, 'black_starts': black_starts, 'voice': p['voice'], 'maximum_narration_spacing_seconds': gap, 'maximum_measured_quiet_seconds': longest * .1, 'full_audio_video_decode_exit_code': 0, 'frame_count': actual_frames, 'encoded_start_middle_end_frames_checked': len(comparisons), 'all_source_images_individually_viewed': True, 'video_stream': video_line, 'audio_stream': audio_line, 'video_bytes': video.stat().st_size, 'image_tool': 'built-in image_gen', 'thumbnail_size': list(thumbnail.size), 'camera': 'locked_full_frame', 'source_cropping': False, 'body_outpainting': False, 'assistant_direct_audio_listening': False, 'voice_sample_approved_by_user': True}
    (root / '.production/production_record_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 7화 완성 영상 오류 확인하는 단계 :: ', record, flush=True)

if stage == 'publish':
    record = json.loads((root / '.production/production_record_01.json').read_text(encoding='utf-8'))
    video = Path(p['deliverables']['final']).name
    thumbnail = Path(p['deliverables']['thumbnail']).name
    credits = '''SCP: FIELD FILES EP.07 — SCP-7589 VS SCP-6824
피의 전쟁 : 인간의 반격 / BLOOD WAR : THE HUMAN COUNTERATTACK

제공 대본 및 시리즈 창작: 주인님
원작: SCP-7589 — A Cure For Dracula / XHAWK77X
https://scp-wiki.wikidot.com/scp-7589
연계 원작: SCP-6824 — Music of the Night / stormbreath
https://scp-wiki.wikidot.com/scp-6824
장면 및 썸네일 배경: 내장 image_gen
SCP 로고: Aelanna / far2
나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / -8% / -16Hz
직접 대사 없음. 주인님이 승인하신 나레이션 샘플의 말투와 속도 유지.
배경음악: 본편을 위해 새로 작곡한 연속 관현악·합창 편성
악기 음원: GeneralUser GS / S. Christian Collins / GeneralUser GS License v2.0
https://www.schristiancollins.com/generaluser.php
https://github.com/mrbumpy409/GeneralUser-GS
효과음·환경음·자막·편집: 자체 제작
고정 엔딩 효과음: field_files/common_01/ending_sound_01.wav

에단 콜, 노라 엘리스, 아드리안 바르가, 감염 군단, 혈의 왕관과 두 종족의 전쟁은 제공 시리즈 대본의 창작 각색입니다.
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
본 영상은 SCP 세계관과 원작의 파생 저작물로서 동일 라이선스로 제공합니다.
'''
    (root / 'exports/credits_01.txt').write_text(credits, encoding='utf-8')
    (root / 'exports/upload_text_01.txt').write_text(p['title'] + '\n' + p['tagline'] + '\n\n' + credits, encoding='utf-8')
    page = '''<!doctype html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SCP: FIELD FILES EP.07</title><style>body{margin:0;background:#090e16;color:#e9edf4;font:17px/1.7 'Malgun Gothic',sans-serif}main{max-width:1200px;margin:auto;padding:32px}h1{font-size:30px}video,img{width:100%;height:auto;border-radius:10px}a{color:#a8d7ff}nav{display:flex;gap:20px;flex-wrap:wrap;margin:24px 0}section{margin:30px 0}</style></head><body><main><h1>SCP: FIELD FILES EP.07</h1><p>SCP-7589 VS SCP-6824 · 피의 전쟁 : 인간의 반격</p><p>14분 · 3840×2160 · 16:9 · 30FPS · 나레이션 전용</p>'''
    page += '<video controls preload="metadata" poster="' + thumbnail + '" src="' + video + '"></video><nav>'
    for label, path in [('완성 영상 다운로드', video), ('썸네일 다운로드', thumbnail), ('동기화 자막', 'subtitles_01.srt'), ('나레이션', 'narration_01.mp3'), ('최종 음향', 'audio_mix_01.mp3')]:
        page += '<a download href="' + path + '">' + label + '</a>'
    page += '</nav><section><img alt="EP.07 썸네일" src="' + thumbnail + '"></section><section><h2>제작 자료</h2><nav>'
    for label, path in [('제공 원문', '../source_script_01.txt'), ('발화 대본', '../narration_script_01.txt'), ('장면 프롬프트', '../prompts/photo_plan_01.json'), ('기준 이미지 프롬프트', '../prompts/master_plan_01.json'), ('이미지 제작 기록', '../prompts/generation_manifest_01.json'), ('개별 이미지 검수', '../.production/image_reviews_01.json'), ('완성 영상 확인', '../.production/production_record_01.json'), ('컷별 프레임 확인', '../.production/encoded_frame_reviews_01.json'), ('출처·라이선스', 'credits_01.txt')]:
        page += '<a href="' + path + '">' + label + '</a>'
    page += '</nav></section><p>장면별로 생성한 실사 이미지를 원본 구도로 유지한 영상입니다. 본편은 제공 시리즈 대본의 창작 각색이며 CC BY-SA 3.0으로 제공합니다.</p></main></body></html>'
    for link in re.findall(r'(?:href|src|poster)="([^"]+)"', page):
        if not (root / 'exports' / link).resolve().is_file():
            raise RuntimeError('결과 페이지 파일 링크 누락: ' + link)
    (root / 'exports/00_LATEST.html').write_text(page, encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text('완성 영상: ' + video + '\n썸네일: ' + thumbnail + '\n재생 페이지: 00_LATEST.html\n14분 / 3840×2160 / 30FPS / H.264·AAC\n', encoding='utf-8')
    print('FIELD FILES 7화 완성본 저장하는 단계 :: ', root / 'exports/00_LATEST.html', flush=True)
