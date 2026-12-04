import html
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_017'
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
style = "body{margin:0;background:#0b1118;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1050px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:21px}a{color:#b9d5d9}p{color:#becdd2}.box{padding:22px;background:#15212b;border:1px solid #304653;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#29404b;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#15212b;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}small{color:#adc1c8}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.21 SCP-017 그림자 인간</title><style>' + style + '</style></head><body><main>'
guide = header + '<p>EP.21 · SCP-017 · SHADOW PERSON · KETER</p><h1>그림자 인간</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">남성 나레이션</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>7개 장면 · 20컷</h2><p>통신 감청실, 격리실, 로봇공학 연구소, 중앙 관제센터, 암흑의 폐기물 지대, 임시 거주 시설, 기밀 기록 보관소로 이어집니다. 장면별 컷 수는 2·3·3·3·3·3·3개입니다.</p><p>개별 생성 이미지를 기반으로 카메라 이동, 검은 연기의 흡수 전후 상태 전환, 화면 속 실시간 통신 표시, 수신기 표시등, 탐조등과 순차적으로 켜지는 손전등을 편집했습니다. 전체 화면 일렁임과 메쉬 왜곡은 사용하지 않았습니다.</p></div>'
guide += '<div class="box"><h2>제공 원문 나레이션</h2><p>7개 장면의 나레이션을 생략·반복·각색 없이 사용했습니다. 기존 한국어 남성 음성 ko-KR-HyunsuMultilingualNeural, +13%, -16Hz입니다. 등장인물 대화와 제작 지시문은 읽지 않습니다.</p><p>자연스러운 원문 낭독과 짧은 공백을 유지해 실제 길이는 ' + length + '입니다. 목표 2분 15초를 채우기 위한 음성 감속이나 무음 추가는 하지 않았습니다.</p><audio controls preload="none" src="narration_01.mp3"></audio></div>'
guide += '<div class="box"><h2>구조 신호</h2><p>저음 음악, 조명 전기음, 탐사구 비행 저음, 장비 조작음, 흡수 충격음과 무선 통신 잡음을 직접 합성했습니다. 나레이션 중 배경음은 낮아집니다. 마지막 암전에서는 음악과 환경음을 끄고 구조 신호음만 남겼습니다.</p><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>자막 중심은 위에서 1140px입니다. 제목과 자막은 상단 300px, 하단 700px, 좌측 100px, 우측 200px를 제외한 안전 영역 안에 배치했습니다. 최대 50MB를 지키며 파일 크기를 채우는 증량은 하지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">이미지 20장</a><a href="../source_script_01.txt">제공 원문</a><a href="../narration_script_01.txt">나레이션 대본</a><a href="../image_prompts_01.json">생성 프롬프트</a><a href="upload_text_01.txt">업로드 문구와 출처</a></div>'
guide += '<div class="box"><h2>원작 및 창작 사건</h2><p>원작: <a href="https://scp-wiki.wikidot.com/scp-017">SCP-017</a> — Sam Swicegood (CityToast), SCP Wiki. <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>.</p><p>개체의 외형, 그림자 반응과 격리 설비는 원작을 바탕으로 합니다. 암흑 내부 탐사, 14초 후 연결 복구, 31년 전 요원과 생존자 거주 시설은 주인님 제공 대본의 독립 창작 사건입니다.</p><small>인물·장비·현장 이미지는 내장 image_gen으로 생성했습니다. 영상은 생성 이미지의 상태 전환과 편집 효과로 구성했습니다.</small></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.21 | SCP-017 그림자 인간\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 / AAC 128kbps\n7개 장면 / 20컷 / 원문 남성 나레이션 +13% / 자막·효과음 포함\n음성 감속과 목표 길이를 채우는 무음 없음\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.21 · 이미지 20장</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.21 | SCP-017 그림자 인간
기획·내부 탐사 창작 사건·원문: 주인님 제공
제공 나레이션 원문을 생략·반복·각색 없이 사용했습니다.

원작: SCP-017 — Sam Swicegood (CityToast), SCP Wiki
https://scp-wiki.wikidot.com/scp-017
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

개체의 외형, 그림자 반응과 격리 설비는 원작에 근거합니다.
암흑 내부 탐사, 14초 후 영상 복구, 31년 전 요원과 생존자 거주 시설은 제공 대본의 독립 창작 사건입니다.
원작 사진은 사용하거나 복제하지 않았습니다.

이미지: Codex 내장 image_gen으로 생성한 개별 장면 20장과 흡수 전후 상태 이미지.
영상: 생성 이미지의 상태 전환, 국소 조명·연기·통신 표시와 카메라 이동을 스크립트로 편집.
나레이션: Microsoft Edge 한국어 남성 합성 음성 ko-KR-HyunsuMultilingualNeural, +13%, -16Hz.
음악·효과음: 직접 합성한 저음 화성, 조명 전기음, 장비 조작음, 탐사구 저음, 흡수 충격음, 통신 잡음과 구조 신호.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = '''EP.21 SCP-017 기밀다큐 | 그림자 인간 (Shadow Person)
격리 등급: Keter
그림자 너머에서 도착한 구조 신호

31년 전 사라진 재단 요원의 구조 신호가, 존재할 수 없는 장소에서 다시 수신됐습니다.
사라진 물체는 정말 소멸한 것일까요?

원작: SCP-017 — Sam Swicegood (CityToast), SCP Wiki
https://scp-wiki.wikidot.com/scp-017
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/

본 영상은 원작 SCP-017을 바탕으로 한 비공식 창작 각색물입니다.
내부 탐사, 14초 후 통신 복구, 31년 전 요원과 생존자 거주 시설은 독립 창작 사건입니다.
영상 속 인물·장비·현장 이미지는 AI로 생성했습니다.

#SCP #SCP재단 #SCP017 #그림자인간 #ShadowPerson #Keter #기밀다큐 #미스터리 #공포 #Shorts #Reels
'''
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [s['image'] for s in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.21 SCP-017' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.21 SCP-017 그림자 인간 — ' + length + ' / 7개 장면·20컷 / 원문 남성 해설 +13% / ' + size + '\nscp_017/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.21 자막 중심: 위에서 1140px / 20컷 / 최대 50MB\n', encoding='utf-8')
print('EP21 최종 영상과 안내 저장하는 단계 :: ', final, length, size, flush=True)
