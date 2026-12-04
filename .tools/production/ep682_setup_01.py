import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_682'
for name in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
attachment = Path('C:/Users/ais_j/.codex/attachments/57b35017-36fd-401e-b4f2-1b7e817f126c/Pasted text.txt')
(root / 'source_script_01.txt').write_text(attachment.read_text(encoding='utf-8'), encoding='utf-8')
scenes = [
    ('죽이기 힘든 파충류', ['SCP-682. 죽이기 힘든 파충류.', '극단적인 재생 능력과 환경 적응 능력을 가진 거대 파충류형 생명체입니다.', '이 개체는 알려진 거의 모든 생명체에 강한 적대성을 보입니다.']),
    ('손상을 넘어서는 적응', ['682의 핵심 위협은 단순한 힘이 아닙니다.', '심각한 손상에도 회복하며, 새로운 환경에 맞춰 신체를 바꿉니다.', '높은 지능으로 재단의 대응 전략까지 학습합니다.']),
    ('생명이 없는 공간', ['한 연구팀은 개체의 적대성이 주변 생명의 존재에 반응한다고 가정했습니다.', '열과 소리, 움직임과 생체 신호를 모두 차단한 인공 공간.', '살아 있는 대상이 없으면, 개체도 진정할 것이라는 실험이었습니다.', '실패는 곧 격리 붕괴를 의미했습니다.']),
    ('성공으로 오판한 정적', ['처음 30초 동안, 개체는 공격하지 않았습니다.', '그곳에는 자신을 제외한 생명 반응이 없었습니다.', '연구팀은 이 짧은 정적을 성공의 징후로 오판했습니다.']),
    ('새로운 감각 기관', ['그러나 682는 진정한 것이 아니었습니다.', '개체는 비어 있는 환경에 적응하고 있었습니다.', '비늘 사이에서 새로운 감각 기관이 형성됐습니다.', '그리고 차단된 벽 너머의 연구원에게 시선을 고정했습니다.']),
    ('벽 너머의 마지막 생명', ['682는 벽의 약한 지점만 정밀하게 파고들었습니다.', '관측실 봉쇄와 전원 후퇴 명령이 내려졌지만, 이미 늦었습니다.', '개체는 눈으로 보는 것이 아니라, 단 하나 남은 생명의 존재를 추적하고 있었습니다.']),
    ('분노가 아닌 확인', ['벽을 뚫기 직전, 개체가 멈춰 섰습니다.', '균열 사이로 드러난 한쪽 눈.', '그리고 아직 살아 있다는 사실을 확인하는 듯한 짧은 발화가 기록됐습니다.', '공격을 포기한 것이 아니었습니다.', '살아 있는 대상을 확인하고, 그 존재를 혐오한 것입니다.']),
    ('안전한 환경은 없다', ['실험은 실패했습니다.', 'SCP-682는 단순히 죽이기 힘든 생물이 아닙니다.', '그 본질은 살아 있는 모든 것을 견딜 수 없다는 데 있습니다.', '재단은 다시 한 번 확인했습니다.', '이 개체에게 안전한 환경이란, 존재하지 않습니다.']),
]
definitions = [
    (1, 'acid', 'SCP-682 · HARD-TO-DESTROY REPTILE'),
    (1, 'telemetry', '개체 상태 분석'),
    (2, 'regeneration', '극단적 재생'),
    (2, 'adaptation', '환경 적응 · 고등 지능'),
    (3, 'briefing', 'ZERO-LIFE SIMULATION'),
    (3, 'empty_lab', '생체 신호 차단 실험'),
    (4, 'gate', 'TEST LOG 682-Z'),
    (4, 'silence', '대상 외 생체 반응 없음'),
    (4, 'hope', '초기 30초 · 축약 재연'),
    (5, 'raised_head', '적응 시작'),
    (5, 'sensors', '적응형 감각 기관 형성'),
    (5, 'detection', '반응 급상승 · 시선 고정'),
    (6, 'wall', '구조적 약점 침식'),
    (6, 'observer', '관측실 노출 위험'),
    (7, 'pause', '충돌 직전 정지'),
    (7, 'eye_crack', '생존 대상 확인'),
    (7, 'voice_log', '짧은 발화 기록 · 의미 분석'),
    (8, 'aftermath', '실험 결과: 실패'),
    (8, 'final_eye', 'SCP-682 · OBJECT CLASS: KETER'),
]
p = {'title': 'SCP 기밀 다큐멘터리 EP.18', 'subtitle': 'SCP-682 — 죽이기 힘든 파충류', 'tagline': '생명이 사라진 공간에서도, 그것은 당신을 찾는다', 'episode': '18', 'scp_number': '682', 'revision': '01', 'duration_seconds': 120, 'maximum_duration_seconds': 140, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC', 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1140},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+13%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.0, 'extra_sentence_pause_seconds': .042, 'direction': '기존 시리즈와 동일한 낮은 한국어 남성. 대사 연기 없이 전문적인 기밀 브리핑.'},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'scene_count': 8, 'image_count': 19, 'cuts_per_scene': [2, 2, 2, 3, 3, 2, 3, 2], 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'camera_motion': '안정된 느린 접근과 국소적인 증기·먼지·경보 조명. 정적인 기록 재연 중심.', 'dialogue_performance': False, 'lip_sync_required': False, 'mouths': '인물은 말하지 않고 관측·대응·반응한다.'},
    'audio_policy': {'scene_gap_seconds': .14, 'fill_to_fixed_duration': False, 'never_slow_voice': True, 'duck_music_under_speech': True, 'music_loudness_before_ducking_lufs': -29, 'dialogue_removed_by_user': True},
    'scenes': [{'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': lines} for i, (title, lines) in enumerate(scenes, 1)], 'dialogue': [], 'shot_definitions': [{'id': i, 'scene': scene, 'name': name, 'label': label} for i, (scene, name, label) in enumerate(definitions, 1)], 'shots': [], 'deliverables': {'final': 'exports/scp_document_ep18_scp682_01.mp4'}, 'active_captions': '.production/captions_01.json', 'active_narration': 'audio/narration_01.wav', 'active_mix': 'audio/mix_01.wav', 'active_narration_script': 'narration_script_01.txt',
    'continuity': {'creature': '길이 5.5m의 묵직한 낮은 사족보행 파충류. 넓고 납작한 비대칭 쐐기형 머리, 약간 뒤틀린 아래턱, 작고 깊게 들어간 호박색 눈과 검은 세로 동공, 왼쪽 눈 아래의 옅은 회백색 재생 흉터. 회흑색 다각형의 두꺼운 비늘, 어깨의 오래된 희끄무레한 재생 봉합 흔적, 앞다리가 뒷다리보다 조금 굵음. 발마다 4개의 짧고 굵은 발가락. 몸통 길이에 가까운 무거운 근육질 꼬리. 뿔·날개·등의 가시·불꽃·털 없음. 등뼈 노출이나 열린 상처 없이 손상과 재생 흔적을 표현.', 'senior': '서양인 남성 45세, 짧은 짙은 갈색 머리와 회색 관자, 얇은 금속테 안경, 면도한 얼굴, 흰 가운·검은 터틀넥·차콜 바지·파란 무기명 출입증.', 'controller': '서양인 여성 37세, 뒤로 묶은 어깨 길이 적갈색 머리, 회색 시설 근무복·파란 무기명 출입증·검은 헤드셋.', 'security': '서양인 남성 49세, 짧은 회색 머리, 넓은 어깨, 짙은 남색 보안복·검은 조끼·검은 무전기.', 'observer': '서양인 남성 29세, 짧은 모래색 머리, 수염 없음, 밝은 회색 연구복·무기명 파란 출입증.'},
    'attribution': {'work': 'SCP-682', 'author': 'Dr Gears and Epic Phail Spy', 'source': 'https://scp-wiki.wikidot.com/scp-682', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': 'ZERO-LIFE SIMULATION, 새 감각 기관으로 관측실의 연구원을 추적하는 사건과 발화는 제공 대본 기반 독립 창작 사건. 존재 자체를 감지한다는 해석을 공식 확정 능력으로 주장하지 않음.', 'fact_notes': ['파충류와 유사한 거대 개체, 높은 지능과 재생·회복, 급격한 형태 변화, 생명에 대한 적대성, 산성 액체 격리와 Keter 등급은 원작에 근거함.', '주인님의 후속 지시에 따라 모든 등장인물 대사와 SCP-682의 직접 발화를 설명형 내레이션으로 각색함.', '계기 수치는 이야기 연출용 합성 데이터이며 실제 측정 자료가 아님.']}}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-682': '에스씨피 육팔이', '682': '육팔이', 'SCP': '에스씨피', '30초': '삼십 초'}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_343/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep343_audio_01.py').read_text(encoding='utf-8').replace('scp_document/scp_343', 'scp_document/scp_682').replace('SCP-343', 'SCP-682').replace('EP17', 'EP18')
(base / '.tools/production/ep682_audio_01.py').write_text(audio, encoding='utf-8')
print('EP18 설명형 내레이션 설정 저장하는 단계 :: ', root, sum(len(' '.join(s['lines'])) for s in p['scenes']), flush=True)
