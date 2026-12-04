import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_231'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
scenes = [
    ('SCP-231의 정체', [
        'SCP-231은 괴물이나 물체가 아닙니다.',
        '주홍왕의 아이들이라는 종교 집단으로부터 구출된 일곱 명의 피해자입니다.',
        '그들은 모두 정체불명의 변칙적 존재를 임신한 상태였습니다.',
        '문제는 태아가 세상 밖으로 나오는 순간, 대규모 재앙이 발생한다는 것이었습니다.'
    ]),
    ('태어나서는 안 되는 존재', [
        '첫 번째 피해자가 출산하자 대규모 인명 피해가 발생했습니다.',
        '재단은 태아를 제거하거나 만병통치약인 SCP-500을 사용하는 방법까지 시도했습니다.',
        '그러나 출산과 제거 시도, 절차 실패와 탈출 시도 끝에 여섯 명이 사망했습니다.',
        '재앙의 규모는 점차 커졌습니다.',
        '마지막 생존자인 SCP-231-7의 출산은 세계 멸망으로 이어질 가능성이 있습니다.'
    ]),
    ('110-몬톡 절차', [
        '재단은 출산을 막기 위해 종교 집단의 기록을 바탕으로 110-몬톡 절차를 고안했습니다.',
        '이 절차는 24시간마다 최소 한 번 시행됩니다.',
        '정확한 방법은 기밀로 말소되어 있지만, 피해자에게 극심한 고통을 가하는 비인도적인 절차입니다.',
        '재단은 피해자가 상황을 인식하고 있어야 절차가 효과를 발휘한다고 설명합니다.'
    ]),
    ('특수 인력 요구사항의 의미', [
        '바로 이 절차 때문에 특수 인력이 필요합니다.',
        '재단은 미혼이며 자녀가 없고, 명령에 대한 복종도가 높은 인원만 선발합니다.',
        '피해자에게 동정심을 보이는 직원은 즉시 전출됩니다.',
        '모든 직원의 신원은 비밀로 유지되며, 두 달간 근무한 뒤 한 달간 심리 상담을 받아야 합니다.',
        '이것이 특수 인력 요구사항이라는 이름의 의미입니다.'
    ]),
    ('재단의 가장 비윤리적인 선택', [
        'SCP-231-7은 위험한 괴물이 아니라 무고한 피해자입니다.',
        '하지만 재단은 인류의 멸망을 막기 위해 그녀의 고통을 지속시키고 있습니다.',
        '한 사람의 고통으로 전 인류를 구할 수 있다면, 그것은 정당한 선택일까요?',
        '이것이 SCP-231입니다.'
    ]),
]
shots = [
    ('warehouse', '비 내리는 심야의 창고 · 회수 기록 재구성'),
    ('cult_records', '주홍왕의 아이들 · 종교 집단 기록'),
    ('seven_files', 'SCP-231-1 ~ SCP-231-7'),
    ('ultrasound', '변칙적 임신 · 분석용 추상 재구성'),
    ('medical_response', '개체 제거 · SCP-500 사용 시도'),
    ('disaster', '피해자 6명 사망 · 사건 규모 증가'),
    ('procedure_records', '110-MONTAUK'),
    ('procedure_door', '24시간마다 최소 한 번'),
    ('monitoring', '절차의 구체적인 내용: 말소'),
    ('selection', '미혼 · 자녀 없음 · 높은 복종도'),
    ('checkpoint', '신원 은폐 · 음성 변조'),
    ('counseling', '2개월 근무 → 1개월 심리 상담'),
    ('city_life', '무고한 피해자 · 인류를 보호한다는 명분'),
    ('earth', 'XK급 세계 멸망 가능성'),
    ('final_door', 'SCP-231-7'),
]
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.15', 'subtitle': 'SCP-231 – 특수 인력 요구사항',
    'tagline': '한 사람을 고통스럽게 만들어 인류를 구하는 방법', 'episode': '15', 'scp_number': '231', 'revision': '01',
    'duration_seconds': 105, 'maximum_duration_seconds': 125, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.0, 'extra_sentence_pause_seconds': .042, 'direction': '일반 낭독보다 13% 빠른 기밀 브리핑. 동일한 중후한 남성 목소리, 긴 호흡과 침묵 없이 전달. 제작 지시와 제목을 읽지 않음.'},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 5, 'image_count': 15, 'images_per_scene': 3, 'full_frame_ripple': False, 'mesh_warp': False, 'camera_motion': '컷마다 1.2% 이하의 느린 카메라 접근과 국소적인 환경 움직임', 'generated_text_in_images': False, 'graphic_violence': False, 'procedure_depiction': False},
    'audio_policy': {'scene_gap_seconds': .14, 'extra_sentence_pause_seconds': .042, 'fill_to_fixed_duration': False, 'never_slow_voice': True, 'duck_music_under_speech': True},
    'scenes': [{'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': lines} for i, (title, lines) in enumerate(scenes, 1)],
    'dialogue': [], 'shot_definitions': [{'id': i, 'scene': (i - 1) // 3 + 1, 'name': name, 'label': label} for i, (name, label) in enumerate(shots, 1)],
    'shots': [], 'deliverables': {'final': 'exports/scp_document_ep15_scp231_01.mp4'},
    'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'attribution': {'work': 'SCP-231', 'author': 'DrClef', 'source': 'https://scp-wiki.wikidot.com/scp-231', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'scope': '공식 원작의 격리 절차·사건·인력 규정을 설명. 별도 사건이나 대화를 창작하지 않음. 사진은 공식 자료를 시각적으로 설명하는 재구성이며 실제 현장 기록이 아님.', 'fact_notes': ['여섯 명의 사망은 출산·태아 제거·절차 실패·탈출 시도 등 서로 다른 경위에 따른 것임.', '110-몬톡의 구체적인 행위는 말소되어 있으므로 추측하지 않음.', '절차는 24시간마다 최소 한 번. 피해자의 상황 인식이 필요하다고 원문이 설명함.', '전원 미혼·자녀 없음·복종도 검사 기준. 2개월 근무 뒤 1개월 심리 상담.', '현장 직원은 신원 은폐 헬멧과 음성 변조 장치를 사용함.']}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-231-7': '에스씨피 이삼일 칠', 'SCP-231': '에스씨피 이삼일', 'SCP-500': '에스씨피 오백', '110-몬톡': '일일공 몬톡', '24시간': '이십사 시간', 'SCP': '에스씨피'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
script = [p['title'], p['subtitle'], p['tagline'], '공식 원작 정보 전달형 / 5개 SCENE / 15개 이미지 / 남성 내레이션 +13%', '']
for scene in p['scenes']:
    script.extend(['SCENE ' + str(scene['id']).zfill(2) + '. ' + scene['title']] + scene['lines'] + [''])
(root / 'source_script_01.txt').write_text('\n\n'.join(script), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_173/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep173_audio_03.py').read_text(encoding='utf-8').replace('scp_document/scp_173', 'scp_document/scp_231').replace('SCP-173', 'SCP-231').replace('EP14', 'EP15').replace('_03', '_01')
audio = audio.replace('cursor+3.35', 'cursor+1.65').replace('if duration>140:', 'if duration>125:')
(base / '.tools/production/ep231_audio_01.py').write_text(audio, encoding='utf-8')
print('EP15 제작 설정 저장하는 단계 :: ', root, sum(len(' '.join(s['lines'])) for s in p['scenes']), flush=True)
