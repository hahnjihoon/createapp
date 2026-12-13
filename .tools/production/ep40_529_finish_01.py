import argparse
import hashlib
import html
import json
import math
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageOps

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['art', 'prepare', 'preclips', 'clips', 'mux', 'verify', 'publish'])
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_529_ep40'
cache = root / '.production'
exports = root / 'exports'
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ff = imageio_ffmpeg.get_ffmpeg_exe()
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
font = ImageFont.truetype(font_path, 84)
fps = 30
sr = 48000
if (cache / 'timeline_01.json').exists():
    timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))

if args.stage == 'art':
    records = []
    for shot in project['shots']:
        original = Image.open(root / shot['image']).convert('RGB')
        fitted = ImageOps.fit(original, (1080, 1920), method=Image.Resampling.LANCZOS)
        transform = {1: (0, -110, 1.0), 2: (5, -89, .99), 3: (-65, -140, 1.0), 4: (0, -205, 1.0)}[shot['id']]
        dx, dy, scale = transform
        if scale != 1.0:
            fitted = fitted.resize((round(1080 * scale), round(1920 * scale)), Image.Resampling.LANCZOS)
        canvas = Image.new('RGB', (1080, 1920), '#000000')
        canvas.paste(fitted, (dx, dy))
        shade = np.zeros((1920, 1080, 4), dtype=np.uint8)
        shade[1400:1670, :, 3] = np.linspace(0, 255, 270, dtype=np.uint8)[:, None]
        shade[1670:, :, 3] = 255
        if shot['id'] == 3:
            shade[:, 940:1015, 3] = np.maximum(shade[:, 940:1015, 3], np.linspace(0, 255, 75, dtype=np.uint8)[None, :])
            shade[:, 1015:, 3] = 255
        if shot['id'] == 2:
            shade[:, 1030:, 3] = np.maximum(shade[:, 1030:, 3], np.linspace(0, 255, 50, dtype=np.uint8)[None, :])
        fitted = Image.alpha_composite(canvas.convert('RGBA'), Image.fromarray(shade)).convert('RGB')
        fitted.save(cache / f"shot_{shot['id']:02d}_base_01.png")
        records.append({'shot': shot['id'], 'source': shot['image'], 'source_size': original.size, 'output_size': [1080, 1920], 'aspect_ratio_preserved': True, 'placement': {'x': dx, 'y': dy, 'uniform_scale': scale}, 'camera_max_zoom': 1.02, 'camera_anchor': 'bottom center', 'original_visual_review': 'individual full-frame inspection: head, two forelegs, both paws, black terminal plane; scene 3 and 4 hand geometry inspected', 'missing_hindquarters': 'intentional SCP-529 anomaly; not an image defect'})
    thumb = ImageOps.fit(Image.open(root / project['shots'][0]['image']).convert('RGB'), (1080, 1920), method=Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', thumb.size)
    pixels = np.zeros((1920, 1080, 4), dtype=np.uint8)
    pixels[:450, :, 3] = np.linspace(130, 0, 450, dtype=np.uint8)[:, None]
    pixels[1350:, :, 3] = np.linspace(0, 205, 570, dtype=np.uint8)[:, None]
    thumb = Image.alpha_composite(thumb.convert('RGBA'), Image.fromarray(pixels)).convert('RGB')
    draw = ImageDraw.Draw(thumb)
    entries = [('EP40  SCP 기밀 다큐멘터리', 490, 185, 34, '#c2d4dc'), ('SCP-529', 490, 260, 78, '#ffffff'), ('반쪽고양이 조시', 490, 360, 57, '#dbb37c'), ('몸은 반쪽인데', 490, 1445, 98, '#ffffff'), ('멀쩡합니다', 490, 1570, 110, '#f2c36f')]
    bounds = []
    for text, x, y, size, color in entries:
        f = ImageFont.truetype(font_path, size)
        box = draw.textbbox((x, y), text, font=f, anchor='mt', stroke_width=4)
        assert box[0] >= 90 and box[2] <= 890 and box[1] >= 100 and box[3] <= 1740, (text, box)
        draw.text((x, y), text, font=f, fill=color, anchor='mt', stroke_width=4, stroke_fill='#071217')
        bounds.append({'text': text, 'bounds': box})
    thumb.save(exports / project['exports']['thumbnail'])
    ending = Image.new('RGB', (1080, 1920), '#030608')
    logo = Image.open(root / 'references/scp_logo_original_01.png').convert('RGBA').resize((200, 200), Image.Resampling.LANCZOS)
    ending.paste(logo, (390, 355), logo)
    draw = ImageDraw.Draw(ending)
    entries = [('SCP-529', 630, 78, '#ffffff'), ('JOSIE THE HALF-CAT', 750, 32, '#b9c7ca'), ('OBJECT CLASS', 885, 36, '#c7d4d8'), ('SAFE', 950, 72, '#8ec99b'), ('SECURE. CONTAIN. PROTECT.', 1125, 32, '#ffffff'), ('확보. 격리. 보호.', 1200, 36, '#ffffff'), ('SCP-529 · Unknown Author', 1490, 24, '#84969e'), ('scp-wiki.wikidot.com/scp-529', 1535, 23, '#84969e'), ('Adaptation · CC BY-SA 3.0', 1580, 23, '#84969e')]
    for text, y, size, color in entries:
        draw.text((490, y), text, font=ImageFont.truetype(font_path, size), fill=color, anchor='mt')
    ending.save(root / 'images/ending_01.png')
    (cache / 'art_review_01.json').write_text(json.dumps({'shots': records, 'thumbnail_bounds': bounds, 'generator': 'built-in image_gen', 'prompts': 'prompts/image_prompts_01.json', 'logo_source': 'https://scp-wiki.wdfiles.com/local--files/component:theme/logo.png'}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 장면과 썸네일을 구성하는 단계 :: ', len(records), flush=True)

if args.stage == 'prepare':
    aligned = json.loads((cache / 'aligned_01.json').read_text(encoding='utf-8'))
    voices = {}
    loudness = []
    for role in project['voices']:
        target = root / f'audio/{role}_normalized_01.wav'
        source = root / project['voices'][role].get('continuous_audio', f'audio/{role}_continuous_01.wav')
        result = subprocess.run([ff, '-nostdin', '-hide_banner', '-i', str(source), '-af', 'loudnorm=I=-19:TP=-2:LRA=8:print_format=json', '-f', 'null', '-'], capture_output=True, check=True)
        measurement = json.JSONDecoder().raw_decode('{' + result.stderr.decode('utf-8', errors='replace').rsplit('{', 1)[1])[0]
        gain_db = min(-19 - float(measurement['input_i']), -2 - float(measurement['input_tp']))
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(source), '-af', f'volume={gain_db:.6f}dB', '-ar', str(sr), '-ac', '1', '-c:a', 'pcm_f32le', str(target)], check=True)
        voices[role], rate = sf.read(target, dtype='float32')
        assert rate == sr
        loudness.append({'role': role, 'input': measurement, 'gain_db': gain_db, 'post_synthesis_speed_change': False})
    cues = []
    captions = []
    cursor = .12
    for index, row in enumerate(aligned['utterances']):
        audio = voices[row['voice']]
        lo = round(row['source_start'] * sr)
        hi = round(row['source_end'] * sr)
        piece = audio[lo:hi].copy()
        assert len(piece) > sr * .15
        cue = dict(row, start=cursor, end=cursor + len(piece) / sr)
        cues.append(cue)
        np.save(cache / f"utterance_{row['id']:02d}_01.npy", piece)
        for span in row['caption_spans']:
            words = span['text'].split()
            pending = [(words, span['source_start'], span['source_end'])]
            while pending:
                current, start, end = pending.pop(0)
                text = ' '.join(current)
                if font.getlength(text) <= 730:
                    lines = [text]
                else:
                    candidates = []
                    for split in range(1, len(current)):
                        left, right = ' '.join(current[:split]), ' '.join(current[split:])
                        width_left, width_right = font.getlength(left), font.getlength(right)
                        if max(width_left, width_right) <= 730:
                            candidates.append((abs(width_left - width_right), [left, right]))
                    if candidates:
                        lines = min(candidates, key=lambda value: value[0])[1]
                    else:
                        split = max(1, len(current) // 2)
                        weight = len(''.join(current[:split])) / len(''.join(current))
                        middle = start + (end - start) * weight
                        pending = [(current[:split], start, middle), (current[split:], middle, end)] + pending
                        continue
                begin = cursor + start - row['source_start']
                finish = min(cue['end'], cursor + end - row['source_start'])
                assert finish > begin, (row['id'], lines, begin, finish)
                boxes = []
                for offset, line in enumerate(lines):
                    box = ImageDraw.Draw(Image.new('L', (1080, 1920))).textbbox((490, 1595 - (len(lines) - 1 - offset) * 106), line, font=font, anchor='mb', stroke_width=6)
                    assert box[0] >= 100 and box[2] <= 880 and box[1] >= 1220 and box[3] + 2 <= 1610, (line, box)
                    boxes.append(box)
                captions.append({'utterance': row['id'], 'role': row['voice'], 'start': begin, 'end': finish, 'lines': lines, 'font_size': 84, 'bounds': boxes})
        cursor = cue['end']
        if index + 1 < len(aligned['utterances']) and aligned['utterances'][index + 1]['voice'] != row['voice']:
            cursor += .16
    body_frames = math.ceil((cues[-1]['end'] + .25) * fps)
    for left, right in zip(captions, captions[1:]):
        left['end'] = min(left['end'], right['start'])
        assert left['end'] > left['start'] and left['end'] <= right['start']
    total_frames = body_frames + 120
    duration = total_frames / fps
    shots = []
    for index, shot in enumerate(project['shots']):
        start = 0 if index == 0 else next(cue['start'] for cue in cues if cue['shot'] == shot['id'])
        end = next((cue['start'] for cue in cues if cue['shot'] == shot['id'] + 1), body_frames / fps)
        start_frame, end_frame = round(start * fps), round(end * fps)
        shots.append(dict(shot, start=start_frame / fps, end=end_frame / fps, start_frame=start_frame, frames=end_frame - start_frame, duration=(end_frame - start_frame) / fps))
    count = total_frames * (sr // fps)
    mix = np.zeros(count, dtype=np.float32)
    for cue in cues:
        piece = np.load(cache / f"utterance_{cue['id']:02d}_01.npy")
        begin = round(cue['start'] * sr)
        mix[begin:begin + len(piece)] += piece
    t = np.arange(count, dtype=np.float32) / sr
    env = np.minimum(t / 1.0, 1) * np.minimum(np.maximum(duration - t, 0) / 1.0, 1)
    ambience = (np.sin(2 * np.pi * 55 * t) * .0008 + np.sin(2 * np.pi * 110.02 * t) * .00025) * env
    mix += ambience
    for shot in shots[1:]:
        x = np.arange(round(.11 * sr), dtype=np.float32) / sr
        click = .0025 * np.sin(2 * np.pi * 520 * x) * np.exp(-x * 60)
        begin = round(shot['start'] * sr)
        mix[begin:begin + len(click)] += click
    assert np.max(np.abs(mix)) < .95
    sf.write(root / 'audio/mix_01.wav', np.column_stack([mix, mix]), sr, subtype='PCM_24')
    subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '192k', str(exports / 'audio_mix_01.mp3')], check=True)
    timeline = {'fps': fps, 'sample_rate': sr, 'body_frames': body_frames, 'total_frames': total_frames, 'duration': duration, 'cues': cues, 'shots': shots, 'captions': captions, 'loudness': loudness, 'post_synthesis_speed_change': False, 'direct_audio_listening': False}
    (cache / 'timeline_01.json').write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    ass = '[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Caption,Malgun Gothic,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,2,100,200,325,1\nStyle: Header,Malgun Gothic,33,&H00DBDDD6,&H00FFFFFF,&H00201A10,&H80000000,-1,0,0,0,100,100,0,0,1,1,0,7,100,200,145,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    srt = []
    for index, cue in enumerate(captions, 1):
        times_ass, times_srt = [], []
        for second in [cue['start'], cue['end']]:
            centisecond = round(second * 100)
            millisecond = round(second * 1000)
            times_ass.append(f'{centisecond // 360000}:{centisecond // 6000 % 60:02d}:{centisecond // 100 % 60:02d}.{centisecond % 100:02d}')
            times_srt.append(f'{millisecond // 3600000:02d}:{millisecond // 60000 % 60:02d}:{millisecond // 1000 % 60:02d},{millisecond % 1000:03d}')
        value = r'\N'.join(cue['lines'])
        assert all(re.fullmatch('[가-힣A-Za-z0-9 ]+', line) for line in cue['lines'])
        ass += f'Dialogue: 1,{times_ass[0]},{times_ass[1]},Caption,,0,0,0,,{{\\an2\\pos(490,1595)}}{value}\n'
        srt.append(f'{index}\n{times_srt[0]} --> {times_srt[1]}\n' + '\n'.join(cue['lines']) + '\n')
    end_cs = round(shots[-1]['start'] * 100)
    ass += f'Dialogue: 0,0:00:00.00,0:{end_cs // 6000:02d}:{end_cs // 100 % 60:02d}.{end_cs % 100:02d},Header,,0,0,0,,EP40   SCP-529\n'
    (exports / project['exports'].get('subtitles_ass', 'subtitles_01.ass')).write_text(ass, encoding='utf-8')
    (exports / project['exports'].get('subtitles_srt', 'subtitles_01.srt')).write_text('\n'.join(srt), encoding='utf-8')
    project['actual_duration_seconds'] = duration
    (root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 연속 음성과 의미 단위 자막을 배치하는 단계 :: ', duration, len(captions), flush=True)

if args.stage == 'preclips':
    for shot in project['shots'][:3]:
        target = cache / f"source_motion_{shot['id']:02d}_01.mp4"
        filters = "scale=2160:3840,zoompan=z='1+0.02*on/1199':x='(iw-iw/zoom)/2':y='ih-ih/zoom':d=1200:s=1080x1920:fps=30,setsar=1"
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(cache / f"shot_{shot['id']:02d}_base_01.png"), '-vf', filters, '-threads', '2', '-filter_threads', '1', '-an', '-frames:v', '1200', '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-g', '1', '-bf', '0', '-tune', 'stillimage', '-pix_fmt', 'yuv420p', str(target)], check=True)
        print('EP40 장면 이동 원본을 준비하는 단계 :: ', shot['id'], flush=True)

if args.stage == 'clips':
    shots = timeline['shots'] + [{'id': 5, 'frames': 120, 'duration': 4, 'image': 'images/ending_01.png'}]
    for shot in shots:
        target = cache / f"clip_{shot['id']:02d}_01.mp4"
        motion = cache / f"source_motion_{shot['id']:02d}_01.mp4"
        if shot['id'] < 4 and shot['frames'] <= 1200 and motion.exists():
            subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(motion), '-an', '-frames:v', str(shot['frames']), '-c:v', 'copy', str(target)], check=True)
            print('EP40 실제 발화 길이로 장면을 연결하는 단계 :: ', shot['id'], shot['duration'], flush=True)
            continue
        source = root / shot['image'] if shot['id'] == 5 else cache / f"shot_{shot['id']:02d}_base_01.png"
        if shot['id'] == 5:
            filters = 'scale=1080:1920,setsar=1,fade=t=in:st=0:d=0.25,fade=t=out:st=3.5:d=0.5'
            command = [ff, '-nostdin', '-y', '-v', 'error', '-loop', '1', '-framerate', '30', '-i', str(source), '-vf', filters]
        else:
            frames = shot['frames']
            filters = f"scale=2160:3840,zoompan=z='1+0.02*on/{max(1, frames - 1)}':x='(iw-iw/zoom)/2':y='ih-ih/zoom':d={frames}:s=1080x1920:fps=30,setsar=1"
            if shot['id'] == 4:
                filters += f",fade=t=out:st={shot['duration'] - .25:.6f}:d=0.25"
            command = [ff, '-nostdin', '-y', '-v', 'error', '-i', str(source), '-vf', filters]
        command += ['-threads', '2', '-filter_threads', '1', '-an', '-frames:v', str(shot['frames']), '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-bf', '0', '-tune', 'stillimage', '-pix_fmt', 'yuv420p', str(target)]
        subprocess.run(command, check=True)
        print('EP40 안정된 카메라 이동을 인코딩하는 단계 :: ', shot['id'], shot['duration'], flush=True)
    concat = 'ffconcat version 1.0\n' + ''.join("file '" + str((cache / f"clip_{shot['id']:02d}_01.mp4").resolve()).replace('\\', '/') + "'\n" for shot in shots)
    (cache / 'clips_01.ffconcat').write_text(concat, encoding='utf-8')

if args.stage == 'mux':
    command = [ff, '-nostdin', '-y', '-hide_banner', '-f', 'concat', '-safe', '0', '-i', str(cache / 'clips_01.ffconcat'), '-i', str(root / 'audio/mix_01.wav'), '-vf', 'ass=exports/' + project['exports'].get('subtitles_ass', 'subtitles_01.ass'), '-map', '0:v:0', '-map', '1:a:0', '-frames:v', str(timeline['total_frames']), '-r', '30', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-maxrate', '3600k', '-bufsize', '7200k', '-threads', '3', '-filter_threads', '1', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-metadata', 'title=' + project['title'], '-metadata', 'copyright=SCP-529 by Unknown Author; adaptation CC BY-SA 3.0', str(exports / project['exports']['video'])]
    with (cache / 'encode_01.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=root, stdout=log, stderr=log, check=True)
    print('EP40 최종 MP4를 저장하는 단계 :: ', (exports / project['exports']['video']).stat().st_size, flush=True)

if args.stage == 'verify':
    video = exports / project['exports']['video']
    assert video.stat().st_size < 50000000
    result = subprocess.run([ff, '-nostdin', '-hide_banner', '-i', str(video)], capture_output=True)
    info = result.stderr.decode('utf-8', errors='replace')
    assert re.search(r'Video: h264[^\n]*1080x1920[^\n]*30 fps', info), info
    assert re.search(r'Audio: aac[^\n]*48000 Hz, stereo', info), info
    decode = subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(video), '-f', 'null', '-'], capture_output=True)
    assert decode.returncode == 0 and not decode.stderr, decode.stderr
    for index, cue in enumerate(timeline['captions'], 1):
        point = (cue['start'] + cue['end']) / 2
        target = cache / f'review/caption_{index:03d}_01.png'
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-ss', str(point), '-i', str(video), '-frames:v', '1', str(target)], check=True)
        shot = next(shot for shot in timeline['shots'] if shot['start'] <= point < shot['end'])
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-ss', str(point - shot['start']), '-i', str(cache / f"clip_{shot['id']:02d}_01.mp4"), '-frames:v', '1', str(cache / f'review/caption_{index:03d}_base_01.png')], check=True)
    for shot in timeline['shots']:
        for label, point in [('start', shot['start'] + .05), ('middle', (shot['start'] + shot['end']) / 2), ('end', shot['end'] - .05)]:
            subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-ss', str(point), '-i', str(video), '-frames:v', '1', str(cache / f"review/shot_{shot['id']:02d}_{label}_01.png")], check=True)
    review = {'video': project['exports']['video'], 'bytes': video.stat().st_size, 'duration_seconds': timeline['duration'], 'resolution': [1080, 1920], 'fps': 30, 'decode_errors': 0, 'caption_count': len(timeline['captions']), 'caption_font_size': 84, 'baseline_font_size': 42, 'caption_punctuation': 0, 'maximum_lines': 2, 'post_synthesis_speed_change': False, 'direct_audio_listening': False, 'visual_frame_review': 'pending individual inspection of exported frames', 'sha256': hashlib.sha256(video.read_bytes()).hexdigest()}
    (cache / 'verification_01.json').write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (cache / 'media_info_01.txt').write_text(info, encoding='utf-8')
    print('EP40 출력 파일을 검사하는 단계 :: ', review, flush=True)

if args.stage == 'publish':
    page = f'''<!doctype html>
<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>EP40 SCP-529 반쪽고양이 조시</title>
<style>body{{margin:0;background:#091117;color:#e7edf0;font-family:"Malgun Gothic",sans-serif}}main{{max-width:980px;margin:auto;padding:32px 20px}}h1{{font-size:26px}}.grid{{display:flex;flex-wrap:wrap;gap:24px}}video,img{{width:100%;max-width:380px;border-radius:16px;background:#000}}a{{color:#eed19b;display:inline-block;margin:10px 18px 10px 0}}p{{line-height:1.8;color:#b9c9d0}}small{{line-height:1.8;color:#99adb8}}</style><main>
<h1>EP40 · SCP-529 반쪽고양이 조시</h1><p>몸은 반쪽인데, 평범한 하루를 살아가는 고양이입니다.</p>
<div class="grid"><video controls preload="metadata" poster="{project['exports']['thumbnail']}"><source src="{project['exports']['video']}" type="video/mp4"></video><div><img src="{project['exports']['thumbnail']}" alt="EP40 세로 썸네일"><p>{timeline['duration']:.2f}초 · 1080×1920 · 30FPS</p><a href="{project['exports']['video']}" download>영상 다운로드</a><a href="{project['exports']['thumbnail']}" download>썸네일 다운로드</a><a href="subtitles_01.srt" download>자막 SRT</a><a href="upload_text_01.txt">제목과 설명</a><a href="audio_mix_01.mp3" download>완성 음성 MP3</a></div></div>
<p>Qwen3-TTS · 승인된 이 PC의 남성 샘플 음색과 인물별 고정 음색 · 화자별 연속 합성</p><p>음성 검수 범위는 원고 대조·자동 인식·파형 검사입니다. 직접 청취 검수는 완료하지 못했습니다.</p>
<small>Based on <a href="https://scp-wiki.wikidot.com/scp-529">SCP-529</a> by Unknown Author, SCP Wiki. 영상 각색: CC BY-SA 3.0. <a href="../source_attribution_01.txt">원작 및 라이선스 기록</a><br>요원과 연구원의 대화는 원작 설정에 기반한 재연입니다. 장면 이미지는 내장 image_gen으로 새로 생성했습니다.</small></main></html>'''
    page = page.replace('href="subtitles_01.srt"', 'href="' + project['exports'].get('subtitles_srt', 'subtitles_01.srt') + '"')
    page = page.replace('</div></div>', '<a href="../source_script_01.txt">제작 대본</a><a href="../prompts/image_prompts_01.json">이미지 프롬프트</a></div></div>')
    (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
    print('EP40 재생 페이지를 저장하는 단계 :: ', exports / '00_LATEST.html', flush=True)
