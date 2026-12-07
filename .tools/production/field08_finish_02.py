import html
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import ImageFont

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_18906'
exports = root / 'exports'
cache = root / '.production'
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
fps = project['fps']
width, height = project['width'], project['height']
source_name = project['exports']['video']
stage = sys.argv[1]
version = sys.argv[2] if len(sys.argv) > 2 else '02'
final = exports / source_name.replace('_01.mp4', f'_{version}.mp4')
timing = json.loads((cache / f'narration_timing_{version}.json').read_text(encoding='utf-8'))
total_frames = timing['total_frames']
body_frames = timing['body_frames']
new_plan = root / f'timeline_{version}.json'
sentence_path = cache / f'speech_sentences_{version}.json'

if stage == 'prepare':
    sentences = json.loads(sentence_path.read_text(encoding='utf-8'))
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 94)
    breaks = {
        1: {2: '기억했지만,', 3: '듯했고,', 5: '말보다,'},
        2: {2: '달랐고,'},
        3: {1: '검사에서는', 2: '정상이었고', 5: '이유만으로'},
        4: {2: '뒤였고,', 4: '보고되면', 5: '검사 항목보다'},
        5: {2: '확보했지만,'},
        6: {1: '시점을', 2: '흡입 노출 가능성을', 5: '기록은'},
        7: {2: '생겼고,', 3: '확인하며', 6: '확인된 것은'},
        8: {2: '행동 억제에,', 3: '멈췄고,', 4: '혼란만으로'},
        9: {2: '풀리고', 3: '작아졌고,'},
        10: {4: '검사 과정의 차이를', 6: '두 사람 앞에는'},
        11: {2: '관찰됐고,', 5: '사실을 넘어,'},
        12: {1: '몸 안의 성분이', 2: '관련되는지', 4: '생기지 않았고,', 5: '생활 환경에서도'},
        13: {6: '변한 것인지,'},
        14: {5: '찾고 있었지만,'},
        15: {3: '입자와', 4: '사실만으로는', 6: '모이고,'},
        16: {3: '낮을 때는'},
        17: {2: '해서', 3: '커지자,', 4: '공간을 차지하면서', 5: '변형을 설명할'},
        18: {},
        19: {1: '환경 기록에도 있던', 3: '분석 표지가 남아 있었고,'},
        20: {2: '환자의 날숨에서', 4: '배출되고 있다는', 5: '이동한 경로가'},
        21: {2: '주변의 압박은', 3: '주변의 압박은', 5: '저장되지 않은 기억이'},
        22: {1: '변칙 바이러스에', 2: '압박을 만들고,', 5: '근거가 됐지만,'},
        23: {3: '엘니뇨의 영향으로', 6: '발견한 현상이'},
        24: {2: '인지 이상,', 3: '회신이 왔고,', 5: '있던 기록들이'},
        25: {1: '한 병원에는', 2: '압박이 있었고,', 6: '현상의 일부를'},
        26: {},
        27: {2: '유사 사건에서도', 3: '저장했고,', 6: '같은 사건이'},
        28: {},
    }
    layout = []
    for cue in sentences:
        original = cue['text']
        if font.getlength(original) > 2700:
            anchor = breaks.get(cue['scene'], {}).get(cue['sentence'])
            assert anchor and original.count(anchor) == 1, (cue['scene'], cue['sentence'])
            split = original.index(anchor) + len(anchor)
            assert original[split] == ' '
            display = original[:split] + '\n' + original[split + 1:]
        else:
            display = original
        rows = display.splitlines()
        assert ' '.join(rows) == original and len(rows) <= 2
        assert max(font.getlength(row) for row in rows) <= 3230, (cue['scene'], cue['sentence'], rows)
        layout.append({**cue, 'display': display})
    (cache / f'captions_{version}.json').write_text(json.dumps(layout, ensure_ascii=False, indent=2), encoding='utf-8')
    srt = []
    ass = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {width}', f'PlayResY: {height}',
           'WrapStyle: 2', 'ScaledBorderAndShadow: yes', 'YCbCr Matrix: TV.709', '',
           '[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
           'Style: Subtitle,Malgun Gothic,94,&H00FFFFFF,&H00FFFFFF,&H00090909,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,205,205,132,1',
           '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    for index, cue in enumerate(layout, 1):
        ass_times = []
        srt_times = []
        for stamp in [cue['start'], cue['end']]:
            sec, ms = divmod(round(stamp * 1000), 1000)
            minute, sec = divmod(sec, 60)
            hour, minute = divmod(minute, 60)
            srt_times.append(f'{hour:02d}:{minute:02d}:{sec:02d},{ms:03d}')
            sec, centisec = divmod(round(stamp * 100), 100)
            minute, sec = divmod(sec, 60)
            hour, minute = divmod(minute, 60)
            ass_times.append(f'{hour}:{minute:02d}:{sec:02d}.{centisec:02d}')
        srt.extend([str(index), ' --> '.join(srt_times), cue['display'], ''])
        escaped = cue['display'].replace('\n', r'\N')
        ass.append(f'Dialogue: 0,{ass_times[0]},{ass_times[1]},Subtitle,,0,0,0,,{escaped}')
    (exports / f'subtitles_{version}.srt').write_text('\n'.join(srt) + '\n', encoding='utf-8')
    (cache / f'caption_overlay_{version}.ass').write_text('\n'.join(ass) + '\n', encoding='utf-8')

    old_plan = json.loads((root / 'timeline_01.json').read_text(encoding='utf-8'))
    old_captions = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
    cut_entries = []
    for old_scene, new_scene in zip(project['scenes'], timing['scenes']):
        sid = old_scene['id']
        shots = [shot for shot in old_plan if shot.get('scene') == sid]
        old_start = old_scene['start'] * fps
        old_end = old_scene['end'] * fps
        new_start = new_scene['start_frame']
        new_end = new_scene['end_frame']
        keys = sorted({cue['sentence'] for cue in old_captions if cue['scene'] == sid})
        first_old = [next(cue for cue in old_captions if (cue['scene'], cue['sentence']) == (sid, index)) for index in keys]
        first_new = [cue for cue in sentences if cue['scene'] == sid]
        assert [record['sentence'] for record in first_old] == [record['sentence'] for record in first_new]
        old_anchors = [old_start, *(cue['start'] * fps for cue in first_old), old_end]
        new_anchors = [new_start, *(cue['start'] * fps for cue in first_new), new_end]
        minimums = [max(1, math.floor(shot['frames'] * .45)) for shot in shots]
        maximums = [shot['frames'] for shot in shots]
        assert sum(minimums) <= new_end-new_start <= sum(maximums), sid
        bound = new_start
        for i, shot in enumerate(shots):
            old_stop = shot['start_frame'] + shot['frames']
            proposed = round(np.interp(old_stop, old_anchors, new_anchors))
            floor = max(bound + minimums[i], new_end - sum(maximums[i+1:]))
            ceiling = min(bound + maximums[i], new_end - sum(minimums[i+1:]))
            end = min(max(proposed, floor), ceiling)
            cut_entries.append({**shot, 'start_frame': bound, 'frames': end-bound,
                                'source_start_frame': shot['start_frame'], 'source_frames': shot['frames']})
            bound = end
        assert bound == new_end
    ending = old_plan[-1]
    cut_entries.append({**ending, 'start_frame': body_frames, 'source_start_frame': ending['start_frame'],
                        'source_frames': ending['frames']})
    assert total_frames == body_frames + ending['frames']
    assert sum(cut['frames'] for cut in cut_entries) == total_frames
    new_plan.write_text(json.dumps(cut_entries, ensure_ascii=False, indent=2), encoding='utf-8')

    select_shots = []
    for cut in cut_entries:
        start, source_length, count = cut['source_start_frame'], cut['source_frames'], cut['frames']
        assert 0 < count <= source_length
        check = f'between(n,{start},{start + source_length - 1})'
        if source_length != count:
            check += f'*gt(ceil((n-{start}+1)*{count}/{source_length}),ceil((n-{start})*{count}/{source_length}))'
        select_shots.append(check)
    vf = "select='" + '+'.join(select_shots) + f"',setpts=N/(30*TB),ass=.production/caption_overlay_{version}.ass"
    (cache / f'video_filter_{version}.txt').write_text(vf + '\n', encoding='utf-8')
    print('FIELD FILES 8화 자막과 컷을 발화에 맞추는 단계 :: ', len(layout), len(cut_entries), total_frames / fps, flush=True)

if stage == 'render':
    candidate = cache / f'ep08_candidate_{version}.mp4'
    common = [ff, '-nostdin', '-y', '-hide_banner', '-v', 'warning', '-threads', '6', '-i', f'exports/{source_name}',
              '-i', f'audio/mix_{version}.wav', '-map', '0:v:0', '-map', '1:a:0', '-filter_threads', '3',
              '-filter_script:v', f'.production/video_filter_{version}.txt', '-frames:v', str(total_frames)]
    output = ['-profile:v', 'high', '-level:v', '5.1', '-pix_fmt', 'yuv420p', '-fps_mode', 'passthrough',
              '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
              '-video_track_timescale', '15360', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
              '-movflags', '+faststart', '-progress', f'.production/render_progress_{version}.txt',
              '-stats_period', '5', str(candidate)]
    gpu = ['-c:v', 'h264_nvenc', '-preset', 'p3', '-tune', 'hq', '-rc', 'vbr', '-cq', '18',
           '-b:v', '0', '-bf', '0', '-rc-lookahead', '0', '-g', '150']
    with (cache / f'render_{version}.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(common + gpu + output, cwd=root, stdout=log, stderr=log)
    if result.returncode:
        software = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-threads', '8']
        with (cache / f'render_fallback_{version}.log').open('w', encoding='utf-8') as log:
            subprocess.run(common + software + output, cwd=root, stdout=log, stderr=log, check=True)
    candidate.replace(final)
    print('FIELD FILES 8화 자막을 넣은 4K 수정본을 저장하는 단계 :: ', final, final.stat().st_size, flush=True)

if stage == 'verify':
    layout = json.loads((cache / f'captions_{version}.json').read_text(encoding='utf-8'))
    plan = json.loads(new_plan.read_text(encoding='utf-8'))
    targets = {0, body_frames, body_frames + 59, total_frames - 1}
    targets.update(cut['start_frame'] + cut['frames']//2 for cut in plan)
    targets.update(round((cue['start'] + cue['end']) / 2 * fps) for cue in layout)
    samples = sorted(targets)
    sample_dir = cache / f'verify_{version}'
    sample_dir.mkdir(exist_ok=True)
    review = '+'.join(f'eq(n,{x})' for x in samples)
    log_file = cache / f'final_decode_{version}.log'
    with log_file.open('w', encoding='utf-8') as log:
        subprocess.run([ff, '-hide_banner', '-nostats', '-nostdin', '-y', '-xerror', '-err_detect', 'explode',
                        '-threads', '6', '-i', str(final), '-filter_complex_threads', '3',
                        '-filter_complex', f"[0:v]split[all][a];[a]select='{review}',scale=960:540[review]",
                        '-map', '[all]', '-map', '0:a:0', '-f', 'null', '-',
                        '-map', '[review]', '-fps_mode', 'vfr', '-q:v', '3', str(sample_dir / '%04d.jpg')],
                       stdout=log, stderr=log, check=True)
    info = log_file.read_text(encoding='utf-8')
    frame_count = int(re.findall(r'frame=\s*(\d+)', info)[-1])
    assert frame_count == total_frames
    expected_sec = total_frames / fps
    info_dur = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', info)
    actual_sec = int(info_dur[1])*3600 + int(info_dur[2])*60 + float(info_dur[3])
    assert abs(actual_sec - expected_sec) < .06
    assert re.search(r'Stream.*Video: h264.*3840x2160.*30 fps', info)
    assert 'Audio: aac' in info
    assert len(list(sample_dir.glob('*.jpg'))) == len(samples)

    gap = max(next_scene['speech_start']-scene['speech_end'] for scene, next_scene in zip(timing['scenes'], timing['scenes'][1:]))
    expected_rate = '+28%' if version == '03' else '+20%'
    assert gap < 2 and all(scene['rate'] == expected_rate and scene['pace_multiplier'] >= 1.0
                           for scene in timing['scenes'])
    if version == '03':
        assert timing['pace_multiplier'] == 1.0 and timing['sentence_takes'] == len(layout)
        assert all(.129 <= after['start']-before['end'] < .205 for before, after in zip(layout, layout[1:]))
    else:
        assert abs(timing['relative_pace'] - 1.30) <= .01
    old = json.loads((root / 'production_record_01.json').read_text(encoding='utf-8'))
    old.pop('speech_review', None)
    recognition = json.loads((cache / f'asr_review_{version}.json').read_text(encoding='utf-8'))
    assert len(recognition['scenes']) == len(project['scenes']) and recognition['longest_quiet_seconds'] < 2
    old.update(revision=int(version), duration_seconds=expected_sec, body_seconds=body_frames/fps,
               video_bytes=final.stat().st_size, frame_count=frame_count, frame_samples=len(samples),
               caption_cues=len(layout), maximum_caption_gap_seconds=round(max(
                   after['start']-before['end'] for before, after in zip(layout, layout[1:])), 3),
               maximum_scene_narration_gap_seconds=round(gap, 3),
               voice={'name': project['voice']['name'], 'pitch': project['voice']['pitch'],
                      'tts_rate': expected_rate, 'pace_multiplier': round(timing['pace_multiplier'], 5),
                      'pace_relative_to_original': round(timing['relative_pace'], 5)}, visual_timeline=f'timeline_{version}.json',
               revised_narration_script='narration_script_02.txt',
               narration_timing=f'.production/narration_timing_{version}.json',
               subtitles='burned-in Korean captions and separate SRT',
               speech_review={'local_recognized_scenes': len(recognition['scenes']),
                              'maximum_measured_quiet_seconds': recognition['longest_quiet_seconds'],
                              'direct_listening': False})
    if version == '03':
        assert recognition['sentence_joins'] == len(layout) - 1
        old['voice']['sentence_takes'] = timing['sentence_takes']
        old['voice']['sentence_join_seconds'] = timing['sentence_join_seconds']
        old['speech_review']['sentence_joins'] = recognition['sentence_joins']
        old['speech_review']['minimum_join_seconds'] = recognition['minimum_join_seconds']
        old['speech_review']['maximum_join_seconds'] = recognition['maximum_join_seconds']
    (root / f'production_record_{version}.json').write_text(json.dumps(old, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (sample_dir / f'frames_{version}.json').write_text(json.dumps(samples), encoding='utf-8')
    print('FIELD FILES 8화 수정본 영상과 음성을 전체 검수하는 단계 :: ',
          frame_count, len(samples), round(actual_sec, 3), flush=True)

if stage == 'publish':
    record = json.loads((root / f'production_record_{version}.json').read_text(encoding='utf-8'))
    title = html.escape(project['title'])
    seconds = round(record['duration_seconds'])
    info = f'{seconds//60}분 {seconds%60:02d}초 · 3840×2160 · 30 FPS · H.264/AAC · 한글 자막'
    cover = project['exports']['thumbnail']
    links = [
        (final.name, '수정 완성 영상 MP4'), (cover, '썸네일 PNG'), (f'subtitles_{version}.srt', '동기화 자막 SRT'),
        (f'narration_{version}.mp3', '나레이션 MP3'), (f'audio_mix_{version}.mp3', '음향 믹스 MP3'),
        ('../source_script_01.txt', '제공 원문'), ('../narration_script_02.txt', '교정 낭독 원고'),
        (f'../timeline_{version}.json', '컷별 타임라인'), ('../prompts/image_prompts_01.json', '이미지 생성 프롬프트'),
        (f'../production_record_{version}.json', '제작 및 검수 기록'),
    ]
    nav = ''.join(f'<a href="{path}"{" download" if not path.startswith("../") else ""}>{label}</a>'
                  for path, label in links)
    for path, _ in links:
        assert (exports / path).is_file()
    document = ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{title}</title><style>'
                'body{margin:0;background:#10161b;color:#eff3f6;font:16px/1.6 "Malgun Gothic",sans-serif}'
                'main{max-width:1040px;margin:auto;padding:24px}h1{line-height:1.25;margin-top:14px}'
                'video,img{width:100%;height:auto;display:block}video{background:#090b0e}nav{margin:20px 0;display:flex;gap:18px;flex-wrap:wrap}'
                'a{color:#c1d9ee}figure{max-width:510px;margin:20px 0}figcaption{margin-top:6px}.meta{color:#bfccd5}'
                f'</style></head><body><main><h1>{title}</h1><p class="meta">{info}</p>'
                f'<video controls preload="metadata" playsinline src="{final.name}" poster="{cover}"></video>'
                f'<nav>{nav}</nav><figure><a href="{cover}" download><img src="{cover}" alt="EP.08 썸네일"></a>'
                '<figcaption>썸네일</figcaption></figure></main></body></html>')
    (exports / '00_LATEST.html').write_text(document, encoding='utf-8')
    (exports / '00_LATEST.txt').write_text(f"{project['title']}\n{info}\n{final.name}\n{cover}\n00_LATEST.html\n", encoding='utf-8')
    print('FIELD FILES 8화 수정본 재생 페이지를 연결하는 단계 :: ', exports / '00_LATEST.html', flush=True)

