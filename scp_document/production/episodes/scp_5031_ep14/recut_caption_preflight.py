import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
EXPORTS = EPISODE / 'exports'
WORK = EPISODE / 'work/recut02'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
timeline = json.loads((EPISODE / 'timeline/timeline_02.json').read_text(encoding='utf-8'))
style = (EXPORTS / 'SCP5031_EP14_subtitles_02.ass').read_text(encoding='utf-8').split('[Events]')[0]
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
folder = EPISODE / 'review/recut02/caption_masks'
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
               'safe': bound[0] >= 180 and bound[1] >= 100 and bound[2] <= 3660
               and bound[3] <= 2070 and bound[3] - bound[1] <= 410}
        bounds.append(row)
        Image.fromarray(mask).crop((150, 1500, 3690, 2140)).save(folder / f'caption_{index:03}.png')
        if not row['safe']:
            failures.append(row)
    assert process.wait() == 0
(EPISODE / 'review/recut02/caption_bounds.json').write_text(json.dumps({'font_size': 188, 'all_safe': not failures,
    'failures': failures, 'captions': bounds}, ensure_ascii=False, indent=2), encoding='utf-8')
assert not failures, failures
print('실제 글꼴로 모든 자막의 경계를 확인하는 단계 :: ', len(bounds), flush=True)
