import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_7179_ep39'
cache = root / '.production/revision_01'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((cache / 'captions_01.json').read_text(encoding='utf-8'))
bounds = json.loads((cache / 'caption_bounds_review_01.json').read_text(encoding='utf-8'))['captions']
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
folder = cache / 'caption_video_frames_01'
folder.mkdir(exist_ok=True)
indexes = [round((c['start'] + c['end']) / 2 * 30) for c in captions]
assert indexes == sorted(set(indexes))
expression = '+'.join(f'eq(n,{n})' for n in indexes)
subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-threads', '4', '-filter_threads', '2', '-i', str(root / 'exports' / p['exports']['video']), '-vf', "select='" + expression + "'", '-fps_mode', 'vfr', '-frames:v', str(len(captions)), str(folder / 'caption_%03d.png')], check=True)
for offset in range(0, len(captions), 15):
    canvas = Image.new('RGB', (1140, 900), '#11151b')
    draw = ImageDraw.Draw(canvas)
    for local, caption in enumerate(captions[offset:offset + 15]):
        index = offset + local
        source = Image.open(folder / f'caption_{index + 1:03d}.png').convert('RGB')
        left, top, right, bottom = bounds[index]['bounds']
        crop = source.crop((left - 20, top - 15, right + 20, bottom + 15))
        crop.thumbnail((365, 142), Image.Resampling.LANCZOS)
        x = local % 3 * 380
        y = local // 3 * 180
        canvas.paste(crop, (x + (380 - crop.width) // 2, y + 27))
        draw.text((x + 9, y + 5), f"CAPTION {index + 1:02d} | {caption['start']:.2f}s | U{caption['utterance']}", fill='white')
    canvas.save(cache / f'caption_video_view_{offset // 15 + 1:02d}.png')
(cache / 'caption_video_frames_01.json').write_text(json.dumps({'video': p['exports']['video'], 'frames': [{'caption': i + 1, 'video_frame': n, 'file': f'.production/revision_01/caption_video_frames_01/caption_{i + 1:03d}.png'} for i, n in enumerate(indexes)], 'every_caption_extracted_from_final_mp4': True}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('최종 MP4에서 모든 자막 프레임을 확인하는 단계 :: ', len(captions), flush=True)
