import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_871_ep41'
cache = root / '.production/video_trial_01'
ff = base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))
reviews = []
for index, cue in enumerate(timeline['captions'], 1):
    seconds = (cue['start'] + cue['end']) / 2
    path = cache / 'review' / f'caption_mask_{index:02d}_01.png'
    filters = f"format=rgba,setpts=PTS+{seconds:.6f}/TB,ass=exports/subtitles_trial_01.ass:fontsdir='C\\:/Windows/Fonts'"
    command = [str(ff), '-nostdin', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=magenta:s=1080x1920:r=30:d=0.034', '-vf', filters, '-frames:v', '1', '-fps_mode', 'passthrough', str(path)]
    subprocess.run(command, cwd=root, check=True)
    pixels = np.asarray(Image.open(path).convert('RGB')).astype(np.int16)
    mask = np.max(np.abs(pixels - pixels[0, 0]), axis=2) > 4
    ys, xs = np.nonzero(mask)
    if not len(xs):
        raise RuntimeError('실제 자막 렌더링 프레임에 글자가 없습니다.')
    box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    passed = box[0] >= 100 and box[2] <= 880 and box[1] >= 300 and box[3] <= 1220
    reviews.append({'cue': index, 'text': cue['lines'], 'time': seconds, 'native_ass_bounds': box, 'safe_area_passed': passed, 'mask_frame': path.relative_to(root).as_posix(), 'actual_mp4_frame': f'.production/video_trial_01/review/caption_{index:02d}_01.png'})
    if not passed:
        raise RuntimeError(('실제 자막 렌더링이 안전영역을 벗어났습니다.', reviews[-1]))
(cache / 'caption_render_bounds_01.json').write_text(json.dumps({'all_passed': True, 'safe_area': timeline['safe_area'], 'font_size': 84, 'reviewed_cues': len(reviews), 'reviews': reviews}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('EP41 실제 자막 렌더링의 안전영역을 확인하는 단계 :: ', len(reviews), True, flush=True)
