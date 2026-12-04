import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_095'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/ac6cd22c-1475-4fab-a716-208bc2b3bacb/Pasted text.txt').read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(original, encoding='utf-8')
blocks = re.findall(r'\n나레이션\s*\n(.*?)\n효과음', original, re.S)
if len(blocks) != 6:
    raise RuntimeError('나레이션 장면 수 확인 필요: ' + str(len(blocks)))
titles = ['미래를 기록한 만화책', '이미 기록되어 있었던 역사', '새로운 미래의 발견', '미래를 바꾸려는 재단', '재단이 완성한 예언', '이미 인쇄된 다음 이야기']
bounds = [5, 26, 49, 72, 97, 120, 146]
scenes = [{'id': i + 1, 'title': titles[i], 'start': bounds[i], 'end': bounds[i + 1], 'lines': [line.strip() for line in block.splitlines() if line.strip()]} for i, block in enumerate(blocks)]
definitions = [(0, 'thumbnail', '별도 제작 썸네일'), (0, 'printing_open', '1930년대 · 오래된 인쇄기'), (1, 'antique_shop', '콜로라도주 덴버 · 골동품 상점'), (1, 'three_comics', '1932년 출판 · 확보 수량 3권'), (1, 'authentication', '종이·잉크 감정 · 위조품 아님'), (2, 'election_comic', '1980년 대통령 선거 · 기록 재구성'), (2, 'assassination_news', '1981년 대통령 피격 사건 · 보도 재구성'), (2, 'iran_contra', '1986년 이란 콘트라 사건 · 기록 재구성'), (2, 'publisher_archive', '존재하지 않는 출판사와 출판 지역'), (3, 'restoration_scanner', '2027년 · 훼손된 페이지 복원'), (3, 'restored_page', '현대 도시 · 홀로 빛나는 병원'), (3, 'city_normal', '그레이포트 · 예측 사건 발생까지 72시간'), (4, 'grid_control', '전력 관제센터 · 예방 조치 검토'), (4, 'hospital_prepared', '병원 비상 전력 확보'), (4, 'clock_before', '2027년 12월 17일 · 오후 8시 16분'), (5, 'city_blackout', '오후 8시 17분 · 계획된 일시 정전'), (5, 'comic_city', '만화와 현실 · 동일한 도시'), (5, 'researcher_realization', '재단 개입 이후 · 예언 실현'), (6, 'archive_reader', '재단 지하 문서 보관소'), (6, 'self_reference', '마지막 칸에 그려진 연구원'), (6, 'unseen_factory', '존재가 확인되지 않은 인쇄 공장'), (7, 'ending', '기밀 기록 종료')]
p = {'episode': '29', 'scp_number': '095', 'revision': '01', 'title': 'SCP 기밀 다큐멘터리 EP.29', 'subtitle': 'SCP-095 로니 레이 건의 원자력 대탐험', 'tagline': '미래는 이미 인쇄되어 있었다', 'duration_seconds': 150, 'width': 1080, 'height': 1920, 'fps': 30, 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1150}, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'shots': [], 'encoding': {'max_size_bytes': 50000000}, 'deliverables': {'final': 'exports/scp_document_ep29_scp095_01.mp4', 'thumbnail': 'exports/thumbnail_ep29_scp095_01.png'}, 'attribution': {'author': 'Wildt', 'source': 'https://scp-wiki.wikidot.com/scp-095', 'license': 'CC BY-SA 3.0', 'adaptation': '1932년 만화와 1980년대 사건은 원작 기반이며, 2027년 그레이포트·병원 정전·자기 참조·인쇄 공장은 주인님 제공 대본의 창작 확장'}, 'continuity': {'researcher': '서양인 남성 45세, 짧은 짙은 갈색 머리와 약간의 회색 관자, 둥근 금속테 안경, 흰 가운·남색 셔츠·파란 무기명 출입증', 'city': '가상의 그레이포트. 중앙 왼쪽의 넓은 10층 흰색·청색 유리 병원과 중앙 오른쪽의 네모난 석조 시계탑. 현대적인 2027년 교통·건축물.', 'comic': '표지가 없고 물 얼룩과 찢어진 가장자리가 있는 1932년 싸구려 펄프 종이. 거친 흑백 잉크 선화와 망점. 미래 도시와 우주 영웅.', 'future_event': '2027-12-17 20:17', 'restoration_date': '2027-12-14'}}
for i, (scene, name, label) in enumerate(definitions):
    image = p['deliverables']['thumbnail'] if name == 'thumbnail' else 'references/end_black_01.png' if name == 'ending' else 'images/shot_' + str(i).zfill(2) + '_' + name + '_01.png'
    p['shots'].append({'id': i, 'scene': scene, 'name': name, 'label': label, 'image': image, 'clip': 'clips/shot_' + str(i).zfill(2) + '_' + name + '_01.mp4'})
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-095': '에스씨피 공구오', '1932년': '천구백삼십이 년', '1980년대': '천구백팔십 년대', '1980년': '천구백팔십 년', '1981년': '천구백팔십일 년', '1986년': '천구백팔십육 년', '2027년 12월 17일': '이천이십칠 년 십이 월 십칠 일', '2027년': '이천이십칠 년', '50년': '오십 년', '8시 17분': '여덟 시 십칠 분'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
logo = base / 'scp_document/scp_18903/references/scp_logo_01.png'
if logo.exists() and not (root / 'references/scp_logo_01.png').exists():
    shutil.copy2(logo, root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep18902_audio_01.py').read_text(encoding='utf-8')
audio = audio[:audio.index('\ncaptions = []')].replace('scp_document/scp_18902', 'scp_document/scp_095').replace('SCP-18902', 'SCP-095')
audio = audio.replace('for attempt in range(6):', 'for attempt in range(0):', 1).replace('for part_attempt in range(3):', 'for part_attempt in range(6):')
audio += '''
prepared = []
for source in sources:
    pieces = []
    records = []
    cursor = 0
    for i, record in enumerate(source['records']):
        previous = source['records'][i - 1] if i else None
        following = source['records'][i + 1] if i + 1 < len(source['records']) else None
        a = round((previous['end'] + record['start']) / 2 * sample_rate) if previous else 0
        b = round((record['end'] + following['start']) / 2 * sample_rate) if following else len(source['audio'])
        piece = source['audio'][max(0, a):min(len(source['audio']), b)]
        live = np.flatnonzero(np.abs(piece) > .0025)
        if len(live):
            piece = piece[max(0, live[0] - 2400):min(len(piece), live[-1] + 3840)]
        records.append({'start': cursor, 'end': cursor + len(piece) / sample_rate, 'text': record['text']})
        pause = .72 if source['scene']['id'] == 5 and i == 0 else .042
        pieces.extend([piece, np.zeros(round(pause * sample_rate))])
        cursor += len(piece) / sample_rate + pause
    prepared.append({'scene': source['scene'], 'audio': np.concatenate(pieces), 'records': records})
minimum = np.array([len(s['audio']) / sample_rate + .38 for s in prepared])
body = max(141, float(np.sum(minimum)))
target = np.array([21, 23, 23, 25, 23, 26])
room = np.maximum(0, target - minimum)
allocated = minimum + max(0, body - np.sum(minimum)) * room / max(.01, np.sum(room))
duration = round((5 + body + 4) * 30) / 30
full = np.zeros(round(duration * sample_rate), dtype=np.float64)
captions = []
timings = []
cursor = 5.0
for source, length in zip(prepared, allocated):
    scene = source['scene']
    scene['start'] = round(cursor * 30) / 30
    start = scene['start'] + .18
    raw = subprocess.run([ffmpeg, '-v', 'error', '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', '-i', 'pipe:0', '-af', 'highpass=f=80,lowpass=f=10500,equalizer=f=185:t=q:w=0.9:g=1,loudnorm=I=-17:TP=-2:LRA=7', '-f', 's16le', '-ar', str(sample_rate), '-ac', '1', 'pipe:1'], input=(source['audio'] * 32767).astype(np.int16).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    voice = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    a = round(start * sample_rate);full[a:a + len(voice)] += voice
    for i, record in enumerate(source['records'], 1):
        captions.append({'scene': scene['id'], 'line': i, 'start': round(start + record['start'], 3), 'end': round(start + record['end'], 3), 'text': record['text']})
    cursor += float(length)
    scene['end'] = round(cursor * 30) / 30
    timings.append({'scene': scene['id'], 'speech_start': start, 'speech_end': start + len(voice) / sample_rate, 'tempo_fit': 1.0})
    print('EP29 원문 음성 배치하는 단계 :: ', timings[-1], flush=True)
project['duration_seconds'] = duration
project['body_end'] = duration - 4
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
    output.setnchannels(1);output.setsampwidth(2);output.setframerate(sample_rate);output.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/narration_01.mp3')], check=True)
(root / 'narration_script_01.txt').write_text('\\n\\n'.join(script), encoding='utf-8')
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/narration_timing_01.json').write_text(json.dumps(timings, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP29 동일 음색 원문 음성 완료하는 단계 :: ', duration, len(captions), flush=True)
'''
(base / '.tools/production/ep095_audio_01.py').write_text(audio, encoding='utf-8')
print('EP29 대본과 제작 설정 준비하는 단계 :: ', [len(' '.join(s['lines'])) for s in scenes], flush=True)
