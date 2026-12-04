import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_343'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
scenes = [
    ('스스로 격리된 신', ['자신을 우주의 창조자라고 주장하는 인간형 개체, SCP-343.', '재단은 그를 가둘 수 없었습니다.', '그는 스스로 재단에 머물기로 선택했습니다.']),
    ('연구원의 질문', ['한 연구원은 그의 정체를 확인하기 위해 독특한 실험을 제안했습니다.']),
    ('멈춰버린 세상', ['그 순간, 모든 것이 멈췄습니다.', '사람도, 바람도, 바다의 파도조차 움직이지 않았습니다.', '세상은 마치 하나의 거대한 정지 화면으로 변했습니다.']),
    ('유일하게 움직이는 사람', ['움직일 수 있는 사람은 연구원과 SCP-343뿐이었습니다.', '모든 시계가 멈췄지만 연구원의 손목시계만은 계속 움직이고 있었습니다.']),
    ('신의 대답', ['연구원은 그제야 자신이 던진 질문의 의미를 깨달았습니다.', '만약 자연의 모든 움직임이 신의 개입으로 유지되고 있었다면, 지금까지 당연하다고 믿었던 자연법칙은 무엇이었던 것일까요?']),
    ('다시 움직이는 세계', ['연구원의 시계로 정확히 60초.', '세상은 다시 움직이기 시작했습니다.', '그러나 그 누구도 시간의 정지를 기억하지 못했습니다.']),
    ('증명할 수 없는 기적', ['모든 관측 장비는 정상적으로 작동한 것으로 기록됐습니다.', '연구원이 경험한 60초를 증명할 방법은 없었습니다.', '재단은 여전히 그를 Safe 등급으로 분류합니다.', '하지만 그가 정말 신인지는 아무도 증명하지 못했습니다.']),
]
dialogue_specs = [
    ('research_question', 2, 1, '연구원', '당신이 정말 신이라면, 당신의 개입 없이도 세상이 움직일 수 있습니까?'),
    ('god_invitation', 2, 1, 'SCP-343', '직접 확인해 보겠습니까?'),
    ('research_time', 4, 2, '연구원', '시간을 멈춘 겁니까?'),
    ('god_time', 4, 2, 'SCP-343', '그렇게 생각하는 편이 이해하기 쉽겠지요.'),
    ('research_action', 5, 0, '연구원', '당신이 무엇을 한 겁니까?'),
    ('god_nothing', 5, 0, 'SCP-343', '아무것도 하지 않았습니다.'),
    ('research_plea', 6, 0, '연구원', '부탁드립니다. 원래대로 돌려놓아 주십시오.'),
    ('god_restore', 6, 0, 'SCP-343', '그렇게 하지요.'),
    ('research_last', 7, 2, '연구원', '정말 세상이 멈췄던 겁니까?'),
    ('god_last', 7, 2, 'SCP-343', '아니면 당신에게 그렇게 믿도록 만든 것일 수도 있겠지요.'),
]
dialogue = []
for identifier, scene, after, role, text in dialogue_specs:
    god = role == 'SCP-343'
    dialogue.append({'id': identifier, 'scene': scene, 'after_line': after, 'text': text, 'caption_prefix': role + ': ', 'type': 'dialogue', 'voice': 'ko-KR-HyunsuMultilingualNeural' if god else 'ko-KR-InJoonNeural', 'rate': '+2%' if god else '+8%', 'pitch': '-24Hz' if god else '-6Hz', 'role': role})
definitions = [
    (1, 'prague', '프라하 · 원작 발견 기록 재구성', '프라하의 고풍스러운 거리에서 사라졌다가 지붕 위에 나타난 노인. 같은 컷 안에서 위로 이동하는 카메라.'),
    (1, 'chamber', 'SITE-17 · 자발적 체류', '두꺼운 시설 문 너머 벽난로와 영국풍 가구가 있는 방. 의자에서 차를 마시는 SCP-343.'),
    (2, 'laboratory', '제17기지 · 실험 제안', '현대 연구실의 40대 서양인 연구원이 우주 관측 자료와 물리학 서적을 검토한다.'),
    (2, 'interview', 'EXPERIMENT 343', '고풍스러운 접견실에서 마주 앉아 대화하는 두 사람. 안정된 구도.'),
    (3, 'frozen_coffee', '변칙 현상 발생', '직원 식당의 쏟아진 커피와 직원들이 모두 멈춰 있다.'),
    (3, 'frozen_city', '외부 시간 측정 불가', '도심 교차로에서 차량과 보행자, 비둘기가 멈춰 있다.'),
    (3, 'frozen_sea', '정지한 바다', '부서지기 직전에 멈춘 거대한 해안 파도.'),
    (4, 'control', '모든 시계 정지 · 연구원 시계만 진행', '직원들이 멈춘 중앙 통제실에서 연구원만 반응을 확인한다. 검은 손목시계.'),
    (4, 'overlook', '두 명의 관측자', '외부 전망대의 두 사람 뒷모습과 정지한 도시를 하나의 넓은 구도에 담는다.'),
    (5, 'park', '아무것도 하지 않았습니다', '도시 외곽 공원에서 두 사람이 정지한 나뭇잎 사이를 걷는 순간.'),
    (5, 'earth', '현상 설명을 위한 상징적 연출', '우주에서 바라본 지구와 정지한 구름. 카메라가 천천히 멀어진다.'),
    (6, 'rooftop', '연구원의 시계 · 60초', '높은 건물 옥상에서 두려워하는 연구원과 평온한 노인. 손목시계가 60초를 나타낸다.'),
    (6, 'resumed_city', '세계 재개', '다시 흐르는 도심 교차로. 움직이는 차량과 새, 일상을 이어가는 시민.'),
    (7, 'records', '관측 기록: 정상', '늦은 밤 디지털 분석실에서 정상 기록만 남은 CCTV와 관측 데이터를 확인한다.'),
    (7, 'return_visit', '접견실 · 마지막 질문', '연구원이 다시 방문한 방. SCP-343은 벽난로 앞에서 책을 읽는다.'),
    (7, 'portrait', 'IDENTITY: UNVERIFIED', '책에서 시선을 떼고 온화하게 카메라를 바라보는 노인의 얼굴. 서서히 암전.'),
]
p = {'title': 'SCP 기밀 다큐멘터리 EP.17', 'subtitle': 'SCP-343 — 신 (God)', 'tagline': '신이 세상에서 손을 놓은 60초', 'episode': '17', 'scp_number': '343', 'revision': '01', 'duration_seconds': 132, 'maximum_duration_seconds': 140, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC', 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+10%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.0, 'extra_sentence_pause_seconds': .042},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 7, 'image_count': 16, 'cuts_per_scene': [2, 2, 3, 2, 2, 2, 3], 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'camera_motion': '안정된 느린 접근과 수평·수직 이동. 정지 구간에서는 환경 움직임을 제거.', 'perspective': '연구원의 시점으로 통일한 SCP-343의 외형. 관측자마다 다르게 보인다는 원작 설정 유지.'},
    'audio_policy': {'scene_gap_seconds': .14, 'fill_to_fixed_duration': False, 'never_slow_voice': True, 'duck_music_under_speech': True, 'music_loudness_before_ducking_lufs': -29, 'frozen_world': '장면 3부터 6 재개 직전까지 배경음과 환경음을 최소화'},
    'scenes': [{'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': lines, 'tail_seconds': .35 if i in [3, 5] else 0} for i, (title, lines) in enumerate(scenes, 1)], 'dialogue': dialogue,
    'shot_definitions': [{'id': i, 'scene': scene, 'name': name, 'label': label, 'direction': direction} for i, (scene, name, label, direction) in enumerate(definitions, 1)], 'shots': [], 'deliverables': {'final': 'exports/scp_document_ep17_scp343_01.mp4'}, 'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'continuity': {'god': '서양인처럼 보이는 76세 남성. 어깨까지 내려오는 단정한 백발, 둥근 짧은 흰 수염, 푸른 회색 눈, 온화한 주름진 얼굴. 짙은 올리브색 울 카디건, 크림색 버튼 셔츠, 갈색 울 바지, 갈색 가죽 구두. 후광·날개·로브·장신구 없음.', 'researcher': '서양인 남성 43세. 짧고 옆으로 빗은 짙은 갈색 머리와 관자놀이의 약간의 회색, 면도한 각진 얼굴, 회색 눈. 흰 연구 가운, 차콜 셔츠, 짙은 회색 바지, 검은 구두, 무기명 파란 출입증. 왼손목의 검은 직사각 디지털 손목시계. 매 장면 같은 외형과 복장.'},
    'attribution': {'work': 'SCP-343', 'author': 'Unknown Author', 'source': 'https://scp-wiki.wikidot.com/scp-343', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '질문·60초 정지·연구원만 움직이는 세계·기록 부재·모호한 답변은 제공 대본 기반의 독립 창작 사건. 시간 정지와 신이라는 정체를 공식 확정 설정으로 주장하지 않음.', 'fact_notes': ['프라하에서 거리에서 사라졌다 지붕에 나타난 발견 기록, 제17기지의 자발적 체류, 영국풍 가구와 벽난로, 관측자마다 달라 보이는 노인의 외형, Safe 등급은 공식 원작에 근거함.', '노인의 외형은 주인공 관점의 한 가지 모습으로 통일함.', '우주 장면은 현상 설명을 위한 상징적 연출임.']}}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-343': '에스씨피 삼사삼', 'SCP': '에스씨피', 'Safe': '세이프'}, ensure_ascii=False, indent=2), encoding='utf-8')
script = [p['title'], p['subtitle'], p['tagline'], '제공 대본 기반 독립 창작 에피소드 / 7개 장면·16컷 / 최대 2분 20초·50MB', '']
for scene in p['scenes']:
    script.append('SCENE ' + str(scene['id']).zfill(2) + '. ' + scene['title'])
    script.extend('화면: ' + definition['direction'] for definition in p['shot_definitions'] if definition['scene'] == scene['id'])
    for index in range(len(scene['lines']) + 1):
        script.extend(d['caption_prefix'] + d['text'] for d in dialogue if d['scene'] == scene['id'] and d['after_line'] == index)
        if index < len(scene['lines']):
            script.append(scene['lines'][index])
(root / 'source_script_01.txt').write_text('\n\n'.join(script), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_294/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep294_audio_01.py').read_text(encoding='utf-8').replace('scp_document/scp_294', 'scp_document/scp_343').replace('SCP-294', 'SCP-343').replace('EP16', 'EP17').replace('if duration>150:', 'if duration>140:')
(base / '.tools/production/ep343_audio_01.py').write_text(audio, encoding='utf-8')
print('EP17 제작 설정 저장하는 단계 :: ', root, sum(len(' '.join(s['lines'])) for s in p['scenes']), sum(len(d['text']) for d in dialogue), flush=True)
