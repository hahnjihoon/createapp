import html
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_682'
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
style = "body{margin:0;background:#0e1418;color:#edf0e8;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1080px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:21px}a{color:#d6c593}p{color:#c3cdd0}.box{padding:22px;background:#192329;border:1px solid #394a4d;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#304047;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#192329;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#d6c593}small{color:#afbdc0}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.18 SCP-682 죽이기 힘든 파충류</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.18 · SCP-682 · HARD-TO-DESTROY REPTILE</p><h1>죽이기 힘든 파충류</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">남성 해설 음성</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>대사 없이 설명으로 이어지는 다큐멘터리</h2><p>등장인물의 대사와 SCP-682의 직접 발화를 모두 해설로 각색했습니다. 연구팀의 가설, 실패 위험, 경보 보고와 후퇴 명령, 개체의 짧은 발화가 뜻하는 바를 기존 시리즈의 한 남성 나레이터가 설명합니다. 인물은 말하지 않고 관측하고 반응합니다.</p><p>동일한 한국어 남성 음색을 유지하고 일반 낭독보다 13% 빠르게 진행했습니다. 제작 지시문·장면 번호·시간 정보는 읽지 않았습니다. 음성을 늘이거나 대사를 반복하지 않았고 마지막 내레이션이 끝난 뒤 영상을 종료합니다.</p><audio controls preload="none" src="narration_01.mp3"></audio></div>'
guide += '<div class="box"><h2>8개 장면 · 19컷</h2><p>장면별 컷 수는 2·2·2·3·3·2·3·2개입니다. 산성 격리조, 조직 확대 영상과 환경 분석실, 회의실과 비어 있는 실험실, 격리 게이트와 감시 부스, 감각 기관과 관제 화면, 손상된 벽과 관측실, 음성 기록실과 사고 후 격리조를 구분했습니다.</p><p>개체의 쐐기형 머리, 호박색 눈과 왼쪽 눈 아래의 재생 흉터, 회흑색 비늘과 굵은 사지·꼬리를 공통 참조로 유지했습니다. 재생 컷은 같은 구도의 회복 전후 상태를 한 컷 안에서 연결합니다. 인물 얼굴과 복장도 고정했습니다.</p><p>모든 수치·분석 곡선·시간·경보는 편집 단계에서 삽입한 연출용 데이터입니다. 초기 30초는 축약 재연으로 표시했습니다. 화면 전체의 일렁임이나 신체를 흔드는 변형은 적용하지 않았습니다.</p></div>'
guide += '<div class="box"><h2>정적에서 격리 경보로</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>저음 화성, 미세한 격리조 환경음, 게이트와 금속 긁힘, 경보와 심장박동을 직접 합성했습니다. 실험 초반에는 배경음을 낮추고 감각 기관의 형성 이후 압박감을 높였습니다. 배경음은 해설이 나올 때 자동으로 낮아집니다. 인물 대사나 괴물의 발화 음성은 포함하지 않았습니다.</p><p>자막 중심은 위에서 1140px입니다. 제목·자막·로고는 상단 300px, 하단 700px, 좌측 100px, 우측 200px를 제외한 안전 영역 안에 배치했습니다. 50MB는 최대 용량으로 적용했고 크기를 채우기 위해 비트레이트를 올리지 않았습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">최종 이미지 19장</a><a href="../narration_script_01.txt">각색한 해설 대본</a><a href="../source_script_01.txt">제공 원문</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>원작과 독립 창작 사건</h2><p>재생 능력과 높은 지능, 급격한 형태 변화와 생명에 대한 적대성, 산성 격리와 Keter 등급은 공식 SCP-682에 근거합니다.</p><p>ZERO-LIFE SIMULATION, 새로운 감각 기관으로 벽 너머의 연구원을 추적하는 사건과 발화의 의미는 제공 대본 기반의 독립 창작 재연입니다. 존재 자체를 추적한다는 해석을 공식 원작의 확정 능력으로 제시하지 않습니다.</p><small>내장 image_gen으로 생성한 사진 형태의 재연입니다. 실제 사건·실험·감시 기록이나 측정 자료가 아닙니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-682">SCP-682 — Dr Gears and Epic Phail Spy / SCP Wiki</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.18 | SCP-682 죽이기 힘든 파충류\n' + p['tagline'] + '\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n8개 장면 / 19컷 / 기존 한국어 남성 나레이터 / +13%\n등장인물과 SCP-682의 대사 연기 없음 / 모두 설명형 해설\n제공 원문 기반 독립 창작 사건 / 전체 화면 일렁임 없음\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.18 · 최종 이미지 19장</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.18 | SCP-682 죽이기 힘든 파충류
기획·독립 창작 사건 원문: 주인님 제공
후속 요청에 따라 모든 등장인물 대사와 SCP-682의 직접 발화를 설명형 내레이션으로 각색했습니다.

원작: SCP-682 — Dr Gears and Epic Phail Spy / SCP Wiki
https://scp-wiki.wikidot.com/scp-682
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

강한 재생·회복, 높은 지능, 급격한 신체 변화, 생명에 대한 적대성, 산성 격리와 Keter 등급은 원작에 근거합니다.
ZERO-LIFE SIMULATION과 새 감각 기관으로 관측실 연구원을 추적하는 사건은 제공 원문 기반의 독립 창작 재연입니다.
존재 자체를 감지한다는 해석은 공식 원작의 확정된 능력으로 제시하지 않습니다.
초기 30초는 축약 재연이며 계기 값·그래프·감시 화면은 합성한 연출용 자료입니다.

이미지: Codex 내장 image_gen으로 생성한 개별 사진 형태의 재연 19장.
외형 참조와 같은 구도의 재생 완료 상태는 별도 제작 자료로 보존했습니다.
원작에 수록된 개체 사진은 사용하거나 복제하지 않았습니다.
AI 생성 이미지이며 실제 현장·실험·감시 기록이 아닙니다.
내레이션: Microsoft Edge 한국어 남성 합성 음성, ko-KR-HyunsuMultilingualNeural, +13%, -16Hz.
인물 대사와 괴물 발화 음성은 사용하지 않았습니다.
음악·효과음: 직접 합성한 저음 화성, 격리조 환경음, 게이트, 금속 긁힘, 경보, 심장박동.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
(root / 'exports/upload_text_01.txt').write_text('SCP-682 죽이기 힘든 파충류 | 생명이 없는 공간\n\n생명이 사라진 공간에서도, 그것은 당신을 찾는다.\n\nSCP-682의 원작 개체 설정과 제공된 독립 창작 사건을 바탕으로 제작한 기밀 다큐멘터리입니다.\nZERO-LIFE 실험과 관측실 추적 사건은 창작 재연입니다.\nAI 생성 이미지와 남성 해설로 제작했습니다.\n\n' + credits + '\n#SCP #SCP682 #죽이기힘든파충류 #기밀다큐멘터리 #재난스릴러 #쇼츠 #릴스\n', encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [shot['image'] for shot in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.18 SCP-682' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.18 SCP-682 죽이기 힘든 파충류 — ' + length + ' / 8개 장면·19컷 / 대사 없는 남성 해설 +13% / ' + size + '\nscp_682/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.18 자막 중심: 위에서 1140px / 독립 창작 사건 / 대사 연기 없음 / 19컷 / 최대 50MB\n', encoding='utf-8')
print('EP18 최종 영상과 안내 저장하는 단계 :: ', final, length, size, flush=True)
