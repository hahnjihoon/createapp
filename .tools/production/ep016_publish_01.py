import html
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_016'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
encoding = p['encoding']['actual']
seconds = round(p['duration_seconds'])
length = str(seconds // 60) + '분 ' + str(seconds % 60) + '초'
count = len(p['shots'])
final = Path(p['deliverables']['final']).name
style = "body{margin:0;background:#0b131b;color:#edf3f7;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1100px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:20px}a{color:#a7d0eb}p{color:#c0ced9}.box{padding:22px;background:#14232f;border:1px solid #2e4557;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#284152;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#14232f;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#e1b480}small{color:#adbdc9}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.13 SCP-016 의식이 있는 미생물</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.13 · SCP-016 · 남극 집단 감염 사건</p><h1>의식이 있는 미생물</h1><p>남극에서 인간이 사라지고 새로운 생명체가 탄생한 날</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + str(encoding['file_MB']) + ' MB · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final + '"></video></div><div class="links"><a href="' + final + '">완성 영상</a><a href="narration_01.mp3">남성 음성</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">자막 SRT</a><a href="video_only_01.mp4">음성 없는 영상</a></div>'
guide += '<div class="box"><h2>빠른 진행과 남성 내레이션</h2><audio controls preload="none" src="narration_01.mp3"></audio><p>중후한 남성 음색으로 전체 내레이션과 인용 대사를 제작했습니다. 문장 사이 공백을 줄이고 음성 길이에 맞춰 편집했습니다. 제공된 대본의 주요 대사와 장면을 유지하며, 약 2분 30초를 채우기 위한 무음을 추가하지 않았습니다.</p></div>'
guide += '<div class="box"><h2>장면과 음향</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>서로 다른 ' + str(count) + '개 컷을 2~4초 단위로 전환했습니다. 이미지마다 구도와 공간을 달리하고, 전체 화면을 변형하지 않은 상태에서 눈보라·수중 입자·분석 그래픽을 국소 합성했습니다. 화면 전체 일렁임과 메시 왜곡은 사용하지 않았습니다.</p><p>눈보라, 얼음 균열, 심장박동, 심해 저주파와 현악기 계열의 음산한 합성 음악을 연결했습니다. 배경음은 대사를 가리지 않도록 자동으로 낮췄습니다.</p><p>제목·자막·로고는 상단 300px, 하단 700px, 좌측 100px, 우측 200px의 안전 영역에 배치했습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">컷별 이미지</a><a href="../gifs/gallery_01.html">컷별 움짤</a><a href="../narration_script_01.txt">음성 대본</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><small>원작 SCP-016의 변칙적 신체 재구성 능력을 바탕으로 각색했습니다. 남극 집단 감염, 기지 인원 32명, 저온 적응, 열흘째 이동과 영상 일지는 제공 대본에 따른 창작 사건입니다. 실제 현장 영상이나 공식 실험 기록이 아닙니다. 미생물·DNA·인체 이미지는 설명용 재구성입니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-016">SCP-016 — DrClef / SCP Wiki</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text(p['title'] + '\n' + p['subtitle'] + '\n\n완성본: ' + final + '\n길이: ' + length + '\n용량: ' + str(encoding['file_MB']) + ' MB\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n' + str(count) + '개 서로 다른 컷 / 남성 내레이션 / 전체 화면 일렁임 없음\n제공 대본 기반 남극 창작 재연\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
for kind, field in [('images', 'image'), ('gifs', 'gif')]:
    cards = []
    for shot in p['shots']:
        filename = Path(shot[field]).name
        cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · ' + html.escape(shot['label'] or shot['name']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
    (root / kind / 'gallery_01.html').write_text(header + '<h1>EP.13 · 컷별 ' + ('이미지' if kind == 'images' else '움짤') + '</h1><p><a href="../exports/00_LATEST.html">완성본으로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.13 — SCP-016 의식이 있는 미생물
부제: 남극에서 인간이 사라지고 새로운 생명체가 탄생한 날
기획·사건·장면 구성·대사 원문: 주인님 제공

원작: SCP-016 — DrClef / SCP Wiki
https://scp-wiki.wikidot.com/scp-016
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: Aelanna / SCP Foundation, CC BY-SA 3.0

남극 집단 감염, 32명, 기지 고립, 저온 적응, 열흘째 이동과 영상 일지는 제공 대본에 따른 창작 사건입니다.
미생물의 탄광 회수와 위기 상황에서의 숙주 신체 재구성은 원작 설정에 기반합니다.
수중 환경에서의 변이 반응은 원작에 등장하지만, 본 영상 속 남극 생존 집단은 창작입니다.
극지의 방한복과 등장인물, 기지의 외관은 본 영상의 재연 연출입니다.
미생물·DNA·인체 구조는 설명용 이미지이며 실제 관측·의료 영상이 아닙니다.

이미지: Codex 내장 image_gen. 프롬프트는 image_prompts_01.json에 보관.
남성 음성: Microsoft Edge 온라인 음성 합성, ko-KR-HyunsuMultilingualNeural.
전체 내레이션 +18% / -16Hz. 인용 대사도 남성 음성으로 제작.
음악·효과음·눈보라·수중 입자·분석 그래픽: 본 프로젝트 자체 합성.
인물 동작을 외부 영상 생성 서비스로 만들지 않았으며, 전체 화면 일렁임과 메시 왜곡은 사용하지 않았습니다.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = 'SCP-016 | 생존했지만, 더 이상 인간이 아니다\n\n남극의 고립된 연구기지.\n서른두 명 모두 감염된 뒤, 난방시설이 멈췄습니다.\n미생물은 인간을 구한 것이 아니었습니다.\n인간이라는 종을 바꾸고 있었습니다.\n\n공식 SCP 설정을 기반으로 새롭게 창작한 가상 사건입니다. 실제 현장 기록이 아닙니다.\n\n' + credits + '\n#SCP #SCP016 #의식이있는미생물 #남극 #생존공포 #쇼츠 #릴스\n'
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.13 SCP-016' not in catalog:
    marker = '각 에피소드 exports/00_LATEST.html'
    index = catalog.index(marker)
    entry = 'EP.13 SCP-016 의식이 있는 미생물 — ' + length + ' / ' + str(count) + '컷 / 남성 음성·빠른 진행 / ' + str(encoding['file_MB']) + 'MB\nscp_016/exports/' + final + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.13 자막 중심: 위에서 1150px / 남극 창작 재연 / VBR 2-Pass 45~55MB\n', encoding='utf-8')
sheet = Image.new('RGB', (8 * 135, math.ceil(count / 8) * 260), '#0b131b')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 16)
for index, shot in enumerate(p['shots']):
    x, y = index % 8 * 135, index // 8 * 260
    sheet.paste(Image.open(root / shot['image']).resize((135, 240)), (x, y))
    draw.text((x + 3, y + 241), str(shot['id']).zfill(2) + ' ' + str(round(shot['start'], 1)), font=font, fill='white')
sheet.save(root / '.production/contact_sheet_01.jpg', quality=93)
print('EP13 완성본 안내 저장하는 단계 :: ', length, encoding['file_MB'], flush=True)
