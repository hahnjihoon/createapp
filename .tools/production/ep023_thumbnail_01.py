import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_023'
spec_path = root / 'prompts/thumbnail_01.json'
spec = json.loads(spec_path.read_text(encoding='utf-8'))
source = Image.open(root / spec['background']).convert('RGB')
crop = (round(source.width * 87 / 941), round(source.height * 154 / 1672), source.width, source.height)
image = ImageOps.fit(source.crop(crop), (1080, 1920), method=Image.Resampling.LANCZOS).convert('RGBA')
items = [
    {'text': 'EP23 · SCP 기밀 다큐멘터리', 'size': 29, 'center_y': 467, 'fill': (255, 255, 255, 255), 'stroke': 3, 'zone': [450, 620]},
    {'text': 'SCP-023', 'size': 70, 'center_y': 518, 'fill': (255, 255, 255, 255), 'stroke': 5, 'zone': [450, 620]},
    {'text': '검은 마견', 'size': 62, 'center_y': 585, 'fill': (255, 255, 255, 255), 'stroke': 5, 'zone': [450, 620]},
    {'text': '정확히 1년 뒤', 'size': 52, 'center_y': 1064, 'fill': (255, 255, 255, 255), 'stroke': 4, 'zone': [1030, 1180]},
    {'text': '수감자 128명 전원 사망', 'size': 60, 'center_y': 1142, 'fill': (255, 45, 41, 255), 'stroke': 5, 'zone': [1030, 1180]},
]
layout = []
for item in items:
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', item['size'])
    draw = ImageDraw.Draw(image)
    box = draw.textbbox((0, 0), item['text'], font=font, stroke_width=item['stroke'])
    while box[2] - box[0] > 760:
        item['size'] -= 1
        font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', item['size'])
        box = draw.textbbox((0, 0), item['text'], font=font, stroke_width=item['stroke'])
    x = 490 - (box[0] + box[2]) / 2
    y = item['center_y'] - (box[1] + box[3]) / 2
    bounds = [round(x + box[0], 2), round(y + box[1], 2), round(x + box[2], 2), round(y + box[3], 2)]
    if bounds[0] < 100 or bounds[2] > 880 or bounds[1] < item['zone'][0] or bounds[3] > item['zone'][1]:
        raise RuntimeError('썸네일 문구 안전 영역 확인 필요: ' + item['text'] + str(bounds))
    shadow = Image.new('RGBA', image.size)
    ImageDraw.Draw(shadow).text((x + 3, y + 5), item['text'], font=font, fill=(0, 0, 0, 225), stroke_width=item['stroke'] + 2, stroke_fill=(0, 0, 0, 225))
    image = Image.alpha_composite(image, shadow.filter(ImageFilter.GaussianBlur(4)))
    ImageDraw.Draw(image).text((x, y), item['text'], font=font, fill=item['fill'], stroke_width=item['stroke'], stroke_fill=(0, 0, 0, 255))
    layout.append({'text': item['text'], 'font_size': item['size'], 'bounds': bounds, 'fill': list(item['fill'][:3]), 'center_x': 490})
final = root / spec['final_image']
if final.exists():
    raise RuntimeError('기존 썸네일 보존을 위한 새 버전 지정 필요')
image.convert('RGB').save(final, format='PNG', optimize=True)
spec['composition'] = {'source_size': list(source.size), 'source_crop': list(crop), 'output_size': [1080, 1920], 'text_layout': layout, 'font': 'C:/Windows/Fonts/malgunbd.ttf', 'black_outline': True, 'shadow': True}
spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP23 썸네일과 정확한 문구 저장하는 단계 :: ', final, image.size, flush=True)
