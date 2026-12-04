import html
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_6717'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
ff = imageio_ffmpeg.get_ffmpeg_exe()
compatible = list((root / '.production/tools').glob('*v7*.exe'))
if compatible:
    ff = str(compatible[0])
W, H, sr = 3840, 2160, 48000
fonts = {size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size) for size in [40, 48, 52, 58, 64, 72, 80, 84, 96, 110, 128, 176, 224]}

if stage == 'select':
    captions = json.loads((root / '.production/candidate_captions_01.json').read_text(encoding='utf-8'))
    originals = [c for c in captions if c['line'] < 200]
    extras = [c for c in captions if c['line'] >= 200]
    base_duration = sum(c['end'] - c['start'] + .14 for c in originals) + .24 + 13 * .12 + 1.35 + 6.4 + 15 + sum(u.get('duration', 0) for sc in p['scenes'] for u in sc['units'] if u['type'] != 'narration')
    wanted = round((900 - base_duration) * 100)
    targets = [45, 60, 75, 80, 70, 70, 70, 75, 75, 70, 65, 65, 65]
    chosen = set()
    scene_options = []
    deficits = [max(0, target - sum(c['end'] - c['start'] + .14 for c in originals if c['scene'] == sid)) for sid, target in enumerate(targets, 1)]
    for sid in range(1, 14):
        options = {0: ()}
        for c in [c for c in extras if c['scene'] == sid]:
            cost = round((c['end'] - c['start'] + .14) * 100)
            for total, selected in list(options.items())[::-1]:
                options.setdefault(total + cost, selected + ((sid, c['line']),))
        desired = wanted * deficits[sid - 1] / sum(deficits)
        ranked = sorted(options, key=lambda x: abs(x - desired))[:8]
        scene_options.append([(cost, options[cost], ((cost - desired) / 100) ** 2) for cost in ranked])
    states = {0: (0, ())}
    for options in scene_options:
        next_states = {}
        for total, (penalty, selected) in states.items():
            for cost, keys, delta in options:
                new = total + cost
                if new > wanted + 2000:
                    continue
                score = penalty + delta
                if new not in next_states or score < next_states[new][0]:
                    next_states[new] = (score, selected + keys)
        states = next_states
    best = min(states, key=lambda x: abs(x - wanted) * 1000 + states[x][0])
    selected = set(states[best][1])
    for scene in p['scenes']:
        scene['units'] = [u for u in scene['units'] if u.get('line', 0) < 200 or (scene['id'], u['line']) in selected]
    p['selected_supplemental_units'] = len(selected)
    p['timing_selection'] = {'target_seconds': 900, 'estimated_seconds': base_duration + best / 100, 'original_units': len(originals), 'selected_analysis_units': len(selected)}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 4화 목표 길이 해설 선택하는 단계 :: ', p['timing_selection'], flush=True)

if stage == 'apply_revisions':
    updates = json.loads((root / 'prompts/continuity_revisions_02.json').read_text(encoding='utf-8'))['photos']
    fixes = {s['name']: s for s in updates}
    for shot in p['shots']:
        if shot['name'] in fixes:
            shot['image'] = fixes[shot['name']]['image']
    plan = json.loads((root / 'prompts/photo_plan_01.json').read_text(encoding='utf-8'))
    plan['photos'] = [fixes.get(s['name'], s) for s in plan['photos']]
    (root / 'prompts/photo_plan_02.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    p['final_photo_plan'] = 'prompts/photo_plan_02.json'
    p['visual_continuity_revision'] = '02'
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 4화 얼굴과 소품 수정 반영하는 단계 :: ', len(fixes), flush=True)

if stage in ['prepare', 'render']:
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    events = []
    for c in captions:
        rows, row = [], ''
        for word in c['text'].split():
            candidate = (row + ' ' + word).strip()
            if row and fonts[84].getlength(candidate) > 3060:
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
            end = cursor + (c['end'] - c['start']) * weight / sum(weights)
            events.append((cursor, end, 'Caption', r'{\pos(1920,1940)}' + r'\N'.join(group)))
            cursor = end
    for scene in p['scenes']:
        events.append((scene['start'] + .1, min(scene['end'], scene['start'] + 4), 'Header', r'{\pos(240,175)}' + str(scene['id']).zfill(2) + '  |  ' + scene['title']))
        if 3 <= scene['id'] <= 7:
            events.append((scene['start'] + .2, min(scene['end'], scene['start'] + 6), 'Fact', r'{\pos(260,1620)}과거 탐사 기록 각색 · 1997–1998'))
        if scene['id'] == 8:
            events.append((scene['start'] + .2, scene['start'] + 6, 'Fact', r'{\pos(260,1620)}2026 · 시리즈 자체 창작 추가 조사'))
    for segment in p['special_segments']:
        if segment['type'] == 'anomaly':
            events.append((segment['start'], segment['end'], 'Caption', r'{\pos(1920,1940)}당신을 알아보지 못하겠습니다.'))
    for shot in p['shots']:
        if shot['name'] == 'paper_money':
            events.append((shot['start'] + .2, shot['end'] - .2, 'Fact', r'{\pos(260,1520)}DOLLAR · 가짜 화폐'))
    srt = []
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,84,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
Style: Header,Malgun Gothic,58,&H00D9E5E8,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,7,240,240,180,1
Style: Fact,Malgun Gothic,52,&H00AFD5D8,&H000000FF,&H00060606,&HA0000000,-1,0,0,0,100,100,0,0,3,3,1,7,260,260,0,1
Style: Recon,Malgun Gothic,40,&H00D9E5E8,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,9,240,240,180,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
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
    concat = ['ffconcat version 1.0']
    frames = root / '.production/frames'
    frames.mkdir(exist_ok=True)
    for shot in p['shots']:
        source = root / shot['image']
        if not source.exists():
            raise RuntimeError('장면 이미지 누락: ' + str(source))
        target = frames / ('%03d.png' % shot['id'])
        identity = frames / ('%03d.source' % shot['id'])
        signature = shot['image'] + ':' + str(source.stat().st_mtime_ns)
        if not target.exists() or target.stat().st_mtime < source.stat().st_mtime or not identity.exists() or identity.read_text(encoding='utf-8') != signature:
            im = ImageOps.fit(Image.open(source).convert('RGB'), (W, H), method=Image.Resampling.LANCZOS)
            im.save(target, compress_level=2)
            identity.write_text(signature, encoding='utf-8')
        concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30', 'duration %.9f' % (shot['frames'] / 30)])
    concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30'])
    (root / '.production/images_01.ffconcat').write_text('\n'.join(concat) + '\n', encoding='utf-8')
    if stage == 'prepare':
        print('FIELD FILES 4화 한국어 자막과 4K 화면 준비하는 단계 :: ', len(p['shots']), flush=True)
        sys.exit(0)
    final = root / p['deliverables']['final']
    command = [ff, '-y', '-v', 'warning', '-f', 'concat', '-safe', '0', '-i', str(root / '.production/images_01.ffconcat'), '-i', str(root / 'audio/mix_01.wav'), '-vf', 'fps=30,setsar=1,ass=.production/captions_01.ass', '-t', str(p['duration_seconds']), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'h264_nvenc', '-preset', 'p6', '-tune', 'hq', '-rc', 'vbr', '-cq', '19', '-b:v', '0', '-profile:v', 'high', '-level:v', '5.1', '-pix_fmt', 'yuv420p', '-g', '180', '-threads', '8', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-progress', str(root / '.production/render_progress_01.txt'), '-stats_period', '2', str(final)]
    command[command.index('-vf') + 1] += ",noise=alls=1:allf=t+u:enable='gte(t," + str(p['body_end']) + ")'"
    archive_start, archive_end = p['scenes'][2]['start'], p['scenes'][6]['end']
    archive_window = "between(t," + str(archive_start) + "," + str(archive_end) + ")"
    command[command.index('-vf') + 1] += ",eq=saturation=0.82:enable='" + archive_window + "',noise=alls=2:allf=t+u:enable='" + archive_window + "'"
    print('FIELD FILES 4화 4K 장편 인코딩하는 단계 :: ', p['duration_seconds'], len(p['shots']), flush=True)
    subprocess.run(command, cwd=root, check=True)
    p['encoding']['actual_bytes'] = final.stat().st_size
    p['encoding']['encoder'] = 'h264_nvenc / CQ19 / p6'
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 4화 완성 영상 저장하는 단계 :: ', final.stat().st_size, flush=True)

if stage == 'verify':
    video = root / p['deliverables']['final']
    metadata = subprocess.run([ff, '-hide_banner', '-i', str(video), '-t', '0', '-f', 'null', '-'], capture_output=True, text=True)
    if metadata.returncode:
        raise RuntimeError(metadata.stderr)
    video_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Video:' in x)
    audio_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Audio:' in x)
    if '3840x2160' not in video_line or '30 fps' not in video_line or 'h264' not in video_line or 'aac' not in audio_line:
        raise RuntimeError(video_line + '\n' + audio_line)
    measured = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', metadata.stderr)
    duration = int(measured[1]) * 3600 + int(measured[2]) * 60 + float(measured[3])
    if abs(duration - 900) > .1 or duration >= 1200:
        raise RuntimeError('최종 영상 길이 오류: ' + str(duration))
    if Image.open(root / p['deliverables']['thumbnail']).size != (3840, 2160):
        raise RuntimeError('썸네일 크기 오류')
    command = [ff, '-nostdin', '-v', 'error', '-xerror', '-hwaccel', 'cuda', '-i', str(video), '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-', '-progress', str(root / '.production/verification_progress_01.txt'), '-stats_period', '2']
    print('FIELD FILES 4화 완성 영상 전체 디코딩 확인하는 단계 :: ', duration, flush=True)
    decoded = subprocess.run(command, capture_output=True, text=True)
    if decoded.returncode:
        command.remove('-hwaccel')
        command.remove('cuda')
        decoded = subprocess.run(command, capture_output=True, text=True)
    (root / '.production/decode_error_01.log').write_text(decoded.stderr, encoding='utf-8')
    if decoded.returncode:
        raise RuntimeError(decoded.stderr)
    progress = (root / '.production/verification_progress_01.txt').read_text(encoding='utf-8')
    frames = int(re.findall(r'(?m)^frame=(\d+)', progress)[-1])
    if frames != 27000:
        raise RuntimeError('프레임 수 오류: ' + str(frames))
    review = Image.new('RGB', (1920, 1620), 'black')
    targets = ['perfect_bungalows', 'all_heads_turn', 'egg_full_scale', 'ethan_helps_agent', 'final_report', 'ending']
    for index, name in enumerate(targets):
        shot = next(s for s in p['shots'] if s['name'] == name)
        stamp = (shot['start'] + shot['end']) / 2
        frame = root / ('.production/review_' + name + '_01.jpg')
        subprocess.run([ff, '-y', '-v', 'error', '-ss', str(stamp), '-i', str(video), '-frames:v', '1', '-vf', 'scale=960:540', '-q:v', '2', str(frame)], check=True)
        review.paste(Image.open(frame), ((index % 2) * 960, (index // 2) * 540))
    review.save(root / '.production/final_review_01.jpg', quality=94)
    record = json.loads((root / '.production/production_record_01.json').read_text(encoding='utf-8'))
    record['final_verification'] = {'full_decode_exit_code': 0, 'decoded_frames': frames, 'duration_seconds': duration, 'video_stream': video_line, 'audio_stream': audio_line, 'thumbnail_size': [3840, 2160], 'video_bytes': video.stat().st_size}
    (root / '.production/production_record_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 4화 전체 재생 오류 확인 완료하는 단계 :: ', frames, duration, video.stat().st_size, flush=True)

