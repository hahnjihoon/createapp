import hashlib
import html
import json
import math
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_18906'
cache = root / '.production'
exports = root / 'exports'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
stage = sys.argv[1]
W, H, fps = p['width'], p['height'], p['fps']
ending_start = p['body_end']
duration = p['duration']
final = exports / p['exports']['video']
thumbnail = exports / p['exports']['thumbnail']
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
timeline_path = root / 'timeline_01.json'

if stage == 'art':
    rng = np.random.default_rng(8)
    grain = rng.choice(np.arange(8, dtype=np.uint8), size=(H, W), p=[.06, .14, .22, .25, .19, .09, .04, .01])
    card = Image.fromarray(grain).convert('RGB')
    draw = ImageDraw.Draw(card)
    draw.text((W // 2, 625), 'SCP: FIELD FILES', anchor='mm', font=ImageFont.truetype(font_path, 135),
              fill='#f2f3f2')
    draw.text((W // 2, 823), '다음 기록에서 계속됩니다', anchor='mm', font=ImageFont.truetype(font_path, 63),
              fill='#dedfdf')
    card.save(root / 'references/ending_card_01.png')
    photo = Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA')
    assert abs(photo.width / photo.height - W / H) < .007
    cover = ImageOps.fit(photo, (W,H), Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', (W, H))
    alpha = np.interp(np.arange(W), [0, 700, 1380, 2160, W], [100, 76, 47, 0, 0]).astype('uint8')
    shade.putalpha(Image.fromarray(np.tile(alpha[None, :], (H, 1))))
    cover.alpha_composite(shade)
    draw = ImageDraw.Draw(cover)
    for text, y, point, color in [
        ('SCP: FIELD FILES  /  EP.08', 555, 82, '#d3deeb'),
        ('SCP-18906', 892, 167, '#f6f6f3'),
        ('분노 바이러스', 1150, 163, '#f3f5f1'),
    ]:
        draw.text((240, y), text, fill=color, stroke_width=2, stroke_fill='#0a111b', anchor='lm',
                  font=ImageFont.truetype(font_path, point))
    cover.convert('RGB').save(thumbnail, optimize=True)
    print('FIELD FILES 8화 썸네일과 15초 엔딩 준비하는 단계 :: ', thumbnail, flush=True)

if stage == 'prepare':
    captions = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
    srt, vtt = [], ['WEBVTT', '']
    for i, cue in enumerate(captions, 1):
        stamps = []
        for t in [cue['start'], cue['end']]:
            sec, ms = divmod(round(t * 1000), 1000)
            minute, sec = divmod(sec, 60)
            hr, minute = divmod(minute, 60)
            stamps.append(f'{hr:02d}:{minute:02d}:{sec:02d},{ms:03d}')
        separator = ' --> '
        srt.extend([str(i), separator.join(stamps), cue['text'], ''])
        vtt.extend([separator.join(s.replace(',', '.') for s in stamps), cue['text'], ''])
    (exports / 'subtitles_01.srt').write_text('\n'.join(srt) + '\n', encoding='utf-8')
    (exports / 'subtitles_01.vtt').write_text('\n'.join(vtt) + '\n', encoding='utf-8')
    preferred = [
        (6, 14, 22), (7, 13, 22), (7, 14, 22), (7, 15, 22), (5, 13, 21), (6, 14, 22),
        (6, 14, 22), (8, 15, 22), (7, 14, 23), (7, 15, 23), (7, 14, 22), (6, 14, 22),
        (7, 14, 23), (7, 15, 23), (7, 14, 22), (7, 15, 23), (7, 15, 23), (8, 15, 23),
        (7, 14, 23), (7, 14, 23), (7, 14, 22), (6, 14, 22), (7, 14, 22), (8, 16, 23),
        (7, 14, 22), (7, 14, 22), (7, 14, 22), (5, 10.4),
    ]
    motion = {
        's01_01': 'tilt', 's01_04': 'push', 's02_01': 'push', 's03_02': 'push', 's04_01': 'push',
        's05_01': 'push', 's06_02': 'push', 's06_03': 'push', 's07_01': 'push', 's07_02': 'push',
        's07_03': 'push', 's08_01': 'push', 's08_02': 'push', 's09_01': 'push', 's09_03': 'push',
        's10_01': 'push', 's11_02': 'push', 's12_02': 'push', 's13_04': 'push', 's14_02': 'push',
        's15_01': 'push', 's15_04': 'push', 's16_03': 'push', 's17_03': 'push', 's18_03': 'push',
        's19_03': 'push', 's20_01': 'push', 's21_01': 'push', 's21_02': 'push', 's22_01': 'push',
        's22_02': 'push', 's23_01': 'push', 's23_03': 'slide', 's25_01': 'push', 's26_01': 'push',
        's27_02': 'push', 's28_02': 'slide', 's28_03': 'final_push',
    }
    revisions_path = root / 'prompts/visual_revisions_01.json'
    revisions = json.loads(revisions_path.read_text(encoding='utf-8')) if revisions_path.exists() else {}
    plan = []
    for scene, guides in zip(p['scenes'], preferred):
        words = [cue['start'] for cue in captions if cue['scene'] == scene['id']]
        points = [round(scene['start'] * fps)]
        for i, offset in enumerate(guides):
            desired = scene['start'] + offset
            near = min(words, key=lambda t: abs(desired - t))
            corrected = near - .09 if abs(desired - near) < 1.8 else desired
            begin = round(corrected * fps)
            assert begin - points[-1] > fps * 3, (scene['id'], i, corrected)
            points.append(begin)
        points.append(scene['end'] * fps)
        for i, (start, stop) in enumerate(zip(points, points[1:]), 1):
            name = f's{scene["id"]:02d}_{i:02d}'
            records = revisions.get(name, [{'id': name, 'version': '01'}])
            shares = [record.get('share', 1) for record in records]
            total_share = sum(shares)
            first = start
            for j, record in enumerate(records):
                cut_name = record['id']
                version = record['version']
                clip_version = record.get('clip_version', version)
                last = start + round((stop-start)*sum(shares[:j+1])/total_share)
                plan.append({'id': cut_name, 'scene': scene['id'], 'number': i, 'start_frame': first,
                             'frames': last-first, 'motion': record.get('motion', motion.get(name, 'locked')),
                             'image': f'images/{cut_name}_{version}.png', 'clip': f'clips/{cut_name}_{clip_version}.mp4',
                             'description': scene['pictures'][i-1]})
                first = last
    plan.append({'id': 'ending', 'start_frame': ending_start * fps, 'frames': (duration-ending_start) * fps,
                 'motion': 'ending_fade', 'image': 'references/ending_card_01.png', 'clip': 'clips/ending_01.mp4'})
    assert sum(shot['frames'] for shot in plan) == duration * fps
    staged_timeline = timeline_path.with_suffix('.tmp')
    staged_timeline.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    staged_timeline.replace(timeline_path)
    print('FIELD FILES 8화 28개 장면과 동기화 자막 준비하는 단계 :: ', len(plan) - 1, len(captions), flush=True)

if stage in ('clips', 'mux', 'verify', 'publish'):
    plan = json.loads(timeline_path.read_text(encoding='utf-8'))

if stage == 'clips':
    selected = set(sys.argv[2:]) or {shot['id'] for shot in plan}
    pending = [shot for shot in plan if shot['id'] in selected and (root / shot['image']).is_file()
               and not (root / shot['clip']).is_file()]

    def render(shot):
        source = root / shot['image']
        output = root / shot['clip']
        temp = output.with_suffix('.tmp.mp4')
        with Image.open(source) as original:
            ratio = original.width / original.height
            if abs(ratio - W / H) > .008:
                raise RuntimeError(f'{shot["id"]} 원본 화면 비율 확인 필요: {original.size}')
        frames = shot['frames']
        action = shot['motion']
        normalize = f'scale={W}:{H}:force_original_aspect_ratio=increase:out_color_matrix=bt709:flags=lanczos,crop={W}:{H}'
        if action in ('push', 'tilt', 'slide', 'crop', 'final_push'):
            span = frames - 1
            smooth = f'(1-cos(PI*on/{span}))/2'
            anchor_x = f'(.18+.64*{smooth})' if action == 'slide' else '.50'
            anchor_y = f'(.73-.45*{smooth})' if action == 'tilt' else '.44'
            if action == 'tilt':
                zoom = f'(1.095-.084*{smooth})'
            elif action == 'slide':
                zoom = '1.033'
            elif action == 'crop':
                zoom = '1.045'
            else:
                zoom = f'(1.006+.026*{smooth})'
            scale = ('scale=4608:2592:force_original_aspect_ratio=increase:out_color_matrix=bt709:flags=lanczos,'
                     'crop=4608:2592')
            effects = scale + (f",zoompan=z='{zoom}':x='iw*{anchor_x}*(1-1/zoom)':"
                               f"y='ih*{anchor_y}*(1-1/zoom)':d={frames}:s={W}x{H}:fps={fps}")
            if action == 'final_push':
                effects += f',fade=t=out:s={frames-22}:n=22'
        else:
            effects = normalize + f',tpad=stop_mode=clone:stop={frames - 1}'
            if action == 'ending_fade':
                effects += f',fade=t=in:s=0:n={2*fps},fade=t=out:s={frames-2*fps}:n={2*fps-1}'

        vf = effects + ',setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
        command = [ff, '-nostdin', '-y', '-v', 'error', '-filter_threads', '1', '-threads', '2',
                   '-framerate', str(fps), '-i', str(source), '-vf', vf, '-frames:v', str(frames), '-an']
        common = ['-profile:v', 'high', '-level:v', '5.1', '-bf', '0', '-g', '150',
                  '-video_track_timescale', '15360', '-pix_fmt', 'yuv420p', str(temp)]
        hw = ['-c:v', 'h264_nvenc', '-preset', 'p2', '-tune', 'hq', '-rc', 'vbr', '-cq', '20',
              '-b:v', '0', '-rc-lookahead', '0']
        attempt = subprocess.run([*command, *hw, *common], capture_output=True)
        if attempt.returncode:
            soft = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-threads', '4']
            subprocess.run([*command, *soft, *common], check=True)
        temp.replace(output)
        print('FIELD FILES 8화 4K 컷 인코딩하는 단계 :: ', shot['id'], frames, action, flush=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(render, pending))
    print('FIELD FILES 8화 렌더된 영상 컷 확인하는 단계 :: ',
          sum((root / s['clip']).is_file() for s in plan), '/', len(plan), flush=True)

if stage == 'mux':
    missing = [shot['id'] for shot in plan if not (root / shot['clip']).exists()]
    if missing:
        raise RuntimeError(f'인코딩이 필요한 컷: {missing}')
    lines = ['ffconcat version 1.0']
    for shot in plan:
        lines.extend([f"file '../{shot['clip']}'", f"duration {shot['frames']/fps:.9f}"])
    (cache / 'clips_01.ffconcat').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    candidate = cache / 'ep08_candidate_01.mp4'
    subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-f', 'concat', '-safe', '0',
                    '-i', '.production/clips_01.ffconcat', '-i', 'audio/mix_01.wav', '-i', 'exports/subtitles_01.srt',
                    '-map', '0:v:0', '-map', '1:a:0', '-map', '2:s:0', '-c:v', 'copy', '-c:a', 'aac',
                    '-b:a', '192k', '-ar', '48000', '-c:s', 'mov_text', '-metadata:s:s:0', 'language=kor',
                    '-disposition:s:0', '0', '-t', str(duration), '-movflags', '+faststart', str(candidate)],
                   cwd=root, check=True)
    candidate.replace(final)
    print('FIELD FILES 8화 영상과 음향·선택 자막 연결하는 단계 :: ', final, final.stat().st_size, flush=True)

if stage == 'verify':
    targets = []
    for shot in plan:
        start = shot['start_frame']
        targets.extend([start+2, start+shot['frames']//2, start+shot['frames']-3])
    filt = '+'.join(f'eq(n,{frame})' for frame in targets)
    review = cache / 'final_frames'
    review.mkdir(exist_ok=True)
    existing = sorted(review.glob('*.jpg'))
    for path in existing:
        path.unlink()
    log = cache / 'final_decode_01.log'
    with log.open('w', encoding='utf-8') as out:
        result = subprocess.run([ff, '-nostdin', '-y', '-hide_banner', '-nostats', '-xerror', '-err_detect', 'explode',
                                 '-threads', '8', '-i', str(final), '-filter_complex_threads', '3',
                                 '-filter_complex', f"[0:v]select='{filt}',scale=1024:576[review]",
                                 '-map', '[review]', '-fps_mode', 'vfr', '-q:v', '3', str(review / '%04d.jpg'),
                                 '-map', '0:a:0', '-f', 'null', '-'], stdout=out, stderr=out)
    info = log.read_text(encoding='utf-8')
    assert result.returncode == 0, info[-3000:]
    assert 'Duration: 00:14:00.00' in info and re.search(r'Stream.*Video: h264.*3840x2160.*30 fps', info)
    assert 'Audio: aac' in info and 'Subtitle: mov_text' in info
    assert len(list(review.glob('*.jpg'))) == 3 * len(plan)
    counts = subprocess.run([ff, '-nostdin', '-hide_banner', '-nostats', '-i', str(final), '-map', '0:v:0',
                             '-c', 'copy', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', check=True)
    count = int(re.findall(r'frame=\s*(\d+)', counts.stderr)[-1])
    assert count == fps * duration, count
    comparisons = []
    sample = (320, 180)
    for i, shot in enumerate(plan):
        name = shot['id']
        reference = ImageOps.fit(Image.open(root / shot['image']).convert('L'), (880, 495), Image.Resampling.LANCZOS)
        for k, frame in enumerate(targets[i*3:(i+1)*3]):
            index = i * 3 + k + 1
            still = Image.open(review / f'{index:04d}.jpg').convert('L').resize(sample, Image.Resampling.LANCZOS)
            f = (frame-shot['start_frame']) / max(1, shot['frames']-1)
            fade = name == 'ending' and k in (0, 2) or shot['motion'] == 'final_push' and k == 2
            ease = (1 - math.cos(math.pi * f)) / 2
            z, x, y = 1.0, .5, .44
            if shot['motion'] in ('push', 'final_push'):
                z = 1.006+.026*ease
            elif shot['motion'] == 'tilt':
                z, y = 1.095-.084*ease, .73-.45*ease
            elif shot['motion'] == 'slide':
                z, x = 1.033, .18+.64*ease
            elif shot['motion'] == 'crop':
                z = 1.045
            w, h = reference.size
            left, top = x*(1-1/z)*w, y*(1-1/z)*h
            expected = reference.resize(sample, Image.Resampling.LANCZOS,
                                        box=(left, top, left+w/z, top+h/z))
            similarity = None
            if not fade:
                target = np.asarray(expected, dtype=np.float32).ravel()
                decoded = np.asarray(still, dtype=np.float32).ravel()
                similarity = round(float(np.corrcoef(target, decoded)[0, 1]), 4)
                assert similarity >= .96, (name, frame, similarity)
            comparisons.append({'cut': name, 'frame': frame, 'source_match': similarity,
                                'fade_frame': fade, 'sample': f'final_frames/{index:04d}.jpg'})
    (cache / 'encoded_frame_review_01.json').write_text(
        json.dumps(comparisons, ensure_ascii=False, indent=2), encoding='utf-8')
    subtitles = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
    speech_gap = max(v['start'] - u['end'] for u, v in zip(subtitles, subtitles[1:]))
    asr_data = json.loads((cache / 'asr_review_01.json').read_text(encoding='utf-8'))
    record = {'episode': 8, 'duration_seconds': duration, 'body_seconds': ending_start,
              'video_bytes': final.stat().st_size, 'scenes': len(p['scenes']), 'story_images': len(plan)-1,
              'numbered_screens': sum(len(scene['pictures']) for scene in p['scenes']),
              'frame_samples': len(targets), 'frame_count': count, 'format': '3840×2160 30FPS H.264/AAC',
              'caption_cues': len(subtitles), 'maximum_caption_gap_seconds': round(speech_gap, 3),
              'speech_review': {'local_recognized_scenes': len(asr_data), 'maximum_measured_quiet_seconds':
                                max(item['quiet_seconds'] for item in asr_data),
                                'direct_listening': False},
              'voice': {'name': p['voice']['name'], 'pitch': p['voice']['pitch'], 'baseline_rate': '-8%'},
              'original_script': 'source_script_01.txt', 'visual_timeline': 'timeline_01.json',
              'source_sha256': hashlib.sha256((root / 'source_script_01.txt').read_bytes()).hexdigest(),
              'narration_timing': '.production/narration_timing_01.json',
              'prompts': 'prompts/image_prompts_01.json', 'character_masters': p['character_masters'],
              'character_master_sha256': {name: hashlib.sha256((base / path).read_bytes()).hexdigest()
                                          for name, path in p['character_masters'].items()},
              'subtitles': 'selectable Korean subtitle track and SRT',
              'image_generation': 'built-in image_gen', 'audio_and_video_decoded': True}
    (root / 'production_record_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 8화 영상과 음향 전체 디코딩하는 단계 :: ', len(targets), final.stat().st_size, flush=True)

if stage == 'publish':
    assert final.exists() and thumbnail.exists() and (root / 'production_record_01.json').exists()
    title = html.escape(p['title'])
    meta = '14분 00초 · 3840×2160 · 30 FPS · H.264/AAC'
    link_pairs = [
        (final.name, '완성 영상 MP4'), (thumbnail.name, '썸네일 PNG'), ('subtitles_01.srt', '동기화 자막 SRT'),
        ('narration_01.mp3', '나레이션 MP3'), ('audio_mix_01.mp3', '음향 믹스 MP3'),
        ('../source_script_01.txt', '제공 원문'), ('../timeline_01.json', '컷별 타임라인'),
        ('../prompts/image_prompts_01.json', '이미지 생성 프롬프트'), ('../production_record_01.json', '제작 및 검수 기록')
    ]
    nav = ''.join(f'<a href="{path}"{" download" if not path.startswith("../") else ""}>{label}</a>' for path, label in link_pairs)
    page = ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><style>'
            'body{margin:0;background:#10161b;color:#eff3f6;font:16px/1.6 "Malgun Gothic",sans-serif}'
            'main{max-width:1040px;margin:auto;padding:24px}h1{line-height:1.25;margin-top:14px}'
            'video,img{width:100%;height:auto;display:block}video{background:#090b0e}nav{margin:20px 0;display:flex;gap:18px;flex-wrap:wrap}'
            'a{color:#c1d9ee}figure{max-width:510px;margin:20px 0}figcaption{margin-top:6px}.meta{color:#bfccd5}'
            f'</style></head><body><main><h1>{title}</h1><p class="meta">{meta}</p>'
            f'<video controls preload="metadata" playsinline src="{final.name}" poster="{thumbnail.name}">'
            '<track kind="subtitles" src="subtitles_01.vtt" srclang="ko" label="한국어"></video>'
            f'<nav>{nav}</nav><figure><a href="{thumbnail.name}" download><img src="{thumbnail.name}" alt="EP.08 썸네일"></a>'
            '<figcaption>썸네일</figcaption></figure></main></body></html>')
    (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
    (exports / '00_LATEST.txt').write_text(f"{p['title']}\n{meta}\n{final.name}\n{thumbnail.name}\n00_LATEST.html\n", encoding='utf-8')
    print('FIELD FILES 8화 영상·썸네일 다운로드 연결하는 단계 :: ', exports / '00_LATEST.html', flush=True)

