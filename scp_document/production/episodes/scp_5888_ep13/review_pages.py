import json
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
REVIEW = EPISODE / 'review'
timeline = json.loads((EPISODE / 'timeline/timeline_01.json').read_text(encoding='utf-8'))
manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
assert len(manifest) == 160 and all(item['status'] == 'reviewed' for item in manifest)
folder = REVIEW / 'scene_pages'
folder.mkdir(exist_ok=True)
font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 20)
index = []
for scene in range(1, 41):
    selected = [shot for shot in timeline['shots'] if shot['scene'] == scene]
    entries = []
    for shot in selected:
        for position, frame in [('START', shot['first']), ('MIDDLE', (shot['first'] + shot['last'] - 1) // 2), ('END', shot['last'] - 1)]:
            entries.append({'shot': shot['id'], 'position': position, 'frame': frame,
                            'file': REVIEW / 'actual_frames' / f'frame_{frame:06}.jpg'})
    if not all(entry['file'].exists() and time.time() - entry['file'].stat().st_mtime > 2 for entry in entries):
        continue
    output = folder / f'scene_{scene:02}.jpg'
    if not output.exists():
        canvas = Image.new('RGB', (1920, 1560), (16, 16, 16))
        draw = ImageDraw.Draw(canvas)
        for cell, entry in enumerate(entries):
            row, column = divmod(cell, 3)
            left, top = column * 640, row * 390
            label = f"{entry['shot']}  {entry['position']}  {entry['frame'] / 30:.3f}s"
            draw.text((left + 8, top + 2), label, font=font, fill='white')
            with Image.open(entry['file']) as picture:
                canvas.paste(picture.resize((640, 360), Image.Resampling.LANCZOS), (left, top + 30))
        canvas.save(output, quality=94, subsampling=0)
    index.append({'scene': scene, 'page': 'scene_pages/' + output.name,
                  'frames': [{**entry, 'file': str(entry['file'].relative_to(REVIEW))} for entry in entries]})
(folder / 'index.json').write_text(json.dumps(index, indent=2), encoding='utf-8')
log_path = REVIEW / 'visual_review.json'
if not log_path.exists():
    log = {'source_images_individually_viewed': 160, 'actual_scene_pages_reviewed': [],
           'actual_native_frames_reviewed': ['opening_frame_0.png', 'opening_frame_60.png', 'opening_frame_90.png'],
           'ending_card_original_viewed': True, 'thumbnail_original_and_mobile_viewed': True,
           'direct_audio_listening': False, 'final_video_player_or_browser_opened': False}
    log_path.write_text(json.dumps(log, indent=2), encoding='utf-8')
print('실제 컷의 시작 중간 끝 확인 화면을 저장하는 단계 :: ', len(index), flush=True)
