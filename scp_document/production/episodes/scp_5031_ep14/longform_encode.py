import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image
import math

import av

parser = argparse.ArgumentParser()
parser.add_argument('--through', type=int, default=999)
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
WORK = EPISODE / 'work/long03'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
timeline = json.loads((EPISODE / 'timeline/timeline_03.json').read_text(encoding='utf-8'))
subtitle_path = EPISODE / 'exports/SCP5031_EP14_subtitles_03.ass'
subtitle = subtitle_path.as_posix().replace(':', '\\:')
segments = WORK / 'segments'
segments.mkdir(exist_ok=True)
for index, shot in enumerate(timeline['shots'], 1):
    if index > options.through:
        break
    assert shutil.disk_usage(BASE).free > 25 * 1024 ** 3
    assert hashlib.sha256(Path(shot['image']).read_bytes()).hexdigest() == shot['image_sha256']
    count = shot['last'] - shot['first']
    duration = count / 30
    output = segments / (shot['id'] + '.mp4')
    checkpoint = output.with_suffix('.complete.json')
    identity = {'shot': shot, 'caption_sha256': hashlib.sha256(subtitle_path.read_bytes()).hexdigest(),
                'motion_padding_limit_seconds': .18, 'motion_interpolation': False}
    if checkpoint.is_file():
        if output.is_file() and json.loads(checkpoint.read_text(encoding='utf-8')) == identity:
            continue
    temporary = output.with_suffix('.part.mp4')
    pan = '(iw-3840)/2'
    motion = shot['source_motion']
    if motion:
        source = EPISODE / motion['file']
        assert motion['visual_review'] == 'accepted' and source.is_file()
        assert hashlib.sha256(source.read_bytes()).hexdigest() == motion['sha256']
        first, last = motion['trim_start'], motion['trim_end']
        if shot['asset_id'] == 'scene_12_04':
            first = max(first, last - 4.7083333333)
        available = last - first
        factor = max(1.0, min(1.35, duration / available))
        last = min(last, first + duration / factor)
        remaining = duration - (last - first) * factor
        assert remaining < .18, (shot['id'], duration, available, remaining)
        inputs = ['-i', str(source)]
        backward = 'reverse,' if motion.get('reverse_action') else ''
        fixed_crop = 'crop='+':'.join(map(str,motion['picture_crop']))+',' if 'picture_crop' in motion else ''
        filters = (f'trim=start={first}:end={last},{fixed_crop}{backward}setpts=(PTS-STARTPTS)*{factor},fps=30,'
                   'tpad=stop_mode=clone:stop=5,'
                   'scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,setsar=1,'
                   f"crop=3840:2160:x='{pan}':y='(ih-2160)/2',settb=expr=1/30,setpts=N,")
    else:
        inputs = ['-i', shot['image']]
        with Image.open(shot['image']) as im:
            sw,sh=im.size
        zoom,fx,fy,direction=shot['angle']
        step=0 if shot['locked_wide'] else 1 if zoom<1.2 else 2
        travel=(count-1)*step
        scale=max((3840+travel+4)/sw,3840*zoom/sw,2160*zoom/sh)
        width,height=2*math.ceil(sw*scale/2),2*math.ceil(sh*scale/2)
        x0=min(width-3840-travel,max(0,round(width*fx-1920-travel/2)))
        y0=min(height-2160,max(0,round(height*fy-1080)))
        xexpr=f'{x0}+n*{step}' if direction=='>' else f'{x0+travel}-n*{step}'
        filters=(f'scale={width}:{height}:flags=lanczos,setsar=1,format=yuv444p,'
            f'loop=loop={count-1}:size=1:start=0,settb=expr=1/30,setpts=N,fps=30,'
            f"crop=3840:2160:x='{xexpr}':y={y0}:exact=1,format=yuv420p,")
    tail = f"settb=expr=1/30,setpts=N+{shot['first']},ass='{subtitle}',setpts=PTS-STARTPTS,format=yuv420p"
    if index == len(timeline['shots']):
        tail += f',fade=t=out:st={duration - .45}:d=0.45'
    if shot['local_motion']:
        inputs += ['-i', str(WORK / (shot['local_motion']+'.mov'))]
        graph = filters.rstrip(',') + '[picture];[1:v]scale=3840:2160[steam];[picture][steam]overlay=0:0:shortest=1,' + tail
        filter_args = ['-filter_complex', graph]
    else:
        filter_args = ['-vf', filters + tail]
    command = [str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-threads', '2', '-filter_threads', '2',
               '-filter_complex_threads', '2', *inputs, *filter_args, '-frames:v', str(count), '-an',
               '-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '19',
               '-b:v', '12M', '-maxrate', '20M', '-bufsize', '24M', '-spatial-aq', '1', '-aq-strength', '8',
               '-g', '60', '-r', '30', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709',
               '-color_trc', 'bt709', '-colorspace', 'bt709', '-video_track_timescale', '15360',
               '-movflags', '+faststart', str(temporary)]
    with (segments / (shot['id'] + '.log')).open('w', encoding='utf-8') as log:
        subprocess.run(command, stdout=log, stderr=log, check=True)
    with av.open(str(temporary)) as container:
        stream = container.streams.video[0]
        assert stream.frames == count and abs(float(stream.duration * stream.time_base) - duration) < .001
    result = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-threads', '2', '-err_detect', 'explode',
                             '-i', str(temporary), '-f', 'null', 'NUL'], capture_output=True, check=True)
    assert not result.stderr, (shot['id'], result.stderr)
    temporary.replace(output)
    checkpoint.write_text(json.dumps(identity, ensure_ascii=False, indent=2), encoding='utf-8')
    print('동작과 발화가 이어지는 컷을 인코딩하고 확인하는 단계 :: ', index, len(timeline['shots']), shot['id'], duration, flush=True)
