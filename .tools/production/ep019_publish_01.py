import html
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_019'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
encoding = p['encoding']['actual']
candidate = root / encoding['candidate']
final = root / p['deliverables']['final']
if not final.exists():
    shutil.copy2(candidate, final)
elif final.stat().st_size != candidate.stat().st_size:
    raise RuntimeError('기존 완성본 보존을 위한 새 버전 지정 필요')
seconds = round(p['duration_seconds'])
length = str(seconds // 60) + '분 ' + str(seconds % 60) + '초'
size = f"{encoding['file_bytes'] / 1000000:.2f} MB"
style = "body{margin:0;background:#11151a;color:#f1ede6;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1050px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:21px}a{color:#e3bd8e}p{color:#cac3b8}.box{padding:22px;background:#1b2229;border:1px solid #4a4843;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#493c30;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#1b2229;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}small{color:#b8b0a5}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.22 SCP-019 괴물 항아리</title><style>' + style + '</style></head><body><main>'
guide = header + '<p>EP.22 · SCP-019 · THE MONSTER POT · KETER</p><h1>괴물 항아리</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">남성 나레이션</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>7개 장면 · 20컷 · 원문 시간표</h2><p>저온 격리실에서 생물학 분석실과 소각 실험시설, 중앙 관제센터, 공간구조 분석실, 대피 통로, 비상 관제시설과 항아리 내부, 무인 관측실로 이어집니다. 컷별 나레이션과 재생 구간은 제공 대본을 유지했습니다.</p><p>높이 2.4m, 입구 지름 1.8m의 고대 그리스 항아리 외형을 기준으로 제작했습니다. 같은 항아리와 장비를 서로 다른 구도에서 보여주며 회색 인간형·동물형, 반투명 개체와 소각 저항성 개체를 구분했습니다.</p></div>'
guide += '<div class="box"><h2>나레이션과 음향</h2><p>원문 나레이션 20개를 생략·반복·각색 없이 사용했습니다. 기존 한국어 남성 음성 ko-KR-HyunsuMultilingualNeural, +13%, -16Hz입니다. 각 컷 안에 자연스럽게 배치했고 추가 음성 감속은 없습니다. 등장인물의 대사·대화·독백은 사용하지 않았습니다.</p><audio controls preload="none" src="narration_01.mp3"></audio><p>저음 음악, 냉각·전기음, 발톱 마찰음, 거친 숨소리, 화염음, 도자기 조각음, 경보와 공간 수축음, 무선 통신 잡음을 직접 합성했습니다. 나레이션 중 배경음이 낮아지고 마지막 조각이 맞물린 뒤 마지막 1초에는 모든 음향을 중단합니다.</p><audio controls preload="none" src="audio_mix_01.mp3"></audio></div>'
guide += '<div class="box"><h2>영상 구성</h2><p>내장 image_gen으로 생성한 개별 장면 20장에 출현 전후, 재질 변화, 공간 수축의 중간·완료 상태와 마지막 문양·조각 배치 화면을 결합했습니다. 생성 이미지의 상태 전환, 느린 카메라 이동, 열화상 전환, 관제 모니터 합성과 국소 조명·입자 효과를 스크립트로 편집한 영상입니다.</p><p>자막은 흰색 글씨·검은 외곽선, 중심은 위에서 1140px입니다. 제목·자막·로고를 상단 300px, 하단 700px, 좌측 100px, 우측 200px를 제외한 영역에 배치했습니다. 전체 화면 일렁임·메쉬 왜곡·카메라 흔들림은 사용하지 않았습니다.</p><p>요청한 평균 영상 비트레이트 2250kbps와 AAC 128kbps를 적용한 VBR 2-Pass 인코딩입니다. 최대 50MB를 지키며 용량을 채우는 증량은 하지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">이미지 20장</a><a href="../source_script_01.txt">제공 원문</a><a href="../narration_script_01.txt">나레이션 대본</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>원작과 창작 사건</h2><p>원작: <a href="https://scp-wiki.wikidot.com/scp-019">SCP-019</a> — Sophia Light, SCP Wiki. <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>.</p><p>항아리의 규격·외형, 저온 격리, 생명체 생성, 반투명 개체와 소각 저항성은 원작에 근거합니다. 도자기 조각 수집, 공간 문양, 격리실 재질 변화와 수축, 내부 격리실과 관측실 문양은 주인님 제공 대본의 독립적인 비공식 창작 사건입니다.</p><small>원작 사진은 사용하거나 복제하지 않았습니다. 인물·개체·장비·현장 이미지는 AI로 생성했습니다.</small></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.22 | SCP-019 괴물 항아리\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n7개 장면 / 20컷 / 원문 남성 나레이션 +13% / 자막·효과음 포함\n원문 컷별 시간표 유지 / 마지막 1초 암전·음향 중단\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + str(shot['start']) + '–' + str(shot['end']) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.22 · 이미지 20장</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.22 | SCP-019 괴물 항아리
기획·격리시설 공간 변환 창작 사건·원문: 주인님 제공
제공 나레이션 원문과 컷별 시간표를 유지했습니다.

원작: SCP-019 — Sophia Light, SCP Wiki
https://scp-wiki.wikidot.com/scp-019
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

항아리의 규격·외형, 저온 격리, 생명체 생성, 반투명 개체와 소각 저항성은 원작에 근거합니다.
도자기 조각 수집, 공간 문양, 격리실 재질 변화와 수축, 내부 격리실과 관측실 문양은 제공 대본의 독립 창작 사건입니다.
원작 사진은 사용하거나 복제하지 않았습니다.

이미지: Codex 내장 image_gen으로 생성한 개별 장면 20장과 상태 이미지.
영상: 생성 이미지의 상태 전환, 카메라 이동, 열화상·모니터 합성, 국소 조명·입자 효과를 스크립트로 편집.
나레이션: Microsoft Edge 한국어 남성 합성 음성 ko-KR-HyunsuMultilingualNeural, +13%, -16Hz.
음악·효과음: 직접 합성한 저음 화성, 냉각·전기음, 발톱 마찰, 거친 숨소리, 화염, 도자기, 경보, 공간 수축과 통신 잡음.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = '''EP22 SCP 기밀 다큐멘터리 | SCP-019 괴물 항아리 The Monster Pot
격리 등급: Keter

이 고대의 항아리는 끊임없이 살아 있는 괴물을 만들어 냅니다.
재단은 항아리를 격리하고 있다고 생각했습니다.
그러나 항아리는 자신을 가두는 공간을 하나씩 삼키고 있었습니다.

원작: SCP-019 — Sophia Light, SCP Wiki
https://scp-wiki.wikidot.com/scp-019
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/

본 영상은 SCP-019를 바탕으로 한 비공식 창작 각색물입니다.
도자기 문양과 격리시설의 공간 변환·수축 사건은 독립 창작입니다.
영상 속 인물·개체·장비·현장 이미지는 AI로 생성했습니다.

#SCP #SCP재단 #SCP019 #괴물항아리 #TheMonsterPot #Keter #기밀다큐 #공포 #미스터리 #Shorts #Reels
'''
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [s['image'] for s in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.22 SCP-019' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.22 SCP-019 괴물 항아리 — ' + length + ' / 7개 장면·20컷 / 원문 시간표·남성 해설 +13% / ' + size + '\nscp_019/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.22 자막 중심: 위에서 1140px / 20컷 / 2분 15초 / 최대 50MB\n', encoding='utf-8')
print('EP22 최종 영상과 안내 저장하는 단계 :: ', final, length, size, flush=True)
