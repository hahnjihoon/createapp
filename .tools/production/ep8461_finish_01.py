import html
import json
import math
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/shorts/scp_8461'
cache = root / '.production'
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
shots = project['shots']
body_end = project['body_end']
duration = project['duration_seconds']
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
font_file = 'C:/Windows/Fonts/malgunbd.ttf'
exports = root / 'exports'
final = root / project['deliverables']['final']
thumbnail = root / project['deliverables']['thumbnail']
stage = sys.argv[1]
logo_path = root / 'references/scp_logo_01.png'

if stage in ('artwork', 'prepare'):
    ending = Image.new('RGBA', (1080, 1920), 'black')
    logo = Image.open(logo_path).convert('RGBA')
    mark = logo.resize((133, 133), Image.Resampling.LANCZOS)
    ending.alpha_composite(mark, (490 - mark.width // 2, 396))
    draw = ImageDraw.Draw(ending)
    ending_rows = [
        ('SCP-8461', 620, 89, '#f5f5f5'),
        ('GET ALMOST, ALMOST ANYTHING', 747, 35, '#f5f5f5'),
        ('OBJECT CLASS:', 855, 27, '#f5f5f5'),
        ('KETER', 911, 57, '#ef4050'),
        ('SECURE. CONTAIN. PROTECT.', 1041, 27, '#f5f5f5'),
        ('확보. 격리. 보호.', 1097, 31, '#f5f5f5'),
    ]
    for message, y, size, color in ending_rows:
        font = ImageFont.truetype(font_file, size)
        x0, y0, x1, y1 = draw.textbbox((490, y), message, font=font, anchor='mm')
        assert 100 <= x0 < x1 <= 880 and 300 <= y0 < y1 <= 1220
        draw.text((490, y), message, font=font, anchor='mm', fill=color)
    ending.convert('RGB').save(root / 'references/ending_card_01.png')

if stage == 'artwork':
    cover = ImageOps.fit(Image.open(root / project['thumbnail_background']).convert('RGBA'),
                         (1080, 1920), Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', cover.size)
    shade.putalpha(Image.fromarray(np.tile(np.interp(np.arange(1920), [0, 760, 975, 1165, 1315, 1920],
                                                     [0, 0, 160, 189, 53, 0]).astype('uint8')[:, None], (1, 1080))))
    cover.alpha_composite(shade)
    cover.alpha_composite(logo.resize((48, 48), Image.Resampling.LANCZOS), (110, 305))
    draw = ImageDraw.Draw(cover)
    rows = [
        ('SCP 기밀 다큐멘터리', (173, 328), 'lm', 29, '#f3f7f2'),
        ('EP.33', (870, 328), 'rm', 34, '#d1ff6c'),
        ('SCP-8461', (490, 980), 'mm', 100, '#d1ff6c'),
        ('저주받은 배달 앱', (490, 1109), 'mm', 77, '#fbfbf4'),
    ]
    for message, position, anchor, size, color in rows:
        font = ImageFont.truetype(font_file, size)
        x0, y0, x1, y1 = draw.textbbox(position, message, font=font, anchor=anchor, stroke_width=3)
        assert 100 <= x0 < x1 <= 880 and 300 <= y0 < y1 <= 1220
        draw.text(position, message, font=font, anchor=anchor, stroke_width=3,
                  stroke_fill='#0b1008', fill=color)
    cover.convert('RGB').save(thumbnail, optimize=True)
    print('EP33 안전영역에 썸네일과 엔딩 저장하는 단계 :: ', thumbnail, flush=True)

if stage == 'sound':
    sr = 48000
    count = duration * sr
    limit = body_end * sr
    music = np.zeros((count, 2), dtype=np.float32)
    effects = np.zeros_like(music)
    rng = np.random.default_rng(338461)
    notes = [55, 58.27, 55, 65.41, 51.91, 55, 46.25, 51.91]
    for index, tick in enumerate(np.arange(-1., body_end, .66)):
        first, last = max(0, round(tick * sr)), min(limit, round((tick + 2.45) * sr))
        if last <= first:
            continue
        t = np.arange(first, last, dtype=np.float32) / sr - tick
        frequency = notes[(index // 3 + index % 2) % len(notes)]
        for channel in range(2):
            wave_phase = 2 * np.pi * (frequency + channel * .21) * t + .10 * np.sin(2 * np.pi * (4.6 + .14 * channel) * t)
            bowed = np.zeros_like(t)
            for harmonic in range(1, 12):
                bowed += np.sin(wave_phase * harmonic + harmonic * .27) * (.026 / harmonic ** 1.29)
            attack = np.clip(t / .19, 0, 1)
            release = np.clip((2.45 - t) / .92, 0, 1)
            tremolo = .83 + .17 * np.sin(2 * np.pi * (3.7 + .055 * index % 2) * t)
            music[first:last, channel] += bowed * attack * release * tremolo * (.7 + .14 * np.sin(tick * .15))
    events = []
    tick = .51
    while tick <= body_end - .32:
        events.extend([(tick, 'heart', .073, .27), (tick + .155, 'heart', .042, .22)])
        tick += float(rng.uniform(.62, 1.29))
    for number in [3, 4, 5, 7, 11, 17]:
        shot = shots[number - 1]
        events.append((shot['start'] + .18, 'electronic', .045 if number in [4, 7, 11] else .032, 1.12))
    for number, offset in [(6, 1.06), (18, 1.12)]:
        events.append((shots[number - 1]['start'] + offset, 'order', .082, .63))
    events.extend([(body_end, 'doorbell', .24, 1.25), (body_end + .285, 'doorbell_low', .19, 1.30)])
    for tick, kind, gain, length in sorted(events):
        is_doorbell = kind.startswith('doorbell')
        first, last = round(tick * sr), min(count if is_doorbell else limit, round((tick + length) * sr))
        t = np.arange(last - first, dtype=np.float32) / sr
        if kind == 'heart':
            phase = 2 * np.pi * (53 * t - 20 * t * t)
            sound = (np.sin(phase) + .22 * np.sin(2.06 * phase)) * np.minimum(1, t / .012) * np.exp(-t * 19)
        elif kind == 'electronic':
            noise = rng.normal(0, 1, len(t)).astype(np.float32)
            grains = np.convolve(noise, np.ones(9, dtype=np.float32) / 9, 'same')
            sound = (grains * .7 + .18 * np.sin(2 * np.pi * (1230 + 227 * np.sin(t * 6.5)) * t)) * np.maximum(0, np.sin(2 * np.pi * 8.4 * t)) * np.sin(np.pi * t / length) ** 2
        elif kind == 'order':
            attack = np.clip(t / .009, 0, 1)
            high_t = np.maximum(0, t - .12)
            sound = (np.sin(2 * np.pi * 740 * t) * np.exp(-t * 14) +
                     .66 * np.sin(2 * np.pi * 1108 * high_t) * np.exp(-high_t * 12) * np.clip(high_t / .006, 0, 1)) * attack
        else:
            fundamental = 584 if kind == 'doorbell' else 439
            sound = (np.sin(2 * np.pi * fundamental * t) * np.exp(-t * 4.9) +
                     .36 * np.sin(2 * np.pi * fundamental * 2.46 * t) * np.exp(-t * 9.2) +
                     .14 * np.sin(2 * np.pi * fundamental * 4.73 * t) * np.exp(-t * 14)) * np.clip(t / .003, 0, 1)
        sound *= gain * np.clip((length - t) / .025, 0, 1)
        effects[first:last, 0] += sound
        effects[first:last, 1] += sound * (.83 if kind == 'electronic' else .97)
    # The lab's transmission failure is heard under the continuing narrator.
    silence = round((shots[15]['start'] + 3.2) * sr)
    resume = round(shots[15]['end'] * sr)
    edge = round(.11 * sr)
    for bed in (music, effects):
        bed[silence-edge:silence] *= np.linspace(1, 0, edge, dtype=np.float32)[:, None]
        bed[silence:resume] = 0.0
        bed[resume:resume+edge] *= np.linspace(0, 1, edge, dtype=np.float32)[:, None]
        bed[limit-320:limit] *= np.linspace(1, 0, 320, dtype=np.float32)[:, None]
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as track:
        narrator = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2').astype(np.float32) / 32768
    envelope = np.sqrt(np.mean(narrator.reshape(-1, 480) ** 2, axis=1))
    duck = np.convolve(np.clip(envelope * 17, 0, 1), np.ones(15) / 15, 'same')
    duck = np.interp(np.arange(count) / 480, np.arange(len(duck)), duck).astype(np.float32)
    music *= (1 - .48 * duck)[:, None]
    effects *= (1 - .34 * duck)[:, None]
    mix = music + effects + narrator[:, None]
    peak = float(np.max(np.abs(mix)))
    if peak > .94:
        mix *= .94 / peak
    for name, track in [('music', music), ('effects', effects), ('mix', mix)]:
        with wave.open(str(root / f'audio/{name}_01.wav'), 'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(sr)
            output.writeframes((np.clip(track, -1, 1) * 32767).astype('<i2').tobytes())
    for source, output in [('narration', 'narration'), ('mix', 'audio_mix')]:
        subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / f'audio/{source}_01.wav'),
                        '-c:a', 'libmp3lame', '-b:a', '192k', str(exports / f'{output}_01.mp3')], check=True)
    (cache / 'sound_events_01.json').write_text(json.dumps(sorted(events), indent=2), encoding='utf-8')
    print('EP33 현악·심장박동·전자음·초인종 믹싱하는 단계 :: ', duration, round(peak, 3), flush=True)

if stage == 'prepare':
    captions = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
    ass = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1080', 'PlayResY: 1920', 'WrapStyle: 2',
           'ScaledBorderAndShadow: yes', 'YCbCr Matrix: TV.709', '', '[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
           'Style: Default,Malgun Gothic,43,&H00FFFFFF,&H00FFFFFF,&H00000000,&H40000000,-1,0,0,0,100,100,0,0,1,3.5,1,5,100,200,0,1',
           '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    srt = []
    for i, cue in enumerate(captions, 1):
        ass_times = []
        srt_times = []
        for value in [cue['start'], cue['end']]:
            milliseconds = round(value * 1000)
            seconds, ms = divmod(milliseconds, 1000)
            minutes, sec = divmod(seconds, 60)
            hours, minute = divmod(minutes, 60)
            srt_times.append(f'{hours:02}:{minute:02}:{sec:02},{ms:03}')
            centiseconds = round(value * 100)
            secs, cs = divmod(centiseconds, 100)
            mins, secs = divmod(secs, 60)
            ass_times.append(f'{mins // 60}:{mins % 60:02}:{secs:02}.{cs:02}')
        text = cue['text'].replace('\n', r'\N')
        ass.append(f'Dialogue: 0,{ass_times[0]},{ass_times[1]},Default,,0,0,0,,{{\\an5\\pos(490,1145)}}{text}')
        srt.extend([str(i), f'{srt_times[0]} --> {srt_times[1]}', cue['text'], ''])
    (cache / 'captions_01.ass').write_text('\n'.join(ass) + '\n', encoding='utf-8')
    (exports / 'subtitles_01.srt').write_text('\n'.join(srt) + '\n', encoding='utf-8')
    opener = Image.new('RGBA', (1080, 1920))
    panel = Image.new('RGBA', opener.size)
    shadow = ImageDraw.Draw(panel)
    shadow.rounded_rectangle((100, 300, 801, 560), radius=20, fill=(3, 9, 7, 239))
    shadow.rounded_rectangle((111, 311, 790, 549), radius=14, outline=(173, 207, 164, 95), width=2)
    opener.alpha_composite(panel)
    opener.alpha_composite(logo.resize((43, 43), Image.Resampling.LANCZOS), (130, 332))
    draw = ImageDraw.Draw(opener)
    draw.line((130, 395, 757, 395), fill=(167, 215, 170, 142), width=2)
    for message, position, size, color in [
        ('SCP 기밀 다큐멘터리   /   EP.33', (189, 340), 26, '#d0e2ce'),
        ('SCP-8461', (130, 409), 59, '#d1ff6c'),
        ('저주받은 배달 앱', (132, 490), 31, '#f6f6f4'),
    ]:
        draw.text(position, message, font=ImageFont.truetype(font_file, size), fill=color)
    opener.save(root / 'references/opening_title_01.png')

if stage == 'clips':
    selected = {int(arg) for arg in sys.argv[2:]} or {shot['id'] for shot in shots}
    pending = [shot for shot in shots if shot['id'] in selected and (root / shot['image']).is_file() and
               not (root / shot['clip']).is_file()]

    def render(shot):
        number = shot['id']
        frames = shot['frames']
        source = root / shot['image']
        out = root / shot['clip']
        temp = out.with_suffix('.tmp.mp4')
        command = [ffmpeg, '-y', '-v', 'error', '-filter_complex_threads', '1', '-i', str(source)]
        denominator = frames - 1
        zoom = (f'1.012+0.022*on/{denominator}' if number % 2 else f'1.041-0.024*on/{denominator}')
        anchor_x = .42 if number % 3 else .61
        anchor_y = .31 if number in [3, 5, 10, 11, 15] else .39
        camera = ('scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840,'
                  f"zoompan=z='{zoom}':x='iw*{anchor_x}*(1-1/zoom)':y='ih*{anchor_y}*(1-1/zoom)'"
                  f':d={frames}:s=1080x1920:fps=30,setsar=1')
        graph = '[0:v]' + camera + '[camera]'
        latest = '[camera]'
        if number in (1, 3, 7, 10, 11, 16, 18):
            fx_width, fx_height = 216, 384
            fx = cache / f'light_{number:02d}_01.mov'
            palette = {
                1: ((26, 65, 255), (235, 33, 23), (209, 162), (42, 248)),
                3: ((49, 239, 96), (37, 132, 88), (129, 117), (54, 185)),
                7: ((47, 240, 89), (228, 135, 41), (105, 158), (180, 71)),
                10: ((189, 218, 195), (217, 176, 78), (121, 258), (200, 153)),
                11: ((81, 239, 132), (73, 134, 109), (154, 151), (179, 196)),
                16: ((240, 36, 26), (173, 16, 12), (141, 84), (29, 146)),
                18: ((46, 231, 83), (73, 92, 125), (81, 176), (126, 89)),
            }
            first_color, second_color, first_center, second_center = palette[number]
            gradients = []
            for center, color in [(first_center, first_color), (second_center, second_color)]:
                color_layer = Image.new('RGBA', (fx_width, fx_height), (*color, 0))
                mask = Image.new('L', color_layer.size)
                x, y = center
                ImageDraw.Draw(mask).ellipse((x-39, y-76, x+39, y+76), fill=255)
                gradients.append((color_layer, mask.filter(ImageFilter.GaussianBlur(27))))
            encoder = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgba',
                                        '-video_size', f'{fx_width}x{fx_height}', '-framerate', '15',
                                        '-i', 'pipe:0', '-c:v', 'qtrle', '-threads', '1', str(fx)], stdin=subprocess.PIPE)
            for i in range(math.ceil(frames / 2) + 2):
                time = i / 15
                if number in (1, 16):
                    strength = 14 + 24 * (.5 + .5 * math.sin(2 * math.pi * .72 * time)) ** 3
                else:
                    strength = 7 + 10 * (.5 + .5 * math.sin(time * 2.32 + number))
                canvas = Image.new('RGBA', (fx_width, fx_height))
                for j, (layer, mask) in enumerate(gradients):
                    amount = strength if j == 0 else ((50 - strength) * .56 if number == 1 else strength * .50)
                    layer.putalpha(mask.point([round(value * amount / 255) for value in range(256)]))
                    canvas.alpha_composite(layer)
                encoder.stdin.write(canvas.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError(f'{number:02d} 환경광 인코딩 실패')
            command.extend(['-i', str(fx)])
            graph += ';[1:v]fps=30,scale=1080:1920:flags=bilinear[effect];[camera][effect]overlay[lit]'
            latest = '[lit]'
        if number == 1:
            command.extend(['-i', str(root / 'references/opening_title_01.png')])
            graph += f";{latest}[2:v]overlay=enable='lt(t,2.63)'[title]"
            latest = '[title]'
        graph += f';{latest}format=yuv420p[video]'
        command.extend(['-filter_complex', graph, '-map', '[video]', '-an', '-frames:v', str(frames),
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-threads', '3', str(temp)])
        subprocess.run(command, check=True)
        temp.replace(out)
        print('EP33 컷 인코딩하는 단계 :: ', number, frames, flush=True)

    with ThreadPoolExecutor(max_workers=3) as executor:
        list(executor.map(render, pending))
    ready = sum((root / shot['clip']).is_file() for shot in shots)
    print('EP33 본편 컷 준비하는 단계 :: ', ready, '/ 18', flush=True)

if stage == 'encode':
    clips = root / 'clips'
    expected = [root / shot['clip'] for shot in shots]
    assert all(path.is_file() for path in expected), '본편 18컷 인코딩 필요'
    ending_clip = clips / 'ending_01.mp4'
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-loop', '1', '-i', str(root / 'references/ending_card_01.png'),
                    '-vf', 'fps=30,setsar=1,format=yuv420p', '-frames:v', str(30 * (duration - body_end)),
                    '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-threads', '3',
                    str(ending_clip)], check=True)
    concat = 'ffconcat version 1.0\n'
    for path in [*expected, ending_clip]:
        concat += f"file '../clips/{path.name}'\n"
    (cache / 'concat_01.ffconcat').write_text(concat, encoding='utf-8')
    bitrate = 3100
    temporary = cache / 'ep33_candidate_01.mp4'
    for attempt in range(3):
        inputs = [ffmpeg, '-y', '-v', 'warning', '-f', 'concat', '-safe', '0', '-i', '.production/concat_01.ffconcat']
        video = ['-vf', 'ass=.production/captions_01.ass,setsar=1', '-pix_fmt', 'yuv420p', '-c:v', 'libx264',
                 '-preset', 'veryfast', '-threads', '10', '-filter_threads', '3', '-profile:v', 'high',
                 '-level:v', '4.1', '-b:v', f'{bitrate}k', '-maxrate', '5700k', '-bufsize', '9000k',
                 '-x264-params', 'aq-mode=2:qcomp=0.64:keyint=60:min-keyint=15:colorprim=bt709:transfer=bt709:colormatrix=bt709',
                 '-passlogfile', '.production/ep33_vbr_01', '-frames:v', str(duration * 30)]
        subprocess.run([*inputs, '-map', '0:v:0', *video, '-pass', '1', '-an', '-f', 'null', '-'],
                       cwd=root, check=True)
        print('EP33 VBR 1차 분석 완료하는 단계 :: ', bitrate, flush=True)
        subprocess.run([*inputs, '-i', 'audio/mix_01.wav', '-map', '0:v:0', '-map', '1:a:0', *video, '-pass', '2',
                        '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-movflags', '+faststart', str(temporary)],
                       cwd=root, check=True)
        filesize = temporary.stat().st_size
        print('EP33 VBR 2차 용량 확인하는 단계 :: ', bitrate, filesize, flush=True)
        if 45_000_000 <= filesize <= 50_000_000:
            temporary.replace(final)
            break
        bitrate = round(bitrate * (47_500_000 - 1_920_000) / (filesize - 1_920_000))
    else:
        raise RuntimeError(f'45~50MB 결과를 인코딩하지 못했습니다. 마지막 용량 {filesize}')

if stage == 'publish':
    assert final.is_file() and thumbnail.is_file()
    title = 'EP.33 SCP 기밀 다큐멘터리 | SCP-8461 저주받은 배달 앱'
    story = 'https://scp-wiki.wikidot.com/scp-8461'
    license_url = 'https://creativecommons.org/licenses/by-sa/3.0/'
    size = final.stat().st_size / 1_000_000
    date = '2026-12-07'
    links = [
        (final.name, '영상 MP4', True), (thumbnail.name, '썸네일 PNG', True),
        ('subtitles_01.srt', '자막 SRT', True), ('narration_01.mp3', '나레이션 MP3', True),
        ('audio_mix_01.mp3', '음향 믹스 MP3', True), ('upload_text_01.txt', '업로드 문구', False),
        ('../source_script_01.txt', '제공 원문', False), ('../narration_script_01.txt', '나레이션 원고', False),
        ('../image_prompts_01.json', '이미지 생성 프롬프트', False), ('../images/gallery_01.html', '본편 이미지 18컷', False),
        ('../production_record_01.json', '제작 및 검수 기록', False),
        ('../credits_01.txt', '크레딧', False),
    ]
    header = '''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>
:root{{color-scheme:dark}}body{{margin:0;background:#0e1311;color:#e8ede7;font:16px/1.6 "Malgun Gothic",sans-serif}}main{{max-width:970px;margin:auto;padding:clamp(18px,5vw,48px)}}h1{{line-height:1.25}}a{{color:#d0ef9f}}.media{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr));gap:24px}}figure{{margin:0}}video,.cover{{display:block;width:100%;max-width:360px;height:auto;aspect-ratio:9/16;background:#090a09}}figcaption{{margin-top:8px}}nav{{display:flex;gap:18px;flex-wrap:wrap;margin:24px 0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:18px}}.grid img{{width:100%;display:block}}.meta{{color:#aebdb1}}
</style></head><body><main>'''.format(title=html.escape(title))
    page = (header + f'<h1>{html.escape(title)}</h1><p>{html.escape(project["subtitle"])}</p>'
            f'<p class="meta">2분 00초 · 1080×1920 · 30 FPS · H.264 VBR 2-Pass · AAC 128 kbps · {size:.2f} MB</p>'
            f'<div class="media"><figure><video controls playsinline preload="metadata" src="{final.name}" poster="{thumbnail.name}"></video>'
            f'<figcaption><a href="{final.name}" download>완성 영상 다운로드</a></figcaption></figure>'
            f'<figure><a href="{thumbnail.name}" download><img class="cover" src="{thumbnail.name}" alt="EP.33 저주받은 배달 앱 썸네일"></a>'
            f'<figcaption><a href="{thumbnail.name}" download>썸네일 다운로드</a></figcaption></figure></div>'
            '<nav>' + ''.join(f'<a href="{quote(path, safe="/.")}"{" download" if download else ""}>{html.escape(label)}</a>'
                              for path, label, download in links[2:]) + '</nav>'
            f'<p class="meta">원작 <a href="{story}">SCP-8461 · MARKLIU</a> · <a href="{license_url}">CC BY-SA 3.0</a></p>'
            '</main></body></html>')
    (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
    (exports / '00_LATEST.txt').write_text(
        f'{title}\n영상: {final.name}\n썸네일: {thumbnail.name}\n길이: 2분 00초\n용량: {size:.2f} MB\n전체 안내: 00_LATEST.html\n',
        encoding='utf-8')
    figures = ''.join(f'<figure><a href="{Path(shot["image"]).name}"><img loading="lazy" src="{Path(shot["image"]).name}" '
                      f'alt="{html.escape(shot["label"])}"></a><figcaption>{shot["id"]:02} · {html.escape(shot["label"])}</figcaption></figure>'
                      for shot in shots)
    (root / 'images/gallery_01.html').write_text(
        header + '<h1>EP.33 본편 이미지 18컷</h1><div class="grid">' + figures + '</div></main></body></html>',
        encoding='utf-8')
    (exports / 'upload_text_01.txt').write_text(
        f'{title}\n\n{project["subtitle"]}\n\n'
        '뮌헨에서 발견된 1942년 무기를 추적하던 재단은 음식 배달 앱 안에서 숨겨진 상점을 발견했습니다. '
        '멸종된 생물, 미래의 물건, 그리고 형태가 없는 개념까지. 손님이 녹색 봉투에 닿는 순간, 주문의 대가가 사라집니다.\n\n'
        f'원작 SCP-8461 / Get Almost, Almost Anything / MARKLIU\n{story}\nCC BY-SA 3.0\n{license_url}\n\n'
        '#SCP #SCP8461 #기밀다큐멘터리 #공포 #쇼츠\n', encoding='utf-8')
    (root / 'credits_01.txt').write_text(
        f'SCP 기밀 다큐멘터리 EP.33 · {date}\n원작 SCP-8461 / Get Almost, Almost Anything / MARKLIU\n{story}\n'
        f'CC BY-SA 3.0\n{license_url}\nSCP Foundation 로고 / Aelanna·far2, CC BY-SA 3.0\n'
        '대본: 주인님 제공 원문, 재연과 한국어 낭독으로 각색\n이미지 및 썸네일 배경: 내장 image_gen\n'
        '음성: ko-KR-HyunsuMultilingualNeural +13% / -16Hz. 첫 장면만 1.015배 길이 보정.\n'
        '음향: 저음 현악기, 심장박동, 전자 잡음, 주문 알림음, 초인종 직접 합성\n',
        encoding='utf-8')
    print('EP33 영상 미리보기와 다운로드 연결하는 단계 :: ', exports / '00_LATEST.html', f'{size:.2f} MB', flush=True)


