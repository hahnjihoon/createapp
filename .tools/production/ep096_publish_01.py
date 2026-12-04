import html
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_096'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
encoding = p['encoding']['actual']
seconds = round(p['duration_seconds'])
length = str(seconds // 60) + '분 ' + str(seconds % 60) + '초'
final = Path(p['deliverables']['final']).name
style = "body{margin:0;background:#0c1014;color:#eef2ef;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1060px;margin:auto;padding:28px 24px}h1{font-size:30px}h2{font-size:20px}a{color:#b1d2c5}p{color:#c3cfca}.box{padding:22px;background:#17211e;border:1px solid #30443c;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#293b33;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#17211e;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#d5be87}small{color:#afc0b7}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.11 SCP-096 부끄럼쟁이</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.11 · SCP-096 · 01</p><h1>부끄럼쟁이</h1><p>네 개의 픽셀만으로도 시작되는 추적</p><p>' + length + ' · 1080 × 1920 · 9:16 · 30 FPS · ' + str(encoding['file_MB']) + ' MB</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final + '"></video></div><div class="links"><a href="' + final + '">완성 영상 MP4</a><a href="narration_01.mp3">남성 나레이션</a><a href="audio_mix_01.mp3">배경음 포함 음성</a><a href="subtitles_01.srt">자막 SRT</a><a href="video_only_01.mp4">음성 없는 영상</a></div>'
guide += '<div class="box"><h2>중후하고 차분한 남성 나레이션</h2><audio controls preload="none" src="narration_01.mp3"></audio><p>첨부된 10개 장면의 나레이션 전체를 사용했습니다. 음성 길이에 맞춰 편집하고 불필요한 무음과 재생 시간을 추가하지 않았습니다.</p></div>'
guide += '<div class="box"><h2>다큐멘터리 분석과 음향</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>서로 다른 40개 컷을 2~4초 간격으로 구성했습니다. 측정선·4픽셀·압력 신호·감지 그래픽을 편집 단계에서 삽입했으며, 얼굴은 가렸습니다. 저주파 미스터리 음악과 설산 바람·발걸음·장비 효과음을 자체 합성했습니다.</p><p>자막과 제목은 좌측 100px, 우측 200px, 상단 300px, 하단 700px 안전 영역에 배치했습니다. 50MB 미만의 파일은 용량을 늘리지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">컷별 이미지</a><a href="../gifs/gallery_01.html">컷별 움짤</a><a href="../narration_script_01.txt">나레이션 대본</a><a href="../image_prompts_01.json">내장 이미지 생성 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><small>공식 SCP-096 문서와 부속 기록에 기반한 가상 재연입니다. 실제 현장·의료·감시 기록이 아닙니다. 측정 및 골격·턱·격리 구조 모형은 설명용이며 외형과 신체 구조의 실제 측정 자료가 아닙니다. 노출을 피하기 위한 가림용 의상은 재연 연출입니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-096">SCP-096 — Dr Dan / SCP Wiki</a> · <a href="https://scp-wiki.wikidot.com/incident-096-1-a">Incident 096-1-A</a> · <a href="https://scp-wiki.wikidot.com/document-096-1">Document #096-1</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text(p['title'] + '\n' + p['subtitle'] + '\n\n완성본: ' + final + '\n길이: ' + length + '\n용량: ' + str(encoding['file_MB']) + ' MB\n1080×1920 / 9:16 / 30 FPS / H.264 / AAC 128kbps\n40개 서로 다른 컷 / 중후하고 차분한 남성 나레이션\n최대 50MB / 용량을 늘리기 위한 추가 인코딩 없음\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
for kind, field in [('images', 'image'), ('gifs', 'gif')]:
    cards = []
    for shot in p['shots']:
        filename = Path(shot[field]).name
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
    (root / kind / 'gallery_01.html').write_text(header + '<h1>EP.11 · 컷별 ' + ('이미지' if kind == 'images' else '움짤') + '</h1><p><a href="../exports/00_LATEST.html">완성본으로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.11 — SCP-096 부끄럼쟁이
기획·장면 구성·나레이션 원문: 주인님 제공

원작: SCP-096 — Dr Dan / SCP Wiki
https://scp-wiki.wikidot.com/scp-096
부속 기록: Incident 096-1-A — Dr Dan / SCP Wiki
https://scp-wiki.wikidot.com/incident-096-1-a
부속 기록: Document #096-1 — Dr Dan / SCP Wiki
https://scp-wiki.wikidot.com/document-096-1
원작 및 본 파생 영상: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: Aelanna / SCP Foundation, CC BY-SA 3.0

이미지: Codex 내장 image_gen으로 생성한 가상 재연. 프롬프트는 image_prompts_01.json에 보관.
나레이션: Microsoft Edge 온라인 한국어 남성 합성 음성, ko-KR-HyunsuMultilingualNeural, +8%, -16Hz.
배경 음악·효과음: 본 프로젝트에서 직접 합성.
실제 관측·감시·의료 영상이 아닙니다. 턱·골격·격리 단면 모형은 기능 설명용입니다.
설산의 특정 장소를 최초 발견 장소로 단정하지 않습니다.
외형 재연의 의상은 노출을 피하기 위한 가림용 연출입니다.
신체적 약점이나 기원은 추가로 설정하지 않았습니다.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = 'SCP-096 | 네 개의 픽셀로 시작되는 추적, 부끄럼쟁이\n\n얼굴을 보는 순간 시작되는 추적.\n사진과 영상에도 반응하지만, 사람이 직접 그린 그림에는 반응하지 않습니다.\n신체 구조부터 추적 능력과 격리 절차까지 분석합니다.\n\n공식 문서에 기반한 가상 재연 다큐멘터리입니다. 실제 현장 기록이 아닙니다.\n\n' + credits + '\n#SCP #SCP096 #부끄럼쟁이 #미스터리 #쇼츠 #릴스\n'
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
catalogs = sorted(root.parent.glob('catalog_*.txt'))
latest = catalogs[-1]
catalog = latest.read_text(encoding='utf-8')
marker = '각 에피소드 exports/00_LATEST.html'
entry = 'EP.11 SCP-096 부끄럼쟁이 — ' + length + ' / 40개 서로 다른 컷 / 남성 나레이션 / ' + str(encoding['file_MB']) + 'MB\nscp_096/exports/' + final + '\n\n'
if 'EP.11 SCP-096' not in catalog:
    index = catalog.index(marker)
    next_number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(next_number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:], encoding='utf-8')
sheet = Image.new('RGB', (8 * 135, math.ceil(len(p['shots']) / 8) * 260), '#0c1014')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 16)
for index, shot in enumerate(p['shots']):
    x, y = index % 8 * 135, index // 8 * 260
    sheet.paste(Image.open(root / shot['image']).resize((135, 240)), (x, y))
    draw.text((x + 3, y + 241), str(shot['id']).zfill(2) + ' ' + str(round(shot['start'], 1)), font=font, fill='white')
sheet.save(root / '.production/contact_sheet_01.jpg', quality=92)
print('EP11 완성본 안내 저장하는 단계 :: ', length, encoding['file_MB'], flush=True)
