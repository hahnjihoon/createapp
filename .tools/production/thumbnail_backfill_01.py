import html
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

workspace = Path(__file__).resolve().parents[2]
root = workspace / 'scp_document'
manifest = Path(__file__).with_suffix('.json')
jobs = json.loads(manifest.read_text(encoding='utf-8'))
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
cards = []
for job in sorted(jobs, key=lambda item: float(item['episode'])):
    episode_root = root / job['folder']
    background = episode_root / 'references' / job['out']
    background.parent.mkdir(exist_ok=True)
    if not background.exists():
        shutil.copy2(job['source'], background)
    poster = ImageOps.fit(Image.open(background).convert('RGB'), (1080, 1920), method=Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(poster, 'RGBA')
    title_shift = job.get('title_shift', 0)
    draw.rounded_rectangle((115, 430 + title_shift, 865, 636 + title_shift), radius=16, fill=(4, 9, 13, 90))
    hook_y = job.get('hook_y', [1068, 1144])
    draw.rounded_rectangle((115, hook_y[0] - 40, 865, hook_y[1] + 44), radius=16, fill=(4, 9, 13, 70))
    lines = [
        ('EP' + job['episode'] + ' · SCP 기밀 다큐멘터리', 458 + title_shift, 28, '#e5e4dc'),
        (job['code'], 522 + title_shift, 72, '#ffffff'),
        (job['title'], 598 + title_shift, 59, '#ffffff'),
        (job['hook1'], hook_y[0], 49, job['accent']),
        (job['hook2'], hook_y[1], 42, '#ffffff'),
    ]
    for text, y, size, color in lines:
        font = ImageFont.truetype(font_path, size)
        while draw.textlength(text, font=font) > 736:
            size -= 1
            font = ImageFont.truetype(font_path, size)
        draw.text((493, y + 4), text, font=font, fill=(0, 0, 0, 205), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0, 205))
        draw.text((490, y), text, font=font, fill=color, anchor='mm', stroke_width=2, stroke_fill='#05080b')
    suffix = job['folder'].replace('scp_', '')
    filename = 'thumbnail_ep' + job['episode'].replace('.', '_') + ('_scp' + suffix if job['episode'] != '00' else '') + '_01.png'
    output = episode_root / 'exports' / filename
    output.parent.mkdir(exist_ok=True)
    poster.save(output)
    job['thumbnail'] = str(output.relative_to(root)).replace('\\', '/')
    job['generator'] = 'built-in image_gen'
    job['size'] = [1080, 1920]
    prompt_path = episode_root / 'prompts/thumbnail_backfill_01.json'
    prompt_path.parent.mkdir(exist_ok=True)
    prompt_path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding='utf-8')
    cards.append({'episode': job['episode'], 'title': job['title'], 'path': job['thumbnail']})
    print('썸네일 저장하는 단계 :: ', output, flush=True)

for episode, folder, code, title in [('23', 'scp_023', '023', '검은 개'), ('24', 'scp_030', '030', '호문쿨루스'), ('25', 'scp_040', '040', '진화의 아이')]:
    existing = root / folder / 'exports' / ('thumbnail_ep' + episode + '_scp' + code + '_01.png')
    if existing.exists():
        cards.append({'episode': episode, 'title': title, 'path': str(existing.relative_to(root)).replace('\\', '/'), 'reused': True})

cards.sort(key=lambda item: float(item['episode']))
style = "body{margin:0;background:#0d1519;color:#ece9df;font:16px/1.6 'Malgun Gothic',sans-serif}main{max-width:1400px;margin:auto;padding:28px 24px}h1{font-size:28px}a{color:#c5d9de}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:20px}figure{margin:0;background:#172326;border:1px solid #35494b;border-radius:10px;overflow:hidden}img{display:block;width:100%;height:auto}figcaption{padding:12px}small{display:block;color:#a6b6b9}"
page = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SCP 회차별 썸네일</title><style>' + style + '</style></head><body><main><h1>SCP 회차별 썸네일</h1><p>1080 × 1920 · 이미지를 누르면 각 회차 exports의 PNG 원본이 열립니다.</p><div class="grid">'
for card in cards:
    page += '<figure><a href="' + html.escape(card['path'], quote=True) + '"><img loading="lazy" src="' + html.escape(card['path'], quote=True) + '" alt="EP' + card['episode'] + ' ' + html.escape(card['title'], quote=True) + '"></a><figcaption>EP' + card['episode'] + ' · ' + html.escape(card['title']) + ('<small>기존 썸네일 사용</small>' if card.get('reused') else '') + '</figcaption></figure>'
page += '</div></main></body></html>'
(root / 'thumbnail_index_01.html').write_text(page, encoding='utf-8')
manifest.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding='utf-8')

for first in range(0, len(cards), 9):
    group = cards[first:first + 9]
    sheet = Image.new('RGB', (972, 1788), '#0d1519')
    label_draw = ImageDraw.Draw(sheet)
    for index, card in enumerate(group):
        x = (index % 3) * 324
        y = (index // 3) * 596
        with Image.open(root / card['path']) as image:
            sheet.paste(image.convert('RGB').resize((324, 576), Image.Resampling.LANCZOS), (x, y))
        label_draw.text((x + 8, y + 576), 'EP' + card['episode'] + ' ' + card['title'], font=ImageFont.truetype(font_path, 13), fill='#ffffff')
    sheet.save(root / ('thumbnail_overview_' + str(first // 9 + 1).zfill(2) + '.jpg'), quality=91)
print('회차별 썸네일 목록 저장하는 단계 :: ', root / 'thumbnail_index_01.html', len(cards), flush=True)
