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
root = base / 'scp_document/shorts/scp_939_ep38'
cache = root / '.production/revision_03'
exports = root / 'exports'
p = json.loads((root / 'project_03.json').read_text(encoding='utf-8'))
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
    assert len(records) == 11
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
        if role == 'agent':
            assert hashlib.sha256(source.read_bytes()).hexdigest() == p['female_preserved_sha256']
            samples = np.load(root / '.production/revision_02/agent_full_48k_01.npy')
            np.save(cache / 'agent_full_48k_01.npy', samples)
            role_audio[role] = samples
            loudness.append({'role': role, 'normalization': 'accepted female dialogue samples preserved exactly', 'speed': 1.0, 'pitch': 0})
            continue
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
        camera = 'stable 1.2 percent optical push' if shot['id'] in (1, 6, 10) else 'locked camera; no reframing of bodies'
        shots.append(dict(shot, start_frame=start_frame, end_frame=end_frame, frames=end_frame - start_frame, start=start_frame / fps, end=end_frame / fps, duration=(end_frame - start_frame) / fps, camera=camera))
        start_frame = end_frame
    total_frames = body_frames + p['ending_seconds'] * fps
    timing = {'fps': fps, 'sample_rate': sr, 'body_frames': body_frames, 'ending_frames': p['ending_seconds'] * fps, 'total_frames': total_frames, 'duration': total_frames / fps, 'cues': cues, 'shots': shots, 'speaker_loudness': loudness, 'audio_speed_processing': 1.0, 'continuous_synthesis': True}
    assert 130 <= timing['duration'] <= 152, timing['duration']
    (cache / 'timeline_01.json').write_text(json.dumps(timing, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    p['actual_duration_seconds'] = timing['duration']
    p['timing_file'] = '.production/revision_03/timeline_01.json'
    (root / 'project_03.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    font = ImageFont.truetype(font_path, p['subtitle_size'])
    stroke = 5
    max_width = 1000
    block_map = {
        1: [['문 좀 열어 주세요', '여기 갇혀 있어요']],
        2: [['정전된 격리동에서', '잠긴 문 너머로'], ['구조 요청이 들렸습니다']],
        3: [['민석 씨', '들리세요'], ['문에서 조금만', '물러나세요']],
        4: [['다쳤어요', '혼자 나갈 수가 없어요']],
        5: [['함께 근무하던 동료', '민석의 목소리였습니다']],
        6: [['민석의 맥박은', '이미 끊겨 있었습니다'], ['독립된 두 센서가 같은', '결과를 보내고 있었습니다']],
        7: [['이상하네요'], ['이 문 아까도', '본 것 같은데요']],
        8: [['요원은 마스크를 썼지만'], ['복도에 들어온 순간은', '기억하지 못했습니다']],
        9: [['카메라 기록 속에서도', '요원은 같은 문 앞에서'], ['같은 목소리를', '듣고 있었습니다']],
        10: [['생체 신호', '소실 확인'], ['이 문은 절대', '열면 안 됩니다']],
        11: [['기록 속에서는', '물러났지만'], ['지금은 그 문을 다시', '열려 하고 있었습니다']],
        12: [['문 좀 열어 주세요', '여기 갇혀 있어요']],
        13: [['민석 씨라면', '제 이름을 말해 보세요']],
        14: [['다쳤어요', '혼자 나갈 수가 없어요']],
        15: [['관찰창에 눈이 없는 붉은', '생명체가 나타났습니다'], ['사람의 목소리가'], ['그 생명체의 입안에서', '흘러나왔습니다']],
        16: [['관제실 구조 요청', '취소합니다'], ['조명 확보하고', '철수하겠습니다']],
        17: [['투광등이 켜지자'], ['생명체가 어둠 속으로', '물러났습니다'], ['요원은 불이 켜진', '복도로 철수했습니다']],
        18: [['이 생명체는 케테르', '등급의 SCP939입니다'], ['눈이 없는 포식자로', '무리 지어 사냥합니다']],
        19: [['희생자의 목소리로', '다음 먹잇감을 유인합니다'], ['음성을 분석해도'], ['실제 사람과', '구별할 수 없습니다']],
        20: [['개체의 숨을 들이마시면'], ['새로운 기억을', '제대로 남기지 못합니다'], ['개체에게서 벗어나도'], ['영향은 평균 삼십 분 더', '이어집니다']],
        21: [['밝은 빛을 싫어해', '어둠 속에 숨습니다'], ['구조 요청이 들려도'], ['생존자가 있다는', '뜻은 아닙니다']],
        22: [['문 너머에서 민석의', '목소리가 다시 들렸습니다']],
        23: [['문 좀 열어 주세요']],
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
            for j in range(6):
                display_to_spoken.append(token_start + min(j, 6))
            display_to_spoken.extend(range(token_start + 7, len(spoken_clean)))
            assert len('에스씨피구삼구') == 7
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
            bottom = {3: 810, 4: 710, 6: 620, 8: 1180, 9: 1180}.get(u['shot'], 1180)
            if u['shot'] == 8:
                bottom = 620
            if u['shot'] == 9:
                bottom = 620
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
    (exports / 'subtitles_03.srt').write_text('\n'.join(srt), encoding='utf-8')
    print('연속 음성 기준 장면과 확대 자막을 배치하는 단계 :: ', timing['duration'], len(captions), flush=True)

if args.stage == 'sound':
    count = timing['total_frames'] * (sr // fps)
    narration = np.zeros((count, 2), dtype=np.float32)
    sources = {role: np.load(cache / f'{role}_full_48k_01.npy') for role in p['voices']}
    for cue in timing['cues']:
        samples = sources[cue['voice']][cue['source_start_sample']:cue['source_end_sample']]
        lo = round(cue['start'] * sr)
        pan = 0
        stereo = np.column_stack((samples * (1 - pan), samples * (1 + pan)))
        narration[lo:lo + len(samples)] += stereo
    t = np.arange(count, dtype=np.float32) / sr
    envelope = np.minimum(t / 1.0, 1) * np.clip((timing['duration'] - t) / 2.0, 0, 1)
    rng = np.random.default_rng(939)
    noise = np.convolve(rng.normal(0, 1, count + 31).astype(np.float32), np.ones(32, dtype=np.float32) / 32, mode='valid')
    bed = noise * .0028 + np.sin(2 * np.pi * 47 * t) * .0007 + np.sin(2 * np.pi * 71.03 * t) * .0004
    bed *= envelope
    ambience = np.column_stack((bed, np.roll(bed, 157) * .97))
    events = []
    for sid, kind in ((3, 'pulse loss'), (6, 'glass presence'), (7, 'floodlight relay'), (10, 'empty corridor')):
        shot = next(s for s in timing['shots'] if s['id'] == sid)
        begin = round((shot['start'] + .06) * sr)
        length = round((.22 if sid == 7 else .8) * sr)
        x = np.arange(length) / sr
        if sid == 7:
            sound = rng.normal(0, 1, length).astype(np.float32) * np.exp(-x / .018) * .006
            sound += np.sin(2 * np.pi * 98 * x) * np.exp(-x / .1) * .004
        elif sid == 3:
            sound = np.sin(2 * np.pi * 740 * x) * np.exp(-x / .11) * .0015
        else:
            sound = (np.sin(2 * np.pi * 42 * x) + .5 * np.sin(2 * np.pi * 63 * x)) * np.minimum(x / .2, 1) * np.exp(-x / .45) * .0015
        ambience[begin:begin + length] += sound[:, None]
        events.append({'shot': sid, 'second': shot['start'] + .06, 'kind': kind})
    ending_start = timing['body_frames'] * (sr // fps)
    ambience[ending_start:] *= np.linspace(1, 0, count - ending_start)[:, None]
    mix = narration + ambience
    assert np.max(np.abs(mix)) < 1.0
    for filename, samples in (('narration_03.wav', narration), ('mix_03.wav', mix)):
        with wave.open(str(root / 'audio' / filename), 'wb') as output:
            output.setparams((2, 2, sr, 0, 'NONE', 'not compressed'))
            output.writeframes((np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
    meters = []
    for source_name, export_name in (('narration_03.wav', 'narration_03.mp3'), ('mix_03.wav', 'audio_mix_03.mp3')):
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
    (cache / 'sound_01.json').write_text(json.dumps({'events': events, 'loudness': meters, 'audio_speed_processing': 1.0, 'pitch_processing': 0, 'continuous_synthesis': True, 'direct_audio_listening': False, 'voice_rms': float(np.sqrt(np.mean(narration ** 2))), 'ambience_rms': float(np.sqrt(np.mean(ambience ** 2)))}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('세 화자의 음량과 복도 환경음을 맞추는 단계 :: ', timing['duration'], flush=True)

if args.stage == 'art':
    thumb = Image.open(root / 'references/thumbnail_background_01.png').convert('RGB')
    draw = ImageDraw.Draw(thumb)
    entries = [('SCP 기밀 다큐멘터리', 115, 310, 34, '#eeeeee'), ('EP38', 750, 310, 32, '#f1bd78'), ('SCP-939', 110, 369, 115, '#ffffff'), ('많은 목소리', 115, 510, 78, '#eb6e62'), ('죽은 동료의 목소리', 115, 1120, 61, '#ffffff')]
    bounds = []
    for text, x, y, size, color in entries:
        font = ImageFont.truetype(font_path, size)
        draw.text((x, y), text, font=font, fill=color, stroke_width=4, stroke_fill='#090c10', anchor='lt')
        box = draw.textbbox((x, y), text, font=font, stroke_width=4, anchor='lt')
        assert 100 <= box[0] < box[2] <= 880 and 300 <= box[1] < box[3] <= 1220, (text, box)
        bounds.append({'text': text, 'bounds': box})
    thumb.save(exports / p['exports']['thumbnail'])
    ending = Image.new('RGB', (1080, 1920), '#030405')
    logo = Image.open(root / 'references/scp_logo_01.png').convert('RGBA')
    logo.thumbnail((130, 130), Image.Resampling.LANCZOS)
    ending.paste(logo, (490 - logo.width // 2, 350), logo)
    draw = ImageDraw.Draw(ending)
    for text, y, size, color in [('SCP-939', 545, 77, '#ffffff'), ('WITH MANY VOICES', 660, 44, '#dddddd'), ('OBJECT CLASS:', 790, 38, '#dddddd'), ('KETER', 854, 64, '#df5555'), ('SECURE. CONTAIN. PROTECT.', 1020, 34, '#eeeeee'), ('확보. 격리. 보호.', 1100, 36, '#dddddd')]:
        font = ImageFont.truetype(font_path, size)
        draw.text((490, y), text, font=font, fill=color, anchor='mt')
    ending.save(root / 'images/ending_01.png')
    (cache / 'art_bounds_01.json').write_text(json.dumps({'thumbnail': bounds, 'safe_area': p['safe_area']}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('세로 썸네일과 고정 엔딩을 완성하는 단계 :: ', p['exports']['thumbnail'], flush=True)

if args.stage == 'clips':
    shots = timing['shots'] + [{'id': 11, 'image': 'images/ending_01.png', 'clip': 'clips/revision_03/ending_03.mp4', 'frames': timing['ending_frames'], 'duration': p['ending_seconds']}]
    for shot in shots:
        filters = 'format=yuv420p,setsar=1'
        if shot['id'] in (1, 6, 10):
            frames = shot['frames']
            filters = f"scale=2160:3840,zoompan=z='1+0.012*on/{max(frames - 1, 1)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,format=yuv420p,setsar=1"
        if shot['id'] == 1:
            filters += ',fade=t=in:st=0:d=0.20'
        if shot['id'] == 10:
            filters += f",fade=t=out:st={shot['duration'] - .35:.6f}:d=0.35"
        if shot['id'] == 11:
            filters += ',fade=t=in:st=0:d=0.35,fade=t=out:st=4.4:d=0.6'
        subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-threads', '4', '-filter_threads', '2', '-loop', '1', '-framerate', '30', '-i', str(root / shot['image']), '-vf', filters, '-an', '-frames:v', str(shot['frames']), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'constqp', '-qp', '18', '-bf', '0', '-g', '60', '-pix_fmt', 'yuv420p', str(root / shot['clip'])], check=True)
        print('장면을 안정된 화면으로 인코딩하는 단계 :: ', shot['id'], shot['duration'], flush=True)
    concat = 'ffconcat version 1.0\n' + ''.join("file '" + (root / shot['clip']).resolve().as_posix() + "'\n" for shot in shots)
    (cache / 'clips_01.ffconcat').write_text(concat, encoding='utf-8')

if args.stage == 'mux':
    video = exports / p['exports']['video']
    command = [ff, '-nostdin', '-y', '-hide_banner', '-threads', '5', '-filter_threads', '3', '-f', 'concat', '-safe', '0', '-i', str(cache / 'clips_01.ffconcat'), '-i', str(root / 'audio/mix_03.wav'), '-vf', 'ass=.production/revision_03/captions_01.ass', '-map', '0:v:0', '-map', '1:a:0', '-frames:v', str(timing['total_frames']), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'h264_nvenc', '-preset', 'p6', '-tune', 'hq', '-rc', 'vbr', '-cq', '20', '-b:v', '2100k', '-maxrate', '2500k', '-bufsize', '5000k', '-multipass', 'fullres', '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-metadata', 'title=' + p['title'], str(video)]
    with (cache / 'encode_01.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=root, check=True, stdout=log, stderr=log)
    assert video.stat().st_size < 50_000_000, video.stat().st_size
    p['encoding'] = {'encoder': 'h264_nvenc p6 HQ VBR full-resolution multipass', 'video_kbps': 2100, 'maximum_video_kbps': 2500, 'audio': 'AAC 192kbps stereo 48kHz', 'audio_speed_processing': 1.0, 'actual_bytes': video.stat().st_size}
    (root / 'project_03.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('완성 MP4와 자막을 결합하는 단계 :: ', video.stat().st_size, flush=True)

if args.stage == 'verify':
    video = exports / p['exports']['video']
    info = subprocess.run([ff, '-hide_banner', '-i', str(video)], capture_output=True).stderr.decode('utf-8', errors='replace')
    assert re.search(r'Video: h264[^\n]*1080x1920[^\n]*30 fps', info), info
    assert re.search(r'Audio: aac[^\n]*48000 Hz, stereo', info), info
    subprocess.run([ff, '-v', 'error', '-xerror', '-i', str(video), '-f', 'null', '-'], check=True, capture_output=True)
    assert video.stat().st_size < 50_000_000
    assert hashlib.sha256((root / 'source_script_03.txt').read_bytes()).hexdigest() == p['source_sha256']
    captions = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
    assert {c['utterance'] for c in captions} == {u['id'] for u in p['utterances']}
    for cue in captions:
        assert cue['font_size'] == 84 and len(cue['lines']) <= 2
        assert all(re.fullmatch('[가-힣A-Za-z0-9 ]+', line) for line in cue['lines'])
    review = cache / 'composition_frames_01'
    review.mkdir(exist_ok=True)
    frames = []
    shots = timing['shots'] + [{'id': 11, 'start': timing['body_frames'] / fps, 'duration': p['ending_seconds']}]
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
    page = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{margin:0;background:#0d1116;color:#eee;font:16px/1.7 "Malgun Gothic",sans-serif}}main{{max-width:1020px;margin:auto;padding:28px}}h1{{font-size:25px}}a{{color:#efb392}}video{{width:min(100%,440px);max-height:82vh;background:#000}}.links a{{display:inline-block;margin:0 18px 12px 0}}.note{{padding:16px;background:#182029;border-radius:8px;margin:20px 0}}.thumb{{width:min(100%,380px)}}</style></head>
<body><main><h1>{title}</h1><p>원고·나레이션·민석 대사 수정본 · {html.escape(p['subtitle'])}</p><p>{seconds // 60}분 {seconds % 60:02d}초 · 1080×1920 · 30FPS · H.264/AAC · {megabytes:.2f} MB</p>
<video controls preload="metadata" poster="{thumbnail}" src="{video}"></video>
<p class="links"><a href="{video}" download>완성 영상 MP4</a><a href="{thumbnail}" download>썸네일 PNG</a><a href="subtitles_03.srt" download>한국어 자막 SRT</a><a href="narration_03.mp3">나레이션과 대사</a><a href="audio_mix_03.mp3">전체 음향</a><a href="upload_text_03.txt">유튜브 제목과 설명</a></p>
<p>잠긴 문 안에서 동료의 목소리가 들렸습니다. 사건과 대화를 따라간 뒤, 후반에 SCP-939의 특징을 짧게 정리합니다.</p>
<p>나레이션 연속 원음</p><audio controls preload="metadata" src="../{p['voices']['narrator']['continuous_audio']}"></audio>
<p>민석의 목소리 대사 원음</p><audio controls preload="metadata" src="../{p['voices']['victim']['continuous_audio']}"></audio>
<p>여성 구조 요원 대사 원음</p><audio controls preload="metadata" src="../{p['voices']['agent']['continuous_audio']}"></audio>
<p class="links"><a href="../{Path(p['voices']['narrator']['continuous_audio']).with_suffix('.json').as_posix()}">나레이션 Qwen3 생성 기록</a><a href="../{Path(p['voices']['victim']['continuous_audio']).with_suffix('.json').as_posix()}">남성 대사 Qwen3 생성 기록</a><a href="../{Path(p['voices']['agent']['continuous_audio']).with_suffix('.json').as_posix()}">여성 대사 Qwen3 생성 기록</a></p>
<a href="{thumbnail}"><img class="thumb" src="{thumbnail}" alt="EP38 SCP939 많은 목소리 세로 썸네일"></a>
<p class="links"><a href="../narration_script_03.txt">발화 대본</a><a href="../source_script_03.txt">대본과 화면 구성</a><a href="../images/gallery_01.html">장면 이미지</a><a href="../prompts/generation_manifest_01.json">이미지 프롬프트와 생성 기록</a><a href="../credits_03.txt">원작 출처와 제작 기록</a></p>
<div class="note">여성 대사 원음은 보존했습니다. 나레이션은 기존 초반 녹음의 음색을 기준으로 고정하고, 다듬은 전체 원고를 Qwen3-TTS Base에 한 번에 전달해 다시 연속 합성했습니다. 민석의 대사는 헐떡임과 과장된 어절 강조를 금지하고 Qwen3-TTS VoiceDesign으로 다시 만들었습니다. 음성 속도·피치 변경과 무전·금속성·딜레이 효과를 적용하지 않았습니다. 원고 대조·파형·음량·음성 인식으로 자동 검수했습니다. 이 환경에서는 실제 소리를 들을 수 없어 직접 청취에 의한 억양·자연스러움 확인은 수행하지 않았습니다.</div>
<p>원작 <a href="https://scp-wiki.wikidot.com/scp-939">SCP-939</a> · Adam Smascher and EchoFourDelta · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></main></body></html>'''
    (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
    (exports / 'upload_text_03.txt').write_text(p['title'] + '\n\n잠긴 문 너머에서 동료의 구조 요청이 들렸습니다.\n하지만 두 개의 맥박 센서는, 이미 그가 살아 있지 않다고 알리고 있었습니다.\n\n#SCP #SCP939 #SCP재단 #많은목소리 #공포 #미스터리 #Shorts\n', encoding='utf-8')
    (root / 'credits_03.txt').write_text('SCP-939 — With Many Voices\nAuthors: Adam Smascher and EchoFourDelta\nhttps://scp-wiki.wikidot.com/scp-939\nCC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n\n' + p['adaptation_note'] + '\n\n각색 영상과 제작 원고: CC BY-SA 3.0\n원작 페이지의 사진은 사용하지 않았습니다\n장면 이미지와 썸네일 배경: 기존 내장 image_gen 결과 보존\n원고: 입안에서 들려오는 목소리 빛을 싫어해 어둠에 숨는 행동 개체의 숨에 따른 기억 형성 방해와 잔류 영향을 명확히 검수했습니다\n나레이션: 기존 초반 14.49초의 기준 음색을 고정한 Qwen3-TTS 1.7B Base 전체 원고 연속 재합성 non_streaming_mode true\n남성 대사: 헐떡임 과장된 어절 끊김과 강조를 금지한 Qwen3-TTS 1.7B VoiceDesign 전체 연속 재합성\n여성 대사: 수정본 02의 원음을 그대로 보존했습니다\n음성 속도 피치 변경과 무전 금속성 딜레이 효과를 적용하지 않았습니다\n음향: 기존 격리동 환기 저음 전기 릴레이 환경음\n음성 검수: faster-whisper small 원고 대조 단어 시각 파형 음량 자동 검수\n이 환경에서는 실제 소리를 들을 수 없어 직접 청취 완료로 보고하지 않습니다\n', encoding='utf-8')
    print('완성 영상 재생 페이지를 저장하는 단계 :: ', str(exports / '00_LATEST.html'), flush=True)
