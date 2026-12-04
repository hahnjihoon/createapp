import html
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_294'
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
size = str(encoding['file_MB']) + ' MB'
style = "body{margin:0;background:#0d1319;color:#edf0ec;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1080px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:21px}a{color:#e4c389}p{color:#c2ccd1}.box{padding:22px;background:#182128;border:1px solid #34434c;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#2d3a42;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#182128;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#e4c389}small{color:#aebdc5}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.16 SCP-294 커피 자판기</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.16 · SCP-294 · THE COFFEE MACHINE</p><h1>커피 자판기</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">남성 내레이션</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>6개 장면 · 18장</h2><p>장면마다 세 장의 사진을 사용하고 대본의 의미에 맞춰 전환했습니다. 휴게실, 액체 분석실, 야간 카페테리아, 비상 복도와 관제실, 물자가 바닥난 조리대, 새벽 구조 현장을 구분했습니다. 닥터 밀러와 경비원 두 명, 회색 자판기와 흰 종이컵의 외형을 참조 이미지로 통일했습니다.</p><p>처음 배출된 컵은 후반의 같은 음료를 알아차리는 순간 작은 비교 화면으로 다시 보여줍니다. 느린 카메라 이동과 미세한 먼지·창밖 눈발을 적용했으며 화면 전체의 일렁임과 변형은 넣지 않았습니다.</p><p>동일한 한국어 남성 음성을 일반 낭독보다 13% 빠르게 사용했습니다. 문장 사이의 공백을 줄이고 음성을 인위적으로 늘이지 않았습니다. 제작 지시문과 엔딩 표시는 낭독하지 않습니다.</p><audio controls preload="none" src="narration_01.mp3"></audio></div>'
guide += '<div class="box"><h2>자판기 작동음과 봉쇄 경보</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>직접 합성한 추출 모터, 키보드 입력, 형광등 험, 낮은 드론, 셔터, 경보와 심장박동을 대사 시점에 맞췄습니다. 배경음은 나레이션 구간에서 자동으로 낮아집니다.</p><p>자막 중심은 위에서 1140px입니다. 제목·자막·로고는 상단 300px, 하단 700px, 좌측 100px, 우측 200px를 제외한 안전 영역에 배치했습니다. 최대 50MB를 지키며 파일 크기를 채우기 위해 비트레이트를 올리지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">최종 이미지 18장</a><a href="../narration_script_01.txt">최종 내레이션 대본</a><a href="../source_script_01.txt">제공 원문</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>원작과 창작 재연</h2><p>장면 1~2는 공식 SCP-294의 기본 설정을 설명하는 재구성입니다. 제공 대본의 ‘실험용으로만 제한’ 문장 하나는 원작의 보안 등급 2 이상 접근·경비원 두 명 상시 감시 규정으로 보정했습니다. 수은과 거미독은 기능 설명을 위한 요청 예시입니다.</p><p>장면 3~6의 닥터 밀러, 마지막 음료, 봉쇄와 구조 사건은 주인님께서 제공하신 창작 대본의 재연입니다. 화면에도 창작 재연이라고 표시했습니다. 미래를 아는 능력을 공식 원작의 확정된 능력으로 설명하지 않습니다. 의료 물자는 이야기의 소품이며 실제 음용 방법을 설명하는 영상이 아닙니다.</p><small>이미지 18장은 내장 image_gen으로 생성한 사진 형태의 재연입니다. 실제 재단·실험·사고 기록 영상이 아닙니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-294">SCP-294 — Arcibi / SCP Wiki</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.16 | SCP-294 커피 자판기\n' + p['tagline'] + '\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n6개 장면 / 장면당 3장 / 최종 이미지 18장\n한국어 남성 내레이션 / 일반 낭독 대비 +13%\n장면 1~2 원작 설정 / 장면 3~6 제공 대본 기반 창작 재연\n화면 전체 일렁임 없음 / 처음의 컵과 현재 컵 비교\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.16 · 최종 이미지 18장</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.16 | SCP-294 커피 자판기
부제: 그 자판기는 그날 밤, 마지막으로 마실 음료를 먼저 알고 있었다
기획·창작 사건 대본: 주인님 제공

원작: SCP-294 — Arcibi / SCP Wiki
https://scp-wiki.wikidot.com/scp-294
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

장면 1~2는 공식 원작의 기본 설정을 설명하는 재구성입니다.
실험 전용이라는 문장만 원작의 보안 등급 2 이상 접근·경비원 2명 상시 감시 규정으로 보정했습니다.
거미독·수은 등은 요청 예시 재구성이며 공식 실험 기록이라 주장하지 않습니다.
장면 3~6의 닥터 밀러·마지막 음료 요청·봉쇄·같은 액체·구조는 제공 대본 기반의 창작 사건입니다.
미래를 아는 능력은 공식 원작의 확정된 능력으로 제시하지 않습니다.
의료 물자는 창작 장면의 소품이며 실제 음용 방법이나 안전성을 설명하지 않습니다.

이미지: Codex 내장 image_gen으로 개별 생성한 사진 형태의 재연 18장.
공통 외형 참조 이미지 1장과 안전 영역 구도 조정본은 제작 자료에 별도 보존했습니다.
AI 생성 이미지이며 실제 현장·실험·감시 기록이 아닙니다.
내레이션: Microsoft Edge 한국어 남성 합성 음성, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz.
배경음·효과음: 직접 합성한 자판기 작동음, 입력음, 형광등 험, 드론, 셔터, 경보, 심장박동.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = 'SCP-294 커피 자판기 | 마지막으로 마실 음료\n\n그 자판기는 그날 밤, 마지막으로 마실 음료를 먼저 알고 있었다.\n\n공식 SCP-294 기본 설정과 주인님 제공 창작 사건 대본을 바탕으로 제작한 기밀 다큐멘터리입니다.\n후반의 밀러 사건은 창작 재연이며 SCP-294의 미래 예지 능력을 공식 설정으로 주장하지 않습니다.\n등장 장면은 AI 생성 이미지로 제작했습니다.\n\n' + credits + '\n#SCP #SCP294 #커피자판기 #기밀다큐멘터리 #시설괴담 #쇼츠 #릴스\n'
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [shot['image'] for shot in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.16 SCP-294' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.16 SCP-294 커피 자판기 — ' + length + ' / 6개 장면·18장 / 남성 음성 +13% / ' + size + '\nscp_294/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.16 자막 중심: 위에서 1140px / 밀러 사건 창작 재연 / 18장 / 최대 50MB\n', encoding='utf-8')
print('EP16 최종 영상과 안내 저장하는 단계 :: ', final, length, size, flush=True)
