import argparse
import hashlib
import html
import json
import math
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['prepare', 'render', 'verify', 'publish'])
parser.add_argument('--episode', type=int)
options = parser.parse_args()
base = Path(__file__).resolve().parents[2]
ff = base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
for project_path in sorted((base / 'scp_document/shorts').glob('insta_scp_*_ep*/project_01.json')):
    project = json.loads(project_path.read_text(encoding='utf-8'))
    if options.episode is not None and project['episode'] != options.episode:
        continue
    root = project_path.parent
    cache = root / '.production/video_01'
    exports = root / 'exports'
    for folder in (cache, cache / 'clips', cache / 'review'):
        folder.mkdir(parents=True, exist_ok=True)
    prefix = f"INSTA_EP{project['episode']}_SCP{project['scp']}"
    target = exports / (prefix + '_01.mp4')
    audio_revision = project.get('audio_revision', 1)
    narration = exports / (prefix + f'_narration_{audio_revision:02d}.mp3')

    if options.stage == 'prepare':
        alignment = json.loads((root / '.production/alignment_01.json').read_text(encoding='utf-8'))
        font = ImageFont.truetype(font_path, 84)
        drawing = ImageDraw.Draw(Image.new('L', (1080, 1920)))
        captions = []
        offset = 4 / 30
        for row in alignment['utterances']:
            cursor = row['character_start']
            for chunk in row['caption_chunks']:
                normalized = re.sub('[^가-힣A-Za-z0-9]', '', chunk.replace('SCP' + project['scp'], '에스씨피' + project['spoken_number'])).lower()
                assert alignment['expected'][cursor:cursor + len(normalized)] == normalized, (project['episode'], chunk)
                words = chunk.split()
                if font.getlength(chunk) <= 742:
                    lines = [chunk]
                else:
                    candidates = []
                    for split in range(1, len(words)):
                        left, right = ' '.join(words[:split]), ' '.join(words[split:])
                        if max(font.getlength(left), font.getlength(right)) <= 742:
                            candidates.append((abs(font.getlength(left) - font.getlength(right)), [left, right]))
                    assert candidates, (project['episode'], chunk)
                    lines = min(candidates, key=lambda value: value[0])[1]
                bounds = []
                for index, line in enumerate(lines):
                    y = 1202 - (len(lines) - 1 - index) * 103
                    box = drawing.textbbox((490, y), line, font=font, anchor='mb', stroke_width=6)
                    assert 100 <= box[0] and box[2] + 2 <= 880 and 300 <= box[1] and box[3] + 2 <= 1220, (line, box)
                    bounds.append(list(box))
                start = max(0, alignment['character_starts'][cursor] - .025) + offset
                end = alignment['character_ends'][cursor + len(normalized) - 1] + .10 + offset
                captions.append({'utterance': row['id'], 'start': start, 'end': end, 'lines': lines, 'bounds': bounds, 'font_size': 84})
                cursor += len(normalized)
            assert cursor == row['character_end']
        for left, right in zip(captions, captions[1:]):
            left['end'] = min(left['end'], right['start'] - .015)
            assert left['end'] > left['start'], left
        speech = np.frombuffer(subprocess.check_output([str(ff), '-nostdin', '-v', 'error', '-i', str(narration), '-ac', '1', '-ar', '48000', '-f', 'f32le', '-']), dtype=np.float32)
        body_frames = math.ceil((len(speech) / 48000 + offset) * 30)
        total_frames = body_frames + 120
        count = total_frames * 1600
        mix = np.zeros(count, dtype=np.float32)
        first = round(offset * 48000)
        mix[first:first + len(speech)] = speech * .93
        seconds = np.arange(count, dtype=np.float32) / 48000
        duration = total_frames / 30
        ambience = np.sin(2 * np.pi * 55 * seconds) * .00055 + np.sin(2 * np.pi * 110.03 * seconds) * .00015
        envelope = np.minimum(seconds / .5, 1) * np.minimum(np.maximum(duration - seconds, 0) / 1.0, 1)
        mix += ambience * envelope
        assert np.max(np.abs(mix)) < .95
        with wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(48000)
            output.writeframes((np.column_stack([mix, mix]).clip(-1, 1) * 32767).astype('<i2').tobytes())
        events = []
        for index, row in enumerate(alignment['utterances']):
            if not events or row['image_id'] != events[-1][1]:
                start = 0 if not index else max(alignment['utterances'][index - 1]['speech_end'], (alignment['utterances'][index - 1]['speech_end'] + row['speech_start']) / 2) + offset
                events.append((start, row['image_id']))
        shots = []
        for index, (start, image_id) in enumerate(events):
            begin = round(start * 30)
            finish = round(events[index + 1][0] * 30) if index + 1 < len(events) else body_frames
            image = root / 'images' / f'shot_{image_id:02d}_02.png'
            if not image.exists():
                image = root / 'images' / f'shot_{image_id:02d}_01.png'
            assert image.exists(), image
            zoom = 1.15 if project['episode'] == 39 and image_id == 2 else 1.25 if project['episode'] == 41 and image_id == 3 else 1.0
            anchor = 'bottom_right' if project['episode'] == 39 and image_id == 2 else 'bottom' if project['episode'] == 41 and image_id == 3 else 'center'
            shots.append({'index': index + 1, 'image_id': image_id, 'image': image.relative_to(root).as_posix(), 'start_frame': begin, 'frames': finish - begin, 'start': begin / 30, 'end': finish / 30, 'fixed_zoom': zoom, 'camera_anchor': anchor})
        ending = Image.new('RGB', (1080, 1920), 'black')
        logo = ImageOps.contain(Image.open(base / '.tools/production/field_files/common_01/scp_logo_01.png').convert('RGBA'), (280, 280), Image.Resampling.LANCZOS)
        ending.paste(logo, (490 - logo.width // 2, 345), logo)
        draw = ImageDraw.Draw(ending)
        color = '#88d4b2' if project['class'] == 'SAFE' else '#edc879'
        entries = [(f"SCP-{project['scp']}", 705, 100, 'white'), (project['english_title'].upper(), 835, 42, 'white'), ('OBJECT CLASS: ' + project['class'], 925, 43, color), ('SECURE. CONTAIN. PROTECT.', 1035, 32, 'white'), ('확보. 격리. 보호.', 1120, 34, 'white')]
        ending_bounds = []
        for text, y, size, color in entries:
            face = ImageFont.truetype(font_path, size)
            box = draw.textbbox((490, y), text, font=face, anchor='mt')
            assert box[0] >= 100 and box[2] <= 880 and box[1] >= 300 and box[3] <= 1220
            draw.text((490, y), text, font=face, fill=color, anchor='mt')
            ending_bounds.append({'text': text, 'bounds': list(box)})
        ending.save(root / 'images/ending_01.png')
        ass = '[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Caption,Malgun Gothic,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,2,100,200,718,1\nStyle: Opening,Malgun Gothic,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,3,1,8,100,200,320,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
        srt = []
        for index, cue in enumerate(captions, 1):
            ass_times, srt_times = [], []
            for second in (cue['start'], cue['end']):
                cs, ms = round(second * 100), round(second * 1000)
                ass_times.append(f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}')
                srt_times.append(f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}')
            assert all(re.fullmatch('[가-힣A-Za-z0-9 ]+', line) for line in cue['lines'])
            value = r'\N'.join(cue['lines'])
            ass += f'Dialogue: 0,{ass_times[0]},{ass_times[1]},Caption,,0,0,0,,{{\\an2\\pos(490,1202)}}{value}\n'
            srt.append(f'{index}\n{srt_times[0]} --> {srt_times[1]}\n' + '\n'.join(cue['lines']) + '\n')
        opening_end = shots[0]['end']
        cs = round(opening_end * 100)
        stop = f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}'
        ass += f"Dialogue: 1,0:00:00.00,{stop},Opening,,0,0,0,,{{\\an8\\pos(490,340)}}사건 기록 EP{project['episode']}\n"
        (exports / 'subtitles_01.ass').write_text(ass, encoding='utf-8')
        (exports / 'subtitles_01.srt').write_text('\n'.join(srt), encoding='utf-8')
        timeline = {'episode': project['episode'], 'width': 1080, 'height': 1920, 'fps': 30, 'duration_seconds': duration, 'body_frames': body_frames, 'total_frames': total_frames, 'opening_seconds': opening_end, 'opening_not_forced_to_three_seconds': True, 'audio_offset': offset, 'narration': narration.relative_to(root).as_posix(), 'reference_sha256': project['reference_sha256'], 'captions': captions, 'shots': shots, 'ending_bounds': ending_bounds, 'safe_area': project['safe_area'], 'continuous_voice_preserved': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False}
        (cache / 'timeline_01.json').write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('인스타 실제 발화와 자연스러운 도입을 배치하는 단계 :: ', project['episode'], round(duration, 2), round(opening_end, 2), len(captions), flush=True)

    if options.stage == 'render':
        timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))
        shots = timeline['shots'] + [{'index': len(timeline['shots']) + 1, 'image_id': 0, 'image': 'images/ending_01.png', 'frames': 120, 'fixed_zoom': 1.0, 'camera_anchor': 'center'}]
        clips = []
        for shot in shots:
            clip = cache / 'clips' / f"clip_{shot['index']:02d}_01.mp4"
            clips.append(clip)
            width, height = math.ceil(1080 * shot['fixed_zoom'] / 2) * 2, math.ceil(1920 * shot['fixed_zoom'] / 2) * 2
            x = 'iw-1080' if shot['camera_anchor'].endswith('right') else '(iw-1080)/2'
            y = 'ih-1920' if shot['camera_anchor'].startswith('bottom') else '(ih-1920)/2'
            filters = f'scale={width}:{height}:force_original_aspect_ratio=increase,crop=1080:1920:{x}:{y},setsar=1,fps=30'
            if shot['image_id'] == 0:
                filters += ',fade=t=in:st=0:d=0.25,fade=t=out:st=3.5:d=0.5'
            subprocess.run([str(ff), '-nostdin', '-y', '-v', 'error', '-loop', '1', '-framerate', '30', '-i', str(root / shot['image']), '-vf', filters, '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-threads', '4', str(clip)], check=True)
        concat = cache / 'concat_01.txt'
        concat.write_text('\n'.join("file '" + p.as_posix() + "'" for p in clips) + '\n', encoding='utf-8')
        background = cache / 'background_01.mp4'
        subprocess.run([str(ff), '-nostdin', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat), '-c', 'copy', str(background)], check=True)
        command = [str(ff), '-nostdin', '-y', '-v', 'error', '-i', str(background), '-i', str(root / 'audio/mix_01.wav'), '-vf', "ass=exports/subtitles_01.ass:fontsdir='C\\:/Windows/Fonts'", '-map', '0:v:0', '-map', '1:a:0', '-frames:v', str(timeline['total_frames']), '-r', '30', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-threads', '4', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(target)]
        with (cache / 'encode_01.log').open('w', encoding='utf-8') as log:
            subprocess.run(command, cwd=root, stdout=log, stderr=log, check=True)
        if target.stat().st_size > 50_000_000:
            at = command.index('-crf')
            command[at:at + 2] = ['-b:v', str(math.floor(46_000_000 * 8 / timeline['duration_seconds'] - 192000))]
            subprocess.run(command, cwd=root, check=True)
        assert target.stat().st_size <= 50_000_000
        print('인스타 자막 삽입 영상을 저장하는 단계 :: ', project['episode'], target.stat().st_size, flush=True)

    if options.stage == 'verify':
        timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))
        subprocess.run([str(ff), '-nostdin', '-v', 'error', '-i', str(target), '-f', 'null', '-'], check=True)
        samples = []
        all_shots = timeline['shots'] + [{'index': len(timeline['shots']) + 1, 'start': timeline['body_frames'] / 30, 'end': timeline['duration_seconds']}]
        for shot in all_shots:
            for position, second in [('start', shot['start'] + .10), ('middle', (shot['start'] + shot['end']) / 2), ('end', shot['end'] - .10)]:
                samples.append({'kind': 'composition', 'shot': shot['index'], 'position': position, 'frame': round(second * 30)})
        for index, cue in enumerate(timeline['captions'], 1):
            samples.append({'kind': 'caption', 'cue': index, 'frame': round((cue['start'] + cue['end']) / 2 * 30)})
        frames = sorted(set(item['frame'] for item in samples))
        selection = '+'.join(f'eq(n\\,{number})' for number in frames)
        pattern = cache / 'review/frame_%03d_01.png'
        subprocess.run([str(ff), '-nostdin', '-y', '-v', 'error', '-i', str(target), '-vf', 'select=' + selection, '-fps_mode', 'passthrough', '-frames:v', str(len(frames)), str(pattern)], check=True)
        for item in samples:
            item['path'] = 'review/frame_' + f"{frames.index(item['frame']) + 1:03d}" + '_01.png'
            assert Image.open(cache / item['path']).size == (1080, 1920)
        cue_frames = sorted(set(round((cue['start'] + cue['end']) / 2 * 30) for cue in timeline['captions']))
        selection = '+'.join(f'eq(n\\,{number})' for number in cue_frames)
        pattern = cache / 'review/mask_%03d_01.png'
        filters = "format=rgba,ass=exports/subtitles_01.ass:fontsdir='C\\:/Windows/Fonts',select=" + selection
        subprocess.run([str(ff), '-nostdin', '-y', '-v', 'error', '-f', 'lavfi', '-i', f"color=c=magenta:s=1080x1920:r=30:d={timeline['duration_seconds']}", '-vf', filters, '-fps_mode', 'passthrough', '-frames:v', str(len(cue_frames)), str(pattern)], cwd=root, check=True)
        native_bounds = []
        for index, frame_number in enumerate(cue_frames, 1):
            pixels = np.asarray(Image.open(cache / 'review' / f'mask_{index:03d}_01.png').convert('RGB')).astype(np.int16)
            ys, xs = np.nonzero(np.max(np.abs(pixels - pixels[0, 0]), axis=2) > 4)
            assert len(xs), (project['episode'], frame_number)
            box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
            assert 100 <= box[0] and box[2] <= 880 and 300 <= box[1] and box[3] <= 1220, (project['episode'], box)
            native_bounds.append({'frame': frame_number, 'bounds': box})
        report = {'episode': project['episode'], 'file_bytes': target.stat().st_size, 'duration_seconds': timeline['duration_seconds'], 'opening_seconds': timeline['opening_seconds'], 'full_decode_passed': True, 'native_subtitle_bounds_passed': True, 'native_subtitle_bounds': native_bounds, 'samples': samples, 'continuous_voice_preserved': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False}
        (cache / 'output_review_01.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('인스타 실제 영상과 자막의 오류를 확인하는 단계 :: ', project['episode'], len(samples), len(native_bounds), True, flush=True)

    if options.stage == 'publish':
        timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))
        source = root / 'images/thumbnail_generated_02.png'
        if not source.exists():
            source = root / 'images/thumbnail_generated_01.png'
        ImageOps.fit(Image.open(source).convert('RGB'), (1080, 1920), method=Image.Resampling.LANCZOS).save(exports / (prefix + '_thumbnail_01.png'))
        title = html.escape(project['title'])
        page = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>body{{margin:0;background:#10181c;color:#eef2f4;font:16px/1.6 'Malgun Gothic',sans-serif}}main{{max-width:1000px;margin:auto;padding:24px}}.grid{{display:grid;grid-template-columns:minmax(0,440px) 1fr;gap:28px}}video{{width:100%;max-height:82vh;background:black}}audio{{width:100%}}a{{color:#f2d27e}}img{{max-width:260px;width:100%}}.button{{display:inline-block;padding:9px 13px;background:#263840;border-radius:6px;margin:6px 8px 6px 0;text-decoration:none}}.muted{{color:#b3c2cb}}@media(max-width:700px){{.grid{{grid-template-columns:1fr}}}}</style></head><body><main><p class="muted">인스타 별도편 EP{project['episode']} · {timeline['duration_seconds']:.2f}초</p><h1>{title}</h1><div class="grid"><section><video controls playsinline preload="metadata" poster="{prefix}_thumbnail_01.png"><source src="{prefix}_01.mp4" type="video/mp4"></video><a class="button" href="{prefix}_01.mp4" download>영상 다운로드</a></section><section><p>{html.escape(project['description']).replace(chr(10), '<br>')}</p><p>나레이션</p><audio controls preload="metadata" src="{narration.name}"></audio><a class="button" href="{narration.name}" download>나레이션 MP3</a><a class="button" href="subtitles_01.srt" download>한국어 SRT</a><p><a href="{prefix}_thumbnail_01.png" download><img src="{prefix}_thumbnail_01.png" alt="{title} 썸네일"></a></p><a class="button" href="{prefix}_thumbnail_01.png" download>썸네일 다운로드</a><a class="button" href="upload_text_01.txt" download>업로드 문구</a><p class="muted">승인된 Qwen3 원음을 고정 기준으로 전체 원고를 연속 합성했습니다. 자동 원고 대조와 화면 검수를 수행했으며 직접 청취 검수는 완료하지 않았습니다.</p><p class="muted">원작: <a href="https://scp-wiki.wikidot.com/scp-{project['scp']}">SCP-{project['scp']}</a> · {html.escape(project['author'])} · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></section></div></main></body></html>'''
        (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
        print('인스타 결과물 링크를 파일로 저장하는 단계 :: ', project['episode'], exports / '00_LATEST.html', flush=True)
