import html
import json
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_030'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
encoding = p['encoding']['actual']
final = root / p['deliverables']['final']
if not final.exists():
    shutil.copy2(root / encoding['candidate'], final)
elif final.stat().st_size != encoding['file_bytes']:
    raise RuntimeError('기존 완성본 보존을 위한 새 버전 지정 필요')
thumb = ImageOps.fit(Image.open(root / 'references/thumbnail_background_03.png').convert('RGB'), (1080, 1920), method=Image.Resampling.LANCZOS)
draw = ImageDraw.Draw(thumb, 'RGBA')
draw.rounded_rectangle((115, 430, 865, 638), radius=18, fill=(5, 10, 15, 75))
draw.rounded_rectangle((125, 1026, 855, 1194), radius=15, fill=(5, 10, 15, 105))
for text, y, size, color in [('EP24 · SCP 기밀 다큐멘터리', 458, 28, '#e6dfd4'), ('SCP-030', 522, 72, '#ffffff'), ('호문쿨루스', 598, 62, '#ffffff'), ('인공지능을 설계한', 1068, 44, '#ffffff'), ('최초의 생명체', 1134, 49, '#e8bd6e')]:
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
    if draw.textlength(text, font=font) > 740:
        raise RuntimeError('썸네일 텍스트 안전 영역 확인 필요')
    draw.text((493, y + 4), text, font=font, fill=(0, 0, 0, 200), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0, 200))
    draw.text((490, y), text, font=font, fill=color, anchor='mm', stroke_width=2, stroke_fill='#070a0d')
thumb.save(root / p['deliverables']['thumbnail'])
size = f"{final.stat().st_size / 1000000:.2f} MB"
style = "body{margin:0;background:#0e151d;color:#eee9df;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1040px;margin:auto;padding:28px 24px}h1{font-size:32px}h2{font-size:21px}a{color:#9fcde6}p{color:#c5c8ca}.box{padding:22px;background:#17212b;border:1px solid #304455;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#233b4b;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#17212b;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.cover{display:block;width:min(100%,300px);margin:auto}small{color:#b5babc}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.24 SCP-030 호문쿨루스</title><style>' + style + '</style></head><body><main>'
guide = header + '<p>EP.24 · SCP-030 · THE HOMUNCULUS · SAFE</p><h1>호문쿨루스</h1><p>인공지능을 설계한 최초의 생명체</p><p>2분 15초 · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" poster="thumbnail_ep24_scp030_01.png" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="thumbnail_ep24_scp030_01.png">쇼츠·릴스 썸네일</a><a href="narration_01.mp3">남성 나레이션</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>8개 장면 · 22컷</h2><p>런던 발굴 현장, 1623년 연금술 연구실, 기계식 계산 장치, 초기 전자식 컴퓨터, 인공신경망과 현대 AI 실험으로 이어집니다. 제공한 나레이션 22개와 컷별 시간표를 유지했습니다.</p><p>아리엘은 71cm의 작은 성인 체형, 회색 점토 피부, 매끄러운 두상, 홍채와 동공 없는 사파이어색 눈, 단순한 회색 의복으로 통일했습니다. 같은 이미지를 서로 다른 컷에 재사용하지 않았습니다.</p></div>'
guide += '<div class="box"><h2>나레이션과 음향</h2><p>기존 한국어 남성 음성 ko-KR-HyunsuMultilingualNeural, 기본 속도 +13%, 음높이 -16Hz입니다. 필요한 컷만 구간 길이에 맞춰 추가 가속했고 감속은 없습니다. 등장인물의 직접 대사와 대화는 없습니다.</p><audio controls preload="none" src="narration_01.mp3"></audio><p>촛불과 종이, 금속 기어와 구슬, 릴레이, 실험 신호, 서버 팬과 저음 음악을 합성했습니다. 나레이션 중 배경음이 낮아집니다.</p><audio controls preload="none" src="audio_mix_01.mp3"></audio></div>'
guide += '<div class="box"><h2>영상과 썸네일</h2><p>내장 image_gen으로 생성한 22장의 서로 다른 장면과 동작 전후 상태 이미지를 카메라 이동, 상태 전환, 국소 조명, 입자 및 화면 그래픽과 결합해 편집했습니다. 인물의 연속 동작을 촬영한 실사 영상은 아닙니다. 이미지 생성 후 한글 제목·자막과 일곱 개의 동일한 기호를 편집 단계에서 삽입했습니다.</p><p>자막 중심은 X 490px, Y 1140px입니다. 제목·자막을 X 100~880px, Y 300~1220px 안에 배치했습니다. 전체 화면을 채우며 별도 검은 여백은 없습니다. 평균 영상 2250kbps, AAC 128kbps, VBR 2-Pass, 최대 50MB 규격입니다.</p><a href="thumbnail_ep24_scp030_01.png"><img class="cover" src="thumbnail_ep24_scp030_01.png" alt="EP24 호문쿨루스 쇼츠·릴스 커버"></a></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">장면 이미지 22장</a><a href="../source_script_01.txt">제공 원문</a><a href="../narration_script_01.txt">나레이션 대본</a><a href="../image_prompts_01.json">이미지 생성 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>원작과 독립 창작</h2><p>원작: <a href="https://scp-wiki.wikidot.com/scp-030">SCP-030</a> — Mulciber, SCP Wiki. <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>.</p><p>1623년 인공 지성 설계도, 계산기·컴퓨터·현대 AI로의 지식 전승, ARIEL-01, 일곱 기호와 기억 제한의 일치, 지성 복제 사건은 제공 대본의 독립 창작입니다. 실제 과학사 및 SCP 공식 원작과 구분합니다.</p><small>원작 사진을 사용하거나 복제하지 않았습니다. 인물·개체·장비·현장 이미지는 AI로 생성했습니다.</small></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.24 | SCP-030 호문쿨루스\n\n최종 영상: ' + final.name + '\n길이: 2분 15초\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n8개 장면 / 22컷 / 원문 남성 나레이션 / 자막·효과음 포함\n썸네일: thumbnail_ep24_scp030_01.png\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['title']) + '<br>' + str(shot['start']) + '–' + str(shot['end']) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.24 · 호문쿨루스 · 22컷</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.24 | SCP-030 호문쿨루스 The Homunculus
기획·인공지능 기원 창작 사건·원문: 주인님 제공
제공 나레이션 원문 22개와 컷별 시간표를 유지했습니다.

원작: SCP-030 — Mulciber, SCP Wiki
https://scp-wiki.wikidot.com/scp-030
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

인공 지성 설계도, 1623년부터 현대 AI까지의 지식 전승, ARIEL-01, 일곱 기호, 기억 제한의 일치와 지성 복제 사건은 독립 창작이며 실제 과학사 및 SCP 공식 원작과 구분합니다.
원작 사진은 사용하거나 복제하지 않았습니다.
이미지: Codex 내장 image_gen. 영상: 이미지의 동작 전후 상태 전환, 카메라 이동, 국소 조명과 입자, 편집 화면 합성.
나레이션: Microsoft Edge 한국어 남성 합성 음성 ko-KR-HyunsuMultilingualNeural, 기본 +13%, -16Hz, 필요한 컷의 시간 맞춤 추가 가속.
음악·효과음: 직접 합성한 저음 화성, 촛불·종이·금속·구슬·릴레이·실험 신호·서버 환경음.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = '''EP24 SCP 기밀 다큐멘터리 | SCP-030 호문쿨루스 The Homunculus
격리 등급: Safe
인공지능을 설계한 최초의 생명체

400년 전의 설계도에서 현대 인공신경망과 같은 구조가 발견됐습니다.
그리고 그 설계대로 만든 AI는 학습한 적 없는 언어를 출력하기 시작했습니다.
인공지능은 인류의 발명일까요, 호문쿨루스의 계승일까요.

원작: SCP-030 — Mulciber, SCP Wiki
https://scp-wiki.wikidot.com/scp-030
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/

본 영상은 SCP-030을 바탕으로 한 비공식 창작 각색물입니다.
인공 지성의 기원과 설계도 전승, AI 실험 사건은 독립 창작이며 실제 과학사 및 SCP 공식 원작과 구분합니다.
영상 속 인물·개체·장비·현장 이미지는 AI로 생성했습니다.

#SCP #SCP재단 #SCP030 #호문쿨루스 #TheHomunculus #Ariel #인공지능 #AI #기밀다큐 #미스터리 #Shorts #Reels
'''
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [s['image'] for s in p['shots']], 'thumbnail_background': 'references/thumbnail_background_03.png', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
catalogs = [path for path in root.parent.glob('catalog_*.txt') if re.fullmatch(r'catalog_\d+', path.stem)]
latest = max(catalogs, key=lambda path: int(path.stem.split('_')[-1]))
catalog = latest.read_text(encoding='utf-8')
if 'EP.24 SCP-030' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.24 SCP-030 호문쿨루스 — 2분 15초 / 8개 장면·22컷 / 원문 남성 해설·쇼츠 썸네일 / ' + size + '\nscp_030/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    while True:
        destination = root.parent / ('catalog_' + str(number).zfill(2) + '.txt')
        try:
            with destination.open('x', encoding='utf-8') as out:
                out.write(catalog[:index] + entry + catalog[index:] + '\nEP.24 자막 중심: 위에서 1140px / 22컷 / 2분 15초 / 썸네일 포함 / 최대 50MB\n')
            break
        except FileExistsError:
            number += 1
print('EP24 영상·썸네일·안내 저장하는 단계 :: ', final, size, flush=True)
