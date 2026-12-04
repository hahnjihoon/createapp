import html
import json
import re
from pathlib import Path

base = Path(__file__).resolve().parents[2] / 'scp_document'
cards = []
for root in sorted(base.iterdir()):
    project = root / 'project_01.json'
    if not root.is_dir() or not project.exists():
        continue
    p = json.loads(project.read_text(encoding='utf-8'))
    episode = str(p['episode'])
    scp = str(p['scp_number'])
    name = 'thumbnail_ep' + episode + '_scp' + scp + '_01.png'
    thumbnail = root / 'exports' / name
    if not thumbnail.exists():
        continue
    p.setdefault('deliverables', {})['thumbnail'] = 'exports/' + name
    project.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    guide = root / 'exports/00_LATEST.html'
    if guide.exists():
        text = guide.read_text(encoding='utf-8')
        if re.search(r'<video\b[^>]*\bposter=', text):
            text = re.sub(r'(<video\b[^>]*\bposter=")[^"]*', lambda m: m.group(1) + name, text)
        else:
            text = text.replace('<video ', '<video poster="' + name + '" ', 1)
        section = '<section data-thumbnail="cover"><p><a href="' + name + '" download>썸네일 PNG 다운로드</a></p><a href="' + name + '"><img src="' + name + '" alt="EP' + episode + ' 썸네일" width="270" height="480" style="display:block;max-width:100%;height:auto;margin:16px auto"></a></section>'
        if 'data-thumbnail="cover"' in text:
            text = re.sub(r'<section data-thumbnail="cover">.*?</section>', lambda m: section, text, count=1, flags=re.S)
        else:
            text = text.replace('</h1>', '</h1>' + section, 1)
        guide.write_text(text, encoding='utf-8')
        latest = root / 'exports/00_LATEST.txt'
        if latest.exists():
            text = latest.read_text(encoding='utf-8')
            if name not in text:
                latest.write_text(text.rstrip() + '\n썸네일: ' + name + '\n', encoding='utf-8')
    ref = root.name + '/exports/' + name
    title = 'EP' + episode + ' · ' + p['subtitle']
    cards.append('<figure><a href="' + ref + '"><img src="' + ref + '" loading="lazy"></a><figcaption>' + html.escape(title) + '<p><a href="' + ref + '" download>PNG 다운로드</a></p></figcaption></figure>')
    print('썸네일 미리보기·다운로드 연결하는 단계 :: ', episode, thumbnail, flush=True)
page = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SCP 썸네일 모음</title><style>body{background:#101820;color:#eef1ed;font:16px/1.6 "Malgun Gothic",sans-serif;margin:30px}a{color:#badcde}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,300px));gap:24px}figure{margin:0}img{display:block;width:100%;height:auto}figcaption{padding:12px;background:#1a2934}</style></head><body><h1>SCP 썸네일 모음</h1><div class="grid">' + ''.join(cards) + '</div></body></html>'
(base / 'thumbnail_index_01.html').write_text(page, encoding='utf-8')
