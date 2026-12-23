import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import time
from pathlib import Path

import av
import numpy as np
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument('--wait', action='store_true')
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
WORK = EPISODE / 'work/recut02'
REVIEW = EPISODE / 'review/recut02'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
while not (WORK / 'final_mux_complete.json').exists():
    if not options.wait:
        raise RuntimeError('최종 영상 저장이 필요합니다')
    print('완성 영상 저장을 기다리는 단계 :: ', 'final_mux_complete.json', flush=True)
    time.sleep(30)
timeline = json.loads((EPISODE / 'timeline/timeline_02.json').read_text(encoding='utf-8'))
motions = json.loads((EPISODE / 'motion/accepted.json').read_text(encoding='utf-8'))
checkpoint = json.loads((WORK / 'final_mux_complete.json').read_text(encoding='utf-8'))
final = Path(checkpoint['file'])
assert shutil.disk_usage(EPISODE).free > 25 * 1024 ** 3
with final.open('rb') as file:
    assert hashlib.file_digest(file, 'sha256').hexdigest() == checkpoint['sha256']
with av.open(str(final)) as container:
    video_stream = container.streams.video[0]
    audio_stream = container.streams.audio[0]
    probe = {'inspector': 'PyAV/libavformat', 'streams': [
        {'codec_type': 'video', 'width': video_stream.width, 'height': video_stream.height,
         'r_frame_rate': f'{video_stream.average_rate.numerator}/{video_stream.average_rate.denominator}',
         'codec_name': video_stream.codec_context.name, 'pix_fmt': video_stream.codec_context.format.name,
         'nb_frames': video_stream.frames, 'duration': float(video_stream.duration * video_stream.time_base),
         'time_base': str(video_stream.time_base)},
        {'codec_type': 'audio', 'codec_name': audio_stream.codec_context.name,
         'sample_rate': audio_stream.codec_context.sample_rate, 'channels': len(audio_stream.codec_context.layout.channels),
         'duration': float(audio_stream.duration * audio_stream.time_base), 'time_base': str(audio_stream.time_base)}],
        'format': {'duration': container.duration / av.time_base, 'bytes': final.stat().st_size}}
video = next(stream for stream in probe['streams'] if stream['codec_type'] == 'video')
audio = next(stream for stream in probe['streams'] if stream['codec_type'] == 'audio')
assert (video['width'], video['height'], video['r_frame_rate'], video['codec_name'], video['pix_fmt']) == (3840, 2160, '30/1', 'h264', 'yuv420p')
assert int(video['nb_frames']) == timeline['total_frames']
assert audio['codec_name'] == 'aac' and int(audio['sample_rate']) == 48000 and audio['channels'] == 2
assert abs(float(video['duration']) - timeline['duration']) < .04
assert abs(float(audio['duration']) - timeline['duration']) < .05
(REVIEW / 'final_probe.json').write_text(json.dumps(probe, ensure_ascii=False, indent=2), encoding='utf-8')
print('완성 영상 전체를 끝까지 디코딩하는 단계 :: ', final, flush=True)
decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-threads', '2', '-err_detect', 'explode', '-i', str(final), '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', 'NUL'], capture_output=True, check=True)
(REVIEW / 'final_decode.log').write_bytes(decoded.stderr)
assert not decoded.stderr, decoded.stderr
print('전체 디코딩 오류가 없음을 확인하는 단계 :: ', timeline['total_frames'], flush=True)

samples = {0: [{'kind': 'opening', 'second': 0}], 60: [{'kind': 'opening', 'second': 2}], 90: [{'kind': 'opening', 'second': 3}]}
for index, shot in enumerate(timeline['shots']):
    for name, frame in [('start', shot['first']), ('middle', (shot['first'] + shot['last'] - 1) // 2), ('end', shot['last'] - 1)]:
        samples.setdefault(frame, []).append({'kind': 'shot', 'id': shot['id'], 'position': name, 'shot_index': index})
for index, caption in enumerate(timeline['captions'], 1):
    frame = math.floor((caption['start'] + caption['end']) / 2 * 30)
    samples.setdefault(frame, []).append({'kind': 'caption', 'caption': index, 'text': caption['text']})
for offset in [0, 60, 225, 389, 449]:
    samples.setdefault(timeline['body_frames'] + offset, []).append({'kind': 'ending', 'offset_frame': offset})
folder = REVIEW / 'actual_frames'
folder.mkdir(exist_ok=True)
records, suspicious, caption_failures, geometry_failures = [], [], [], []
source_index, source_image = None, None
frame_count, min_std, max_pts_error = 0, 999.0, 0.0
with av.open(str(final)) as container:
    stream = container.streams.video[0]
    stream.thread_type = 'FRAME'
    stream.codec_context.thread_count = 2
    for index, frame in enumerate(container.decode(stream)):
        assert frame.width == 3840 and frame.height == 2160
        pts_error = abs(float(frame.time) - index / 30)
        max_pts_error = max(max_pts_error, pts_error)
        assert pts_error < .001, (index, frame.time)
        assert frame.format.name == 'yuv420p'
        luma = np.ndarray((frame.height, frame.planes[0].line_size), dtype=np.uint8, buffer=frame.planes[0])
        small = luma[::48, :frame.width:48]
        deviation = float(small.std())
        if index < timeline['body_frames'] - 24:
            min_std = min(min_std, deviation)
            if deviation < 1.0:
                suspicious.append({'frame': index, 'std': deviation, 'mean': float(small.mean())})
        if index in samples:
            picture = frame.to_image()
            filename = f'frame_{index:06}.jpg'
            picture.save(folder / filename, quality=94, subsampling=0)
            row = {'frame': index, 'seconds': index / 30, 'file': 'actual_frames/' + filename,
                   'luma_std': deviation, 'checks': samples[index]}
            for check in samples[index]:
                if check['kind'] == 'caption':
                    mask = np.array(Image.open(REVIEW / 'caption_masks' / f"caption_{check['caption']:03}.png").convert('L')) > 230
                    assert mask.sum() > 100, check
                    region = np.array(picture.crop((150, 1500, 3690, 2140)))
                    core_ratio = float(np.mean(np.min(region[mask], axis=1) > 190))
                    check['visible_white_core_ratio'] = core_ratio
                    check['safe_bounds_preflight'] = True
                    if core_ratio < .98:
                        caption_failures.append({'frame': index, **check})
                    picture.crop((150, 1500, 3690, 2140)).save(REVIEW / 'actual_frames' / f"caption_{check['caption']:03}.jpg", quality=95, subsampling=0)
                if check['kind'] == 'shot' and index < timeline['body_frames'] - 24 and not timeline['shots'][check['shot_index']]['source_motion'] and not timeline['shots'][check['shot_index']]['local_motion']:
                    shot_index = check['shot_index']
                    shot = timeline['shots'][shot_index]
                    if source_index != shot_index:
                        with Image.open(shot['image']) as original:
                            ratio = max(3880 / original.width, 2184 / original.height)
                            dimensions = (round(original.width * ratio), round(original.height * ratio))
                            source_image = original.convert('RGB').resize(dimensions, Image.Resampling.LANCZOS)
                        source_index = shot_index
                    fraction = (index - shot['first']) / max(1, shot['last'] - shot['first'] - 1)
                    left = int(40 * fraction if (shot_index + 1) % 2 else 40 - 40 * fraction)
                    left -= left % 2
                    expected = source_image.crop((left, 12, left + 3840, 12 + 1450)).resize((192, 73)).convert('L')
                    observed = picture.crop((0, 0, 3840, 1450)).resize((192, 73)).convert('L')
                    x, y = np.array(expected, dtype=np.float64), np.array(observed, dtype=np.float64)
                    correlation = float(np.corrcoef(x.ravel(), y.ravel())[0, 1])
                    check['reviewed_source_geometry_correlation'] = correlation
                    if not correlation > .98:
                        geometry_failures.append({'frame': index, **check})
            records.append(row)
        frame_count += 1
        if index and index % 1800 == 0:
            print('실제 출력 프레임과 자막을 확인하는 단계 :: ', index, timeline['total_frames'], flush=True)
assert frame_count == timeline['total_frames']
assert len(records) == len(samples)
report = {'final_sha256': checkpoint['sha256'], 'full_decode_errors': 0, 'decoded_frames': frame_count,
          'all_frames_flat_or_gray_inspected': True, 'flat_body_frames': suspicious,
          'body_minimum_luma_standard_deviation': min_std, 'maximum_pts_error_seconds': max_pts_error,
          'shot_positions_checked': sum(check['kind'] == 'shot' for row in records for check in row['checks']),
          'captions_checked': sum(check['kind'] == 'caption' for row in records for check in row['checks']),
          'caption_failures': caption_failures, 'source_geometry_failures': geometry_failures,
          'checks_are_automated': True, 'direct_audio_listening': False, 'frames': records}
(REVIEW / 'actual_frame_checks.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
assert not suspicious and not caption_failures and not geometry_failures, (suspicious, caption_failures, geometry_failures)
measured = subprocess.run([str(FFMPEG), '-nostdin', '-hide_banner', '-threads', '2', '-i', str(final), '-map', '0:a:0', '-af', 'loudnorm=I=-17:TP=-1:LRA=9:print_format=json', '-f', 'null', 'NUL'], capture_output=True, text=True, encoding='utf-8', check=True)
measurement = json.loads(re.findall(r'\{\s*"input_i".*?\}', measured.stderr, re.DOTALL)[-1])
(REVIEW / 'final_audio_measurement.json').write_text(json.dumps(measurement, indent=2), encoding='utf-8')
assert float(measurement['input_tp']) < 0, measurement
report['final_aac_true_peak_dbtp'] = float(measurement['input_tp'])
report['completed'] = True
(REVIEW / 'actual_frame_checks.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('전체 영상과 모든 컷 및 자막 검사를 완료하는 단계 :: ', frame_count, report['shot_positions_checked'], report['captions_checked'], measurement['input_tp'], flush=True)
