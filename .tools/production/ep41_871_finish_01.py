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
options = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_871_ep41'
exports = root / 'exports'
cache = root / '.production/video_trial_01'
ff = base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
for folder in (cache, cache / 'clips', cache / 'review', exports):
    folder.mkdir(parents=True, exist_ok=True)
target = exports / 'EP41_SCP871_trial_01.mp4'
safe = [100, 300, 880, 1220]

if options.stage == 'prepare':
    alignment = json.loads((root / '.production/voice_trial_01/alignment_01.json').read_text(encoding='utf-8'))
    caption_groups = [
        ['재단에는 케이크를 남김없이', '먹어야 하는 격리실이 있습니다'],
        ['SCP871 자가복구 케이크입니다'],
        ['겉보기에는 평범한 케이크입니다'],
        ['사람이 먹어도', '특별한 이상은 없습니다'],
        ['하지만 다 먹고 나면', '약 스물네 시간 뒤', '근처에 비슷한', '케이크가 나타납니다'],
        ['태우거나 부숴도 소용없습니다'],
        ['사람이 먹는 것 외의 방법으로', '크게 훼손하면 즉시 복구됩니다'],
        ['진짜 문제는', '먹지 않고 남겼을 때입니다'],
        ['전체의 십 퍼센트를', '넘게 남기면', '하루 뒤 새 케이크가', '하나 더 생깁니다'],
        ['남은 것도 사라지지 않습니다'],
        ['그대로 두면', '두 개가 네 개로', '네 개가 여덟 개로 늘어납니다'],
        ['그래서 재단은', '케이크가 나타날 때마다', 'D계급 인원 세 명을', '방에 들여보냅니다'],
        ['제한 시간은 한 시간입니다'],
        ['식사가 끝나도', '바로 나갈 수는 없습니다'],
        ['접시와 방을 검사하고', '남은 조각이 없는지', '확인해야 합니다'],
        ['한 개라도 통제 밖에서', '늘어나기 시작하면', '팔십 일 안에', '지구가 사람이 살 수 없는 곳이', '될 수 있습니다'],
        ['재단의 추산입니다'],
        ['그래서 오늘도', '누군가는 이 케이크를', '끝까지 먹어야 합니다'],
    ]
    assert len(caption_groups) == len(alignment['sentences'])
    font = ImageFont.truetype(font_path, 84)
    drawing = ImageDraw.Draw(Image.new('L', (1080, 1920)))
    captions = []
    offset = .20
    for sentence, chunks in zip(alignment['sentences'], caption_groups):
        cursor = sentence['character_start']
        for chunk in chunks:
            normalized = re.sub('[^가-힣A-Za-z0-9]', '', chunk.replace('SCP871', '에스씨피팔칠일').replace('D계급', '디계급')).lower()
            assert alignment['expected'][cursor:cursor + len(normalized)] == normalized, chunk
            words = chunk.split()
            if font.getlength(chunk) <= 742:
                lines = [chunk]
            else:
                candidates = []
                for split in range(1, len(words)):
                    left, right = ' '.join(words[:split]), ' '.join(words[split:])
                    if max(font.getlength(left), font.getlength(right)) <= 742:
                        candidates.append((abs(font.getlength(left) - font.getlength(right)), [left, right]))
                assert candidates, chunk
                lines = min(candidates, key=lambda item: item[0])[1]
            bounds = []
            for index, line in enumerate(lines):
                y = 1202 - (len(lines) - 1 - index) * 103
                box = drawing.textbbox((490, y), line, font=font, anchor='mb', stroke_width=6)
                assert box[0] >= 100 and box[2] + 2 <= 880 and box[1] >= 300 and box[3] + 2 <= 1220, (line, box)
                bounds.append(list(box))
            start = max(0, alignment['character_starts'][cursor] - .025) + offset
            end = alignment['character_ends'][cursor + len(normalized) - 1] + .10 + offset
            captions.append({'scene': sentence['scene'], 'start': start, 'end': end, 'lines': lines, 'bounds': bounds, 'font_size': 84})
            cursor += len(normalized)
        assert cursor == sentence['character_end']
    for left, right in zip(captions, captions[1:]):
        left['end'] = min(left['end'], right['start'] - .015)
        assert left['end'] > left['start'], left
    voice_path = exports / 'EP41_SCP871_narration_trial_01.mp3'
    speech = np.frombuffer(subprocess.check_output([str(ff), '-nostdin', '-v', 'error', '-i', str(voice_path), '-ac', '1', '-ar', '48000', '-f', 'f32le', '-']), dtype=np.float32)
    body_frames = math.ceil((len(speech) / 48000 + offset) * 30)
    total_frames = body_frames + 120
    count = total_frames * 1600
    mix = np.zeros(count, dtype=np.float32)
    first = round(offset * 48000)
    mix[first:first + len(speech)] = speech * .93
    seconds = np.arange(count, dtype=np.float32) / 48000
    duration = total_frames / 30
    ambience = np.sin(2 * np.pi * 55 * seconds) * .0006 + np.sin(2 * np.pi * 110.03 * seconds) * .00018
    envelope = np.minimum(seconds / .8, 1) * np.minimum(np.maximum(duration - seconds, 0) / 1.0, 1)
    mix += ambience * envelope
    assert np.max(np.abs(mix)) < .95
    with wave.open(str(root / 'audio/mix_trial_01.wav'), 'wb') as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(48000)
        output.writeframes(np.column_stack([mix, mix]).clip(-1, 1).astype(np.float64).__mul__(32767).astype('<i2').tobytes())
    s = alignment['sentences']
    events = [(0, 1), (s[4]['start'] + offset, 2), (s[4]['end'] - 1.4 + offset, 1), (s[5]['start'] + offset, 3), (s[6]['end'] - .55 + offset, 1), (s[7]['start'] + offset, 4), (s[8]['end'] - 1.1 + offset, 5), (s[11]['start'] + offset, 6), (s[13]['start'] + offset, 7), (s[15]['start'] + offset, 8), (s[17]['start'] + offset, 1)]
    shots = []
    for index, (start, image_id) in enumerate(events):
        begin = round(start * 30)
        finish = round(events[index + 1][0] * 30) if index + 1 < len(events) else body_frames
        image_name = f'shot_{image_id:02d}_02.png' if image_id in (6, 7) else f'shot_{image_id:02d}_01.png'
        zoom = 1.08 if image_id == 6 else 1.20 if image_id == 7 else 1.0
        shots.append({'index': index + 1, 'image_id': image_id, 'image': 'images/' + image_name, 'start_frame': begin, 'frames': finish - begin, 'start': begin / 30, 'end': finish / 30, 'fixed_zoom': zoom, 'camera_anchor': 'bottom' if image_id in (6, 7) else 'center'})
    ending = Image.new('RGB', (1080, 1920), 'black')
    logo = Image.open(base / '.tools/production/field_files/common_01/scp_logo_01.png').convert('RGBA')
    logo = ImageOps.contain(logo, (280, 280), Image.Resampling.LANCZOS)
    ending.paste(logo, (490 - logo.width // 2, 345), logo)
    draw = ImageDraw.Draw(ending)
    entries = [('SCP-871', 705, 100, 'white'), ('SELF-REPLACING CAKE', 835, 43, 'white'), ('OBJECT CLASS: KETER', 925, 43, '#eb655f'), ('SECURE. CONTAIN. PROTECT.', 1035, 32, 'white'), ('확보. 격리. 보호.', 1120, 34, 'white')]
    ending_bounds = []
    for value, y, size, color in entries:
        face = ImageFont.truetype(font_path, size)
        box = draw.textbbox((490, y), value, font=face, anchor='mt')
        assert box[0] >= 100 and box[2] <= 880 and box[1] >= 300 and box[3] <= 1220, (value, box)
        draw.text((490, y), value, font=face, fill=color, anchor='mt')
        ending_bounds.append({'text': value, 'bounds': list(box)})
    ending.save(root / 'images/ending_01.png')
    ass = '[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Caption,Malgun Gothic,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,2,100,200,718,1\nStyle: Label,Malgun Gothic,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,3,1,8,100,200,320,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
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
    forecast = next(shot for shot in shots if shot['image_id'] == 8)
    times = []
    for second in (forecast['start'], forecast['end']):
        cs = round(second * 100)
        times.append(f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}')
    ass += f'Dialogue: 1,{times[0]},{times[1]},Label,,0,0,0,,{{\\an8\\pos(490,340)}}확산 예측\n'
    (exports / 'subtitles_trial_01.ass').write_text(ass, encoding='utf-8')
    (exports / 'subtitles_trial_01.srt').write_text('\n'.join(srt), encoding='utf-8')
    timeline = {'episode': 41, 'fps': 30, 'width': 1080, 'height': 1920, 'body_frames': body_frames, 'total_frames': total_frames, 'duration_seconds': duration, 'audio_offset': offset, 'voice_duration_seconds': len(speech) / 48000, 'audio_source': voice_path.relative_to(base).as_posix(), 'audio_sha256': hashlib.sha256(voice_path.read_bytes()).hexdigest(), 'captions': captions, 'shots': shots, 'ending_bounds': ending_bounds, 'safe_area': safe, 'continuous_voice_preserved': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False, 'voice_status': 'recreated Qwen3 VoiceDesign trial, original EP40 reference unavailable'}
    (cache / 'timeline_01.json').write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP41 실제 음성에 장면과 두 줄 자막을 맞추는 단계 :: ', round(duration, 3), len(captions), len(shots), flush=True)

if options.stage == 'render':
    timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))
    shots = timeline['shots'] + [{'index': 12, 'image_id': 0, 'image': 'images/ending_01.png', 'frames': 120, 'fixed_zoom': 1.0, 'camera_anchor': 'center'}]
    clips = []
    for shot in shots:
        clip = cache / 'clips' / f"clip_{shot['index']:02d}_01.mp4"
        clips.append(clip)
        if clip.exists():
            continue
        width = math.ceil(1080 * shot['fixed_zoom'] / 2) * 2
        height = math.ceil(1920 * shot['fixed_zoom'] / 2) * 2
        y = 'ih-1920' if shot['camera_anchor'] == 'bottom' else '(ih-1920)/2'
        filters = f'scale={width}:{height}:force_original_aspect_ratio=increase,crop=1080:1920:(iw-1080)/2:{y},setsar=1,fps=30'
        if shot['image_id'] == 0:
            filters += ',fade=t=in:st=0:d=0.25,fade=t=out:st=3.5:d=0.5'
        command = [str(ff), '-nostdin', '-y', '-v', 'error', '-loop', '1', '-framerate', '30', '-i', str(root / shot['image']), '-vf', filters, '-frames:v', str(shot['frames']), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-threads', '4', str(clip)]
        subprocess.run(command, check=True)
        print('EP41 장면 영상을 인코딩하는 단계 :: ', shot['index'], shot['frames'], flush=True)
    concat = cache / 'concat_01.txt'
    concat.write_text('\n'.join("file '" + path.as_posix() + "'" for path in clips) + '\n', encoding='utf-8')
    background = cache / 'background_01.mp4'
    subprocess.run([str(ff), '-nostdin', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat), '-c', 'copy', str(background)], check=True)
    filters = "ass=exports/subtitles_trial_01.ass:fontsdir='C\\:/Windows/Fonts'"
    command = [str(ff), '-nostdin', '-y', '-v', 'error', '-i', str(background), '-i', str(root / 'audio/mix_trial_01.wav'), '-vf', filters, '-map', '0:v:0', '-map', '1:a:0', '-frames:v', str(timeline['total_frames']), '-r', '30', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-threads', '4', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(target)]
    with (cache / 'final_encode_01.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=root, stdout=log, stderr=log, check=True)
    if target.stat().st_size > 50_000_000:
        command[command.index('-crf'):command.index('-crf') + 2] = ['-b:v', str(math.floor(46_000_000 * 8 / timeline['duration_seconds'] - 192000))]
        with (cache / 'final_encode_size_01.log').open('w', encoding='utf-8') as log:
            subprocess.run(command, cwd=root, stdout=log, stderr=log, check=True)
    assert target.stat().st_size <= 50_000_000
    print('EP41 자막과 연속 음성을 합치는 단계 :: ', target, target.stat().st_size, flush=True)

if options.stage == 'verify':
    timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))
    subprocess.run([str(ff), '-nostdin', '-v', 'error', '-i', str(target), '-f', 'null', '-'], check=True)
    source_rows = timeline['shots'] + [{'index': 12, 'start': timeline['body_frames'] / 30, 'end': timeline['duration_seconds']}]
    frames = []
    for shot in source_rows:
        for point, seconds in [('start', shot['start'] + .10), ('middle', (shot['start'] + shot['end']) / 2), ('end', shot['end'] - .10)]:
            path = cache / 'review' / f"shot_{shot['index']:02d}_{point}_01.png"
            subprocess.run([str(ff), '-nostdin', '-y', '-v', 'error', '-ss', str(seconds), '-i', str(target), '-frames:v', '1', str(path)], check=True)
            image = Image.open(path)
            assert image.size == (1080, 1920)
            frames.append({'shot': shot['index'], 'position': point, 'time': seconds, 'path': path.relative_to(root).as_posix()})
    for index, cue in enumerate(timeline['captions'], 1):
        seconds = (cue['start'] + cue['end']) / 2
        path = cache / 'review' / f'caption_{index:02d}_01.png'
        subprocess.run([str(ff), '-nostdin', '-y', '-v', 'error', '-ss', str(seconds), '-i', str(target), '-frames:v', '1', str(path)], check=True)
        assert Image.open(path).size == (1080, 1920)
    report = {'video': target.relative_to(base).as_posix(), 'file_bytes': target.stat().st_size, 'duration_seconds': timeline['duration_seconds'], 'width': 1080, 'height': 1920, 'fps': 30, 'full_decode_passed': True, 'subtitle_font_size': 84, 'subtitle_bounds_passed': all(100 <= box[0] and box[2] + 2 <= 880 and 300 <= box[1] and box[3] + 2 <= 1220 for cue in timeline['captions'] for box in cue['bounds']), 'caption_frames': len(timeline['captions']), 'composition_frames': frames, 'continuous_voice_preserved': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False, 'exact_ep40_voice_match_verified': False}
    (cache / 'output_review_01.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP41 영상과 자막 오류를 확인하는 단계 :: ', report['full_decode_passed'], report['subtitle_bounds_passed'], len(frames), flush=True)

if options.stage == 'publish':
    timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))
    thumbnail_source = root / 'images/thumbnail_generated_02.png'
    thumbnail = ImageOps.fit(Image.open(thumbnail_source).convert('RGB'), (1080, 1920), method=Image.Resampling.LANCZOS)
    thumbnail.save(exports / 'EP41_SCP871_thumbnail_01.png')
    title = 'EP41 SCP 기밀 다큐멘터리 | SCP-871 자가복구 케이크'
    duration = timeline['duration_seconds']
    page = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<style>body{{margin:0;background:#10181c;color:#edf1f2;font:16px/1.6 'Malgun Gothic',sans-serif}}main{{max-width:1080px;margin:auto;padding:28px 20px}}h1{{font-size:28px}}.grid{{display:grid;grid-template-columns:minmax(0,460px) minmax(0,1fr);gap:30px}}video{{width:100%;max-height:82vh;background:black;border-radius:12px}}a{{color:#f9d677}}.button{{display:inline-block;padding:10px 15px;background:#26343c;margin:5px 8px 5px 0;border-radius:7px;text-decoration:none}}audio{{width:100%}}img{{width:100%;max-width:300px;border-radius:10px}}.muted{{color:#adbcc5}}@media(max-width:700px){{.grid{{grid-template-columns:1fr}}}}</style></head>
<body><main><p class="muted">EP41 · 재합성 음색 시안 · {duration:.2f}초</p><h1>{html.escape(title)}</h1><div class="grid"><section>
<video controls playsinline preload="metadata" poster="EP41_SCP871_thumbnail_01.png"><source src="EP41_SCP871_trial_01.mp4" type="video/mp4"><track kind="captions" srclang="ko" label="한국어"></video>
<a class="button" href="EP41_SCP871_trial_01.mp4" download>영상 다운로드</a></section><section><p>먹지 않고 남긴 케이크가 다시 늘어나는 격리 기록입니다.</p>
<p class="muted">Qwen3 VoiceDesign으로 전체 원고를 한 번에 합성한 음색 시안입니다. 40화 기준 원본이 없어 동일 음색 대조는 하지 못했습니다. 자동 원고 대조를 수행했으며 직접 청취 검수는 완료하지 않았습니다.</p>
<p>나레이션 원음</p><audio controls preload="metadata" src="EP41_SCP871_narration_trial_01.mp3"></audio>
<a class="button" href="EP41_SCP871_narration_trial_01.mp3" download>나레이션 MP3</a><a class="button" href="subtitles_trial_01.srt" download>한국어 SRT</a>
<p><a href="EP41_SCP871_thumbnail_01.png" download><img src="EP41_SCP871_thumbnail_01.png" alt="EP41 자가복구 케이크 썸네일"></a></p><a class="button" href="EP41_SCP871_thumbnail_01.png" download>세로 썸네일</a><a class="button" href="upload_text_01.txt" download>업로드 문구</a>
<p class="muted">원작: <a href="https://scp-wiki.wikidot.com/scp-871">SCP-871</a> · Seibai · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></section></div></main></body></html>'''
    (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
    print('EP41 영상과 음성 재생 페이지를 저장하는 단계 :: ', exports / '00_LATEST.html', flush=True)
