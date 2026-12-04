import html
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_343'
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
style = "body{margin:0;background:#111713;color:#eff1e9;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1080px;margin:auto;padding:30px 24px}h1{font-size:30px}h2{font-size:21px}a{color:#e5cea0}p{color:#c7d0c7}.box{padding:22px;background:#1b241e;border:1px solid #39473b;border-radius:12px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#304035;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;margin:auto;background:black}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#1b241e;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#e5cea0}small{color:#b2c0b4}"
header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EP.17 SCP-343 신</title><style>' + style + '</style></head><body><main>'
guide = header + '<p class="tag">EP.17 · SCP-343 · GOD</p><h1>신 (God)</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 1080 × 1920 · 30 FPS · ' + size + ' · H.264 VBR 2-Pass / AAC 128kbps</p>'
guide += '<div class="box"><video controls preload="metadata" src="' + final.name + '"></video></div><div class="links"><a href="' + final.name + '">최종 영상 MP4</a><a href="narration_01.mp3">내레이션·대사 음성</a><a href="audio_mix_01.mp3">음향 포함 음성</a><a href="subtitles_01.srt">한국어 자막 SRT</a></div>'
guide += '<div class="box"><h2>7개 장면 · 16컷</h2><p>프라하 거리와 제17기지의 따뜻한 방, 연구실과 접견실, 정지한 식당·도심·바다, 중앙 통제실과 전망대, 공원과 지구, 옥상, 밤의 기록 분석실을 구분했습니다. 장면별 컷 수는 2·2·3·2·2·2·3개입니다.</p><p>SCP-343과 연구원의 얼굴·복장·시계는 공통 참조 이미지로 통일했습니다. 노인의 모습은 연구원의 관점에서 보이는 한 가지 외형이며, 날개나 후광은 사용하지 않았습니다. 프라하에서는 거리의 인물이 사라진 후 카메라가 지붕으로 이동합니다. 세계 재개 장면에는 별도 생성한 새와 차량을 합성해 움직였습니다.</p><p>화면 전체의 일렁임과 신체 변형을 적용하지 않았습니다. 정지 구간에는 환경의 움직임을 넣지 않고 카메라만 천천히 움직입니다. 모든 문자·시계·자료 표시는 편집 단계에서 넣었습니다.</p></div>'
guide += '<div class="box"><h2>실제 영상에서도 60초</h2><p>정지 시작은 ' + format(p['experiment']['freeze_start'], '.3f') + '초, 세계 재개는 ' + format(p['experiment']['resume'], '.3f') + '초입니다. 두 시점의 간격은 정확히 60초, 30 FPS 기준 1,800프레임입니다. 통제실과 옥상에서 연구원의 시계가 이 경과에 따라 진행하며 외부 시계는 고정됩니다.</p><p>같은 컷 안에서 파도·도시·지구를 관찰하고 시계의 경과를 확인하는 시간을 사용했습니다. 대본에 없는 장면과 대사는 추가하지 않았고 음성을 늘이지 않았습니다.</p><p>내레이션은 낮고 침착한 한국어 남성 음성입니다. 연구원과 SCP-343의 대사는 각각 다른 낭독 속도와 음역으로 구분했습니다. 제작 지시문과 엔딩 문구는 읽지 않습니다.</p><audio controls preload="none" src="narration_01.mp3"></audio></div>'
guide += '<div class="box"><h2>정적과 소음의 대비</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>넓은 배음의 신비로운 저음 음악과 희미한 종소리, 벽난로, 도시 소음을 직접 합성했습니다. 세계가 정지하면 음악과 환경음을 최소화하고, 60초가 끝나는 순간 새소리와 차량 소음을 돌려놓았습니다. 배경음은 대사가 나올 때 자동으로 낮아집니다.</p><p>자막 중심은 위에서 1140px입니다. 제목·자막·로고는 상단 300px, 하단 700px, 좌측 100px, 우측 200px를 제외한 안전 영역 안에 배치했습니다. 50MB 미만인 출력의 용량을 늘리지 않습니다.</p></div>'
guide += '<div class="links"><a href="../images/gallery_01.html">최종 이미지 16장</a><a href="../narration_script_01.txt">최종 음성 대본</a><a href="../source_script_01.txt">제공 대본 정리</a><a href="../image_prompts_01.json">내장 imagegen 프롬프트</a><a href="upload_text_01.txt">업로드 문구·출처</a></div>'
guide += '<div class="box"><h2>원작과 독립 창작 사건</h2><p>프라하의 발견 기록, 제17기지의 자발적 체류, 영국풍 가구와 벽난로, 관측자마다 달라 보이는 노인의 외형과 Safe 등급은 공식 원작을 바탕으로 재구성했습니다.</p><p>연구원의 질문과 60초 실험, 정지한 세계, 정상으로 남은 관측 기록과 마지막 답변은 주인님께서 제공하신 독립 창작 에피소드입니다. 시간 정지 능력이나 신이라는 정체를 공식 원작의 확정된 사실로 주장하지 않습니다. 지구 영상은 현상을 설명하는 상징적 연출입니다.</p><small>내장 image_gen으로 생성한 사진 형태의 재연이며 실제 사건·실험·감시 기록이 아닙니다.</small><p><a href="https://scp-wiki.wikidot.com/scp-343">SCP-343 — Unknown Author / SCP Wiki</a> · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></p></div></main></body></html>'
(root / 'exports/00_LATEST.html').write_text(guide, encoding='utf-8')
(root / 'exports/00_LATEST.txt').write_text('SCP 기밀 다큐멘터리 EP.17 | SCP-343 신 (God)\n' + p['tagline'] + '\n\n최종 영상: ' + final.name + '\n길이: ' + length + '\n용량: ' + size + '\n1080×1920 / 9:16 / 30 FPS / H.264 VBR 2-Pass / AAC 128kbps\n7개 장면 / 16컷 / 한국어 남성 내레이션과 인물 대사\n실제 정지 구간 60초·1,800프레임 / 화면 전체 일렁임 없음\n제공 대본 기반 독립 창작 에피소드\n\n전체 안내: 00_LATEST.html\n', encoding='utf-8')
cards = []
for shot in p['shots']:
    filename = Path(shot['image']).name
    cards.append('<figure><a href="' + filename + '"><img loading="lazy" src="' + filename + '"></a><figcaption>' + str(shot['id']).zfill(2) + ' · SCENE ' + str(shot['scene']) + '<br>' + html.escape(shot['label']) + '<br>' + str(round(shot['start'], 2)) + '–' + str(round(shot['end'], 2)) + '초</figcaption></figure>')
(root / 'images/gallery_01.html').write_text(header + '<h1>EP.17 · 최종 이미지 16장</h1><p><a href="../exports/00_LATEST.html">영상 안내로 돌아가기</a></p><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
credits = '''SCP 기밀 다큐멘터리 EP.17 | SCP-343 신 (God)
부제: 신이 세상에서 손을 놓은 60초
기획·독립 창작 사건 대본: 주인님 제공

원작: SCP-343 — Unknown Author / SCP Wiki
https://scp-wiki.wikidot.com/scp-343
원작 및 원작 기반 각색물: CC BY-SA 3.0
https://creativecommons.org/licenses/by-sa/3.0/
SCP 재단 로고: SCP Foundation / Aelanna·far2, CC BY-SA 3.0

프라하 발견·제17기지의 자발적 체류·영국풍 방·관측자별 외형·Safe 등급은 원작에 근거합니다.
이번 영상은 연구원 관점의 한 가지 외형으로 노인의 모습을 통일했습니다.
질문과 60초 정지 실험, 연구원만 움직이는 세계, 관측 기록과 모호한 답변은 제공 대본의 독립 창작 사건입니다.
시간 정지 능력이나 신이라는 정체를 공식 원작의 확정 설정으로 제시하지 않습니다.
우주 장면은 현상 설명을 위한 상징적 연출입니다.

이미지: Codex 내장 image_gen으로 생성한 개별 사진 형태의 재연 16장.
인물 외형 참조, 소멸 인물·차량·새의 투명 레이어와 구도 조정본은 제작 자료에 별도 보존했습니다.
AI 생성 이미지이며 실제 현장·실험·감시 자료가 아닙니다.
내레이션: Microsoft Edge 한국어 남성 합성 음성, ko-KR-HyunsuMultilingualNeural, +10%, -16Hz.
연구원 대사: ko-KR-InJoonNeural, +8%, -6Hz.
SCP-343 대사: ko-KR-HyunsuMultilingualNeural, +2%, -24Hz.
음악·효과음: 직접 합성한 저음 화성, 배음 패드, 종소리, 도시, 새, 벽난로, 낮은 심장박동.
정지부터 재개까지 실제 영상 경과 60초·1,800프레임입니다.
음성을 인위적으로 늘이거나 대본 밖의 장면을 추가하지 않았습니다.
'''
(root / 'credits_01.txt').write_text(credits, encoding='utf-8')
(root / 'exports/upload_text_01.txt').write_text('SCP-343 신 | 신이 세상에서 손을 놓은 60초\n\n당신의 개입 없이도 세상이 움직일 수 있습니까?\n\nSCP-343의 원작 세계관을 바탕으로 제작한 독립 창작 에피소드입니다.\n60초 정지 사건과 대사는 창작이며, 실제 사건이나 원작의 확정된 능력 기록이 아닙니다.\n영상은 AI 생성 이미지로 제작했습니다.\n\n' + credits + '\n#SCP #SCP343 #신 #기밀다큐멘터리 #초자연적미스터리 #쇼츠 #릴스\n', encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [shot['image'] for shot in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
latest = sorted(root.parent.glob('catalog_*.txt'))[-1]
catalog = latest.read_text(encoding='utf-8')
if 'EP.17 SCP-343' not in catalog:
    index = catalog.index('각 에피소드 exports/00_LATEST.html')
    entry = 'EP.17 SCP-343 신 — ' + length + ' / 7개 장면·16컷 / 남성 음성과 대사 / 실제 정지 60초 / ' + size + '\nscp_343/exports/' + final.name + '\n\n'
    number = int(latest.stem.split('_')[-1]) + 1
    (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(catalog[:index] + entry + catalog[index:] + '\nEP.17 자막 중심: 위에서 1140px / 독립 창작 사건 / 16컷 / 최대 50MB\n', encoding='utf-8')
print('EP17 최종 영상과 안내 저장하는 단계 :: ', final, length, size, flush=True)
