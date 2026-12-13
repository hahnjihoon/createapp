import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['prepare', 'voice'])
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_939_ep38'

if args.stage == 'prepare':
    for folder in ('audio/continuous', 'references', 'images', 'clips/revision_05', 'exports', 'prompts/image_records', '.production/revision_05'):
        (root / folder).mkdir(parents=True, exist_ok=True)
    rows = [
        (1, '죽은 동료의 목소리가, 잠긴 문 안에서 들렸습니다. SCP-939는, 희생자의 목소리로 사람을 유인하는 케테르 등급의 포식자입니다.'),
        (2, '눈이 없는 붉은 몸에, 네 개의 발이 달려 있습니다. 밝은 빛을 싫어해, 어둠 속에 숨습니다. 목소리를 분석해도, 실제 사람과 구별할 수 없습니다.'),
        (3, '정전된 격리동에서, 한 요원이 실종된 동료를 찾고 있었습니다. 문 안쪽에서 들려온 목소리는, 함께 근무하던 민석의 것이었습니다.'),
        (4, '그러나 민석의 맥박은, 이미 끊겨 있었습니다. 시설의 주 전원과 별개로 작동하는 두 센서가, 같은 결과를 보내고 있었습니다.'),
        (5, '요원은 마스크를 밀착시키고, 신체 카메라를 확인했습니다. 기록 속의 자신도, 같은 문 앞에서 같은 목소리를 듣고 있었습니다.'),
        (5, '그때도 위험을 알아차리고 물러났습니다. 하지만 지금은, 그 일을 기억하지 못한 채 다시 손잡이를 잡으려 했습니다.'),
        (6, '관찰창에, 눈이 없는 붉은 머리가 나타났습니다. 사람의 목소리가, 그 생명체의 입안에서 흘러나오고 있었습니다. 요원은 문을 열지 않았습니다.'),
        (7, '비상 투광등이 켜지자, 개체가 어둠 속으로 물러났습니다. 요원은 조명이 켜진 복도로 철수했습니다. 문 안에서는, 같은 구조 요청이 계속됐습니다.'),
        (8, '개체가 내쉬는 숨에는, 새로운 기억을 남기지 못하게 하는 물질이 섞여 있습니다. 색도 냄새도 없어, 들이마신 사실을 알아차리기 어렵습니다.'),
        (8, '오염된 공기를 벗어나도, 기억에 미치는 영향은 평균 삼십 분 더 이어집니다. 같은 문 앞에 돌아와도, 방금 지나온 길을 기억하지 못할 수 있습니다.'),
        (8, '요원이 살아서 나올 수 있었던 것은, 익숙한 목소리보다 끊긴 생체 신호를 믿었기 때문입니다. 문 너머의 목소리는, 끝내 멈추지 않았습니다.'),
    ]
    visuals = [
        ('목소리만 남은 문', '정전된 지하 격리동의 닫힌 기밀 철문과 좁은 관찰창 붉은 비상등 아래 빈 복도 문 안쪽은 완전한 어둠'),
        ('눈 없는 포식자', '어두운 격리실 안의 붉은 SCP939 전신 네 개의 다리와 발 등 가시 눈 없는 긴 머리 투명한 유리 너머 차가운 흰 복도'),
        ('실종된 동료를 찾는 요원', '마흔두 살 한국인 여성 요원이 남색 방호복 검은 조끼 장갑 부츠를 착용하고 닫힌 기밀문 앞에 서 있음 투명한 전면 마스크는 목에 걸고 있음 전신과 양발이 보임'),
        ('독립된 두 센서', '여성 요원의 장갑 낀 두 손과 휴대 단말기 클로즈업 두 개의 생체 신호 평평한 선 두 개가 붉게 표시됨 문이 뒤에 흐릿하게 보임'),
        ('기록 속의 자신', '전면 마스크를 밀착한 같은 여성 요원이 신체 카메라의 휴대 재생 화면을 보고 있음 화면 속에는 같은 닫힌 문과 손잡이에서 물러나는 자신의 장갑 낀 팔이 일인칭 시점으로 보임 의도적인 어깨 너머 상반신 구도'),
        ('입안에서 흘러나온 목소리', '닫힌 철문의 강화 관찰창 너머 눈도 눈구멍도 없는 붉은 포식자의 머리와 작은 긴 이빨 입이 조금 열려 있음 손이나 다리는 없는 의도된 머리 클로즈업'),
        ('빛이 켜진 복도로 철수', '마스크를 밀착한 같은 여성 요원이 흰색 비상 투광등이 켜진 복도로 물러남 전신과 양발이 완전히 보임 뒤의 닫힌 기밀문 안쪽에는 희미한 붉은 형체'),
        ('기억을 지우는 숨', '봉인된 격리 유리 뒤의 붉은 SCP939 두 개체 네 다리와 발이 자연스럽게 연결되고 전체 몸이 보임 공기는 맑고 연기나 안개가 없음 한 개체는 정면 다른 한 개체는 어둠 속 옆모습'),
    ]
    utterances = [{'id': index, 'shot': shot, 'voice': 'narrator', 'text': text, 'spoken': text.replace('SCP-939', '에스씨피 구삼구')} for index, (shot, text) in enumerate(rows, 1)]
    reference36 = base / 'scp_document/shorts/scp_662/references/voice_narrator_01.wav'
    reference37 = base / 'scp_document/shorts/scp_1507/references/voice_narrator_01.wav'
    digest = hashlib.sha256(reference36.read_bytes()).hexdigest()
    assert digest == hashlib.sha256(reference37.read_bytes()).hexdigest()
    assert digest == 'be21e2832ec20fc12b0f2d988d90c2c4db664ee681ad8fbbf852a972579ca4d4'
    for extension in ('wav', 'txt', 'json'):
        shutil.copy2(reference36.with_suffix('.' + extension), root / ('references/voice_narrator_ep36_37_01.' + extension))
    shutil.copy2(base / '.tools/production/field_files/common_01/scp_logo_01.png', root / 'references/scp_logo_01.png')
    p = {
        'episode': 38, 'revision': 5, 'episode_kind': '정규 쇼츠', 'scp_number': '939', 'english_title': 'With Many Voices', 'korean_title': '많은 목소리', 'object_class': 'Keter',
        'title': 'EP38 SCP 기밀 다큐멘터리 | SCP-939 With Many Voices 많은 목소리', 'subtitle': '죽은 동료의 구조 요청',
        'width': 1080, 'height': 1920, 'fps': 30, 'requested_duration_seconds': 140, 'ending_seconds': 5,
        'subtitle_size': 84, 'subtitle_baseline_reference_size': 42, 'safe_area': {'left': 100, 'right': 880, 'top': 300, 'bottom': 1220},
        'dialogue_explicitly_authorized': False, 'narration_only': True, 'engine': 'Qwen/Qwen3-TTS-12Hz-1.7B-Base',
        'voices': {'narrator': {'label': '나레이터', 'seed': 662, 'reference': 'references/voice_narrator_ep36_37_01.wav', 'reference_text': reference36.with_suffix('.txt').read_text(encoding='utf-8').strip(), 'reference_sha256': digest, 'continuous_text': 'audio/continuous/narrator_only_05.txt', 'continuous_audio': 'audio/continuous/scp939_narrator_only_05.mp3', 'engine': 'Qwen3-TTS 1.7B Base original EP36 EP37 reference and original generation defaults'}},
        'utterances': utterances,
        'shots': [{'id': index, 'title': title, 'visual': visual, 'image': f'images/shot_{index:02d}_05.png', 'clip': f'clips/revision_05/shot_{index:02d}_05.mp4'} for index, (title, visual) in enumerate(visuals, 1)],
        'exports': {'video': 'ep38_scp939_narration_05.mp4', 'thumbnail': 'thumbnail_ep38_scp939_05.png'}, 'audio_speed_processing': 1.0,
        'duration_policy': '약 2분 20초를 목표로 자연스러운 연속 발화 길이에 맞춰 편집하며 합성 후 속도 변경과 무음 채우기를 하지 않습니다',
        'voice_policy': '36화와 37화에서 사용한 동일한 원본 기준 음원만 사용합니다. 후속 합성 음원을 기준으로 다시 사용하지 않습니다. 원래 기본 합성 설정을 사용하고 전체 원고를 한 번에 녹음합니다. 등장인물 대사와 인물 목소리 연기를 넣지 않습니다.',
        'source_attribution': {'title': 'SCP-939 — With Many Voices', 'author': 'Adam Smascher and EchoFourDelta', 'url': 'https://scp-wiki.wikidot.com/scp-939', 'license': 'CC BY-SA 3.0'},
        'adaptation_note': '원작의 붉은 군집 포식자와 희생자 음성 모방, 독립 맥박계 두 개, 기억 형성 방해 물질과 노출 후 평균 삼십 분의 잔류 영향, 밝은 빛에 대한 기피를 바탕으로 한 창작 사건 재연입니다. 여성 구조 요원과 민석, 정전 뒤 잠긴 문 및 신체 카메라 기록은 각색입니다. 개체는 닫힌 문 안에 머뭅니다. 공기 중 기억 형성 방해 물질에는 색과 냄새가 없으며 연기나 안개로 표현하지 않습니다. 마스크를 밀착하기 전 초기 노출이 발생합니다.',
        'continuity': '복구된 세계의 공식 달력 2026년 이후의 사건이며 이전 사건 기록은 보존됩니다.',
        'source_script_file': 'source_script_05.txt', 'timing_file': '.production/revision_05/timeline_01.json',
        'baseline_comparison': {'ep36_reference_sha256': digest, 'ep37_reference_sha256': digest, 'selected_reference_sha256': digest, 'all_three_identical': True, 'generation_defaults': '36화와 37화처럼 non_streaming_mode 및 temperature를 별도 덮어쓰지 않습니다', 'long_form_difference': '한 번의 연속 합성을 위해 원문 전체를 한 번에 전달하고 max_new_tokens는 2048로 사용합니다', 'direct_audio_listening': False},
    }
    for shot in p['shots']:
        record_path = root / f"prompts/image_records/{shot['id']:02d}_05.json"
        if record_path.exists():
            record = json.loads(record_path.read_text(encoding='utf-8'))
            shot['image'] = record.get('selected_image', shot['image'])
    source = p['title'] + '\n남성 나레이션 전용 · 약 2분 20초 · EP36 EP37 원본 음색 · Qwen3-TTS\n\n'
    for shot in p['shots']:
        source += f"SCENE {shot['id']:02d} {shot['title']}\n화면: {shot['visual']}\n\n"
        source += '\n\n'.join(u['text'] for u in utterances if u['shot'] == shot['id']) + '\n\n'
    source += '고정 엔딩\n흰색 SCP 로고\nSCP-939\nWITH MANY VOICES\nOBJECT CLASS: KETER\nSECURE. CONTAIN. PROTECT.\n확보. 격리. 보호.\n\n썸네일 문구\nSCP-939\n죽은 동료가\n부르고 있다\n'
    (root / 'source_script_05.txt').write_text(source, encoding='utf-8')
    (root / 'narration_script_05.txt').write_text('\n\n'.join(u['text'] for u in utterances) + '\n', encoding='utf-8')
    (root / p['voices']['narrator']['continuous_text']).write_text('\n\n'.join(u['spoken'] for u in utterances) + '\n', encoding='utf-8')
    p['source_sha256'] = hashlib.sha256((root / 'source_script_05.txt').read_bytes()).hexdigest()
    (root / 'project_05.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP38 나레이션 전용 원고와 원본 기준 음색을 준비하는 단계 :: ', sum(len(u['spoken']) for u in utterances), digest, flush=True)

if args.stage == 'voice':
    p = json.loads((root / 'project_05.json').read_text(encoding='utf-8'))
    voice = p['voices']['narrator']
    output = root / voice['continuous_audio']
    reference = root / voice['reference']
    assert hashlib.sha256(reference.read_bytes()).hexdigest() == voice['reference_sha256']
    if not output.exists():
        command = [str(base / '.tools/qwen3/Scripts/python.exe'), '-X', 'utf8', str(base / '.tools/production/qwen3_narrate_01.py'), '--text-file', str(root / voice['continuous_text']), '--output', str(output), '--reference-audio', str(reference), '--reference-text', str(reference.with_suffix('.txt')), '--local-only', '--seed', str(voice['seed'])]
        print('36화와 37화 원본 기준 음색으로 전체를 연속 합성하는 단계 :: ', voice['reference_sha256'], flush=True)
        subprocess.run(command, cwd=base, check=True)
    work = base / '.tools/qwen3_runs' / output.stem
    shutil.copy2(work / 'narration.wav', output.with_suffix('.wav'))
    shutil.copy2(work / 'generation.json', output.with_suffix('.json'))
    metadata = json.loads(output.with_suffix('.json').read_text(encoding='utf-8'))
    assert metadata['model'] == 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'
    assert metadata['generation_settings'] == {}
    assert metadata['post_synthesis_speed_change'] is False
    (root / '.production/revision_05/baseline_reference_01.json').write_text(json.dumps(p['baseline_comparison'], ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('원래 기준 음색의 연속 녹음과 실제 Qwen3 기록을 보관하는 단계 :: ', metadata['duration_seconds'], flush=True)
