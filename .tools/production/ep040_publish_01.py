import html
import json
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_040'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
encoding = p['encoding']['actual']
final = root / p['deliverables']['final']
if not final.exists():
    shutil.copy2(root / encoding['candidate'], final)
elif final.stat().st_size != encoding['file_bytes']:
    raise RuntimeError('기존 완성본 보존을 위한 새 버전 지정 필요')
thumb = ImageOps.fit(Image.open(root / 'references/thumbnail_background_02.png').convert('RGB'), (1080, 1920), method=Image.Resampling.LANCZOS)
draw = ImageDraw.Draw(thumb, 'RGBA')
draw.rounded_rectangle((115, 430, 865, 636), radius=16, fill=(4, 9, 13, 100))
for text, y, size, color in [('EP25 · SCP 기밀 다큐멘터리', 458, 28, '#e5e4dc'), ('SCP-040', 522, 72, '#ffffff'), ('진화의 아이', 595, 59, '#ffffff'), ('악인들의 최후', 1068, 49, '#b45d5a'), ('인간의 모습을 잃어버린 자들', 1160, 34, '#ffffff')]:
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
    if draw.textlength(text, font=font) > 740:
        raise RuntimeError('썸네일 텍스트 안전 영역 확인 필요')
    draw.text((493, y + 4), text, font=font, fill=(0, 0, 0, 205), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0, 205))
    draw.text((490, y), text, font=font, fill=color, anchor='mm', stroke_width=2, stroke_fill='#05080b')
thumb.save(root / p['deliverables']['thumbnail'])
size = f"{final.stat().st_size / 1000000:.2f} MB"
style = "body{margin:0;background:#0d1519;color:#ece9df;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1040px;margin:auto;padding:28px 24px}h1{font-size:32px}h2{font-size:21px}a{color:#a9cdd2}p{color:#c5c9c7}.box{padding:22px;background:#172326;border:1px solid #35494b;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#263f43;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#172326;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.cover{display:block;width:min(100%,300px);margin:auto}small{color:#b7bfbb}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.25 SCP-040 진화의 아이</title><style>' + style + '</style></head><body><main>'
guide = header + "<p>EP.25 · SCP-040 · EVOLUTION'S CHILD</p><h1>진화의 아이</h1><p>객체 등급: Anomalous Human · 격리 등급: Active · 위협 등급: Yellow</p><p>인간의 모습을 잃어버린 자들</p><p>2분 40초 · 1080 × 1920 · 30 FPS · " + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" poster="thumbnail_ep25_scp040_01.png" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="thumbnail_ep25_scp040_01.png">쇼츠·릴스 썸네일</a><a href="narration_01.mp3">남성 나레이션</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>8개 장면 · 24컷</h2><p>재단 생활시설, 생체 연구실, 관제실, 산악 산업시설, 동물 보관구역, 중앙 실험실, 기계실, 연결통로, 거래 사무실, 회수시설, 분석센터와 장기 격리시설로 이어집니다. 제공한 나레이션 24개와 컷별 시간표를 유지했습니다.</p><p>소녀의 분홍색 머리, 오른쪽 녹색 홍채, 왼쪽 검은 공막과 노란색 홍채, 회색 긴소매 생활복을 기준으로 제작했습니다. 세 남성의 얼굴과 의상, 각 인물에 대응하는 회백색 생체 덩어리·검은 곤충·흰 애벌레의 외형을 이어갑니다.</p></div>'
guide += '<div class="box"><h2>나레이션과 음향</h2><p>기존 한국어 남성 음성 ko-KR-HyunsuMultilingualNeural, 기본 +13%, 음높이 -16Hz입니다. 필요한 구간만 컷 길이에 맞춰 추가 가속했고 감속은 없습니다. 모든 사건을 제3자 해설로 설명합니다.</p><audio controls preload="none" src="narration_01.mp3"></audio><p>환풍기·폭우·서류·의료 장비·경보·천과 외피 마찰·날개 진동·호흡·시계·저음 음악을 합성했습니다. 나레이션 중 배경음이 낮아지며 마지막에는 음향이 멈춥니다.</p><audio controls preload="none" src="audio_mix_01.mp3"></audio></div>'
guide += '<div class="box"><h2>영상과 썸네일</h2><p>내장 image_gen으로 만든 24장의 서로 다른 장면과 동작 전후 상태 이미지를 상태 전환, 느린 카메라 이동, 국소 조명·입자·우천 효과, 의료 파형과 유전자 대조 화면으로 편집했습니다. 신체 변화는 의복 아래 윤곽과 그림자, 완성된 생명체로 표현합니다.</p><p>제목·자막·등급·기록 표시는 편집 단계에서 삽입했습니다. 자막 중심은 X 490px, Y 1140px이며 제목과 자막을 X 100~880px, Y 300~1220px 안에 배치했습니다. 전체 화면을 채우고 별도 검은 여백을 넣지 않았습니다. 평균 영상 2100kbps, AAC 128kbps, VBR 2-Pass, 최대 50MB 규격입니다.</p><a href="thumbnail_ep25_scp040_01.png"><img class="cover" src="thumbnail_ep25_scp040_01.png" alt="EP25 진화의 아이 쇼츠·릴스 커버"></a></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">장면 이미지 24장</a><a href="../source_script_01.txt">제공 원문</a><a href="../narration_script_01.txt">나레이션 대본</a><a href="../image_prompts_01.json">이미지 생성 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>원작과 독립 창작</h2><p>원작: <a href="https://scp-wiki.wikidot.com/scp-040">SCP-040</a> — Kain Pathos Crow, 개정 Djoric, SCP Wiki. <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>.</p><p>세 단계 등급, 소녀의 외형, 생명체 변형과 충성심, 집중력·시간의 필요성, 장시간 사용의 두통·메스꺼움과 재변형 성공 사례가 없다는 설정은 원작에 근거합니다. 부패 연구진과 불법 생체 병기 거래, 산악 연구시설, 인간 유래 α·β·γ 개체, 기억 잔존·복원 연구 중단·장기 격리 사건은 제공 대본의 독립 창작입니다.</p><small>원작 사진을 사용하거나 복제하지 않았습니다. 인물·개체·장비·현장 이미지는 AI로 생성했습니다.</small></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.25 | SCP-040 진화의 아이\n\n최종 영상: ' + final.name + '\n길이: 2분 40초\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n8개 장면 / 24컷 / 원문 남성 나레이션 / 자막·효과음 포함\nAnomalous Human / Active / Yellow\n썸네일: thumbnail_ep25_scp040_01.png\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['title']) + '<br>' + str(shot['start']) + '–' + str(shot['end']) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.25 · 진화의 아이 · 24컷</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.25 | SCP-040 진화의 아이 Evolution's Child
기획·불법 연구시설 및 인간 변형 사건·원문: 주인님 제공
제공 나레이션 원문 24개와 컷별 시간표를 유지했습니다.

원작: SCP-040 — Kain Pathos Crow, 개정 Djoric, SCP Wiki
https://scp-wiki.wikidot.com/scp-040
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

부패 연구진과 불법 생체 병기 거래, 산악 시설, 인간 유래 α·β·γ 개체, 기억 잔존과 복원 연구 중단·장기 격리는 독립 창작이며 SCP 공식 원작과 구분합니다.
원작 사진은 사용하거나 복제하지 않았습니다.
이미지: Codex 내장 image_gen. 영상: 이미지의 동작 전후 상태 전환, 카메라 이동, 국소 조명·입자·우천 효과, 의료 파형과 유전자 기록 화면 편집.
나레이션: Microsoft Edge 한국어 남성 합성 음성 ko-KR-HyunsuMultilingualNeural, 기본 +13%, -16Hz, 필요한 컷의 시간 맞춤 추가 가속.
음악·효과음: 직접 합성한 환풍기·폭우·의료 신호·경보·종이·천·외피·날개·호흡·시계·저음 화성.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = '''EP25 SCP 기밀 다큐멘터리 | SCP-040 진화의 아이 Evolution's Child
객체 등급: Anomalous Human
격리 등급: Active
위협 등급: Yellow
인간의 모습을 잃어버린 자들

그날 발견된 세 명의 범죄자는 모두 살아 있었습니다.
하지만 그중 누구도 인간의 형태를 유지하고 있지 않았습니다.
그들이 잃어버린 것은 생명이 아니라, 다시 인간으로 살아갈 가능성이었습니다.

원작: SCP-040 — Kain Pathos Crow, 개정 Djoric, SCP Wiki
https://scp-wiki.wikidot.com/scp-040
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/

본 영상은 SCP-040을 바탕으로 한 비공식 창작 각색물입니다.
불법 연구시설과 세 인간의 변형, 인간 기억의 잔존과 장기 격리 사건은 독립 창작입니다.
영상 속 인물·개체·장비·현장 이미지는 AI로 생성했습니다.

#SCP #SCP재단 #SCP040 #진화의아이 #EvolutionsChild #생체변형 #기밀다큐 #공포 #미스터리 #Shorts #Reels
'''
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [s['image'] for s in p['shots']], 'thumbnail_background': 'references/thumbnail_background_02.png', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
catalogs = [path for path in root.parent.glob('catalog_*.txt') if re.fullmatch(r'catalog_\d+', path.stem)]
latest = max(catalogs, key=lambda path: int(path.stem.split('_')[-1]))
catalog = latest.read_text(encoding='utf-8')
if 'EP.25 SCP-040' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.25 SCP-040 진화의 아이 — 2분 40초 / 8개 장면·24컷 / 원문 남성 해설·쇼츠 썸네일 / ' + size + '\nscp_040/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    while True:
        destination = root.parent / ('catalog_' + str(number).zfill(2) + '.txt')
        try:
            with destination.open('x', encoding='utf-8') as out:
                out.write(catalog[:index] + entry + catalog[index:] + '\nEP.25 자막 중심: 위에서 1140px / 24컷 / 2분 40초 / 썸네일 포함 / 최대 50MB\n')
            break
        except FileExistsError:
            number += 1
print('EP25 영상·썸네일·안내 저장하는 단계 :: ', final, size, flush=True)
