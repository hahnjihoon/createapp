import argparse
import hashlib
import html
import json
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['images', 'prepare', 'sound', 'art', 'clips', 'mux', 'verify', 'publish'])
parser.add_argument('--shot', type=int)
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_939_ep38'
cache = root / '.production/revision_05'
exports = root / 'exports'
p = json.loads((root / 'project_05.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
fps = 30
sr = 48000
if (cache / 'timeline_01.json').exists():
    timing = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))

if args.stage == 'images':
    records = []
    for file in sorted((root / 'prompts/image_records').glob('*.json')):
        record = json.loads(file.read_text(encoding='utf-8'))
        key = record['id']
        original = root / record.get('selected_original', f'references/generated_{key}_05.png')
        shutil.copy2(record['source'], original)
        photo = Image.open(original).convert('RGB')
        before = photo.size
        target = root / record.get('selected_image', 'references/thumbnail_background_05.png' if key == 'thumbnail' else f'images/shot_{key}_05.png')
        photo = ImageOps.fit(photo, (1080, 1920), Image.Resampling.LANCZOS, centering=(.5, .5))
        photo.save(target)
        record.update(workspace_original=original.relative_to(root).as_posix(), workspace_image=target.relative_to(root).as_posix(), original_size=before, output_size=[1080, 1920], resampling='종횡비를 보존한 확대와 중앙 가장자리 크롭', sha256=hashlib.sha256(target.read_bytes()).hexdigest())
        records.append(record)
    assert len(records) == 9
    (root / 'prompts/generation_manifest_05.json').write_text(json.dumps({'generator': 'built-in image_gen', 'assets': records}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('장면 이미지와 프롬프트를 보관하는 단계 :: ', len(records), flush=True)

if args.stage == 'prepare':
    alignments = {}
    role_audio = {}
    loudness = []
    for role, voice in p['voices'].items():
        report = json.loads((cache / f'speech_{role}_01.json').read_text(encoding='utf-8'))
        assert report['similarity'] > .95
        for row in report['utterances']:
            assert row['spoken'] == next(u['spoken'] for u in p['utterances'] if u['id'] == row['id'])
            alignments[row['id']] = row
        source = (root / voice['continuous_audio']).with_suffix('.wav')
        probe = subprocess.run([ff, '-nostdin', '-hide_banner', '-i', str(source), '-af', 'loudnorm=I=-20:TP=-2:LRA=9:print_format=json', '-f', 'null', '-'], check=True, capture_output=True)
        meter = json.JSONDecoder().raw_decode('{' + probe.stderr.decode('utf-8', errors='replace').rsplit('{', 1)[1])[0]
        filt = 'loudnorm=I=-20:TP=-2:LRA=9:linear=true'
        filt += f":measured_I={meter['input_i']}:measured_TP={meter['input_tp']}:measured_LRA={meter['input_lra']}:measured_thresh={meter['input_thresh']}:offset={meter['target_offset']}"
        raw = subprocess.run([ff, '-v', 'error', '-i', str(source), '-af', filt, '-ar', str(sr), '-ac', '1', '-f', 'f32le', 'pipe:1'], check=True, capture_output=True).stdout
        samples = np.frombuffer(raw, dtype='<f4').copy()
        np.save(cache / f'{role}_full_48k_01.npy', samples)
        role_audio[role] = samples
        loudness.append({'role': role, 'original': meter, 'target_lufs': -20, 'normalization': 'two-pass loudnorm on whole continuous speaker recording', 'speed': 1.0, 'pitch': 0})
    cursor = .20
    cues = []
    for index, utterance in enumerate(p['utterances']):
        row = alignments[utterance['id']]
        begin_sample = round(row['source_start'] * sr)
        end_sample = round(row['source_end'] * sr)
        duration = (end_sample - begin_sample) / sr
        assert duration > .4
        cues.append(dict(utterance, start=cursor, end=cursor + duration, duration=duration, source_start_sample=begin_sample, source_end_sample=end_sample, character_times=row['character_times'], source_start=row['source_start'], source_end=row['source_end']))
        following = p['utterances'][index + 1] if index + 1 < len(p['utterances']) else None
        gap = .10 if following and following['voice'] != utterance['voice'] else 0
        cursor += duration + gap
    body_frames = math.ceil((cues[-1]['end'] + .50) * fps)
    shots = []
    start_frame = 0
    for shot in p['shots']:
        members = [c for c in cues if c['shot'] == shot['id']]
        following = next((c for c in cues if c['shot'] == shot['id'] + 1), None)
        end_frame = round((members[-1]['end'] + following['start']) / 2 * fps) if following else body_frames
        camera = 'stable 1.2 percent optical push' if shot['id'] in (1,) else 'locked camera; no reframing of bodies'
        shots.append(dict(shot, start_frame=start_frame, end_frame=end_frame, frames=end_frame - start_frame, start=start_frame / fps, end=end_frame / fps, duration=(end_frame - start_frame) / fps, camera=camera))
        start_frame = end_frame
    total_frames = body_frames + p['ending_seconds'] * fps
    timing = {'fps': fps, 'sample_rate': sr, 'body_frames': body_frames, 'ending_frames': p['ending_seconds'] * fps, 'total_frames': total_frames, 'duration': total_frames / fps, 'cues': cues, 'shots': shots, 'speaker_loudness': loudness, 'audio_speed_processing': 1.0, 'continuous_synthesis': True}
    assert 125 <= timing['duration'] <= 158, timing['duration']
    (cache / 'timeline_01.json').write_text(json.dumps(timing, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    p['actual_duration_seconds'] = timing['duration']
    p['timing_file'] = '.production/revision_05/timeline_01.json'
    (root / 'project_05.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    font = ImageFont.truetype(font_path, p['subtitle_size'])
    stroke = 5
    max_width = 1040
    block_map = {
        1: [['죽은 동료의 목소리가', '잠긴 문 안에서 들렸습니다'], ['SCP939는'], ['희생자의 목소리로', '사람을 유인하는'], ['케테르 등급의', '포식자입니다']],
        2: [['눈이 없는 붉은 몸에'], ['네 개의 발이', '달려 있습니다'], ['밝은 빛을 싫어해', '어둠 속에 숨습니다'], ['목소리를 분석해도'], ['실제 사람과', '구별할 수 없습니다']],
        3: [['정전된 격리동에서'], ['한 요원이 실종된', '동료를 찾고 있었습니다'], ['문 안쪽에서', '들려온 목소리는'], ['함께 근무하던', '민석의 것이었습니다']],
        4: [['그러나 민석의 맥박은', '이미 끊겨 있었습니다'], ['시설의 주 전원과', '별개로 작동하는 두 센서가'], ['같은 결과를', '보내고 있었습니다']],
        5: [['요원은 마스크를', '밀착시키고'], ['신체 카메라를', '확인했습니다'], ['기록 속의 자신도'], ['같은 문 앞에서'], ['같은 목소리를', '듣고 있었습니다']],
        6: [['그때도 위험을 알아차리고', '물러났습니다'], ['하지만 지금은'], ['그 일을 기억하지 못한 채'], ['다시 손잡이를', '잡으려 했습니다']],
        7: [['관찰창에 눈이 없는', '붉은 머리가 나타났습니다'], ['사람의 목소리가'], ['그 생명체의 입안에서', '흘러나오고 있었습니다'], ['요원은 문을', '열지 않았습니다']],
        8: [['비상 투광등이 켜지자'], ['개체가 어둠 속으로', '물러났습니다'], ['요원은 조명이 켜진', '복도로 철수했습니다'], ['문 안에서는'], ['같은 구조 요청이', '계속됐습니다']],
        9: [['개체가 내쉬는 숨에는'], ['새로운 기억을', '남기지 못하게 하는'], ['물질이 섞여 있습니다'], ['색도 냄새도 없어'], ['들이마신 사실을', '알아차리기 어렵습니다']],
        10: [['오염된 공기를 벗어나도'], ['기억에 미치는 영향은'], ['평균 삼십 분 더', '이어집니다'], ['같은 문 앞에 돌아와도'], ['방금 지나온 길을', '기억하지 못할 수 있습니다']],
        11: [['요원이 살아서', '나올 수 있었던 것은'], ['익숙한 목소리보다', '끊긴 생체 신호를'], ['믿었기 때문입니다'], ['문 너머의 목소리는', '끝내 멈추지 않았습니다']],
    }
    captions = []
    for u in cues:
        blocks = block_map[u['id']]
        expected = re.sub('[^가-힣A-Za-z0-9]', '', u['text'])
        actual = re.sub('[^가-힣A-Za-z0-9]', '', ''.join(''.join(block) for block in blocks))
        assert expected == actual, (u['id'], expected, actual)
        display_clean = re.sub('[^가-힣A-Za-z0-9]', '', ''.join(''.join(b) for b in blocks))
        spoken_clean = re.sub('[^가-힣A-Za-z0-9]', '', u['spoken'])
        display_to_spoken = []
        if 'SCP939' in display_clean:
            prefix, suffix = display_clean.split('SCP939')
            display_to_spoken.extend(range(len(prefix)))
            token_start = len(prefix)
            display_to_spoken.extend(token_start + j for j in (0, 1, 2, 4, 5, 6))
            display_to_spoken.extend(range(token_start + 7, len(spoken_clean)))
        else:
            display_to_spoken = list(range(len(display_clean)))
        assert len(display_to_spoken) == len(display_clean)
        assert len(u['character_times']) == len(spoken_clean)
        offset = 0
        for bi, lines in enumerate(blocks):
            size = len(re.sub('[^가-힣A-Za-z0-9]', '', ''.join(lines)))
            first = display_to_spoken[offset]
            final = display_to_spoken[offset + size - 1]
            start = u['start'] + u['character_times'][first][0] - u['source_start'] - .06
            end = u['start'] + u['character_times'][final][1] - u['source_start'] + .10
            if bi == 0:
                start = max(u['start'], start)
            if bi + 1 == len(blocks):
                end = min(u['end'], end)
            bottom = 1180 if u['shot'] == 1 else 500
            widths = [font.getlength(line) + 2 * stroke + 4 for line in lines]
            assert max(widths) <= max_width + 4, (u['id'], lines, widths)
            assert len(lines) <= 2
            captions.append({'utterance': u['id'], 'shot': u['shot'], 'voice': u['voice'], 'start': max(u['start'], start), 'end': max(start + .12, end), 'lines': lines, 'font_size': p['subtitle_size'], 'x': 490, 'bottom': bottom, 'max_rendered_width': max(widths)})
            offset += size
    for index, cue in enumerate(captions[:-1]):
        cue['end'] = min(cue['end'], captions[index + 1]['start'] - .015)
        assert cue['end'] > cue['start'], cue
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,1.2,2,100,200,740,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    srt = []
    for index, cue in enumerate(captions, 1):
        stamps = []
        for second in (cue['start'], cue['end']):
            value = round(second * 100)
            stamps.append(f'{value // 360000}:{value // 6000 % 60:02d}:{value // 100 % 60:02d}.{value % 100:02d}')
        color = '&H00DCF4FF&' if cue['voice'] == 'agent' else '&H00FFFFFF&'
        text = r'\N'.join(cue['lines'])
        ass += f"Dialogue: 0,{stamps[0]},{stamps[1]},Caption,,0,0,0,,{{\\an2\\pos({cue['x']},{cue['bottom']})\\fs84\\1c{color}}}{text}\n"
        stamps = []
        for second in (cue['start'], cue['end']):
            value = round(second * 1000)
            stamps.append(f'{value // 3600000:02d}:{value // 60000 % 60:02d}:{value // 1000 % 60:02d},{value % 1000:03d}')
        srt.append(f'{index}\n{stamps[0]} --> {stamps[1]}\n' + '\n'.join(cue['lines']) + '\n')
    (cache / 'captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (cache / 'captions_01.ass').write_text(ass, encoding='utf-8')
    (exports / 'subtitles_05.srt').write_text('\n'.join(srt), encoding='utf-8')
    print('연속 음성 기준 장면과 확대 자막을 배치하는 단계 :: ', timing['duration'], len(captions), flush=True)

if args.stage == 'sound':
    count = timing['total_frames'] * (sr // fps)
    narration = np.zeros((count, 2), dtype=np.float32)
    samples = np.load(cache / 'narrator_full_48k_01.npy')
    edits = []
    for cue in timing['cues']:
        segment = samples[cue['source_start_sample']:cue['source_end_sample']]
        lo = round(cue['start'] * sr)
        narration[lo:lo + len(segment)] = segment[:, None]
        edits.append({'utterance': cue['id'], 'source_start_sample': cue['source_start_sample'], 'source_end_sample': cue['source_end_sample'], 'output_start_sample': lo, 'output_end_sample': lo + len(segment), 'source': p['voices']['narrator']['continuous_audio'], 'method': '한 번에 합성한 전체 음성의 문장 및 호흡 경계에서 자른 원음 구간', 'speed': 1.0})
    (cache / 'narration_edit_map_01.json').write_text(json.dumps({'one_whole_script_synthesis': True, 'edits': edits, 'audio_speed_processing': 1.0}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    t = np.arange(count, dtype=np.float32) / sr
    envelope = np.minimum(t / 1.2, 1) * np.clip((timing['duration'] - t) / 2, 0, 1)
    rng = np.random.default_rng(7179)
    noise = rng.normal(0, 1, count + 63).astype(np.float32)
    air = np.convolve(noise, np.ones(64, dtype=np.float32) / 64, mode='valid') * .0012
    air *= envelope
    ambience = np.column_stack((air, np.roll(air, 221) * .97))
    mix = narration + ambience
    assert np.max(np.abs(mix)) < 1
    for name, data in (('narration_05.wav', narration), ('mix_05.wav', mix)):
        with wave.open(str(root / 'audio' / name), 'wb') as output:
            output.setparams((2, 2, sr, 0, 'NONE', 'not compressed'))
            output.writeframes((np.clip(data, -1, 1) * 32767).astype('<i2').tobytes())
    meters = []
    for source_name, export_name in (('narration_05.wav', 'narration_05.mp3'), ('mix_05.wav', 'audio_mix_05.mp3')):
        source = root / 'audio' / source_name
        probe = subprocess.run([ff, '-nostdin', '-hide_banner', '-i', str(source), '-af', 'loudnorm=I=-18:TP=-1.5:LRA=8:print_format=json', '-f', 'null', '-'], check=True, capture_output=True)
        meter = json.JSONDecoder().raw_decode('{' + probe.stderr.decode('utf-8', errors='replace').rsplit('{', 1)[1])[0]
        filt = 'loudnorm=I=-18:TP=-1.5:LRA=8:linear=true'
        filt += f":measured_I={meter['input_i']}:measured_TP={meter['input_tp']}:measured_LRA={meter['input_lra']}:measured_thresh={meter['input_thresh']}:offset={meter['target_offset']}"
        temporary = cache / source_name
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(source), '-af', filt, '-ar', str(sr), '-ac', '2', '-c:a', 'pcm_s16le', str(temporary)], check=True)
        temporary.replace(source)
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(source), '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '192k', '-id3v2_version', '3', str(exports / export_name)], check=True)
        meters.append({'file': source_name, 'input': meter, 'target_lufs': -18})
    (cache / 'sound_01.json').write_text(json.dumps({'loudness': meters, 'narration_only': True, 'one_whole_script_synthesis': True, 'sentence_breath_boundary_edit_count': len(edits), 'audio_speed_processing': 1.0, 'pitch_processing': 0, 'direct_audio_listening': False, 'voice_rms': float(np.sqrt(np.mean(narration ** 2))), 'ambience_rms': float(np.sqrt(np.mean(ambience ** 2)))}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('전체 Qwen3 녹음을 문장과 호흡 경계에서 잘라 배치하는 단계 :: ', timing['duration'], len(edits), flush=True)

if args.stage == 'art':
    shutil.copy2(root / p.get('thumbnail_background', 'references/thumbnail_background_05.png'), exports / p['exports']['thumbnail'])
    ending = Image.new('RGB', (1080, 1920), '#030708')
    logo = Image.open(root / 'references/scp_logo_01.png').convert('RGBA')
    logo.thumbnail((130, 130), Image.Resampling.LANCZOS)
    ending.paste(logo, (490 - logo.width // 2, 350), logo)
    draw = ImageDraw.Draw(ending)
    for text, y, size, color in [('SCP-939', 545, 77, '#ffffff'), ('WITH MANY VOICES', 660, 44, '#dddddd'), ('OBJECT CLASS:', 790, 38, '#dddddd'), ('KETER', 854, 64, '#df5555'), ('SECURE. CONTAIN. PROTECT.', 1020, 34, '#eeeeee'), ('확보. 격리. 보호.', 1100, 36, '#dddddd')]:
        font = ImageFont.truetype(font_path, size)
        draw.text((490, y), text, font=font, fill=color, anchor='mt')
    ending.save(root / 'images/ending_05.png')
    (cache / 'art_bounds_01.json').write_text(json.dumps({'thumbnail': '이미지와 큰 문구의 크기 대비 및 대각선 배치를 함께 생성한 원본 유지', 'safe_area': p['safe_area']}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    reference = root / p['voices']['narrator']['reference']
    subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(reference), '-af', 'loudnorm=I=-17:TP=-2:LRA=9', '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '192k', '-id3v2_version', '3', str(exports / 'original_reference_ep36_ep37.mp3')], check=True)
    print('썸네일과 케테르 등급 고정 엔딩을 저장하는 단계 :: ', p['exports']['thumbnail'], flush=True)

if args.stage == 'clips':
    shots = timing['shots'] + [{'id': 9, 'image': 'images/ending_05.png', 'clip': 'clips/revision_05/ending_05.mp4', 'frames': timing['ending_frames'], 'duration': p['ending_seconds']}]
    for shot in shots:
        if args.shot and shot['id'] != args.shot:
            continue
        filters = 'format=yuv420p,setsar=1'
        if shot['id'] in (1,):
            frames = shot['frames']
            filters = f"scale=2160:3840,zoompan=z='1+0.012*on/{max(frames - 1, 1)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,format=yuv420p,setsar=1"
        if shot['id'] == 1:
            filters += ',fade=t=in:st=0:d=0.20'
        if shot['id'] == 8:
            filters += f",fade=t=out:st={shot['duration'] - .35:.6f}:d=0.35"
        if shot['id'] == 9:
            filters += ',fade=t=in:st=0:d=0.35,fade=t=out:st=4.4:d=0.6'
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-threads', '4', '-filter_threads', '2', '-loop', '1', '-framerate', '30', '-i', str(root / shot['image']), '-vf', filters, '-an', '-frames:v', str(shot['frames']), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'constqp', '-qp', '18', '-bf', '0', '-g', '60', '-pix_fmt', 'yuv420p', str(root / shot['clip'])], check=True)
        print('장면을 안정된 화면으로 인코딩하는 단계 :: ', shot['id'], shot['duration'], flush=True)
    concat = 'ffconcat version 1.0\n' + ''.join("file '" + (root / shot['clip']).resolve().as_posix() + "'\n" for shot in shots)
    (cache / 'clips_01.ffconcat').write_text(concat, encoding='utf-8')

if args.stage == 'mux':
    video = exports / p['exports']['video']
    command = [ff, '-nostdin', '-y', '-hide_banner', '-threads', '5', '-filter_threads', '3', '-f', 'concat', '-safe', '0', '-i', str(cache / 'clips_01.ffconcat'), '-i', str(root / 'audio/mix_05.wav'), '-vf', 'ass=.production/revision_05/captions_01.ass', '-map', '0:v:0', '-map', '1:a:0', '-frames:v', str(timing['total_frames']), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'h264_nvenc', '-preset', 'p6', '-tune', 'hq', '-rc', 'vbr', '-cq', '20', '-b:v', '2100k', '-maxrate', '2500k', '-bufsize', '5000k', '-multipass', 'fullres', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-metadata', 'title=' + p['title'], str(video)]
    with (cache / 'encode_01.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=root, check=True, stdout=log, stderr=log)
    assert video.stat().st_size < 50_000_000, video.stat().st_size
    p['encoding'] = {'encoder': 'h264_nvenc p6 HQ VBR full-resolution multipass', 'video_kbps': 2100, 'maximum_video_kbps': 2500, 'audio': 'AAC 192kbps stereo 48kHz', 'audio_speed_processing': 1.0, 'actual_bytes': video.stat().st_size}
    (root / 'project_05.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('완성 MP4와 자막을 결합하는 단계 :: ', video.stat().st_size, flush=True)

if args.stage == 'verify':
    video = exports / p['exports']['video']
    info = subprocess.run([ff, '-hide_banner', '-i', str(video)], capture_output=True).stderr.decode('utf-8', errors='replace')
    assert re.search(r'Video: h264[^\n]*1080x1920[^\n]*30 fps', info), info
    assert re.search(r'Audio: aac[^\n]*48000 Hz, stereo', info), info
    subprocess.run([ff, '-v', 'error', '-xerror', '-i', str(video), '-f', 'null', '-'], check=True, capture_output=True)
    assert video.stat().st_size < 50_000_000
    assert hashlib.sha256((root / 'source_script_05.txt').read_bytes()).hexdigest() == p['source_sha256']
    voice = p['voices']['narrator']
    source = (root / voice['continuous_audio']).with_suffix('.wav')
    metadata = json.loads(source.with_suffix('.json').read_text(encoding='utf-8'))
    assert metadata['model'] == 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'
    assert metadata['generation_settings'] == {}
    assert metadata['post_synthesis_speed_change'] is False
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert digest == hashlib.sha256(Path(metadata['raw_wave']).read_bytes()).hexdigest()
    assert hashlib.sha256((root / voice['reference']).read_bytes()).hexdigest() == voice['reference_sha256']
    samples = np.load(cache / 'narrator_full_48k_01.npy')
    with wave.open(str(root / 'audio/narration_05.wav'), 'rb') as source_wave:
        rendered = np.frombuffer(source_wave.readframes(source_wave.getnframes()), dtype='<i2').reshape(-1, 2)
    offset = round(timing['cues'][0]['start'] * sr)
    rendered_voice = rendered[offset:offset + len(samples), 0].astype(np.float64) / 32767
    correlation = float(np.corrcoef(samples[::12], rendered_voice[::12])[0, 1])
    assert correlation > .9999, correlation
    (cache / 'qwen_provenance_01.json').write_text(json.dumps({'model': metadata['model'], 'source': source.relative_to(root).as_posix(), 'source_sha256': digest, 'matches_original_qwen_run': True, 'reference_sha256': voice['reference_sha256'], 'ep36_ep37_original_reference_restored': True, 'continuous_recording_to_rendered_voice_correlation': correlation, 'one_full_script_synthesis': True, 'edited_from_full_recording_at_sentence_and_breath_boundaries': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    captions = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
    assert {c['utterance'] for c in captions} == {u['id'] for u in p['utterances']}
    for cue in captions:
        assert cue['font_size'] == 84 and len(cue['lines']) <= 2
        assert all(re.fullmatch('[가-힣A-Za-z0-9 ]+', line) for line in cue['lines'])
    review = cache / 'composition_frames_01'
    review.mkdir(exist_ok=True)
    frames = []
    shots = timing['shots'] + [{'id': 9, 'start': timing['body_frames'] / fps, 'duration': p['ending_seconds']}]
    for shot in shots:
        for label, offset in (('start', .11), ('middle', shot['duration'] / 2), ('end', shot['duration'] - .11)):
            second = shot['start'] + offset
            target = review / f"shot_{shot['id']:02d}_{label}.png"
            subprocess.run([ff, '-v', 'error', '-y', '-ss', str(second), '-i', str(video), '-frames:v', '1', str(target)], check=True)
            frames.append({'shot': shot['id'], 'position': label, 'second': second, 'file': target.relative_to(root).as_posix()})
    (cache / 'verification_01.json').write_text(json.dumps({'duration': timing['duration'], 'bytes': video.stat().st_size, 'resolution': [1080, 1920], 'fps': 30, 'decode_errors': 0, 'audio_speed_processing': 1.0, 'dialogue_voice_effects': 'none', 'continuous_synthesis_per_speaker': True, 'subtitle_size': 84, 'subtitle_punctuation': 0, 'direct_audio_listening': False, 'composition_frames': frames, 'individual_visual_review': 'pending', 'subtitle_render_bounds_review': 'pending'}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('완성 영상 디코딩과 개별 프레임을 확인하는 단계 :: ', len(frames), flush=True)

if args.stage == 'publish':
    report = json.loads((cache / 'verification_01.json').read_text(encoding='utf-8'))
    assert report['individual_visual_review'] == 'complete'
    assert report['subtitle_render_bounds_review'] == 'complete'
    title = html.escape(p['title'])
    video = p['exports']['video']
    thumbnail = p['exports']['thumbnail']
    seconds = round(timing['duration'])
    megabytes = (exports / video).stat().st_size / 1_000_000
    voice = p['voices']['narrator']
    page = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{margin:0;background:#100e12;color:#eee;font:16px/1.7 "Malgun Gothic",sans-serif}}main{{max-width:1020px;margin:auto;padding:28px}}h1{{font-size:25px}}a{{color:#efb49a}}video{{width:min(100%,440px);max-height:82vh;background:#000}}.links a{{display:inline-block;margin:0 18px 12px 0}}.note{{padding:16px;background:#241c22;border-radius:8px;margin:20px 0}}.thumb{{width:min(100%,380px)}}audio{{width:min(100%,440px)}}</style></head>
<body><main><h1>{title}</h1><p>{html.escape(p['subtitle'])} · 나레이션 전용 재제작본</p><p>{seconds // 60}분 {seconds % 60:02d}초 · 1080×1920 · 30FPS · H.264/AAC · {megabytes:.2f} MB</p>
<video controls preload="metadata" poster="{thumbnail}" src="{video}"></video>
<p class="links"><a href="{video}" download>완성 영상 MP4</a><a href="{thumbnail}" download>썸네일 PNG</a><a href="subtitles_05.srt" download>한국어 자막 SRT</a><a href="narration_05.mp3">편집한 나레이션</a><a href="audio_mix_05.mp3">전체 음향</a><a href="upload_text_01.txt">유튜브 제목과 설명</a></p>
<p>잠긴 문 안에서 실종된 동료의 목소리가 들렸습니다. 그러나 두 개의 독립 센서는, 이미 그의 맥박이 끊겼다고 알리고 있었습니다.</p>
<p>이번 제작에 사용한 36·37화 원본 기준 음색</p><audio controls preload="metadata" src="original_reference_ep36_ep37.mp3"></audio>
<p>전체 대본을 한 번에 읽은 Qwen3 원음</p><audio controls preload="metadata" src="../{voice['continuous_audio']}"></audio>
<p class="links"><a href="../{Path(voice['continuous_audio']).with_suffix('.json').as_posix()}">Qwen3 생성 기록</a><a href="../.production/revision_05/baseline_reference_01.json">원본 음색 파일 대조</a><a href="../.production/revision_05/narration_edit_map_01.json">전체 녹음의 문장별 편집 위치</a><a href="../narration_script_05.txt">발화 대본</a><a href="../source_script_05.txt">대본과 화면 구성</a><a href="../images/gallery_05.html">장면 이미지</a><a href="../prompts/generation_manifest_05.json">이미지 프롬프트와 생성 기록</a><a href="../credits_05.txt">원작 출처와 제작 기록</a></p>
<a href="{thumbnail}"><img class="thumb" src="{thumbnail}" alt="SCP939 죽은 동료가 부르고 있다 세로 썸네일"></a>
<div class="note">36·37화와 파일 해시가 같은 원본 기준 음원을 사용했습니다. Qwen3-TTS Base에 전체 대본을 한 번에 넘겨 음성을 만든 뒤, 그 녹음을 문장과 호흡 경계에서 잘라 화면과 자막에 맞춰 편집했습니다. 당시 기본 합성 설정을 사용했고 등장인물 대사와 목소리 연기는 넣지 않았습니다. 합성 후 속도와 피치는 바꾸지 않았습니다. 원고 대조·음성 인식·파형·음량과 영상 오류를 자동 확인하고 장면 및 자막 프레임을 검수했습니다. 실제 소리를 직접 들을 수 없어 청취에 의한 음색·억양·자연스러움 확인은 수행하지 못했습니다.</div>
<p>원작 <a href="https://scp-wiki.wikidot.com/scp-939">SCP-939 — With Many Voices</a> · Adam Smascher and EchoFourDelta · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></main></body></html>'''
    (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
    upload = p['title'] + '\n\n잠긴 문 너머에서 실종된 동료의 구조 요청이 들렸습니다.\n그러나 두 개의 독립 센서는, 이미 그의 맥박이 끊겼다고 알리고 있었습니다.\n\n#SCP #SCP939 #SCP재단 #많은목소리 #공포 #미스터리 #Shorts\n'
    for name in ('upload_text_01.txt', 'upload_text_05.txt'):
        (exports / name).write_text(upload, encoding='utf-8')
    (root / 'credits_05.txt').write_text('SCP-939 — With Many Voices\nAuthors: Adam Smascher and EchoFourDelta\nhttps://scp-wiki.wikidot.com/scp-939\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n\n' + p['adaptation_note'] + '\n\n각색 영상과 제작 원고: CC BY-SA 3.0\n삭제된 이전 영상과 이미지는 복구하지 않았습니다\n장면 이미지와 역동적인 세로 썸네일: 내장 image_gen으로 새로 생성\n음성: Qwen/Qwen3-TTS-12Hz-1.7B-Base\n기준 음원: 36화와 37화 원본 voice_narrator_01.wav 파일 해시 일치\n기준 음원 SHA256: ' + voice['reference_sha256'] + '\n전체 대본을 한 번에 합성한 뒤 문장 및 호흡 경계에서 편집\n등장인물 대사 및 별도 인물 음성 없음\n기본 합성 설정 복원 후 음성 속도와 피치 변경 없음\n음성 검수는 자동 인식 원고 대조 파형 음량 확인이며 직접 청취는 수행하지 못했습니다\n', encoding='utf-8')
    gallery = '<!doctype html><html lang="ko"><meta charset="utf-8"><title>EP38 나레이션 전용 장면 이미지</title><body style="background:#131015;color:white;font-family:Malgun Gothic">'
    for shot in p['shots']:
        gallery += f'<h2>SCENE {shot["id"]:02d} {html.escape(shot["title"])}</h2><a href="{Path(shot["image"]).name}"><img style="width:360px;max-width:100%" src="{Path(shot["image"]).name}" alt="{html.escape(shot["title"])}"></a>'
    gallery += '</body></html>'
    (root / 'images/gallery_05.html').write_text(gallery, encoding='utf-8')
    print('38화 나레이션 전용 완성본과 재생 페이지를 저장하는 단계 :: ', str(exports / '00_LATEST.html'), flush=True)
