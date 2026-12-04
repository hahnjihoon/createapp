import html
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_106'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
encoding = p['encoding']['actual']
seconds = round(p['duration_seconds'])
length = str(seconds // 60) + '분 ' + str(seconds % 60) + '초'
final = Path(p['deliverables']['final']).name
style = "body{margin:0;background:#0c1014;color:#eef2ef;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1060px;margin:auto;padding:28px 24px}h1{font-size:30px}h2{font-size:20px}a{color:#b1d2c5}p{color:#c3cfca}.box{padding:22px;background:#17211e;border:1px solid #30443c;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#293b33;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#17211e;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#d5be87}small{color:#afc0b7}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.12 SCP-106 늙은이</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.12 · SCP-106 · 01</p><h1>늙은이</h1><p>물리적인 장벽만으로는 가둘 수 없는 존재</p><p>' + length + ' · 1080 × 1920 · 9:16 · 30 FPS · ' + str(encoding['file_MB']) + ' MB</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final + '"></video></div><div class="links"><a href="' + final + '">완성 영상 MP4</a><a href="narration_01.mp3">남성 내레이션</a><a href="audio_mix_01.mp3">배경음 포함 음성</a><a href="subtitles_01.srt">자막 SRT</a><a href="video_only_01.mp4">음성 없는 영상</a></div>'
guide += '<div class="box"><h2>중후하고 차분한 남성 내레이션</h2><audio controls preload="none" src="narration_01.mp3"></audio><p>첨부 대본의 10개 장면을 모두 낭독했습니다. 수치와 설명이 명확하게 들리도록 표준 속도로 새로 합성했으며, 음성을 느리게 늘이지 않았습니다.</p></div>'
guide += '<div class="box"><h2>생물체 분석과 음향</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>서로 다른 43개 컷을 2~4초 간격으로 연결했습니다. 개체의 외형·부식·물질 통과·주머니 차원·회피 반응·격리 구조를 설명하며, 저주파 음악과 부식음·통신 잡음·시설 작동음을 구성했습니다.</p><p>자막 중심은 위에서 1160px입니다. 제목·자막·로고를 좌측 100px, 우측 200px, 상단 300px, 하단 700px 안쪽에 배치했습니다. 일렁임은 사용하지 않았습니다.</p><p>50MB는 최대 허용 용량입니다. 파일을 키우기 위한 비트레이트 상향이나 재생 시간 추가 없이 저장했습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">43컷 이미지</a><a href="../gifs/gallery_01.html">컷별 GIF 미리보기</a><a href="../narration_script_01.txt">내레이션 대본</a><a href="../image_prompts_01.json">이미지 생성 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><small>SCP 공식 원문을 바탕으로 만든 허구의 다큐멘터리입니다. 생성 이미지는 능력과 특성의 설명용 재구성이며 실제 사건이나 실험 기록이 아닙니다. 가림용 의상은 노출을 피하기 위한 연출입니다. 주머니 차원의 세부 구조와 기원은 확정하지 않았습니다. 강한 빛은 회피 반응, 납과 다층 구조는 이동 지연으로 표현했습니다. 격리 구조는 개정 11-8을 기준으로 재구성했습니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-106">SCP-106 — Dr Gears / SCP Wiki</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text(p['title'] + '\n' + p['subtitle'] + '\n\n완성본: ' + final + '\n길이: ' + length + '\n용량: ' + str(encoding['file_MB']) + ' MB\n1080×1920 / 9:16 / 30 FPS / H.264 / AAC 128kbps\n43개 서로 다른 컷 / 중후하고 차분한 남성 내레이션\n최대 50MB / 목표 용량 없음 / 용량을 늘리는 추가 작업 없음\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
for kind, field in [('images', 'image'), ('gifs', 'gif')]:
    cards = []
    for shot in p['shots']:
        filename = Path(shot[field]).name
        label = shot.get('label', p['scenes'][shot['scene'] - 1]['title'])
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(label) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
    (root / kind / 'gallery_01.html').write_text(header + '<h1>EP.12 · 컷별 ' + ('이미지' if kind == 'images' else 'GIF 미리보기') + '</h1><p><a href="../exports/00_LATEST.html">완성본으로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.12 — SCP-106 늙은이
기획·장면 구성·내레이션 원문: 주인님 제공

원작: SCP-106 — Dr Gears / SCP Wiki
https://scp-wiki.wikidot.com/scp-106
원작 및 본 파생 영상: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: Aelanna / SCP Foundation, CC BY-SA 3.0

이미지: Codex 내장 image_gen으로 생성. 프롬프트는 image_prompts_01.json에 보관.
내레이션: Microsoft Edge 온라인 한국어 남성 합성 음성, ko-KR-HyunsuMultilingualNeural, +0%, -16Hz.
배경 음악·효과음: 본 프로젝트에서 직접 합성.
가상 다큐멘터리이며 실제 관측·감시·실험 영상이 아닙니다.
능력 및 격리 구조는 설명용 재구성입니다. 원문에 없는 사건·인물·발견 경위는 추가하지 않았습니다.
외형 재연의 의상은 노출을 피하기 위한 가림용 연출입니다.
기원·탄생 과정·주머니 차원의 생성 원리는 확정하지 않았습니다.
빛은 회피 반응이며 사살 또는 신체 손상을 의미하지 않습니다.
납과 다층 구조는 이동 지연, 유체는 일시적 혼란으로 표현했습니다.
격리 구조: 개정 11-8, 납 내장 강철 40겹, 층간 최소 36cm, 비접촉 전자기 부양 간격 최소 60cm.
보조 구형 격리 공간 16개, 조명 최소 80,000lm, 24시간 감시.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = 'SCP-106 | 벽을 통과하고 모든 것을 부식시키는 늙은이\n\n물리적인 장벽만으로는 가둘 수 없는 존재.\n외형과 행동 특성, 부식 능력, 고체 물질 통과, 주머니 차원과 개정 11-8 격리 절차를 분석합니다.\n\n공식 문서를 바탕으로 제작한 허구의 다큐멘터리입니다. 모든 이미지는 설명용 재구성입니다.\n\n' + credits + '\n#SCP #SCP106 #늙은이 #미스터리 #쇼츠 #릴스\n'
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
catalogs = sorted(root.parent.glob('catalog_*.txt'), key=lambda path: int(path.stem.split('_')[-1]))
latest = catalogs[-1]
catalog = latest.read_text(encoding='utf-8')
entry = 'EP.12 SCP-106 늙은이 — ' + length + ' / 43개 서로 다른 컷 / 남성 내레이션 / ' + str(encoding['file_MB']) + 'MB\nscp_106/exports/' + final + '\n\n'
if 'EP.12 SCP-106' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    next_number = int(latest.stem.split('_')[-1]) + 1
    updated = catalog[:index] + entry + catalog[index:]
    updated += '\nEP.12 자막 중심: 위에서 1160px / 첨부 대본의 하단 700px 안전 영역 적용 / 최대 50MB\n'
    (root.parent / ('catalog_' + str(next_number).zfill(2) + '.txt')).write_text(updated, encoding='utf-8')
elif latest.name == 'catalog_14.txt':
    start = catalog.index('EP.12 SCP-106')
    end = catalog.index('\n\n', start) + 2
    latest.write_text(catalog[:start] + entry + catalog[end:], encoding='utf-8')
sheet = Image.new('RGB', (8 * 135, math.ceil(len(p['shots']) / 8) * 260), '#0c1014')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 16)
for index, shot in enumerate(p['shots']):
    x, y = index % 8 * 135, index // 8 * 260
    sheet.paste(Image.open(root / shot['image']).resize((135, 240)), (x, y))
    draw.text((x + 3, y + 241), str(shot['id']).zfill(2) + ' ' + str(round(shot['start'], 1)), font=font, fill='white')
sheet.save(root / '.production/contact_sheet_01.jpg', quality=92)
print('EP12 완성본 안내 저장하는 단계 :: ', length, encoding['file_MB'], flush=True)
