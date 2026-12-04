import hashlib
import html
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_7589'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
W, H = 3840, 2160
fonts = {size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size) for size in [48, 52, 58, 64, 72, 80, 84, 96, 110, 128, 176, 192]}
captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))

if stage in ['prepare_available', 'prepare']:
    if stage == 'prepare':
        fixes = json.loads((root / 'prompts/visual_fix_plan_01.json').read_text(encoding='utf-8'))['images']
        if p.get('visual_continuity_fixes') != len(fixes):
            raise RuntimeError('생성된 연속성 수정 이미지를 먼저 반영해야 합니다.')
    image = Image.new('RGBA', (W, H), 'black')
    mark = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (280, 280), method=Image.Resampling.LANCZOS)
    image.alpha_composite(mark, (1920 - mark.width // 2, 360))
    d = ImageDraw.Draw(image)
    rows = [('SCP-7589', 820, 128), ('A CURE FOR DRACULA', 1040, 80), ('OBJECT CLASS : KETER', 1260, 72), ('기밀 기록 종료', 1450, 64), ('SECURE. CONTAIN. PROTECT.', 1630, 64), ('확보. 격리. 보호.', 1770, 64)]
    for text, y, size in rows:
        if text == 'OBJECT CLASS : KETER':
            prefix = 'OBJECT CLASS : '
            x = 1920 - fonts[size].getlength(text) / 2
            d.text((x, y), prefix, font=fonts[size], fill='white', anchor='lm')
            d.text((x + fonts[size].getlength(prefix), y), 'KETER', font=fonts[size], fill='#e65c61', anchor='lm')
        else:
            d.text((1920, y), text, font=fonts[size], fill='white', anchor='mm')
    image.convert('RGB').save(root / 'references/ending_card_01.png')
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
            events.append((cursor, stop, 'Spoken' if c['speaker'] != 'NARRATOR' else 'Caption', r'{\pos(1920,1940)}' + r'\N'.join(group)))
            cursor = stop
    events.append((.3, 4.5, 'Brand', r'{\pos(220,160)\fad(180,280)}SCP: FIELD FILES  ·  EP.06\NSCP-7589  |  피의 전쟁 : 전쟁의 서막'))
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,84,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
Style: Spoken,Malgun Gothic,92,&H00D5D8F4,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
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
    (root / '.production/captions_01.ass').write_text(ass, encoding='utf-8')
    (root / 'exports/subtitles_01.srt').write_text('\n'.join(srt), encoding='utf-8')
    frames = root / '.production/frames'
    frames.mkdir(exist_ok=True)
    concat = ['ffconcat version 1.0']
    count = 0
    for shot in p['shots']:
        source = root / shot['image']
        if not source.exists():
            if stage == 'prepare_available':
                continue
            raise RuntimeError('장면 이미지 누락: ' + str(source))
        target = frames / f"{shot['id']:03d}.jpg"
        identity = frames / f"{shot['id']:03d}.source"
        signature = shot['image'] + ':' + str(source.stat().st_mtime_ns)
        if not target.exists() or target.stat().st_mtime < source.stat().st_mtime or not identity.exists() or identity.read_text(encoding='utf-8') != signature:
            im = ImageOps.fit(Image.open(source).convert('RGB'), (2560, 1440), method=Image.Resampling.LANCZOS)
            im.save(target, quality=96, subsampling=0)
            identity.write_text(signature, encoding='utf-8')
        concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30', 'duration %.9f' % (shot['frames'] / 30)])
        count += 1
    if stage == 'prepare':
        concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30'])
        (root / '.production/images_01.ffconcat').write_text('\n'.join(concat) + '\n', encoding='utf-8')
    else:
        concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30'])
        (root / '.production/images_available_01.ffconcat').write_text('\n'.join(concat) + '\n', encoding='utf-8')
    print('FIELD FILES 6화 실사 장면과 자막 준비하는 단계 :: ', count, len(p['shots']), flush=True)

if stage == 'thumbnail':
    image = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (W, H), method=Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    for y in range(1300, H):
        d.line((0, y, W, y), fill=(0, 0, 0, round(210 * (y - 1300) / (H - 1300))))
    image = Image.alpha_composite(image, shade)
    mark = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (140, 140), method=Image.Resampling.LANCZOS)
    image.alpha_composite(mark, (180, 140))
    d = ImageDraw.Draw(image)
    for xy, text, size, color in [((370, 170), 'SCP: FIELD FILES  ·  EP.06', 64, 'white'), ((185, 1430), 'SCP-7589', 110, 'white'), ((180, 1610), '뱀파이어 VS 늑대인간', 192, 'white'), ((190, 1900), '피의 전쟁 : 전쟁의 서막', 110, '#ed6c72')]:
        d.text(xy, text, font=fonts[size], fill=color, stroke_width=5, stroke_fill='#080d10')
    image.convert('RGB').save(root / p['deliverables']['thumbnail'], optimize=True)
    print('FIELD FILES 6화 가로 4K 썸네일 저장하는 단계 :: ', root / p['deliverables']['thumbnail'], flush=True)

if stage == 'contact':
    for sid in range(1, 16):
        shots = [s for s in p['shots'] if s['scene'] == sid and (root / s['image']).exists()]
        if not shots:
            continue
        sheet = Image.new('RGB', (1600, math.ceil(len(shots) / 4) * 247), '#101820')
        draw = ImageDraw.Draw(sheet)
        small = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 14)
        for index, shot in enumerate(shots):
            x, y = (index % 4) * 400, (index // 4) * 247
            im = ImageOps.fit(Image.open(root / shot['image']).convert('RGB'), (400, 225), method=Image.Resampling.LANCZOS)
            sheet.paste(im, (x, y))
            draw.text((x + 4, y + 227), f"{shot['id']:03d} / {shot['name'][:44]}", font=small, fill='white')
        sheet.save(root / f'.production/contact_scene_{sid:02d}_01.jpg', quality=90)
    print('FIELD FILES 6화 장면 검토 이미지 저장하는 단계 :: ', sum((root / s['image']).exists() for s in p['shots'] if s['type'] == 'photo'), flush=True)

if stage in ['preview', 'render']:
    output = root / ('.production/preview_01.mp4' if stage == 'preview' else p['deliverables']['final'])
    duration = 15 if stage == 'preview' else p['duration_seconds']
    filters = f"fps=30,scale=3880:2182:flags=lanczos:out_range=tv,crop=3840:2160:x='if(lt(t,{p['body_end']}),20+12*sin(t/9),20)':y='if(lt(t,{p['body_end']}),11+7*sin(t/11),11)',setsar=1,ass=.production/captions_01.ass"
    image_sequence = root / '.production/images_01.ffconcat'
    if stage == 'preview' and not image_sequence.exists():
        image_sequence = root / '.production/images_available_01.ffconcat'
    common = [ff, '-y', '-v', 'warning', '-threads', '4', '-filter_threads', '4', '-f', 'concat', '-safe', '0', '-i', str(image_sequence), '-i', str(root / 'audio/mix_01.wav'), '-vf', filters, '-t', str(duration), '-r', '30', '-fps_mode', 'cfr']
    tail = ['-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-g', '150', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-progress', str(root / ('.production/preview_progress_01.txt' if stage == 'preview' else '.production/render_progress_01.txt')), '-stats_period', '3', str(output)]
    encoder = p.get('render_encoder', 'h264_nvenc')
    options = ['-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '20', '-b:v', '0', '-profile:v', 'high', '-level:v', '5.1', '-rc-lookahead', '0'] if encoder == 'h264_nvenc' else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-profile:v', 'high', '-level:v', '5.1', '-threads', '8']
    print('FIELD FILES 6화 4K 가로 장편 인코딩하는 단계 :: ', stage, duration, encoder, flush=True)
    result = subprocess.run(common + options + tail, cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode and encoder == 'h264_nvenc':
        print('FIELD FILES 6화 소프트웨어 인코딩으로 전환하는 단계 :: ', result.stderr[-1200:], flush=True)
        encoder = 'libx264'
        options = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-profile:v', 'high', '-level:v', '5.1', '-threads', '8']
        result = subprocess.run(common + options + tail, cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (root / ('.production/preview_encode_01.log' if stage == 'preview' else '.production/render_encode_01.log')).write_text(result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(result.stderr[-5000:])
    p['render_encoder'] = encoder
    p['encoding'] = {'encoder': encoder, 'quality': 'CQ20 / p4' if encoder == 'h264_nvenc' else 'CRF20 / veryfast', 'codec': 'H.264/AAC', 'size_policy': '4K 가로 장편 품질 유지'}
    if stage == 'render':
        p['encoding']['actual_bytes'] = output.stat().st_size
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 영상 저장하는 단계 :: ', stage, output.stat().st_size, flush=True)

if stage == 'verify':
    video = root / p['deliverables']['final']
    metadata = subprocess.run([ff, '-hide_banner', '-i', str(video), '-t', '0', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if metadata.returncode:
        raise RuntimeError(metadata.stderr)
    video_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Video:' in x)
    audio_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Audio:' in x)
    measured = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', metadata.stderr)
    duration = int(measured[1]) * 3600 + int(measured[2]) * 60 + float(measured[3])
    if abs(duration - p['duration_seconds']) > .1 or '3840x2160' not in video_line or '30 fps' not in video_line or 'h264' not in video_line or 'aac' not in audio_line:
        raise RuntimeError('영상 규격 오류: ' + metadata.stderr)
    source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
    parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
    originals = []
    for i in range(1, len(parts), 3):
        if int(parts[i]) == 16:
            continue
        for block in re.findall('“(.*?)”', parts[i + 2], re.S):
            originals.extend(' '.join(x.split()) for x in re.split(r'\n\s*\n', block.strip()) if x.strip())
    if originals != [c['text'] for c in captions if c['origin'] == 'provided_script']:
        raise RuntimeError('제공 원문 누락 또는 변경')
    if hashlib.sha256((root / 'source_script_01.txt').read_bytes()).hexdigest() != p['source_sha256']:
        raise RuntimeError('원문 파일 변경')
    photos = [s for s in p['shots'] if s['type'] == 'photo']
    hashes = [hashlib.sha256((root / s['image']).read_bytes()).hexdigest() for s in photos]
    if len(set(hashes)) != len(hashes) or len({s['image'] for s in photos}) != len(photos):
        raise RuntimeError('이미지 반복 사용 확인 필요')
    if [s['name'] for s in p['shots'] if s['type'] != 'photo'] != ['ending'] or p['shots'][-1]['frames'] != 450:
        raise RuntimeError('텍스트 전용 화면 또는 고정 엔딩 확인 필요')
    for a, b in zip(p['shots'], p['shots'][1:]):
        if abs(a['end'] - b['start']) > .001:
            raise RuntimeError('장면 사이 공백')
    gap = max(b['start'] - a['end'] for a, b in zip(captions, captions[1:]))
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as spoken:
        samples = np.frombuffer(spoken.readframes(spoken.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    block = 4800
    run = longest = 0
    for i in range(0, round(p['body_end'] * 48000), block):
        quiet = float(np.sqrt(np.mean(samples[i:i + block] ** 2))) < .002
        run = run + 1 if quiet else 0
        longest = max(longest, run)
    if gap >= 2 or longest * .1 >= 2:
        raise RuntimeError('긴 음성 공백 확인 필요')
    decode = subprocess.run([ff, '-nostdin', '-v', 'error', '-xerror', '-threads', '4', '-filter_threads', '4', '-i', str(video), '-vf', 'blackdetect=d=0.15:pix_th=0.06:pic_th=0.98,metadata=mode=print:file=.production/blackdetect_01.txt', '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-', '-progress', str(root / '.production/verification_progress_01.txt'), '-stats_period', '3'], cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (root / '.production/decode_error_01.log').write_text(decode.stderr, encoding='utf-8')
    if decode.returncode:
        raise RuntimeError(decode.stderr)
    progress = (root / '.production/verification_progress_01.txt').read_text(encoding='utf-8')
    decoded_frames = int(re.findall(r'(?m)^frame=(\d+)', progress)[-1])
    if decoded_frames != sum(s['frames'] for s in p['shots']):
        raise RuntimeError('프레임 수 오류: ' + str(decoded_frames))
    black_metadata = (root / '.production/blackdetect_01.txt').read_text(encoding='utf-8')
    black_starts = [float(x) for x in re.findall(r'lavfi.black_start=([0-9.]+)', black_metadata)]
    if any(x < p['body_end'] - .05 for x in black_starts):
        raise RuntimeError('본편 검정 화면 검출: ' + str(black_starts))
    review = Image.new('RGB', (1920, 2700), '#101820')
    targets = ['village_response', 'joint_arrival', 'mirror_test', 'count_portrait', 'legion_overlook', 'white_wolf_revealed', 'dracula_speaks', 'evacuation', 'final_before_collision', 'ending']
    for index, name in enumerate(targets):
        shot = next(s for s in p['shots'] if s.get('source_name', s['name']) == name)
        stamp = (shot['start'] + shot['end']) / 2
        frame = root / f'.production/review_{index:02d}_01.jpg'
        subprocess.run([ff, '-y', '-v', 'error', '-ss', str(stamp), '-i', str(video), '-frames:v', '1', '-vf', 'scale=960:540', '-q:v', '2', str(frame)], check=True)
        review.paste(Image.open(frame), ((index % 2) * 960, (index // 2) * 540))
    review.save(root / '.production/final_review_01.jpg', quality=93)
    record = {'episode': '06', 'duration_seconds': duration, 'shots': len(p['shots']), 'unique_story_images': len(photos), 'original_narration_units': len(originals), 'originals_preserved_in_order': True, 'source_preserved_exactly': True, 'supplemental_action_units': p['selected_supplemental_units'], 'intermediate_text_cards': 0, 'ending_seconds': 15, 'black_starts': black_starts, 'voice': p['voice'], 'maximum_narration_spacing_seconds': gap, 'maximum_measured_quiet_seconds': longest * .1, 'full_decode_exit_code': 0, 'decoded_frames': decoded_frames, 'video_stream': video_line, 'audio_stream': audio_line, 'video_bytes': video.stat().st_size, 'battle_started': False, 'image_tool': 'built-in image_gen', 'thumbnail_size': list(Image.open(root / p['deliverables']['thumbnail']).size)}
    (root / '.production/production_record_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 전체 재생과 원문 확인하는 단계 :: ', record, flush=True)

if stage == 'publish':
    record = json.loads((root / '.production/production_record_01.json').read_text(encoding='utf-8'))
    if record['full_decode_exit_code'] != 0 or record['thumbnail_size'] != [3840, 2160]:
        raise RuntimeError('영상 또는 필수 가로 썸네일 확인 필요')
    video = root / p['deliverables']['final']
    thumb = root / p['deliverables']['thumbnail']
    seconds = round(p['duration_seconds'])
    runtime = f'{seconds // 60}분 {seconds % 60:02d}초'
    title = p['title'] + ' — ' + p['tagline']
    size = f'{video.stat().st_size / 1000000:.2f} MB'
    style = "body{margin:0;background:#10131b;color:#f1edef;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1240px;margin:auto;padding:28px}a{color:#e3b8bf}video,.cover{width:100%;height:auto}.box{background:#201c2c;padding:20px;margin:24px 0}"
    body = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(title) + '</title><style>' + style + '</style></head><body><main><h1>' + html.escape(title) + '</h1><p>' + runtime + ' · 3840×2160 · 16:9 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" poster="' + thumb.name + '" src="' + video.name + '"></video><p><a href="' + video.name + '" download>완성 영상 MP4</a> · <a href="' + thumb.name + '" download>가로 4K 썸네일 PNG</a> · <a href="subtitles_01.srt" download>한국어 자막 SRT</a> · <a href="upload_text_01.txt">유튜브 업로드 정보</a> · <a href="audio_mix_01.mp3">전체 음향</a> · <a href="narration_01.mp3">나레이션</a></p><div class="box">제공 원문의 모든 나레이션과 핵심 대사를 유지했습니다. 중간 텍스트 전용 화면과 파트 구분 없이 신규 실사 장면으로 연결하며, 마지막 15초만 기존 고정 엔딩을 사용합니다. 두 군단이 충돌하기 직전에서 종료합니다.</div><a href="' + thumb.name + '"><img class="cover" src="' + thumb.name + '" alt="6화 가로 썸네일"></a><p><a href="../narration_script_01.txt">최종 나레이션</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../prompts/photo_plan_01.json">내장 image_gen 최종 프롬프트</a> · <a href="../prompts/generation_manifest_01.json">이미지 제작 기록</a> · <a href="../credits_01.txt">출처 및 라이선스</a></p></main></body></html>'
    body = body.replace('</main>', '<p><a href="../prompts/visual_fix_plan_01.json">화면 보정 최종 프롬프트</a> · <a href="../prompts/visual_fix_manifest_01.json">화면 보정 제작 기록</a></p></main>')
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n' + runtime + ' · ' + size + '\n' + video.name + '\n', encoding='utf-8')
    credits = 'SCP: FIELD FILES EP.06 — SCP-7589\n피의 전쟁 : 전쟁의 서막\n\n제공 대본 및 시리즈 창작: 주인님\n원작: SCP-7589 — A Cure For Dracula / XHAWK77X\nhttps://scp-wiki.wikidot.com/scp-7589\n연계 원작: SCP-6824 — Music of the Night / stormbreath\nhttps://scp-wiki.wikidot.com/scp-6824\n장면 및 썸네일 배경: 내장 image_gen\nSCP 로고: Aelanna / far2\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +29% / -16Hz\n드라큘라 직접 대사: 같은 음색 / +7% / -23Hz\n배경음악: 본편을 위해 새로 작곡한 연속 관현악·합창 편성\n악기 음원: GeneralUser GS / S. Christian Collins / GeneralUser GS License v2.0\nhttps://www.schristiancollins.com/generaluser.php\nhttps://github.com/mrbumpy409/GeneralUser-GS\n효과음·환경음·자막·편집: 자체 제작\n고정 엔딩 효과음: field_files/common_01/ending_sound_01.wav\n\n에단 콜, 노라 엘리스, 아드리안 바르가, 감염 군단과 하위 개체 분류, 혈의 왕관, 두 종족의 전쟁은 주인님 제공 시리즈 창작 각색입니다. 원작의 설정과 본 시리즈의 신규 사건을 구분하여 제작했습니다.\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n본 영상 역시 SCP 세계관과 원작의 파생 저작물로서 동일 라이선스로 제공합니다.\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
    upload = source.split('7. 유튜브 업로드 정보', 1)[1].split('8. 7화 연결 설정', 1)[0]
    upload_title = upload.split('제목', 1)[1].split('영상 설명란', 1)[0].strip()
    description = upload.split('영상 설명란', 1)[1].split('원작 저작자와 작품명은', 1)[0].strip()
    chapters = []
    for s in p['scenes']:
        stamp = 0 if s['id'] == 1 else round(s['start'])
        chapters.append(f'{stamp // 60:02d}:{stamp % 60:02d} ' + s['title'])
    stamp = round(p['body_end'])
    chapters.append(f'{stamp // 60:02d}:{stamp % 60:02d} 기밀 기록 종료')
    (root / 'exports/upload_text_01.txt').write_text(upload_title + '\n\n' + description + '\n\n챕터\n' + '\n'.join(chapters) + '\n\n추가 제작 출처\n' + credits, encoding='utf-8')
    print('FIELD FILES 6화 완성본 보기 페이지 저장하는 단계 :: ', runtime, video, flush=True)
