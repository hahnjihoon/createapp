import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
REVIEW = EPISODE / 'review/recut02'
timeline = json.loads((EPISODE / 'timeline/timeline_02.json').read_text(encoding='utf-8'))
manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
assert len(manifest) == 70 and all(row['status'] == 'reviewed' for row in manifest)
folder = REVIEW / 'scene_pages'
folder.mkdir(exist_ok=True)
font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 20)
records = []
for scene in range(0, 15):
    shots = [row for row in timeline['shots'] if row['scene'] == scene]
    for first in range(0, len(shots), 5):
        selected = shots[first:first + 5]
        canvas = Image.new('RGB', (1920, len(selected) * 390), '#111111')
        draw = ImageDraw.Draw(canvas)
        entries = []
        for row, shot in enumerate(selected):
            for column, (position, number) in enumerate([('START', shot['first']),
                ('MIDDLE', (shot['first'] + shot['last'] - 1) // 2), ('END', shot['last'] - 1)]):
                source = REVIEW / 'actual_frames' / f'frame_{number:06}.jpg'
                assert source.is_file(), source
                x, y = column * 640, row * 390
                draw.text((x + 8, y + 2), shot['id'] + f' {position} {number / 30:.3f}s', font=font, fill='white')
                with Image.open(source) as picture:
                    canvas.paste(picture.resize((640, 360), Image.Resampling.LANCZOS), (x, y + 30))
                entries.append({'shot': shot['id'], 'position': position, 'frame': number,
                                'file': str(source.relative_to(REVIEW))})
        target = folder / f'scene_{scene:02}_page_{first // 5 + 1:02}.png'
        canvas.save(target)
        records.append({'scene': scene, 'page': str(target.relative_to(REVIEW)), 'frames': entries})
(folder / 'index.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
caption_pages = []
for first in range(0, len(timeline['captions']), 5):
    selected = timeline['captions'][first:first + 5]
    canvas = Image.new('RGB', (1920, len(selected) * 380), '#111111')
    draw = ImageDraw.Draw(canvas)
    entries = []
    for row, caption in enumerate(selected):
        number = first + row + 1
        source = REVIEW / 'actual_frames' / f'caption_{number:03}.jpg'
        assert source.is_file(), source
        draw.text((12, row * 380 + 2), f"{number:02}  {caption['start']:.2f} - {caption['end']:.2f}s", font=font, fill='white')
        with Image.open(source) as picture:
            canvas.paste(picture.resize((1920, 347), Image.Resampling.LANCZOS), (0, row * 380 + 30))
        entries.append({'caption': number, 'file': str(source.relative_to(REVIEW))})
    target = folder / f'captions_page_{first // 5 + 1:02}.png'
    canvas.save(target)
    caption_pages.append({'page': str(target.relative_to(REVIEW)), 'captions': entries})
(folder / 'caption_index.json').write_text(json.dumps(caption_pages, ensure_ascii=False, indent=2), encoding='utf-8')
print('실제 컷의 시작 중간 끝 검수 화면을 저장하는 단계 :: ', len(records), flush=True)
