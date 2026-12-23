import argparse
import json
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser()
parser.add_argument('--only')
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 18)
records = []
for metadata in sorted((EPISODE / 'motion').glob('*f.json')):
    row = json.loads(metadata.read_text(encoding='utf-8'))
    if options.only and row['id'] != options.only:
        continue
    if row.get('seed') not in [*range(503214,503222),503301,503302,503304]:
        continue
    clip = EPISODE / row['file']
    folder = EPISODE / 'review/motion' / clip.stem
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / 'overview.png'
    if target.exists():
        continue
    wanted = sorted(set([0, row['frames'] // 2, row['frames'] - 1] + list(range(0, row['frames'], 24))))
    container = av.open(str(clip))
    selected, count, previous, changes = {}, 0, None, []
    for count, frame in enumerate(container.decode(video=0), 1):
        if count - 1 in wanted:
            picture = frame.to_image()
            picture.save(folder / f'frame_{count - 1:03}.png')
            selected[count - 1] = picture
        gray = np.asarray(frame.to_image().resize((120, 68)).convert('L'), dtype=np.float32)
        if previous is not None:
            changes.append(float(np.mean(np.abs(gray - previous))))
        previous = gray
    container.close()
    assert count == row['frames'], (clip, count)
    columns = 3
    rows = (len(wanted) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * 480, rows * 300), '#16191e')
    draw = ImageDraw.Draw(sheet)
    for index, number in enumerate(wanted):
        x, y = index % columns * 480, index // columns * 300
        preview = selected[number].copy()
        preview.thumbnail((480, 272), Image.Resampling.LANCZOS)
        sheet.paste(preview, (x, y + 28))
        draw.text((x + 8, y + 3), row['id'] + f'  {number / 24:.3f}s', font=font, fill='white')
    sheet.save(target)
    report = {'id': row['id'], 'source': row['file'], 'decoded_frames': count,
              'sampled_frames': wanted, 'overview': str(target.relative_to(EPISODE)),
              'mean_adjacent_frame_change': float(np.mean(changes)),
              'maximum_adjacent_frame_change': float(np.max(changes)),
              'visual_decision': 'pending individual inspection; metrics do not establish natural motion'}
    (folder / 'review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    records.append(report['id'])
print('동작 클립 전체 프레임과 검수용 장면을 확인하는 단계 :: ', records, flush=True)
