import html
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_231'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
encoding = p['encoding']['actual']
candidate = root / encoding['candidate']
final = root / p['deliverables']['final']
if not final.exists():
    shutil.copy2(candidate, final)
elif final.stat().st_size != candidate.stat().st_size:
    raise RuntimeError('기존 완성본을 덮어쓰지 않고 새 버전 지정 필요')
seconds = round(p['duration_seconds'])
length = str(seconds // 60) + '분 ' + str(seconds % 60) + '초'
style = "body{margin:0;background:#0f1317;color:#edf1ef;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1080px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:20px}a{color:#b7d4cd}p{color:#c4cfcb}.box{padding:22px;background:#18221f;border:1px solid #34483f;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#2b4036;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#18221f;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#d9b680}small{color:#afbeb5}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.15 SCP-231 특수 인력 요구사항</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.15 · SCP-231 · SPECIAL PERSONNEL REQUIREMENTS</p><h1>특수 인력 요구사항</h1><p>한 사람을 고통스럽게 만들어 인류를 구하는 방법</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + str(encoding['file_MB']) + ' MB · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">남성 내레이션</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">자막 SRT</a></div>'
guide += '<div class="box"><h2>5개 장면 · 15개 이미지</h2><p>각 장면에 새로운 사진 3장씩을 사용하고, 대사의 의미가 바뀌는 지점에 맞춰 전환했습니다. 기록 번호·관리 현황·절차명·자막은 편집 단계에서 넣었습니다. 느린 카메라 접근, 비와 먼지, 시계 그래픽을 절제해 사용했습니다.</p><p>같은 남성 나레이터의 목소리를 유지하며 일반 낭독보다 13% 빠르게 진행했습니다. 제작 지시와 제목은 낭독하지 않았으며, 길이를 채우기 위한 무음이나 음성 늘이기를 추가하지 않았습니다.</p><audio controls preload="none" src="narration_01.mp3"></audio></div>'
guide += '<div class="box"><h2>긴박한 브리핑 음향</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>현악기 계열의 단조 화성과 짧은 오스티나토, 낮은 심장박동, 시계 초침과 경고음을 합성했습니다. 배경음은 나레이션이 나올 때 자동으로 낮췄습니다. 구체적인 절차나 비명은 표현하지 않았습니다.</p><p>제목·자막·로고는 상단 300px, 하단 700px, 좌측 100px, 우측 200px의 안전 영역 안에 배치했습니다. 최대 50MB를 유지하며 용량을 불필요하게 늘리지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">전체 이미지 15장</a><a href="../narration_script_01.txt">최종 음성 대본</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><small>공식 SCP-231 원문에 기반한 정보 전달형 영상입니다. 별도의 사건과 대화는 창작하지 않았습니다. 사진은 기록을 이해하기 위한 시각적 재구성이며 실제 현장·의료·감시 자료가 아닙니다. 재난과 초음파·지구의 그림자는 상징적 표현입니다. 말소된 절차의 구체적인 행위는 추측하지 않습니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-231">SCP-231 — DrClef / SCP Wiki</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text(p['title'] + '\n' + p['subtitle'] + '\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + str(encoding['file_MB']) + ' MB\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n5개 SCENE / 장면당 3장 / 전체 이미지 15장\n동일한 남성 나레이션 / 표준 대비 +13%\n공식 원작 정보 전달형 / 별도 창작 사건 없음\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.15 · 이미지 15장</h1><p><a href="../exports/00_LATEST.html">최종 영상으로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.15 — SCP-231 특수 인력 요구사항
부제: 한 사람을 고통스럽게 만들어 인류를 구하는 방법
기획·원문 대본: 주인님 제공

원작: SCP-231 — DrClef / SCP Wiki
https://scp-wiki.wikidot.com/scp-231
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

원작에 기반한 사건·규정만 설명하며 별도의 사건과 대화를 창작하지 않았습니다.
여섯 명은 출산·태아 제거·절차 적용과 격리 실패 등 서로 다른 경위로 사망했습니다.
SCP-500은 변칙적 존재를 배출시켰지만, 배출된 존재가 재앙을 일으켰다는 기록입니다.
110-몬톡의 구체적인 행위는 말소되어 있으므로 추측하거나 재현하지 않았습니다.
시행 주기는 24시간마다 최소 한 번이며, 피해자의 상황 인식이 필요하다고 원문이 설명합니다.
인력 선발과 신원 은폐, 2개월 근무 뒤 1개월 심리 상담은 원작 규정에 기반합니다.
피해자를 직접 묘사하지 않고 문서·장비·닫힌 문과 담당 직원으로 설명했습니다.

이미지: Codex 내장 image_gen으로 각각 생성한 15장.
실제 현장·의료·감시 자료가 아니며 원작 이해를 위한 시각적 재구성입니다.
문양·초음파·재난·지구의 그림자는 상징적 재구성입니다.
나레이션: Microsoft Edge 온라인 한국어 남성 합성 음성, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz.
음악·효과음: 자체 합성한 현악기 계열 음악·심장박동·초침·경고음·비.
나레이션을 늘이거나 길이를 채우기 위한 장면과 무음을 추가하지 않았습니다.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = 'SCP-231 | 인류를 보호하기 위해 인간성을 포기할 수 있는가\n\n한 사람의 고통으로 전 인류를 구할 수 있다면,\n그것은 정당한 선택일까요?\n\n공식 SCP-231 원작의 사건과 인력 요구사항을 설명하는 다큐멘터리입니다.\n별도 창작 사건은 없으며, 이미지는 원작 설명을 위한 시각적 재구성입니다.\n\n' + credits + '\n#SCP #SCP231 #특수인력요구사항 #기밀문서 #심리공포 #쇼츠 #릴스\n'
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.15 SCP-231' not in catalog:
    marker = '각 에피소드 exports/00_LATEST.html'
    index = catalog.index(marker)
    entry = 'EP.15 SCP-231 특수 인력 요구사항 — ' + length + ' / 5개 장면·15장 / 남성 음성 +13% / ' + str(encoding['file_MB']) + 'MB\nscp_231/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.15 자막 중심: 위에서 1140px / 공식 원작 설명 / 15장 / 최대 50MB\n', encoding='utf-8')
sheet = Image.new('RGB', (5 * 216, 3 * 410), '#0f1317')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 18)
for index, shot in enumerate(p['shots']):
    x, y = index % 5 * 216, index // 5 * 410
    sheet.paste(ImageOps.fit(Image.open(root / shot['image']).convert('RGB'), (216, 384)), (x, y))
    draw.text((x + 4, y + 387), str(shot['id']).zfill(2) + ' ' + str(round(shot['start'], 1)), font=font, fill='white')
sheet.save(root / '.production/contact_sheet_01.jpg', quality=93)
print('EP15 최종 영상과 안내 저장하는 단계 :: ', final, length, encoding['file_MB'], flush=True)
