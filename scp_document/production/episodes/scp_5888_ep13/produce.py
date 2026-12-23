import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['timeline', 'captions', 'encode'])
parser.add_argument('--wait-for-images', action='store_true')
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
WORK = EPISODE / 'work'
EXPORTS = EPISODE / 'exports'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
VOICE = EPISODE / 'audio/revision_02'
TIMELINE = EPISODE / 'timeline/timeline_01.json'
FONT_PATH = 'C:/Windows/Fonts/malgunbd.ttf'
assert shutil.disk_usage(EPISODE).free > 25 * 1024 ** 3

if options.stage == 'timeline':
    assert (VOICE / 'synthesis_complete.json').exists()
    assert (VOICE / 'speaker_consistency.json').exists()
    timing = json.loads((VOICE / 'timing.json').read_text(encoding='utf-8'))
    sentences = timing['sentences']
    source_scenes = json.loads((EPISODE / 'script/scenes.json').read_text(encoding='utf-8'))
    images = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
    body_frames = math.ceil((timing['complete_voice_end_seconds'] + 1.1) * 30)
    cut_sentence_indices = {
        1: [0, 1, 3, 5], 2: [0, 1, 2, 4], 3: [0, 1, 2, 5], 4: [0, 1, 2, 4],
        5: [0, 1, 2, 3], 6: [0, 2, 4, 5], 7: [0, 1, 3, 4], 8: [0, 2, 4, 6],
        9: [0, 1, 2, 4], 10: [0, 1, 2, 4], 11: [0, 1, 3, 5], 12: [0, 1, 2, 4],
        13: [0, 1, 3, 5], 14: [0, 1, 2, 3], 15: [0, 1, 2, 5], 16: [0, 1, 3, 5],
        17: [0, 1, 2, 4], 18: [0, 1, 2, 4], 19: [0, 1, 2, 5], 20: [0, 1, 2, 4],
        21: [0, 1, 3, 5], 22: [0, 1, 2, 4], 23: [0, 2, 4, 7], 24: [0, 1, 2, 4],
        25: [0, 1, 3, 5], 26: [0, 1, 2, 4], 27: [0, 1, 2, 4], 28: [0, 1, 2, 4],
        29: [0, 2, 3, 5], 30: [0, 1, 2, 4], 31: [0, 1, 2, 4], 32: [0, 1, 2, 5],
        33: [0, 1, 2, 4], 34: [0, 1, 2, 4], 35: [0, 1, 3, 5], 36: [0, 1, 2, 4],
        37: [0, 2, 4, 6], 38: [0, 1, 2, 4], 39: [0, 1, 3, 5], 40: [0, 1, 2, 3]
    }
    shots, scenes = [], []
    for source in source_scenes:
        scene_number = source['scene']
        selected = [sentence for sentence in sentences if sentence['scene'] == scene_number]
        assert [sentence['text'] for sentence in selected] == source['sentences']
        indices = cut_sentence_indices[scene_number]
        assert len(set(indices)) == 4 and max(indices) < len(selected), (scene_number, len(selected), indices)
        scene_start = 0 if scene_number == 1 else math.ceil(selected[0]['start'] * 30)
        scenes.append({'scene': scene_number, 'title': source['title'], 'first': scene_start})
        for index, sentence_index in enumerate(indices):
            key = f'scene_{scene_number:02}_{index + 1:02}'
            image = next(item for item in images if item['id'] == key)
            first = scene_start if index == 0 else math.ceil(selected[sentence_index]['start'] * 30)
            shots.append({'id': key, 'scene': scene_number, 'shot': index + 1, 'first': first,
                          'image': str(EPISODE / image['file']), 'sentence_index': sentence_index,
                          'camera': 'gentle linear pan on one cached image', 'maximum_zoom': 1.018})
    for index, shot in enumerate(shots):
        shot['last'] = shots[index + 1]['first'] if index + 1 < len(shots) else body_frames
        assert shot['last'] - shot['first'] >= 15, shot
    for index, scene in enumerate(scenes):
        scene['last'] = scenes[index + 1]['first'] if index + 1 < len(scenes) else body_frames
    font = ImageFont.truetype(FONT_PATH, 188)
    caption_overrides = json.loads(Path(__file__).with_name('caption_layout.json').read_text(encoding='utf-8'))
    captions = []
    for sentence_index, sentence in enumerate(sentences, 1):
        text = ' '.join(re.sub('[^가-힣A-Za-z0-9 ]', '', sentence['text']).split())
        words = re.findall(r'제1차 세계대전\S*|제십구 기지\S*|[가-힣]+ 년\S*|[가-힣]+월 [가-힣]+일\S*|한 사람\S*|두 사람\S*|\S+', text)
        groups, group = [], []
        for word in words:
            candidate = group + [word]
            fits = font.getlength(' '.join(candidate)) * .75 + 32 <= 3400
            for split in range(1, len(candidate)):
                if max(font.getlength(' '.join(candidate[:split])), font.getlength(' '.join(candidate[split:]))) * .75 + 32 <= 3400:
                    fits = True
            if fits:
                group = candidate
            else:
                assert len(group) >= 2, (sentence, group, word)
                groups.append(group)
                group = [word]
        if group:
            groups.append(group)
        if len(groups) > 1 and len(groups[-1]) == 1 and len(groups[-2]) >= 3:
            groups[-1].insert(0, groups[-2].pop())
        preferred = caption_overrides.get(str(sentence_index))
        if preferred:
            assert ' '.join(' '.join(value.split()) for value in preferred) == text, (sentence_index, text, preferred)
            groups = [value.split() for value in preferred]
        cursor = 0
        for group_index, group in enumerate(groups):
            layouts = []
            single = ' '.join(group)
            if font.getlength(single) * .75 + 32 <= 3400:
                layouts.append((single, -1000))
            for split in range(1, len(group)):
                lines = [' '.join(group[:split]), ' '.join(group[split:])]
                widths = [font.getlength(line) * .75 + 32 for line in lines]
                if max(widths) <= 3400:
                    boundary_penalty = 0 if re.search(r'(지만|으며|면서|뒤에도|때마다|때에는|경우에는|것은|에는|습니다)$', group[split - 1]) else 250
                    layouts.append(('\n'.join(lines), abs(widths[0] - widths[1]) + boundary_penalty))
            assert layouts, group
            display = preferred[group_index] if preferred else min(layouts, key=lambda value: value[1])[0]
            assert len(display.splitlines()) <= 2 and max(font.getlength(line) * .75 + 32 for line in display.splitlines()) <= 3400, (sentence_index, display)
            spoken = single.replace('SCP5888', '에스씨피 오 팔 팔 팔').replace('SCP', '에스씨피')
            count = len(re.sub('[^가-힣a-z0-9]', '', spoken.lower()))
            assert cursor + count <= len(sentence['character_starts']), (sentence, display, cursor, count)
            captions.append({'scene': sentence['scene'], 'sentence_index': sentence_index, 'text': display,
                             'start': max(0, sentence['character_starts'][cursor] - .03),
                             'end': sentence['character_ends'][cursor + count - 1] + .15})
            cursor += count
        assert cursor == len(sentence['character_starts']), (sentence, cursor)
    for index in range(len(captions) - 1):
        captions[index]['end'] = min(captions[index]['end'], captions[index + 1]['start'])
    style = ('[Script Info]\nScriptType: v4.00+\nPlayResX: 3840\nPlayResY: 2160\nWrapStyle: 2\nScaledBorderAndShadow: yes\n'
             '[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
             'Style: Default,Malgun Gothic,188,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,75,100,0,0,1,8,4,2,180,180,120,1\n')
    events = '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    ass, srt = style + events, ''
    for index, caption in enumerate(captions, 1):
        ass_times, srt_times = [], []
        for value in [caption['start'], caption['end']]:
            centiseconds = round(value * 100)
            hours, centiseconds = divmod(centiseconds, 360000)
            minutes, centiseconds = divmod(centiseconds, 6000)
            seconds, centiseconds = divmod(centiseconds, 100)
            ass_times.append(f'{hours}:{minutes:02}:{seconds:02}.{centiseconds:02}')
            milliseconds = round(value * 1000)
            hours, milliseconds = divmod(milliseconds, 3600000)
            minutes, milliseconds = divmod(milliseconds, 60000)
            seconds, milliseconds = divmod(milliseconds, 1000)
            srt_times.append(f'{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}')
        assert caption['end'] > caption['start']
        ass += f'Dialogue: 1,{ass_times[0]},{ass_times[1]},Default,,0,0,0,,' + caption['text'].replace('\n', '\\N') + '\n'
        srt += f'{index}\n{srt_times[0]} --> {srt_times[1]}\n' + caption['text'] + '\n\n'
    (EXPORTS / 'SCP5888_EP13_subtitles_01.ass').write_text(ass, encoding='utf-8')
    (EXPORTS / 'SCP5888_EP13_subtitles_01.srt').write_text(srt, encoding='utf-8')
    timeline = {'width': 3840, 'height': 2160, 'fps': 30, 'body_frames': body_frames, 'ending_frames': 450,
                'total_frames': body_frames + 450, 'duration': (body_frames + 450) / 30,
                'shots': shots, 'scenes': scenes, 'captions': captions, 'sentences': sentences,
                'voice': str(VOICE / 'narration_prepared.wav'), 'audio_delay': timing['audio_timeline_offset_seconds'],
                'voice_end_seconds': timing['complete_voice_end_seconds'], 'voice_tempo_factor': 1.0,
                'narration_fade_out': False, 'narration_crossfade': False, 'caption_font_size': 188}
    TIMELINE.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding='utf-8')
    print('전체 발화에 맞춰 장면과 자막 시각을 확정하는 단계 :: ', timeline['duration'], len(shots), len(captions), flush=True)

if options.stage == 'captions':
    timeline = json.loads(TIMELINE.read_text(encoding='utf-8'))
    style = (EXPORTS / 'SCP5888_EP13_subtitles_01.ass').read_text(encoding='utf-8').split('[Events]')[0]
    ass = style + '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    for index, caption in enumerate(timeline['captions']):
        times = []
        for value in [index, index + 1]:
            hours, seconds = divmod(value, 3600)
            minutes, seconds = divmod(seconds, 60)
            times.append(f'{hours}:{minutes:02}:{seconds:02}.00')
        ass += f'Dialogue: 1,{times[0]},{times[1]},Default,,0,0,0,,' + caption['text'].replace('\n', '\\N') + '\n'
    mask_ass = WORK / 'caption_preflight.ass'
    mask_ass.write_text(ass, encoding='utf-8')
    escaped = mask_ass.as_posix().replace(':', '\\:')
    command = [str(FFMPEG), '-nostdin', '-v', 'error', '-filter_threads', '2', '-f', 'lavfi', '-i',
               'color=c=0x808080:s=3840x2160:r=1', '-vf', f"ass='{escaped}',format=gray", '-frames:v',
               str(len(timeline['captions'])), '-f', 'rawvideo', '-pix_fmt', 'gray', 'pipe:1']
    folder = EPISODE / 'review/caption_masks'
    folder.mkdir(exist_ok=True)
    bounds, failures = [], []
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
        for index, caption in enumerate(timeline['captions'], 1):
            data = bytearray()
            while len(data) < 3840 * 2160:
                chunk = process.stdout.read(3840 * 2160 - len(data))
                assert chunk, index
                data.extend(chunk)
            mask = np.frombuffer(data, dtype=np.uint8).reshape(2160, 3840)
            ys, xs = np.where(np.abs(mask.astype(np.int16) - int(mask[0, 0])) > 2)
            assert len(xs), index
            bound = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
            row = {'caption': index, 'text': caption['text'], 'bounds': bound,
                   'safe': bound[0] >= 180 and bound[1] >= 100 and bound[2] <= 3660 and bound[3] <= 2070 and bound[3] - bound[1] <= 410}
            bounds.append(row)
            Image.fromarray(mask).crop((150, 1500, 3690, 2140)).save(folder / f'caption_{index:03}.png')
            if not row['safe']:
                failures.append(row)
        assert process.wait() == 0
    (EPISODE / 'review/caption_bounds.json').write_text(json.dumps({'font_size': 188, 'all_safe': not failures, 'failures': failures, 'captions': bounds}, ensure_ascii=False, indent=2), encoding='utf-8')
    assert not failures, failures
    print('실제 글꼴 렌더링으로 모든 자막의 경계를 확인하는 단계 :: ', len(bounds), flush=True)

if options.stage == 'encode':
    timeline = json.loads(TIMELINE.read_text(encoding='utf-8'))
    preflight = json.loads((EPISODE / 'review/caption_bounds.json').read_text(encoding='utf-8'))
    assert preflight['all_safe']
    subtitle = (EXPORTS / 'SCP5888_EP13_subtitles_01.ass').as_posix().replace(':', '\\:')
    segments = WORK / 'segments'
    for index, shot in enumerate(timeline['shots'], 1):
        while True:
            manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
            image = next(item for item in manifest if item['id'] == shot['id'])
            if image['status'] == 'reviewed' and Path(shot['image']).exists():
                break
            if not options.wait_for_images:
                raise RuntimeError(('개별 이미지 검수가 필요합니다', shot['id']))
            print('다음 검수 완료 이미지를 기다리는 단계 :: ', shot['id'], flush=True)
            time.sleep(30)
        assert shutil.disk_usage(EPISODE).free > 25 * 1024 ** 3
        assert hashlib.sha256(Path(shot['image']).read_bytes()).hexdigest() == image['sha256']
        frame_count = shot['last'] - shot['first']
        output = segments / (shot['id'] + '.mp4')
        checkpoint = output.with_suffix('.complete.json')
        identity = {'image_sha256': image['sha256'], 'first': shot['first'], 'last': shot['last'],
                    'caption_sha256': hashlib.sha256((EXPORTS / 'SCP5888_EP13_subtitles_01.ass').read_bytes()).hexdigest()}
        if checkpoint.exists() and output.exists():
            assert json.loads(checkpoint.read_text(encoding='utf-8')) == identity
            continue
        temporary = output.with_suffix('.part.mp4')
        pan = f'68*n/{max(1, frame_count - 1)}' if index % 2 else f'68-68*n/{max(1, frame_count - 1)}'
        first_seconds = shot['first'] / 30
        filters = (f'scale=3908:2198:force_original_aspect_ratio=increase:flags=lanczos,setsar=1,'
                   f"loop=loop={frame_count - 1}:size=1:start=0,settb=expr=1/30,setpts=N,fps=30,crop=3840:2160:x='{pan}':y=19,"
                   f"setpts=PTS+{first_seconds}/TB,ass='{subtitle}',setpts=PTS-STARTPTS,format=yuv420p")
        if index == len(timeline['shots']):
            filters += f',fade=t=out:st={max(0, frame_count / 30 - .8)}:d=0.8'
        command = [str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-threads', '2', '-filter_threads', '2',
                   '-i', shot['image'], '-vf', filters, '-frames:v', str(frame_count), '-an',
                   '-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '20',
                   '-b:v', '12M', '-maxrate', '20M', '-bufsize', '24M', '-spatial-aq', '1', '-aq-strength', '8',
                   '-g', '60', '-r', '30', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                   '-colorspace', 'bt709', '-video_track_timescale', '15360', '-movflags', '+faststart', str(temporary)]
        with (segments / (shot['id'] + '.log')).open('w', encoding='utf-8') as log:
            subprocess.run(command, stdout=log, stderr=log, check=True)
        check = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-threads', '2', '-err_detect', 'explode', '-i', str(temporary), '-f', 'null', 'NUL'], capture_output=True, check=True)
        assert not check.stderr, (shot['id'], check.stderr)
        temporary.replace(output)
        checkpoint.write_text(json.dumps(identity, indent=2), encoding='utf-8')
        print('화면과 자막을 한 컷씩 인코딩하고 저장하는 단계 :: ', index, len(timeline['shots']), shot['id'], frame_count, flush=True)
    print('본편의 모든 컷 인코딩을 완료하는 단계 :: ', len(timeline['shots']), flush=True)
