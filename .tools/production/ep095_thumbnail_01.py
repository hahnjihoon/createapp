import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_095'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
image = ImageOps.fit(Image.open(root / 'references/thumbnail_background_02.png').convert('RGBA'), (1080, 1920), method=Image.Resampling.LANCZOS)
logo = Image.open(root / 'references/scp_logo_01.png').convert('RGBA')
logo = ImageOps.contain(logo, (84, 84), method=Image.Resampling.LANCZOS)
image.alpha_composite(logo, (490 - logo.width // 2, 342 - logo.height // 2))
draw = ImageDraw.Draw(image)
rows = [('SCP FOUNDATION', 405, 23, (245, 245, 239, 255)), ('SCP-095', 470, 88, (255, 255, 248, 255)), ('로니 레이 건의', 1007, 46, (255, 255, 248, 255)), ('원자력 대탐험', 1071, 50, (255, 255, 248, 255)), ('미래는 이미 인쇄되어 있었다', 1153, 31, (226, 188, 104, 255))]
for text, y, size, color in rows:
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
    while font.getlength(text) > 730:
        size -= 1
        font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
    bounds = draw.textbbox((490, y), text, font=font, anchor='mm', stroke_width=3)
    if bounds[0] < 100 or bounds[2] > 880 or bounds[1] < 300 or bounds[3] > 1220:
        raise RuntimeError('썸네일 문자 안전영역 확인 필요: ' + text)
    draw.text((490, y), text, font=font, fill=color, anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0, 255))
font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 27)
prefix, grade = 'OBJECT CLASS: ', 'SAFE'
left = 490 - (font.getlength(prefix) + font.getlength(grade)) / 2
draw.text((left, 535), prefix, font=font, fill=(238, 238, 231, 255), anchor='lm', stroke_width=2, stroke_fill=(0, 0, 0, 255))
draw.text((left + font.getlength(prefix), 535), grade, font=font, fill=(130, 212, 158, 255), anchor='lm', stroke_width=2, stroke_fill=(0, 0, 0, 255))
path = root / p['deliverables']['thumbnail']
image.convert('RGB').save(path, optimize=True)
(root / 'prompts/thumbnail_layout_01.json').write_text(json.dumps({'background': 'references/thumbnail_background_02.png', 'generator': 'built-in image_gen', 'typography': 'provided exact text composed in editing', 'logo': 'existing original PNG, aspect ratio preserved', 'safe_area': p['safe_area'], 'rows': [{'text': row[0], 'center_x': 490, 'center_y': row[1], 'font_size': row[2]} for row in rows], 'grade': 'OBJECT CLASS: SAFE', 'grade_color': '#82D49E'}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP29 썸네일·원본 로고·정확한 문구 저장하는 단계 :: ', path, image.size, path.stat().st_size, flush=True)
