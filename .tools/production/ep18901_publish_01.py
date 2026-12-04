import html
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_18901'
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
size = f"{encoding['file_bytes'] / 1000000:.2f} MB"
style = "body{margin:0;background:#0b1118;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1080px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:21px}a{color:#b9d5d9}p{color:#becdd2}.box{padding:22px;background:#15212b;border:1px solid #304653;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#29404b;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#15212b;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#d9b68b}small{color:#adc1c8}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.20 SCP-18901 편도 운송수단</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.20 · SCP-18901 · ONE-WAY TRANSPORT</p><h1>편도 운송수단</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">남성 해설 음성</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>주인님이 창작한 SCP-18901</h2><p>익숙한 운송수단은 먹잇감을 유인하는 생물학적 포식기관입니다. 탑승자의 판단을 억제하고 차원 터널을 통해 거대한 소화기관으로 운반합니다. 본체의 외형과 위치는 확인되지 않은 상태로 남깁니다.</p><p>개체 설정, 사건, 등장인물 및 스토리는 주인님의 자체 창작입니다. 공식 SCP 위키에 등록된 개체가 아닌 독자적인 비공식 창작 에피소드임을 영상과 업로드 문구에 표시했습니다.</p></div>'
guide += '<div class="box"><h2>원문 해설 · 인물 대사 없음</h2><p>첨부 대본의 나레이션 6개 장면을 생략·반복·각색 없이 사용했습니다. 기존 시리즈의 낮고 중후한 한국어 남성 음색으로 13% 빠르게 전달합니다. 등장인물 대화, 비명, 개체의 목소리, 제작 지시문은 읽지 않습니다.</p><audio controls preload="none" src="narration_01.mp3"></audio></div>'
guide += '<div class="box"><h2>6개 장면 · 20컷</h2><p>장면별 컷 수는 3·3·3·3·4·4개입니다. 지하주차장, 자택 차고, 증거 분석실, 유럽 비행장, 통제 실험장, 차원 터널, 생체 공동, 끈끈이주걱 매크로, 두 격리 실험실, 글로벌 관제실과 교외 주택가를 구분했습니다.</p><p>실종자의 짙은 청색 차량과 실제 차량은 같은 외형·흠집·번호판으로 대조합니다. 은회색 실험 차량과 신체 카메라를 착용한 실험 대상자는 탑승 이후 공동 장면까지 연속성을 유지합니다. 관제실에는 별도의 연구 직원이 등장합니다.</p><p>실사 형태의 생성 이미지에 느린 카메라 이동과 환경 효과를 결합한 편집입니다. 소실은 같은 고정 시점의 전후 화면을 순간 전환하며 외부 섬광이나 차원문을 넣지 않았습니다. 차량 해체와 점액질 침강은 같은 컷 안의 상태 이미지 전환으로 표현했습니다. 화면 전체 일렁임이나 메쉬 왜곡은 사용하지 않았습니다.</p><p>전체 형상을 보여주지 않는 거대한 공간과 점액질의 점성으로 공포를 구성하고 직접적인 신체 훼손과 출혈은 표현하지 않았습니다.</p></div>'
guide += '<div class="box"><h2>차량의 적막에서 생체 박동까지</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>낮은 음악과 형광등 전기음, 발걸음, 차량 잠금 해제음, 엔진과 타이어 저음, 생체 박동, 점성 액체와 신호 단절음을 직접 합성했습니다. 해설 구간에는 배경음이 낮아집니다. 마지막 주택가에서는 배경음을 줄이고 암전과 함께 종료합니다.</p><p>자막 중심은 위에서 1140px입니다. 제목·자막·로고는 상단 300px, 하단 700px, 좌측 100px, 우측 200px를 제외한 안전 영역에 배치했습니다. 최대 50MB를 지키며 용량을 채우기 위한 증량은 하지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">최종 이미지 20장</a><a href="../narration_script_01.txt">나레이션 대본</a><a href="../source_script_01.txt">제공 원문</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">제공 업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>창작 및 출처</h2><p>본 영상은 SCP 세계관을 기반으로 제작한 독자적인 비공식 창작 에피소드입니다. SCP-18901의 개체 설정, 사건, 등장인물 및 스토리는 자체 창작이며 공식 SCP 위키에 등록된 개체가 아닙니다.</p><p>세계관: <a href="https://scp-wiki.wikidot.com/">SCP Foundation</a> · 자체 창작 콘텐츠 · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p><small>인물·차량·현장과 사건 자료 이미지는 내장 image_gen으로 생성했습니다. 실제 실종 사건이나 실제 실험 기록이 아닙니다.</small></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.20 | SCP-18901 편도 운송수단\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n6개 장면 / 20컷 / 기존 한국어 남성 나레이터 / +13%\n원문 나레이션 보존 / 등장인물·개체 대사 없음\n독자적인 비공식 창작 에피소드 / 공식 등록 개체 아님\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.20 · 최종 이미지 20장</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.20 | SCP-18901 편도 운송수단
기획·개체 설정·사건·등장인물·스토리·원문: 주인님 자체 창작
제공된 나레이션 원문을 생략·반복·각색 없이 사용했습니다.

본 영상은 SCP 세계관을 기반으로 제작한 독자적인 비공식 창작 에피소드입니다.
SCP-18901의 개체 설정, 사건, 등장인물 및 스토리는 자체 창작이며 공식 SCP 위키에 등록된 개체가 아닙니다.
세계관 출처: SCP Foundation
https://scp-wiki.wikidot.com/
저작자: 자체 창작 콘텐츠
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

이미지: Codex 내장 image_gen으로 생성한 주 장면 20장.
인물·운송수단 참조와 소실·변형 전후 상태 이미지는 별도 제작 자료로 보존했습니다.
주인님이 제공한 이미지의 분위기와 소재를 연출 참조로 사용했습니다.
이미지의 카메라 이동, 상태 전환과 환경 효과를 편집해 구성했습니다.
실제 실종 사건·피해자·실험·의료 기록이 아닙니다.
나레이션: Microsoft Edge 한국어 남성 합성 음성, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz.
등장인물 대사, 개체 발화, 비명은 사용하지 않았습니다.
음악·효과음: 직접 합성한 저음 화성, 전기음, 발걸음, 잠금 해제음, 차량 저음, 생체 박동과 점성 액체, 신호 단절음.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = '''SCP 기밀 다큐멘터리 | SCP-18901 — 편도 운송수단
객체 등급: Keter
격리 상태: 격리 불가능
당신이 매일 타는 자동차.
익숙한 번호판, 운전대의 감촉, 차량 내부의 냄새까지 모든 것이 동일하다면 그것이 자신의 차량이 아니라는 사실을 알아차릴 수 있을까요?
SCP-18901은 인간의 기억을 읽어 익숙한 운송수단으로 위장하는 초차원 포식 생명체입니다.
탑승하는 순간 인간의 사고 능력을 억제하고, 현실과 단절된 터널을 통해 자신의 소화기관으로 운반합니다.
재단은 현재 세계 각지에서 발견되는 해당 개체의 포식기관을 추적하고 있습니다.
그러나 본체의 위치는 여전히 밝혀지지 않았습니다.
━━━━━━━━━━━━━━━━━━━━
본 영상은 SCP 세계관을 기반으로 제작한 독자적인 비공식 창작 에피소드입니다.
SCP-18901의 개체 설정, 사건, 등장인물 및 스토리는 자체 창작이며 공식 SCP 위키에 등록된 개체가 아닙니다.
세계관 출처: SCP Foundation
https://scp-wiki.wikidot.com/
저작자: 자체 창작 콘텐츠
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
#SCP #SCP재단 #SCP18901 #편도운송수단 #Keter #SCP창작 #기밀다큐멘터리 #코즈믹호러 #미스터리 #공포 #괴담 #초차원생명체 #Shorts #Reels
'''
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [s['image'] for s in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.20 SCP-18901' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.20 SCP-18901 편도 운송수단 — ' + length + ' / 6개 장면·20컷 / 원문 남성 해설 +13% / 자체 비공식 창작 / ' + size + '\nscp_18901/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.20 자막 중심: 위에서 1140px / 주인님 자체 창작 / 20컷 / 최대 50MB\n', encoding='utf-8')
print('EP20 최종 영상과 안내 저장하는 단계 :: ', final, length, size, flush=True)
