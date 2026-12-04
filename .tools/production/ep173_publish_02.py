import html
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_173'
p = json.loads((root / 'project_03.json').read_text(encoding='utf-8'))
encoding = p['encoding']['actual']
seconds = round(p['duration_seconds'])
length = str(seconds // 60) + '분 ' + str(seconds % 60) + '초'
count = len(p['shots'])
final = Path(p['deliverables']['final']).name
style = "body{margin:0;background:#0d1216;color:#edf2f3;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1100px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:20px}a{color:#b8d2d0}p{color:#c5d0d3}.box{padding:22px;background:#172126;border:1px solid #34474f;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#2b3c43;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#172126;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#d4b47e}small{color:#b0bfc5}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.14 SCP-173 조각상</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.14 · SCP-173 · THE SCULPTURE</p><h1>조각상</h1><p>마지막 열차에는 아무도 눈을 감을 수 없었다.</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + str(encoding['file_MB']) + ' MB · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final + '"></video></div><div class="links"><a href="' + final + '">완성 영상</a><a href="narration_03.mp3">내레이션·통화 대사</a><a href="audio_mix_03.mp3">효과음 포함 음성</a><a href="subtitles_02.srt">자막 SRT</a><a href="video_only_02.mp4">음성 없는 영상</a></div>'
guide += '<div class="box"><h2>남성 내레이션과 마지막 통화</h2><audio controls preload="none" src="narration_03.mp3"></audio><p>중후한 남성 내레이션을 자연스러운 표준 속도로 제작했습니다. 승객의 다급한 목소리와 관제 직원의 무전 음성을 구분했고, 대사 사이 공백을 짧게 유지했습니다. 마지막 통화 뒤에는 콘크리트 마찰음과 완전한 무음을 배치했습니다.</p></div>'
guide += '<div class="box"><h2>눈을 감는 순간</h2><audio controls preload="none" src="audio_mix_03.mp3"></audio><p>서로 다른 ' + str(count) + '개 컷을 2~4초 단위로 연결했습니다. 조각상은 각 컷 안에서 고정된 상태로 유지하며, 시야가 차단되거나 화면이 전환된 뒤에만 다른 위치에 나타납니다. 이동·보행·모핑 장면과 전체 화면 일렁임을 사용하지 않았습니다.</p><p>조각상은 오각형 머리·세로 홈·비대칭 몸통·황토색 어깨 띠를 가진 독자적인 콘크리트 조형입니다. 기존 SCP-173 원본 사진이나 조각상 외형은 사용하지 않았습니다. 기준 이미지를 참조해 승객의 얼굴·복장과 조각상 외형을 맞췄습니다.</p><p>제목·자막·로고는 상단 300px, 하단 700px, 좌측 100px, 우측 200px의 안전 영역에 배치했습니다. 평균 영상 비트레이트는 2250kbps를 기준으로 하고, 50MB 미만의 파일을 불필요하게 늘리지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_02.html">컷별 이미지</a><a href="../gifs/gallery_02.html">컷별 움짤</a><a href="../narration_script_03.txt">최종 음성 대본</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="../references/statue_reference_01.png">독자 조각상 기준 이미지</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><small>원작 SCP-173의 직접 시선과 격리 절차를 바탕으로 제작한 창작 사건입니다. 운송 차량 사고·마지막 열차·승객·관제센터와 통화 기록은 제공 대본에 따른 재연입니다. 모니터 관찰이 직접 시선을 대신하지 못한다는 결말은 이 각색의 연출이며, 원문에서 CCTV의 모든 작동 조건을 확정했다고 주장하지 않습니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-173">SCP-173 — Moto42 / SCP Wiki</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text(p['title'] + '\n' + p['subtitle'] + '\n\n완성본: ' + final + '\n길이: ' + length + '\n용량: ' + str(encoding['file_MB']) + ' MB\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n' + str(count) + '개 서로 다른 컷 / 남성 내레이션·승객·관제 음성\n독자 조각상 디자인 / 조각상 직접 이동 장면 없음 / 전체 화면 일렁임 없음\n최대 50MB / 불필요한 용량 증가 없음\n\n전체 안내: 00_LATEST.html\n최종 작업 정보: ../project_03.json\n', encoding='utf-8')
for kind, field in [('images', 'image'), ('gifs', 'gif')]:
    cards = []
    for shot in p['shots']:
        filename = Path(shot[field]).name
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label'] or shot['name']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
    (root / kind / 'gallery_02.html').write_text(header + '<h1>EP.14 · 컷별 ' + ('이미지' if kind == 'images' else '움짤') + '</h1><p><a href="../exports/00_LATEST.html">완성본으로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.14 — SCP-173 조각상
부제: 마지막 열차에는 아무도 눈을 감을 수 없었다.
기획·사건·장면 구성·대사 원문: 주인님 제공

원작: SCP-173 — Moto42 / SCP Wiki
https://scp-wiki.wikidot.com/scp-173
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: Aelanna / SCP Foundation, CC BY-SA 3.0

운송 차량 사고, 마지막 열차, 승객과 관제센터 및 통화 기록은 제공 대본에 따른 창작 사건입니다.
최소 3명 진입·2명 직접 응시·눈 깜빡임 사전 통보는 원작의 격리 절차에 기반합니다.
모니터가 직접 시선을 대신하지 못한다는 결말은 이 각색의 연출입니다.
원문이 CCTV 관찰 조건을 모두 확정한 것으로 표현하지 않습니다.

조각상: 기존 원본 사진과 기존 조각상의 외형을 사용하지 않은 독자 디자인.
기준 이미지: references/statue_reference_01.png
오각형 머리·세로 홈·비대칭 몸통·황토색 어깨 띠·청록색 다리 얼룩을 유지했습니다.
이미지: Codex 내장 image_gen, 기준 이미지를 참조하여 제작.
내레이션: ko-KR-HyunsuMultilingualNeural, +0%, -16Hz.
승객: ko-KR-InJoonNeural. 관제 직원: 별도 음역과 무전 처리를 적용한 한국어 남성 합성 음성.
음향: 자체 합성한 콘크리트 마찰음·열차 주행음·심장박동·무전 잡음.
직접적인 공격·유혈 장면과 조각상의 이동·보행·모핑 및 화면 일렁임을 사용하지 않았습니다.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = 'SCP-173 | 마지막 열차에는 아무도 눈을 감을 수 없었다\n\n눈을 깜빡일 때마다 가까워지는 조각상.\n관제센터에서는 계속 보고 있다고 했습니다.\n하지만 그 객실에서 직접 바라보던 사람은 단 한 명뿐이었습니다.\n\nSCP 원작 설정을 바탕으로 각색한 창작 사건입니다. 실제 사건·감시 기록이 아닙니다.\n조각상은 기존 원본 사진을 복제하지 않은 독자 디자인입니다.\n\n' + credits + '\n#SCP #SCP173 #조각상 #마지막열차 #도시괴담 #쇼츠 #릴스\n'
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.14 SCP-173' in catalog:
    entry = 'EP.14 SCP-173 조각상 — ' + length + ' / ' + str(count) + '컷 / 남성 음성·독자 디자인 / ' + str(encoding['file_MB']) + 'MB\nscp_173/exports/' + final + '\n\n'
    revised = re.sub(r'EP\.14 SCP-173[^\n]*\nscp_173/exports/[^\n]*\n\n', lambda match: entry, catalog, count=1)
    if revised != catalog:
        number = int(latest.stem.split('_')[-1]) + 1
        (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(revised, encoding='utf-8')
if 'EP.14 SCP-173' not in catalog:
    marker = '각 에피소드 exports/00_LATEST.html'
    index = catalog.index(marker)
    entry = 'EP.14 SCP-173 조각상 — ' + length + ' / ' + str(count) + '컷 / 남성 음성·독자 디자인 / ' + str(encoding['file_MB']) + 'MB\nscp_173/exports/' + final + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.14 자막 중심: 위에서 1150px / 지하철 창작 사건 / VBR 2-Pass / 최대 50MB\n', encoding='utf-8')
sheet = Image.new('RGB', (8 * 135, math.ceil(count / 8) * 260), '#0d1216')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 16)
for index, shot in enumerate(p['shots']):
    x, y = index % 8 * 135, index // 8 * 260
    sheet.paste(Image.open(root / shot['image']).resize((135, 240)), (x, y))
    draw.text((x + 3, y + 241), str(shot['id']).zfill(2) + ' ' + str(round(shot['start'], 1)), font=font, fill='white')
sheet.save(root / '.production/contact_sheet_02.jpg', quality=93)
print('EP14 완성본 안내 저장하는 단계 :: ', length, encoding['file_MB'], flush=True)
