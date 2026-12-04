import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_294'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
attachment = Path('C:/Users/ais_j/.codex/attachments/2011c58d-d08f-46f8-b192-39bcd6dca692/Pasted text.txt')
(root / 'source_script_01.txt').write_text(attachment.read_text(encoding='utf-8'), encoding='utf-8')
scenes = [
    ('무엇이든 따라주는 자판기', [
        '겉보기에는 평범한 커피 자판기.',
        '하지만 이 자판기는, 사용자가 입력한 거의 모든 액체를 만들어냅니다.',
        '재단 관리 번호 SCP-294.',
        '일반 음료는 물론, 혈액, 독성 물질, 심지어 존재 자체가 불가능해 보이는 액체까지도 배출할 수 있는 변칙 개체입니다.'
    ]),
    ('편리함보다 위험이 큰 이유', [
        '문제는 이 자판기가 단순히 음료를 제공하는 기계가 아니라는 점입니다.',
        '입력된 단어를 해석하고, 그에 맞는 액체를 실제로 생성합니다.',
        '그래서 재단은 보안 등급 2 이상에게만 사용을 허용하고, 두 명의 경비원이 항상 감시합니다.',
        '이 자판기가 내놓는 것은 커피가 아니라, 인간의 호기심이 만들어낸 결과물이기 때문입니다.'
    ]),
    ('야간 근무자의 장난', [
        '사건은 야간 근무 중이던 한 연구원의 장난에서 시작됐습니다.',
        '그는 자판기에 이렇게 입력했습니다.',
        '오늘 밤, 이 시설에서 마지막으로 소비될 음료.',
        '그리고 SCP-294는 즉시 이상한 액체를 한 컵 배출했습니다.',
        '식은 커피. 희석된 포도당 용액. 그리고 녹아버린 얼음물의 맛.',
        '아무도 그 의미를 이해하지 못했습니다.'
    ]),
    ('봉쇄', [
        '불과 몇 분 뒤, 시설 일부에서 격리 사고가 발생했습니다.',
        '복도는 즉시 봉쇄됐고, 카페테리아는 외부와 완전히 차단됐습니다.',
        '전력은 유지됐지만 식수 라인은 끊겼습니다.',
        '구조까지는 최소 몇 시간이 필요했습니다.',
        '그들이 가진 건, 자동판매기 몇 대와 제한된 의료 물자뿐이었습니다.'
    ]),
    ('마지막으로 남겨진 한 잔', [
        '시간이 흐를수록 남은 물자는 바닥났습니다.',
        '결국 닥터 밀러는 남은 차가운 커피와 의료용 포도당 용액, 그리고 녹은 냉동고 얼음을 섞어 버텨야 했습니다.',
        '그리고 그 순간, 그는 알아차렸습니다.',
        '지금 자신이 마시는 이 음료가, 몇 시간 전 SCP-294가 미리 배출했던 바로 그 액체라는 사실을.',
        '자판기는 미래를 예측한 것이 아니라,',
        '그날 밤 마지막으로 마시게 될 한 잔을 이미 알고 있었습니다.'
    ]),
    ('기계는 왜 알고 있었나', [
        '재단은 사건을 예지 능력으로 분류하지 않았습니다.',
        '하지만 설명도 하지 못했습니다.',
        'SCP-294는 단순히 액체를 생성하는 기계가 아닐 수도 있습니다.',
        '어쩌면 그것은 사용자가 무엇을 원하는지가 아니라,',
        '결국 무엇을 마시게 될지를 알고 있는지도 모릅니다.'
    ]),
]
definitions = [
    ('lounge', 'SCP-294 · THE COFFEE MACHINE'),
    ('coffee', 'COFFEE'),
    ('liquids', '액체로 존재할 수 있는 물질'),
    ('analysis', '요청어에 따른 액체 · 분석 재구성'),
    ('venom', '위험한 입력 · 요청 예시 재구성'),
    ('rules', '보안 등급 2 이상 · 경비원 2명'),
    ('night', '야간 근무 · 창작 사건'),
    ('request', 'THE LAST DRINK CONSUMED IN SITE-██ TONIGHT'),
    ('strange_cup', '처음 배출된 한 잔'),
    ('corridor', '구역 봉쇄'),
    ('control', 'SECTION LOCKDOWN'),
    ('sealed', '전력 유지 · 식수 라인 단절'),
    ('supplies', '몇 시간 뒤'),
    ('mixture', '남겨진 물자'),
    ('recognition', '처음의 한 잔 · 지금의 한 잔'),
    ('rescue', '새벽 · 봉쇄 해제'),
    ('machine_close', '정보를 이해하는 방식: 불명'),
    ('empty', 'SCP-294 · OBJECT CLASS: EUCLID'),
]
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.16', 'subtitle': 'SCP-294 – 커피 자판기',
    'tagline': '그 자판기는 그날 밤, 마지막으로 마실 음료를 먼저 알고 있었다',
    'episode': '16', 'scp_number': '294', 'revision': '01', 'duration_seconds': 120, 'maximum_duration_seconds': 150,
    'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.0, 'extra_sentence_pause_seconds': .042, 'direction': '중후한 한국어 남성, 일반 낭독보다 13% 빠르게. 긴 공백과 인위적인 음성 늘이기 없이 사건 브리핑. 제작 지시문과 엔딩 표시는 낭독하지 않음.'},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 6, 'image_count': 18, 'images_per_scene': 3, 'full_frame_ripple': False, 'mesh_warp': False, 'camera_motion': '컷마다 1.2% 이내의 느린 카메라 접근과 국소적인 환경 움직임', 'character_appearance': '서양인 성인 연구원·경비원·기술 인원', 'source_reuse_for_comparison_only': True},
    'audio_policy': {'scene_gap_seconds': .14, 'extra_sentence_pause_seconds': .042, 'fill_to_fixed_duration': False, 'never_slow_voice': True, 'duck_music_under_speech': True, 'music_loudness_before_ducking_lufs': -29},
    'scenes': [{'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': lines} for i, (title, lines) in enumerate(scenes, 1)],
    'dialogue': [], 'shot_definitions': [{'id': i, 'scene': (i - 1) // 3 + 1, 'name': name, 'label': label} for i, (name, label) in enumerate(definitions, 1)], 'shots': [],
    'deliverables': {'final': 'exports/scp_document_ep16_scp294_01.mp4'},
    'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'continuity': {
        'machine': '1980년대 회색 금속 커피 자판기, 직사각 본체, 왼쪽의 짙은 호두색 세로 패널, 작은 호박색 화면, 화면 아래 은색 QWERTY 키보드, 왼쪽 동전 투입구, 하단 우측 컵 배출구. 로고 없는 독자적인 일반 기계 외형.',
        'miller': '서양인 남성 32세, 짧은 밤색 머리, 옅은 수염, 푸른 눈, 남색 카디건·흰 셔츠·카키색 바지, 파란 무기명 출입증과 검은 시계.',
        'guard_one': '서양인 남성 44세, 건장한 체격, 짧은 모래색 머리와 수염, 남색 경비복·검은 조끼.',
        'guard_two': '서양인 여성 36세, 금발 머리를 묶음, 남색 경비복·검은 조끼.',
        'technician': '서양인 여성 40세, 어깨 길이 적갈색 머리, 회색 작업 재킷.',
        'cup': '인쇄 없는 흰색 12온스 종이컵, 짙은 식은 갈색 커피와 투명한 희석층, 작게 남은 녹은 얼음.'
    },
    'attribution': {'work': 'SCP-294', 'author': 'Arcibi', 'source': 'https://scp-wiki.wikidot.com/scp-294', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '닥터 밀러·마지막 음료 요청·봉쇄·물자 고갈·같은 음료의 재현·구조는 제공 대본에 따른 창작 사건. 미래를 아는 능력은 공식 원작의 확정된 능력으로 제시하지 않음.', 'fact_notes': ['원작은 보안 등급 2 이상만 접근을 허용하며, 보안 등급 3 경비원 2명이 상시 감시한다고 설명함. 실험 전용이라는 제공 대본의 문장만 원작에 맞게 보정함.', '혈액은 원작 사고 기록이 있으며, 거미독·수은 화면은 요청어 예시의 시각적 재구성으로 공식 실험 기록이라 주장하지 않음.', '액체로 존재할 수 있는 물질만 다루며, 고체 다이아몬드 등의 요청에는 실패한 기록이 있음.', '의료용 물자를 음료로 사용하는 장면은 창작 사건의 소품 연출이며 실제 음용 방법이나 안전성을 설명하지 않음.']}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-294': '에스씨피 이구사', '보안 등급 2': '보안 등급 이', 'SCP': '에스씨피'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_231/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep231_audio_01.py').read_text(encoding='utf-8').replace('scp_document/scp_231', 'scp_document/scp_294').replace('SCP-231', 'SCP-294').replace('EP15', 'EP16').replace('if duration>125:', 'if duration>150:')
(base / '.tools/production/ep294_audio_01.py').write_text(audio, encoding='utf-8')
print('EP16 제작 설정 저장하는 단계 :: ', root, sum(len(' '.join(s['lines'])) for s in p['scenes']), flush=True)
