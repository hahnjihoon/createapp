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
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_7179_ep39'
cache = root / '.production/revision_01'
exports = root / 'exports'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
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
        original = root / f'references/generated_{key}_01.png'
        shutil.copy2(record['source'], original)
        photo = Image.open(original).convert('RGB')
        before = photo.size
        target = root / ('references/thumbnail_background_01.png' if key == 'thumbnail' else f'images/shot_{key}_01.png')
        photo = ImageOps.fit(photo, (1080, 1920), Image.Resampling.LANCZOS, centering=(.5, .5))
        photo.save(target)
        record.update(workspace_original=original.relative_to(root).as_posix(), workspace_image=target.relative_to(root).as_posix(), original_size=before, output_size=[1080, 1920], resampling='종횡비를 보존한 확대와 중앙 가장자리 크롭', sha256=hashlib.sha256(target.read_bytes()).hexdigest())
        records.append(record)
    assert len(records) == 9
    (root / 'prompts/generation_manifest_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'assets': records}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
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
    assert 135 <= timing['duration'] <= 168, timing['duration']
    (cache / 'timeline_01.json').write_text(json.dumps(timing, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    p['actual_duration_seconds'] = timing['duration']
    p['timing_file'] = '.production/revision_01/timeline_01.json'
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    font = ImageFont.truetype(font_path, p['subtitle_size'])
    stroke = 5
    max_width = 1040
    block_map = {
        1: [['죽은 뒤 완벽한 섬에서', '눈을 뜬다면 어떨까요'], ['세이프 등급의', 'SCP7179는'], ['죽은 사람의 의식이', '도착하는 공간입니다']],
        2: [['따뜻한 바다와 작은 섬'], ['먹을 것과 집이 있습니다'], ['아픈 몸도 건강해집니다'], ['하지만 이곳에는', '밤이 오지 않습니다'], ['세이프 등급인 이유는'], ['재단이 따로 가둬 둘', '필요가 없기 때문입니다']],
        3: [['재단은 암을 앓던', '서른네 살 남성'], ['폴 히들스턴의 의식에', '관측 장치를 연결했습니다'], ['그가 숨진 뒤 도착한 곳도', '같은 섬이었습니다'], ['장치가 보내오는 기록은'], ['그가 죽은 뒤에도', '끊기지 않았습니다']],
        4: [['집에 살던 세 여성은'], ['폴이 원하는 대로만', '행동했습니다'], ['스스로 바라는 일이나'], ['자기 생각은 없었습니다']],
        5: [['삼 년이 지나자'], ['대화는 더 이상', '위로가 되지 못했습니다'], ['그는 섬을', '떠나기로 했습니다']],
        6: [['육 년째 나무로', '뗏목을 만들어'], ['바다로 나갔습니다'], ['그런데 끝까지 나아가면'], ['섬의 반대편으로', '돌아왔습니다'], ['방향을 바꿔도', '결과는 같았습니다']],
        7: [['돌아온 그는', '요리를 배웠습니다'], ['농장을 가꾸고'], ['새로운 음식을', '만들었습니다'], ['무언가를 익히는 동안에는'], ['살아갈 이유가', '생겼습니다']],
        8: [['이번에는 집을', '짓기 시작했습니다'], ['백 년이 지나고', '수백 년이 흘렀습니다'], ['섬을 건물로 채운 뒤에는'], ['허물고 다시 지었습니다']],
        9: [['하지만 할 수 있는 일을', '모두 해도'], ['시간은 끝나지 않았습니다'], ['수천 년 뒤'], ['그는 더 이상 무엇을', '해야 할지 알지 못했습니다']],
        10: [['이곳에서는 죽음으로도', '벗어날 수 없었습니다'], ['몸이 망가져도'], ['오랜 시간이 지나면', '다시 회복됐습니다'], ['재단은 그를', '볼 수 있었지만'], ['말을 전하거나', '데려올 수는 없었습니다']],
        11: [['삼백억 년이 흐른 뒤에도'], ['태양은', '같은 자리에 있었습니다'], ['마침내 그는 아무것도', '하지 않게 됐습니다']],
        12: [['기록은 그 뒤로도', '이어졌습니다'], ['상상할 수 없는', '시간이 지난 뒤'], ['마지막 문장이', '남았습니다'], ['영원의 일 초가', '지났습니다']],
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
        if 'SCP7179' in display_clean:
            prefix, suffix = display_clean.split('SCP7179')
            display_to_spoken.extend(range(len(prefix)))
            token_start = len(prefix)
            display_to_spoken.extend(token_start + j for j in (0, 1, 2, 4, 5, 6, 7))
            display_to_spoken.extend(range(token_start + 8, len(spoken_clean)))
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
            bottom = 1180 if u['shot'] in (2, 5) else 500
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
    (exports / 'subtitles_01.srt').write_text('\n'.join(srt), encoding='utf-8')
    print('연속 음성 기준 장면과 확대 자막을 배치하는 단계 :: ', timing['duration'], len(captions), flush=True)

if args.stage == 'sound':
    count = timing['total_frames'] * (sr // fps)
    narration = np.zeros((count, 2), dtype=np.float32)
    samples = np.load(cache / 'narrator_full_48k_01.npy')
    lo = round(timing['cues'][0]['start'] * sr)
    narration[lo:lo + len(samples)] = samples[:, None]
    t = np.arange(count, dtype=np.float32) / sr
    envelope = np.minimum(t / 1.2, 1) * np.clip((timing['duration'] - t) / 2, 0, 1)
    rng = np.random.default_rng(7179)
    noise = rng.normal(0, 1, count + 63).astype(np.float32)
    air = np.convolve(noise, np.ones(64, dtype=np.float32) / 64, mode='valid') * .0012
    air *= envelope
    ambience = np.column_stack((air, np.roll(air, 221) * .97))
    mix = narration + ambience
    assert np.max(np.abs(mix)) < 1
    for name, data in (('narration_01.wav', narration), ('mix_01.wav', mix)):
        with wave.open(str(root / 'audio' / name), 'wb') as output:
            output.setparams((2, 2, sr, 0, 'NONE', 'not compressed'))
            output.writeframes((np.clip(data, -1, 1) * 32767).astype('<i2').tobytes())
    meters = []
    for source_name, export_name in (('narration_01.wav', 'narration_01.mp3'), ('mix_01.wav', 'audio_mix_01.mp3')):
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
    (cache / 'sound_01.json').write_text(json.dumps({'loudness': meters, 'narration_only': True, 'narration_inserted_as_one_uncut_recording': True, 'audio_speed_processing': 1.0, 'pitch_processing': 0, 'direct_audio_listening': False, 'voice_rms': float(np.sqrt(np.mean(narration ** 2))), 'ambience_rms': float(np.sqrt(np.mean(ambience ** 2)))}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('연속 나레이션을 자르지 않고 전체 음향에 배치하는 단계 :: ', timing['duration'], flush=True)

if args.stage == 'art':
    shutil.copy2(root / p.get('thumbnail_background', 'references/thumbnail_background_01.png'), exports / p['exports']['thumbnail'])
    ending = Image.new('RGB', (1080, 1920), '#030708')
    logo = Image.open(root / 'references/scp_logo_01.png').convert('RGBA')
    logo.thumbnail((130, 130), Image.Resampling.LANCZOS)
    ending.paste(logo, (490 - logo.width // 2, 350), logo)
    draw = ImageDraw.Draw(ending)
    for text, y, size, color in [('SCP-7179', 545, 77, '#ffffff'), ('E IS FOR ETERNITY', 660, 44, '#dddddd'), ('OBJECT CLASS:', 790, 38, '#dddddd'), ('SAFE', 854, 64, '#7bcda8'), ('SECURE. CONTAIN. PROTECT.', 1020, 34, '#eeeeee'), ('확보. 격리. 보호.', 1100, 36, '#dddddd')]:
        font = ImageFont.truetype(font_path, size)
        draw.text((490, y), text, font=font, fill=color, anchor='mt')
    ending.save(root / 'images/ending_01.png')
    (cache / 'art_bounds_01.json').write_text(json.dumps({'thumbnail': '이미지와 큰 문구의 크기 대비 및 대각선 배치를 함께 생성한 원본 유지', 'safe_area': p['safe_area']}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('썸네일과 세이프 등급 고정 엔딩을 저장하는 단계 :: ', p['exports']['thumbnail'], flush=True)

if args.stage == 'clips':
    shots = timing['shots'] + [{'id': 9, 'image': 'images/ending_01.png', 'clip': 'clips/revision_01/ending_01.mp4', 'frames': timing['ending_frames'], 'duration': p['ending_seconds']}]
    for shot in shots:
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
    command = [ff, '-nostdin', '-y', '-hide_banner', '-threads', '5', '-filter_threads', '3', '-f', 'concat', '-safe', '0', '-i', str(cache / 'clips_01.ffconcat'), '-i', str(root / 'audio/mix_01.wav'), '-vf', 'ass=.production/revision_01/captions_01.ass', '-map', '0:v:0', '-map', '1:a:0', '-frames:v', str(timing['total_frames']), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'h264_nvenc', '-preset', 'p6', '-tune', 'hq', '-rc', 'vbr', '-cq', '20', '-b:v', '2100k', '-maxrate', '2500k', '-bufsize', '5000k', '-multipass', 'fullres', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-metadata', 'title=' + p['title'], str(video)]
    with (cache / 'encode_01.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=root, check=True, stdout=log, stderr=log)
    assert video.stat().st_size < 50_000_000, video.stat().st_size
    p['encoding'] = {'encoder': 'h264_nvenc p6 HQ VBR full-resolution multipass', 'video_kbps': 2100, 'maximum_video_kbps': 2500, 'audio': 'AAC 192kbps stereo 48kHz', 'audio_speed_processing': 1.0, 'actual_bytes': video.stat().st_size}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('완성 MP4와 자막을 결합하는 단계 :: ', video.stat().st_size, flush=True)

if args.stage == 'verify':
    video = exports / p['exports']['video']
    info = subprocess.run([ff, '-hide_banner', '-i', str(video)], capture_output=True).stderr.decode('utf-8', errors='replace')
    assert re.search(r'Video: h264[^\n]*1080x1920[^\n]*30 fps', info), info
    assert re.search(r'Audio: aac[^\n]*48000 Hz, stereo', info), info
    subprocess.run([ff, '-v', 'error', '-xerror', '-i', str(video), '-f', 'null', '-'], check=True, capture_output=True)
    assert video.stat().st_size < 50_000_000
    assert hashlib.sha256((root / 'source_script_01.txt').read_bytes()).hexdigest() == p['source_sha256']
    voice = p['voices']['narrator']
    source = (root / voice['continuous_audio']).with_suffix('.wav')
    metadata = json.loads(source.with_suffix('.json').read_text(encoding='utf-8'))
    assert metadata['model'] == 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'
    assert metadata['generation_settings']['non_streaming_mode'] is True
    assert metadata['post_synthesis_speed_change'] is False
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert digest == hashlib.sha256(Path(metadata['raw_wave']).read_bytes()).hexdigest()
    assert hashlib.sha256((root / voice['reference']).read_bytes()).hexdigest() == voice['reference_sha256']
    samples = np.load(cache / 'narrator_full_48k_01.npy')
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as source_wave:
        rendered = np.frombuffer(source_wave.readframes(source_wave.getnframes()), dtype='<i2').reshape(-1, 2)
    offset = round(timing['cues'][0]['start'] * sr)
    rendered_voice = rendered[offset:offset + len(samples), 0].astype(np.float64) / 32767
    correlation = float(np.corrcoef(samples[::12], rendered_voice[::12])[0, 1])
    assert correlation > .9999, correlation
    (cache / 'qwen_provenance_01.json').write_text(json.dumps({'model': metadata['model'], 'source': source.relative_to(root).as_posix(), 'source_sha256': digest, 'matches_original_qwen_run': True, 'reference_sha256': voice['reference_sha256'], 'continuous_recording_to_rendered_voice_correlation': correlation, 'single_uncut_narration': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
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
<style>body{{margin:0;background:#0c1319;color:#eee;font:16px/1.7 "Malgun Gothic",sans-serif}}main{{max-width:1020px;margin:auto;padding:28px}}h1{{font-size:25px}}a{{color:#8ed8da}}video{{width:min(100%,440px);max-height:82vh;background:#000}}.links a{{display:inline-block;margin:0 18px 12px 0}}.note{{padding:16px;background:#18232b;border-radius:8px;margin:20px 0}}.thumb{{width:min(100%,380px)}}audio{{width:min(100%,440px)}}</style></head>
<body><main><h1>{title}</h1><p>{html.escape(p['subtitle'])} · 남성 나레이션 전용</p><p>{seconds // 60}분 {seconds % 60:02d}초 · 1080×1920 · 30FPS · H.264/AAC · {megabytes:.2f} MB</p>
<video controls preload="metadata" poster="{thumbnail}" src="{video}"></video>
<p class="links"><a href="{video}" download>완성 영상 MP4</a><a href="{thumbnail}" download>썸네일 PNG</a><a href="subtitles_01.srt" download>한국어 자막 SRT</a><a href="narration_01.mp3">나레이션</a><a href="audio_mix_01.mp3">전체 음향</a><a href="upload_text_01.txt">유튜브 제목과 설명</a></p>
<p>죽은 뒤 도착한 섬에는 부족한 것이 없었습니다. 그러나 끝까지 나아가도 같은 섬으로 돌아왔고, 시간이 아무리 흘러도 밤은 오지 않았습니다.</p>
<p>Qwen3 나레이션 연속 원음</p><audio controls preload="metadata" src="../{voice['continuous_audio']}"></audio>
<p class="links"><a href="../{Path(voice['continuous_audio']).with_suffix('.json').as_posix()}">Qwen3 생성 기록</a><a href="../narration_script_01.txt">발화 대본</a><a href="../source_script_01.txt">대본과 화면 구성</a><a href="../images/gallery_01.html">장면 이미지</a><a href="../prompts/generation_manifest_01.json">이미지 프롬프트와 생성 기록</a><a href="../credits_01.txt">원작 출처와 제작 기록</a></p>
<a href="{thumbnail}"><img class="thumb" src="{thumbnail}" alt="SCP7179 죽어도 끝나지 않는다 세로 썸네일"></a>
<div class="note">Qwen/Qwen3-TTS-12Hz-1.7B-Base로 전체 나레이션을 한 번에 연속 합성했습니다. 기존 초반 나레이션의 기준 음색을 사용했으며, 합성 후 속도나 피치를 바꾸지 않았습니다. 등장인물 대사는 없습니다. 원고 대조·음성 인식·파형·음량과 영상 디코딩을 자동 검수하고, 장면 및 자막 프레임을 확인했습니다. 이 환경에서는 실제 소리를 들을 수 없어 직접 청취로 억양과 자연스러움을 확인하지 못했습니다.</div>
<p>원작 <a href="https://scp-wiki.wikidot.com/scp-7179">SCP-7179 — E is for Eternity</a> · Calibold · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></main></body></html>'''
    (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
    (exports / 'upload_text_01.txt').write_text(p['title'] + '\n\n죽은 뒤 도착한 섬에는 먹을 것과 집이 있었고, 아픈 몸도 건강해졌습니다.\n하지만 섬을 떠나려던 남자는, 그곳에 끝이라는 것이 없다는 사실을 알게 됐습니다.\n\n#SCP #SCP7179 #SCP재단 #영원 #공포 #미스터리 #Shorts\n', encoding='utf-8')
    (root / 'credits_01.txt').write_text('SCP-7179 — E is for Eternity\nAuthor: Calibold\nhttps://scp-wiki.wikidot.com/scp-7179\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n\n' + p['adaptation_note'] + '\n\n각색 영상과 제작 원고: CC BY-SA 3.0\n원작 페이지의 사진은 사용하지 않았습니다\n장면 이미지와 문구가 통합된 역동적인 세로 썸네일: 내장 image_gen\n나레이션: Qwen/Qwen3-TTS-12Hz-1.7B-Base 기준 음색 전체 원고 연속 합성 non_streaming_mode true\n등장인물 대사 없음\n합성 후 음성 속도 및 피치 변경 없음\n나레이션은 하나의 연속 원음 그대로 배치\n음성 검수: faster-whisper small 원고 대조와 단어 시각 파형 음량 자동 확인\n실제 소리를 들을 수 없어 직접 청취 완료로 보고하지 않습니다\n', encoding='utf-8')
    gallery = '<!doctype html><html lang="ko"><meta charset="utf-8"><title>EP39 장면 이미지</title><body style="background:#10171d;color:white;font-family:Malgun Gothic">'
    for shot in p['shots']:
        gallery += f'<h2>SCENE {shot["id"]:02d} {html.escape(shot["title"])}</h2><a href="{Path(shot["image"]).name}"><img style="width:360px;max-width:100%" src="{Path(shot["image"]).name}" alt="{html.escape(shot["title"])}"></a>'
    gallery += '</body></html>'
    (root / 'images/gallery_01.html').write_text(gallery, encoding='utf-8')
    print('EP39 완성 영상 재생 페이지를 저장하는 단계 :: ', str(exports / '00_LATEST.html'), flush=True)
