import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_7179_ep39'
cache = root / '.production/revision_01'
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
captions = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
ass = (cache / 'captions_01.ass').read_text(encoding='utf-8')
header = ass.split('Dialogue:', 1)[0]
events = [line for line in ass.splitlines() if line.startswith('Dialogue:')]
lines = []
for index, line in enumerate(events):
    fields = line.split(',', 9)
    fields[1] = f'0:{index // 60:02d}:{index % 60:02d}.00'
    fields[2] = f'0:{(index + 1) // 60:02d}:{(index + 1) % 60:02d}.00'
    lines.append(','.join(fields))
review_ass = cache / 'caption_bounds_01.ass'
review_ass.write_text(header + '\n'.join(lines) + '\n', encoding='utf-8')
command = [ff, '-nostdin', '-v', 'error', '-filter_threads', '2', '-f', 'lavfi', '-i', f'color=c=0x00ff00:s=1080x1920:r=1:d={len(captions)}', '-vf', 'ass=.production/revision_01/caption_bounds_01.ass,format=rgb24', '-frames:v', str(len(captions)), '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
process = subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
frame_bytes = 1080 * 1920 * 3
background = None
results = []
review_dir = cache / 'caption_render_frames_01'
review_dir.mkdir(exist_ok=True)
for index, cue in enumerate(captions):
    payload = bytearray()
    while len(payload) < frame_bytes:
        part = process.stdout.read(frame_bytes - len(payload))
        assert part, ('자막 프레임이 부족합니다', index)
        payload.extend(part)
    frame = np.frombuffer(payload, dtype=np.uint8).reshape(1920, 1080, 3)
    if background is None:
        background = frame[0, 0].astype(np.int16)
    changed = np.max(np.abs(frame.astype(np.int16) - background), axis=2) > 16
    ys, xs = np.where(changed)
    assert len(xs), index
    bounds = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    assert 100 <= bounds[0] < bounds[2] <= 880 and 300 <= bounds[1] < bounds[3] <= 1220, (index, cue['lines'], bounds)
    assert cue['font_size'] == 84 and len(cue['lines']) <= 2
    assert all(re.fullmatch('[가-힣A-Za-z0-9 ]+', line) for line in cue['lines'])
    Image.fromarray(frame).save(review_dir / f'caption_{index + 1:03d}.png')
    results.append({'caption': index + 1, 'utterance': cue['utterance'], 'lines': cue['lines'], 'bounds': bounds, 'font_size': 84, 'inside_safe_area': True, 'rendered_with': 'actual libass style font outline and shadow'})
error = process.stderr.read().decode('utf-8', errors='replace')
assert process.wait() == 0, error
(cache / 'caption_bounds_review_01.json').write_text(json.dumps({'safe_area': {'left': 100, 'right': 880, 'top': 300, 'bottom': 1220}, 'captions': results, 'all_passed': True, 'font_size': 84, 'method': '1080x1920 libass raster render including outline and shadow; no character-count estimate'}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('모든 확대 자막의 실제 렌더링 경계를 확인하는 단계 :: ', len(results), flush=True)
