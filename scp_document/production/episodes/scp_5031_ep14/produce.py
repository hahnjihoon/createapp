import argparse
import copy
import hashlib
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import ImageFont

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['timeline', 'encode'])
parser.add_argument('--through', type=int, default=999)
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
EXPORTS = EPISODE / 'exports'
WORK = EPISODE / 'work'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
VOICE = Path(json.loads((EPISODE / 'audio/latest_complete.json').read_text(encoding='utf-8'))['directory'])
TIMELINE = EPISODE / 'timeline/timeline_01.json'
assert shutil.disk_usage(BASE).free > 25 * 1024 ** 3

if options.stage == 'timeline':
    import soundfile as sf
    timing = json.loads((VOICE / 'timing.json').read_text(encoding='utf-8'))
    generation = json.loads((VOICE / 'generation.json').read_text(encoding='utf-8'))
    assert generation['tempo_factor'] == 1.0 and not generation['pitch_changed']
    assert not generation['narration_fade_out'] and not generation['narration_crossfade']
    sources = json.loads((EPISODE / 'script/scenes.json').read_text(encoding='utf-8'))
    stories = json.loads((EPISODE / 'script/story_scenes.json').read_text(encoding='utf-8'))
    manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
    onsets = {
        1: [2, 22, 51], 2: [82, 101, 122, 145], 3: [162, 179, 198, 224],
        4: [242, 260, 283, 303], 5: [322, 342, 362, 384], 6: [407, 432, 452, 468],
        7: [487, 506, 525, 547], 8: [562, 582, 603, 625], 9: [646, 666, 687, 708],
        10: [724, 743, 765, 786], 11: [802, 825, 845, 864], 12: [884, 905, 926, 946],
        13: [962, 985, 1006, 1025], 14: [1042, 1062, 1083, 1103, 1123, 1142, 1162],
    }
    cut_edges = {
        1: [0, 14, 27, 45, 62, 80], 2: [80, 96, 112, 130, 146, 160],
        3: [160, 175, 191, 208, 225, 240], 4: [240, 256, 273, 289, 305, 320],
        5: [320, 336, 353, 369, 385, 400], 6: [400, 416, 433, 450, 466, 480],
        7: [480, 496, 512, 529, 546, 560], 8: [560, 576, 593, 609, 625, 640],
        9: [640, 656, 673, 690, 706, 720], 10: [720, 736, 752, 770, 786, 800],
        11: [800, 817, 834, 851, 867, 880], 12: [880, 896, 912, 930, 946, 960],
        13: [960, 976, 993, 1009, 1025, 1040],
    }
    original, rate = sf.read(VOICE / 'narration_prepared.wav', dtype='float32', always_2d=True)
    assert rate == 24000 and original.shape[1] == 2
    voice_cache = WORK / 'narration_visual_timeline.f32'
    retimed = np.memmap(voice_cache, dtype='<f4', mode='w+', shape=(rate * 1200, 2))
    for first in range(0, len(retimed), rate * 10):
        retimed[first:first + rate * 10] = 0
    sentences, units = [], []
    for source, sentence, unit in zip(sources, timing['sentences'], generation['unit_positions'], strict=True):
        assert source['scene'] == sentence['scene'] == unit['scene']
        assert source['sentences'] == [sentence['text']]
        story = source['story_scene']
        onset = onsets[story][source['sentence'] - 1]
        local_speech_start = sentence['start'] - timing['audio_timeline_offset_seconds'] - unit['first_sample'] / rate
        first_sample = round((onset - local_speech_start) * rate)
        body = original[unit['first_sample']:unit['last_sample']]
        assert len(body) == unit['source_samples']
        last_sample = first_sample + len(body)
        assert first_sample >= 0 and last_sample <= (1185 * rate)
        if units:
            assert first_sample - units[-1]['last_sample'] >= .45 * rate
        retimed[first_sample:last_sample] = body
        assert np.array_equal(retimed[first_sample:last_sample], body)
        delta = onset - sentence['start']
        placed = copy.deepcopy(sentence)
        placed['unit'] = source['scene']
        placed['scene'] = story
        for key in ['start', 'end']:
            placed[key] += delta
        for key in ['character_starts', 'character_ends']:
            placed[key] = [value + delta for value in placed[key]]
        sentences.append(placed)
        units.append({'unit': source['scene'], 'scene': story, 'first_sample': first_sample,
                      'last_sample': last_sample, 'rate': rate, 'source_first_sample': unit['first_sample'],
                      'source_last_sample': unit['last_sample'], 'all_normalized_body_samples_preserved': True,
                      'fade_out': False, 'overlap': False, 'tempo_factor': 1.0})
    retimed.flush()
    retimed_wave = EPISODE / 'audio/narration_visual_timeline.wav'
    with subprocess.Popen([str(FFMPEG), '-nostdin', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(rate),
                           '-ac', '2', '-i', str(voice_cache), '-c:a', 'pcm_s24le', str(retimed_wave)]) as process:
        assert process.wait() == 0
    del retimed, original
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 188)
    captions = []
    layouts_path = Path(__file__).with_name('caption_layout.json')
    overrides = json.loads(layouts_path.read_text(encoding='utf-8')) if layouts_path.exists() else {}
    for index, sentence in enumerate(sentences, 1):
        clean = ' '.join(re.sub('[^가-힣A-Za-z0-9 ]', '', sentence['text']).split())
        words = clean.split()
        preferred = overrides.get(str(index))
        if preferred:
            assert ' '.join(value.replace('\n', ' ') for value in preferred) == clean, (index, preferred, clean)
            displays = preferred
        else:
            candidates = []
            if font.getlength(clean) * .75 + 32 <= 3400:
                candidates.append((-5000, clean))
            for split in range(1, len(words)):
                first, second = ' '.join(words[:split]), ' '.join(words[split:])
                widths = [font.getlength(first) * .75 + 32, font.getlength(second) * .75 + 32]
                if max(widths) > 3400:
                    continue
                boundary = words[split - 1]
                penalty = 0 if boundary.endswith(('은', '는', '고', '며', '면', '보다', '위해', '아니라', '순간', '사실을', '처음으로', '것은')) else 300
                if words[split] in ['수', '있는', '없는', '것은', '것이었습니다', '시작했습니다']:
                    penalty += 3000
                candidates.append((abs(widths[0] - widths[1]) + penalty, first + '\n' + second))
            assert candidates, (index, clean)
            displays = [min(candidates)[1]]
        cursor = 0
        for display in displays:
            assert len(display.splitlines()) <= 2
            assert max(font.getlength(line) * .75 + 32 for line in display.splitlines()) <= 3400, (index, display)
            count = len(re.sub('[^가-힣A-Za-z0-9]', '', display))
            captions.append({'sentence_index': index, 'scene': sentence['scene'], 'text': display,
                             'start': sentence['character_starts'][cursor] - .03,
                             'end': sentence['character_ends'][cursor + count - 1] + .2})
            cursor += count
        assert cursor == len(sentence['character_starts']), (index, cursor, len(sentence['character_starts']))
    style = ('[Script Info]\nScriptType: v4.00+\nPlayResX: 3840\nPlayResY: 2160\nWrapStyle: 2\nScaledBorderAndShadow: yes\n'
             '[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
             'Style: Default,Malgun Gothic,188,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,75,100,0,0,1,8,4,2,180,180,120,1\n')
    ass = style + '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    srt = ''
    for index, caption in enumerate(captions, 1):
        ass_times, srt_times = [], []
        for value in [caption['start'], caption['end']]:
            ticks = round(value * 100)
            hours, ticks = divmod(ticks, 360000)
            minutes, ticks = divmod(ticks, 6000)
            seconds, ticks = divmod(ticks, 100)
            ass_times.append(f'{hours}:{minutes:02}:{seconds:02}.{ticks:02}')
            ticks = round(value * 1000)
            hours, ticks = divmod(ticks, 3600000)
            minutes, ticks = divmod(ticks, 60000)
            seconds, ticks = divmod(ticks, 1000)
            srt_times.append(f'{hours:02}:{minutes:02}:{seconds:02},{ticks:03}')
        ass += f'Dialogue: 1,{ass_times[0]},{ass_times[1]},Default,,0,0,0,,' + caption['text'].replace('\n', '\\N') + '\n'
        srt += f'{index}\n{srt_times[0]} --> {srt_times[1]}\n' + caption['text'] + '\n\n'
    (EXPORTS / 'SCP5031_EP14_subtitles_01.ass').write_text(ass, encoding='utf-8')
    (EXPORTS / 'SCP5031_EP14_subtitles_01.srt').write_text(srt, encoding='utf-8')
    shots = []
    for story, edges in cut_edges.items():
        for index, (first, last) in enumerate(zip(edges[:-1], edges[1:]), 1):
            asset = f'scene_{story:02}_{index:02}'
            image = next(row for row in manifest if row['id'] == asset)
            shots.append({'id': asset, 'asset_id': asset, 'scene': story, 'shot': index,
                          'first': first * 30, 'last': last * 30, 'image': str(EPISODE / image['file'])})
    closing_assets = [
        ('scene_14_01', 1040, 1050), ('scene_01_04', 1050, 1061), ('scene_09_01', 1061, 1072),
        ('scene_07_02', 1072, 1083), ('scene_11_05', 1083, 1094), ('scene_14_02', 1094, 1100),
        ('scene_09_04', 1100, 1107), ('scene_14_03', 1107, 1114), ('scene_08_04', 1114, 1124),
        ('scene_14_04', 1124, 1135), ('scene_10_04', 1135, 1146), ('scene_09_05', 1146, 1156),
        ('scene_13_04', 1156, 1166),
        ('scene_14_05', 1166, 1185),
    ]
    for index, (asset, first, last) in enumerate(closing_assets, 1):
        image = next(row for row in manifest if row['id'] == asset)
        shots.append({'id': f'closing_{index:02}', 'asset_id': asset, 'scene': 14, 'shot': index,
                      'first': first * 30, 'last': last * 30, 'image': str(EPISODE / image['file']),
                      'intentional_before_after_montage': True})
    assert shots[0]['first'] == 0 and shots[-1]['last'] == 1185 * 30
    assert all(a['last'] == b['first'] for a, b in zip(shots[:-1], shots[1:]))
    timeline = {'width': 3840, 'height': 2160, 'fps': 30, 'body_frames': 35550, 'ending_frames': 450,
                'total_frames': 36000, 'duration': 1200, 'shots': shots,
                'scenes': [{'scene': row['scene'], 'title': row['title'],
                            'first': round(row['first_seconds'] * 30), 'last': round(row['last_seconds'] * 30)} for row in stories],
                'captions': captions, 'sentences': sentences, 'unit_positions': units, 'voice': str(retimed_wave),
                'audio_delay': 0, 'voice_end_seconds': max(row['last_sample'] / rate for row in units),
                'voice_tempo_factor': 1.0, 'narration_fade_out': False, 'narration_crossfade': False,
                'caption_font_size': 188, 'visual_led_user_exception_to_continuous_narration': True}
    TIMELINE.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding='utf-8')
    print('완결된 문장과 행동 시간을 배치하는 단계 :: ', len(units), len(shots), len(captions), 1200, flush=True)

if options.stage == 'encode':
    import av
    timeline = json.loads(TIMELINE.read_text(encoding='utf-8'))
    preflight = json.loads((EPISODE / 'review/caption_bounds.json').read_text(encoding='utf-8'))
    assert preflight['all_safe']
    subtitle = (EXPORTS / 'SCP5031_EP14_subtitles_01.ass').as_posix().replace(':', '\\:')
    segments = WORK / 'segments'
    segments.mkdir(exist_ok=True)
    for index, shot in enumerate(timeline['shots'], 1):
        if index > options.through:
            break
        manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
        image = next(row for row in manifest if row['id'] == shot['asset_id'])
        assert image['status'] == 'reviewed' and Path(shot['image']).is_file(), shot['id']
        assert shutil.disk_usage(BASE).free > 25 * 1024 ** 3
        assert hashlib.sha256(Path(shot['image']).read_bytes()).hexdigest() == image['sha256']
        frame_count = shot['last'] - shot['first']
        duration = frame_count / 30
        output = segments / (shot['id'] + '.mp4')
        checkpoint = output.with_suffix('.complete.json')
        motion_index = EPISODE / 'motion/accepted.json'
        motions = json.loads(motion_index.read_text(encoding='utf-8')) if motion_index.exists() else {}
        motion = motions.get(shot['asset_id'])
        identity = {'image_sha256': image['sha256'], 'first': shot['first'], 'last': shot['last'],
                    'caption_sha256': hashlib.sha256((EXPORTS / 'SCP5031_EP14_subtitles_01.ass').read_bytes()).hexdigest(),
                    'motion': motion}
        if output.exists() and checkpoint.exists():
            assert json.loads(checkpoint.read_text(encoding='utf-8')) == identity
            with av.open(str(output)) as container:
                stream = container.streams.video[0]
                complete = stream.frames == frame_count and abs(float(stream.duration * stream.time_base) - duration) < .001
            if complete:
                continue
            rejected = segments / 'rejected_duration'
            rejected.resolve().relative_to(EPISODE.resolve())
            rejected.mkdir(exist_ok=True)
            output.replace(rejected / output.name)
            checkpoint.replace(rejected / checkpoint.name)
        temporary = output.with_suffix('.part.mp4')
        first_seconds = shot['first'] / 30
        pan = f'40*n/{max(1, frame_count - 1)}' if index % 2 else f'40-40*n/{max(1, frame_count - 1)}'
        if motion:
            clip = EPISODE / motion['file']
            assert clip.is_file() and motion['visual_review'] == 'accepted'
            with clip.open('rb') as file:
                assert hashlib.file_digest(file, 'sha256').hexdigest() == motion['sha256']
            lead = min(2.5, max(0, duration - motion['duration']) * .35)
            lead_frames = round(lead * 30)
            tail_frames = max(0, frame_count - lead_frames - round(motion['duration'] * 30)) + 2
            inputs = ['-i', str(clip)]
            filters = (f"trim=start={motion['trim_start']}:end={motion['trim_end']},setpts=PTS-STARTPTS,"
                       f'fps=30,tpad=start_mode=clone:start={lead_frames}:stop_mode=clone:stop={tail_frames},'
                       f'scale=3880:2184:force_original_aspect_ratio=increase:flags=lanczos,setsar=1,'
                       f"crop=3840:2160:x='{pan}':y='(ih-2160)/2',settb=expr=1/30,setpts=N,")
        else:
            inputs = ['-i', shot['image']]
            filters = (f'scale=3880:2184:force_original_aspect_ratio=increase:flags=lanczos,setsar=1,'
                       f'loop=loop={frame_count - 1}:size=1:start=0,settb=expr=1/30,setpts=N,fps=30,'
                       f"crop=3840:2160:x='{pan}':y=12,")
        filters += f"setpts=PTS+{first_seconds}/TB,ass='{subtitle}',setpts=PTS-STARTPTS,format=yuv420p"
        if index == len(timeline['shots']):
            filters += f',fade=t=out:st={duration - 1}:d=1'
        command = [str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-threads', '2', '-filter_threads', '2',
                   *inputs, '-vf', filters, '-frames:v', str(frame_count), '-an', '-c:v', 'h264_nvenc',
                   '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '20', '-b:v', '12M', '-maxrate', '20M',
                   '-bufsize', '24M', '-spatial-aq', '1', '-aq-strength', '8', '-g', '60', '-r', '30',
                   '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                   '-video_track_timescale', '15360', '-movflags', '+faststart', str(temporary)]
        with (segments / (shot['id'] + '.log')).open('w', encoding='utf-8') as log:
            subprocess.run(command, stdout=log, stderr=log, check=True)
        with av.open(str(temporary)) as container:
            stream = container.streams.video[0]
            assert stream.frames == frame_count, (shot['id'], stream.frames, frame_count)
            assert abs(float(stream.duration * stream.time_base) - duration) < .001, shot['id']
        check = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-threads', '2', '-err_detect', 'explode',
                                '-i', str(temporary), '-f', 'null', 'NUL'], capture_output=True, check=True)
        assert not check.stderr, (shot['id'], check.stderr)
        temporary.replace(output)
        checkpoint.write_text(json.dumps(identity, ensure_ascii=False, indent=2), encoding='utf-8')
        print('한 컷씩 인코딩하고 전체 디코딩하는 단계 :: ', index, len(timeline['shots']), shot['id'], frame_count, flush=True)
