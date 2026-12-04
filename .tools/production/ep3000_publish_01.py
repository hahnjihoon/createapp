import html
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_3000'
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
style = "body{margin:0;background:#0b151d;color:#eef1ed;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1080px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:21px}a{color:#b9d5d9}p{color:#becdd2}.box{padding:22px;background:#15252e;border:1px solid #304b58;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#29434f;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#15252e;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#dbbf8e}small{color:#adc1c8}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.19 SCP-3000 아난타셰샤</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.19 · SCP-3000 · ANANTASHESHA</p><h1>아난타셰샤</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">남성 해설 음성</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>원문 그대로 · 남성 나레이션</h2><p>제공된 나레이션 여덟 문단을 빠짐없이 사용했습니다. 기존 시리즈와 동일한 낮은 한국어 남성 음색을 유지하고 일반 낭독보다 13% 빠르게 진행했습니다. 인물과 SCP-3000의 직접 대사는 사용하지 않았습니다.</p><p>빈자리, 일치하는 초상, 실종 기록과 기억의 해안을 관찰하는 시간을 같은 컷 안에 배치해 목표 2분 12초로 구성했습니다. 장면이나 대사를 추가하지 않았으며 음성을 늘이지 않았습니다. 마지막 나레이션이 완전히 끝난 뒤 심해 화면을 암전합니다.</p><audio controls preload="none" src="narration_01.mp3"></audio></div>'
guide += '<div class="box"><h2>7개 장면 · 15컷</h2><p>장면별 컷 수는 2·2·2·3·2·2·2개입니다. 폭풍 전조와 붉은 석양의 해상, 거대한 심해의 공허, 해양 연구시설, 새벽 갑판, 잠수함 식당·침실·기록 공간, 1971년 자료실과 어선, 기억 검사실과 격리 병동을 구분했습니다.</p><p>기억 속 해안은 따뜻한 자연광과 황금빛 모래로, 현실은 차가운 청록색과 남색으로 구성했습니다. 수중 부유물, 탐사 조명의 산란과 느린 카메라 이동을 활용했고 화면 전체 일렁임은 넣지 않았습니다.</p><p>SCP-3000은 같은 단일 머리와 어두운 눈, 거친 회색 피부로 표현했습니다. 머리와 몸통 일부만 보여주며 몸체의 끝과 전체 모습은 공개하지 않습니다. 추정 길이와 머리·몸통 지름은 편집 단계의 정보 표시로 제시합니다.</p></div>'
guide += '<div class="box"><h2>여섯 명과 일곱 번째 빈자리</h2><p>여섯 승무원의 외형과 남색 작업복을 고정했습니다. 갑판에서는 같은 작업복 위에 구명조끼를 착용합니다. 식당에는 승무원 여섯 명, 식사 용기 일곱 개와 빈 의자 하나가 있습니다. 일곱 번째 인물은 실제 잠수함이나 병동의 인물로 등장하지 않습니다.</p><p>기억 속 어부와 딸은 별도 참조로 통일했습니다. 같은 어부의 얼굴을 여섯 초상과 1971년 사진에서 대조하고, 반복되는 해안과 소녀의 그림으로 기억의 유입을 보여줍니다. 사진과 그림은 이 창작 사건을 위한 생성 소품입니다.</p></div>'
guide += '<div class="box"><h2>심해의 압력과 기억 속 파도</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>저주파 음악, 파도와 바람, 선체의 울림, 미세한 기계음과 소나 탐지음을 직접 합성했습니다. 기억 장면에는 따뜻한 배음과 잔잔한 해안의 소리를 더했습니다. 비명이나 개체의 발화는 없으며 해설 구간에는 배경음이 자동으로 낮아집니다.</p><p>자막 중심은 위에서 1140px입니다. 제목·자막·로고는 상단 300px, 하단 700px, 좌측 100px, 우측 200px를 제외한 안전 영역에 배치했습니다. 최대 50MB를 지키며 파일 크기를 채우기 위해 용량을 늘리지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">최종 이미지 15장</a><a href="../narration_script_01.txt">나레이션 대본</a><a href="../source_script_01.txt">제공 원문</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>원작과 창작 가설</h2><p>벵골만의 거대한 곰치형 개체, 추정 길이 600–900km와 머리 약 2.5m·몸통 일부 약 10m, 1971년 발견, Class VIII 인지재해, Thaumiel 분류와 Y-909 활용은 공식 원작을 바탕으로 설명했습니다.</p><p>여섯 조사팀의 일곱 번째 동료, 특정 어부와 딸의 기억, 구조 후 증상과 기억 축적 가설은 제공 대본에 따른 독립 창작 재연입니다. 기억 축적은 확정된 원작 설정으로 제시하지 않습니다.</p><small>이미지와 과거 사진·그림은 내장 image_gen으로 생성했습니다. 실제 현장·역사 자료·의료 기록이 아닙니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-3000">SCP-3000 — A Random Day, djkaktus, and Joreth / SCP Wiki</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.19 | SCP-3000 아난타셰샤\n' + p['tagline'] + '\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n7개 장면 / 15컷 / 기존 한국어 남성 나레이터 / +13%\n원문 나레이션 보존 / 등장인물·개체 대사 없음\n실제 승무원 6명 / 식사 7개 / 빈자리 1개\n기억 축적은 창작 사건의 미확정 가설\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.19 · 최종 이미지 15장</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.19 | SCP-3000 아난타셰샤
기획·독립 창작 사건 대본: 주인님 제공
제공된 나레이션 원문을 생략·반복·각색 없이 사용했습니다.

원작: SCP-3000 — A Random Day, djkaktus, and Joreth / SCP Wiki
https://scp-wiki.wikidot.com/scp-3000
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

벵골만의 곰치형 개체, 추정 길이와 머리·몸통 일부의 지름, 1971년 발견, Class VIII 인지재해와 Thaumiel 분류, 기억 변질과 Y-909의 활용은 원작에 근거합니다.
3000-19의 여섯 조사팀, 일곱 번째 동료의 기억, 특정 실종 어부와 딸, 구조 후 외부 기억 침입은 제공 대본 기반의 독립 창작 사건입니다.
기억 축적은 이번 에피소드의 가설이며 확정된 원작 설정으로 소개하지 않습니다.
과거 사진, 초상, 해안의 그림은 창작 소품입니다. 실제 실종자나 실제 역사·의료 기록이 아닙니다.

이미지: Codex 내장 image_gen으로 생성한 개별 사진 형태의 주 장면 15장.
인물·선박·개체 참조, 증거 소품과 구도 조정본은 별도 제작 자료로 보존했습니다.
원작에 수록된 사진은 사용하거나 복제하지 않았습니다.
나레이션: Microsoft Edge 한국어 남성 합성 음성, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz.
인물 대사와 SCP-3000의 발화 음성은 없습니다.
음악·효과음: 직접 합성한 저음 화성, 해상 바람과 파도, 잠수함 기계음과 선체 울림, 소나, 기억 속 해안.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
(root / 'exports/upload_text_01.txt').write_text('SCP-3000 아난타셰샤 | 심연에 남은 인생\n\n벵골만의 끝없는 심연 아래에는, 누군가의 잊힌 인생이 떠다니고 있을지 모릅니다.\n\n공식 SCP-3000의 기본 설정과 독립 창작 사건을 바탕으로 제작한 기밀 다큐멘터리입니다.\n일곱 번째 동료와 어부의 기억은 창작 재연이며 기억 축적 능력을 확정된 원작 설정으로 주장하지 않습니다.\nAI 생성 이미지와 남성 해설로 제작했습니다.\n\n' + credits + '\n#SCP #SCP3000 #아난타셰샤 #심해공포 #기억미스터리 #기밀다큐멘터리 #쇼츠 #릴스\n', encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [shot['image'] for shot in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.19 SCP-3000' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.19 SCP-3000 아난타셰샤 — ' + length + ' / 7개 장면·15컷 / 원문 남성 해설 +13% / ' + size + '\nscp_3000/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.19 자막 중심: 위에서 1140px / 기억 축적은 창작 가설 / 15컷 / 최대 50MB\n', encoding='utf-8')
print('EP19 최종 영상과 안내 저장하는 단계 :: ', final, length, size, flush=True)
