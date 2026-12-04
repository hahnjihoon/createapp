import html
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_023'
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
style = "body{margin:0;background:#101419;color:#eee9e2;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1050px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:21px}a{color:#f4b17d}p{color:#c4c6c8}.box{padding:22px;background:#1b2229;border:1px solid #414a53;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#49372d;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#1b2229;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}small{color:#acb5bd}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.23 SCP-023 검은 마견</title><style>' + style + '</style></head><body><main>'
guide = header + '<p>EP.23 · SCP-023 · BLACK SHUCK · EUCLID</p><h1>검은 마견</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">남성 나레이션</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>8개 장면 · 22컷</h2><p>재단 격리시설과 법의학 조사실에서 시작해 산악 교도소, 중앙 교차 복도, 수감동, 통제동과 상층 통로, 지하 수감구역, 중앙 감시실과 의무동, 사계절 운동장, 독방, 사건 1주년과 폐쇄된 교도소로 이어집니다.</p><p>어깨 높이 1.5m, 거친 검은 털, 붉은 주황색 눈 두 개, 돌출된 송곳니를 가진 늑대와 마스티프 계열의 거대한 검은 개를 기준으로 제작했습니다. 유혈·신체 훼손 없이 밀폐 용기의 검은 재와 사망 전후 상태로 사건을 보여줍니다.</p></div>'
guide += '<div class="box"><h2>자연스러운 나레이션</h2><p>제공 원문의 나레이션 22개를 생략·각색 없이 사용했습니다. 기존 한국어 남성 음성 ko-KR-HyunsuMultilingualNeural, 속도 +0%, 음높이 -16Hz입니다. 음성 가속과 강제 시간 맞춤을 적용하지 않았습니다.</p><p>주인님의 최신 지시인 최대 2분 50초를 우선 적용해 자연스러운 낭독 길이와 장면 전환에 따라 약 ' + length + '로 완성했습니다. 원문에 적힌 2분 15초 시간표는 고정하지 않았습니다. 등장인물의 대사·독백은 없습니다.</p><audio controls preload="none" src="narration_01.mp3"></audio></div>'
guide += '<div class="box"><h2>영상과 음향</h2><p>내장 image_gen으로 생성한 개별 장면 22장과 걷기·질주·벽 관통·도약과 착지·돌진·사계절·마지막 퇴장의 상태 키프레임을 스크립트로 편집했습니다. 키프레임 전환, 느린 카메라 이동, 감시 모니터·유리 반사상 합성, 국소 먼지·재·비 효과를 결합한 영상입니다.</p><p>감시 화면 여섯 개가 차례로 개체의 얼굴로 바뀌고, 비어 있는 의무동에서는 반사면 안에 얼굴이 나타납니다. 02:17 정전, 날짜 표시, 1년 뒤 동일 시각의 동시 사망을 연결했습니다. 마지막에는 개체가 오른쪽 통로로 사라지고 빈 복도 위에 경고를 표시합니다.</p><p>저음 음악, 폭우와 바람, 무거운 발구름·발톱, 비언어적 짐승 호흡, 착지 충격, 벽 소각음, 전자 간섭, 유리 공명, 초침, 철문·차량·물방울, 마지막 심장 박동을 직접 합성했습니다. 나레이션 중 배경음을 낮춥니다.</p><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>흰색 자막과 검은 외곽선, 자막 중심 1140px, 제목·자막·로고 안전 영역을 적용했습니다. 검은 여백, 전체 화면 일렁임, 메쉬 왜곡과 카메라 흔들림은 없습니다.</p><p>평균 영상 비트레이트 2250kbps, AAC 128kbps, VBR 2-Pass, 최대 50MB로 인코딩했습니다. 용량을 채우는 증량은 하지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">이미지 22장</a><a href="../source_script_01.txt">제공 원문</a><a href="../narration_script_01.txt">나레이션 대본</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>원작과 창작 사건</h2><p>원작: <a href="https://scp-wiki.wikidot.com/scp-023">SCP-023</a> — Pig_catapult, SCP Wiki. <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>.</p><p>검은 개의 외형과 크기, 시선 접촉 종료 후 1년 뒤 당사자 또는 직계 가족의 사망, 내부의 압축된 재, 교차로와 장애물 관통·소각은 원작에 근거합니다. 산악 교도소의 128명과 일부 관계자 집단 노출, 모든 감시 화면·반사체를 통한 동시 접촉과 1년 뒤 동시 사망은 주인님 제공 대본의 독립적인 비공식 창작 사건입니다.</p><small>원작 사진은 사용하거나 복제하지 않았습니다. 인물·개체·장비·현장 이미지는 AI로 생성했습니다.</small></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.23 | SCP-023 검은 마견\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n8개 장면 / 22컷 / 원문 남성 나레이션 +0% / 자막·효과음 포함\n최대 2분 50초 / 강제 축약·가속 없음 / 자연스러운 길이\n마지막 빈 교차 복도와 경고 문구·심장 박동\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + f"{shot['start']:.2f}–{shot['end']:.2f}" + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.23 · 이미지 22장</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.23 | SCP-023 검은 마견
기획·교도소 집단 노출 창작 사건·원문: 주인님 제공
제공 나레이션 원문 22개를 유지했습니다.
최신 지시: 최대 2분 50초, 자연스러운 낭독과 흐름 우선, 강제 축약·가속 없음.

원작: SCP-023 — Pig_catapult, SCP Wiki
https://scp-wiki.wikidot.com/scp-023
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

검은 개의 외형과 크기, 시선 접촉 종료 후 1년 뒤 당사자 또는 직계 가족의 사망, 내부의 압축된 재, 교차로와 장애물 관통·소각은 원작에 근거합니다.
산악 교도소의 128명과 일부 관계자 집단 노출, 모든 감시 화면·반사체를 통한 동시 접촉과 1년 뒤 동시 사망은 제공 대본의 독립 창작 사건입니다.
원작 사진은 사용하거나 복제하지 않았습니다.

이미지: Codex 내장 image_gen으로 생성한 개별 장면 22장과 상태 키프레임.
영상: 생성 키프레임의 시간순 전환, 카메라 이동, 모니터·반사상 합성, 국소 조명·먼지·재·비 효과를 스크립트로 편집.
나레이션: Microsoft Edge 한국어 남성 합성 음성 ko-KR-HyunsuMultilingualNeural, +0%, -16Hz. 별도 음성 가속 없음.
음악·효과음: 직접 합성한 저음 음악, 비·바람, 발구름·발톱·호흡, 착지, 벽 소각, 전자 간섭, 유리·금속, 초침·심장, 차량·철문·물방울.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
upload = '''EP23 SCP 기밀 다큐멘터리 | SCP-023 검은 마견 Black Shuck
격리 등급: Euclid
부제: 1년 뒤, 교도소는 비어 있었다

새벽 2시 13분, 외딴 교도소에 거대한 검은 개가 나타났습니다.
128명의 수감자와 관계자들이 같은 시선을 마주쳤습니다.
그리고 정확히 1년 뒤, 교도소는 비어 있었습니다.

원작: SCP-023 — Pig_catapult, SCP Wiki
https://scp-wiki.wikidot.com/scp-023
라이선스: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/

본 영상은 SCP-023을 바탕으로 한 비공식 창작 각색물입니다.
교도소 128명 집단 노출, 모든 화면·반사체의 동시 접촉, 1년 뒤 동시 사망 사건은 독립 창작입니다.
영상 속 인물·개체·장비·현장 이미지는 AI로 생성했습니다.

#SCP #SCP재단 #SCP023 #검은마견 #BlackShuck #Euclid #기밀다큐 #공포 #미스터리 #Shorts #Reels
'''
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [s['image'] for s in p['shots']], 'motion_atlases': [s['motion_atlas'] for s in p['shots'] if s.get('motion_atlas')], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.23 SCP-023' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.23 SCP-023 검은 마견 — ' + length + ' / 8개 장면·22컷 / 원문 남성 해설 +0%·자연스러운 길이 / ' + size + '\nscp_023/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.23 자막 중심: 위에서 1140px / 22컷 / ' + length + ' / 최대 2분 50초·50MB\n', encoding='utf-8')
print('EP23 최종 영상과 안내 저장하는 단계 :: ', final, length, size, flush=True)
