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
root = base / 'scp_document/shorts/scp_7179_ep39'

if args.stage == 'prepare':
    for folder in ('audio/continuous', 'references', 'images', 'clips/revision_01', 'exports', 'prompts/image_records', '.production/revision_01'):
        (root / folder).mkdir(parents=True, exist_ok=True)
    rows = [
        (1, '죽은 뒤, 완벽한 섬에서 눈을 뜬다면 어떨까요. 세이프 등급의 SCP-7179는, 죽은 사람의 의식이 도착하는 공간입니다.'),
        (1, '따뜻한 바다와 작은 섬, 먹을 것과 집이 있습니다. 아픈 몸도 건강해집니다. 하지만 이곳에는, 밤이 오지 않습니다. 세이프 등급인 이유는, 재단이 따로 가둬 둘 필요가 없기 때문입니다.'),
        (2, '재단은 암을 앓던 서른네 살 남성, 폴 히들스턴의 의식에 관측 장치를 연결했습니다. 그가 숨진 뒤 도착한 곳도, 같은 섬이었습니다. 장치가 보내오는 기록은, 그가 죽은 뒤에도 끊기지 않았습니다.'),
        (3, '집에 살던 세 여성은, 폴이 원하는 대로만 행동했습니다. 스스로 바라는 일이나, 자기 생각은 없었습니다.'),
        (3, '삼 년이 지나자, 대화는 더 이상 위로가 되지 못했습니다. 그는 섬을 떠나기로 했습니다.'),
        (4, '육 년째, 나무로 뗏목을 만들어 바다로 나갔습니다. 그런데 끝까지 나아가면, 섬의 반대편으로 돌아왔습니다. 방향을 바꿔도, 결과는 같았습니다.'),
        (5, '돌아온 그는 요리를 배웠습니다. 농장을 가꾸고, 새로운 음식을 만들었습니다. 무언가를 익히는 동안에는, 살아갈 이유가 생겼습니다.'),
        (6, '이번에는 집을 짓기 시작했습니다. 백 년이 지나고, 수백 년이 흘렀습니다. 섬을 건물로 채운 뒤에는, 허물고 다시 지었습니다.'),
        (6, '하지만 할 수 있는 일을 모두 해도, 시간은 끝나지 않았습니다. 수천 년 뒤, 그는 더 이상 무엇을 해야 할지 알지 못했습니다.'),
        (7, '이곳에서는 죽음으로도 벗어날 수 없었습니다. 몸이 망가져도, 오랜 시간이 지나면 다시 회복됐습니다. 재단은 그를 볼 수 있었지만, 말을 전하거나 데려올 수는 없었습니다.'),
        (8, '삼백억 년이 흐른 뒤에도, 태양은 같은 자리에 있었습니다. 마침내 그는, 아무것도 하지 않게 됐습니다.'),
        (8, '기록은 그 뒤로도 이어졌습니다. 상상할 수 없는 시간이 지난 뒤, 마지막 문장이 남았습니다. 영원의 일 초가, 지났습니다.'),
    ]
    visuals = [
        ('밤이 없는 낙원', '고요한 열대 바다 중앙의 작은 섬과 단층 목조 해변 집 수직 정오 햇빛 파도와 바람 없는 수면 인물 없는 세로 항공 원경'),
        ('폴 히들스턴의 도착', '서른네 살 백인 남성 폴이 밝은 해변에 서서 건강한 자신의 손을 내려다봄 베이지색 티셔츠 짙은 회색 린넨 바지 맨발 전신 두 발과 손이 모두 정상적으로 보임'),
        ('뜻이 없는 환대', '목조 해변 집의 현관 앞 폴과 성인 여성 세 명이 거리를 두고 서 있음 단정한 여름 평상복 무표정한 공손함 자연스러운 서 있는 자세 다리와 발이 모두 보임'),
        ('돌아오는 바다', '나무 뗏목 위의 폴 바다에서 바라본 같은 섬과 같은 집 뗏목 위의 전신과 두 발 노를 잡은 두 손이 정상적으로 보임 완전히 잔잔한 바다'),
        ('삶을 채우는 일', '해변 집 밖 목재 조리대 옆에서 과일 요리를 준비하는 폴 한 손은 그릇 옆에 두고 다른 손으로 나무 숟가락을 잡음 양다리와 발이 모두 보이는 여유 있는 세로 구도 작은 밭과 빈 가축 울타리'),
        ('수백 년의 건축', '같은 열대 섬을 채운 수수한 다층 목조 건물과 쌓아 놓은 목재 폴은 건물 사이 중앙 통로에 작게 서 있음 전신과 맨발이 모두 보임 폐허나 첨단 도시가 아닌 인간이 세운 목조 마을'),
        ('구조할 수 없는 관측', '어두운 재단 관측실 사람 없이 책상과 화면만 보임 화면 속 섬의 같은 폴 얼굴과 어깨를 의도적으로 가까이 보여 줌 나이가 들지 않은 지친 표정 화면에 의미 없는 글자나 숫자를 넣지 않음'),
        ('영원의 일 초', '영원한 정오의 같은 해변 폴이 모래 위 낮은 목재 의자에 앉아 먼 바다를 보고 있음 엉덩이와 의자와 허벅지 무릎 양 종아리 맨발이 자연스럽게 연결됨 손은 무릎 위에 편안히 놓임 뒤에는 목조 마을 일부'),
    ]
    utterances = [{'id': index, 'shot': shot, 'voice': 'narrator', 'text': text, 'spoken': text.replace('SCP-7179', '에스씨피 칠일칠구')} for index, (shot, text) in enumerate(rows, 1)]
    old = base / 'scp_document/shorts/scp_939_ep38/references/revision_03/narrator_approved_early_01.wav'
    for extension in ('wav', 'txt'):
        shutil.copy2(old.with_suffix('.' + extension), root / ('references/narrator_approved_01.' + extension))
    shutil.copy2(base / '.tools/production/field_files/common_01/scp_logo_01.png', root / 'references/scp_logo_01.png')
    p = {
        'episode': 39, 'episode_kind': '정규 쇼츠', 'scp_number': '7179', 'english_title': 'E is for Eternity', 'korean_title': '영원', 'object_class': 'Safe',
        'title': 'EP39 SCP 기밀 다큐멘터리 | SCP-7179 E is for Eternity 영원', 'subtitle': '끝나지 않는 낙원',
        'width': 1080, 'height': 1920, 'fps': 30, 'requested_duration_seconds': 150, 'ending_seconds': 5,
        'subtitle_size': 84, 'subtitle_baseline_reference_size': 42, 'safe_area': {'left': 100, 'right': 880, 'top': 300, 'bottom': 1220},
        'dialogue_explicitly_authorized': False, 'narration_only': True, 'engine': 'Qwen/Qwen3-TTS-12Hz-1.7B-Base',
        'voices': {'narrator': {'label': '나레이터', 'seed': 7179393, 'reference': 'references/narrator_approved_01.wav', 'reference_text': (root / 'references/narrator_approved_01.txt').read_text(encoding='utf-8').strip(), 'reference_sha256': hashlib.sha256(old.read_bytes()).hexdigest(), 'continuous_text': 'audio/continuous/narrator_full_03.txt', 'continuous_audio': 'audio/continuous/scp7179_narrator_full_03.mp3', 'engine': 'Qwen3-TTS 1.7B Base approved early narrator reference full text non-streaming'}},
        'utterances': utterances,
        'shots': [{'id': index, 'title': title, 'visual': visual, 'image': f'images/shot_{index:02d}_01.png', 'clip': f'clips/revision_01/shot_{index:02d}_01.mp4'} for index, (title, visual) in enumerate(visuals, 1)],
        'exports': {'video': 'ep39_scp7179_01.mp4', 'thumbnail': 'thumbnail_ep39_scp7179_01.png'}, 'audio_speed_processing': 1.0,
        'duration_policy': '약 2분 30초를 목표로 자연스러운 연속 발화 길이에 맞춰 편집하며 합성 후 음성 속도 변경과 무음 채우기를 하지 않습니다',
        'voice_policy': '등장인물 대사 없이 승인된 기준 음색의 남성 나레이션 하나를 사용하고 전체 원고를 한 번에 연속 합성합니다',
        'source_attribution': {'title': 'SCP-7179 — E is for Eternity', 'author': 'Calibold', 'url': 'https://scp-wiki.wikidot.com/scp-7179', 'license': 'CC BY-SA 3.0'},
        'adaptation_note': '원작의 Safe 등급과 사후 공간, 멈춘 정오, 나갈 수 없는 바다, 폴 히들스턴의 관측 기록을 바탕으로 한 축약 재연입니다. 공간 안팎의 시간은 다르게 흐릅니다. 원작의 성적 내용과 약물 및 신체 훼손의 구체적인 묘사는 영상에 사용하지 않습니다. 관측실과 인물 외모 및 의상은 시각화 각색입니다. 재단에서 사후 공간으로 말을 전달하거나 구조할 수 있는 것으로 묘사하지 않습니다.',
        'continuity': '복구된 세계의 공식 달력 2026년 이후 재단이 검토하는 보존 관측 기록입니다. 사후 공간의 긴 시간은 현실 세계의 달력을 전진시키지 않습니다.',
        'source_script_file': 'source_script_01.txt', 'timing_file': '.production/revision_01/timeline_01.json',
    }
    source = p['title'] + '\n남성 나레이션 전용 · 약 2분 30초 · Qwen3-TTS\n\n'
    for shot in p['shots']:
        source += f"SCENE {shot['id']:02d} {shot['title']}\n화면: {shot['visual']}\n\n"
        source += '\n\n'.join(u['text'] for u in utterances if u['shot'] == shot['id']) + '\n\n'
    source += '고정 엔딩\n흰색 SCP 로고\nSCP-7179\nE IS FOR ETERNITY\nOBJECT CLASS: SAFE\nSECURE. CONTAIN. PROTECT.\n확보. 격리. 보호.\n\n썸네일 문구\nSCP-7179\n죽어도\n끝나지 않는다\n'
    (root / 'source_script_01.txt').write_text(source, encoding='utf-8')
    (root / 'narration_script_01.txt').write_text('\n\n'.join(u['text'] for u in utterances) + '\n', encoding='utf-8')
    (root / p['voices']['narrator']['continuous_text']).write_text('\n\n'.join(u['spoken'] for u in utterances) + '\n', encoding='utf-8')
    p['source_sha256'] = hashlib.sha256((root / 'source_script_01.txt').read_bytes()).hexdigest()
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP39 나레이션 전용 대본을 준비하는 단계 :: ', sum(len(u['spoken']) for u in utterances), len(utterances), flush=True)

if args.stage == 'voice':
    p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    voice = p['voices']['narrator']
    output = root / voice['continuous_audio']
    if not output.exists():
        command = [str(base / '.tools/qwen3/Scripts/python.exe'), '-X', 'utf8', str(base / '.tools/production/qwen3_narrate_01.py'), '--text-file', str(root / voice['continuous_text']), '--output', str(output), '--reference-audio', str(root / voice['reference']), '--reference-text', str(root / 'references/narrator_approved_01.txt'), '--local-only', '--seed', str(voice['seed']), '--non-streaming', '--temperature', '.6', '--subtalker-temperature', '.6']
        print('Qwen3로 남성 나레이션 전체를 한 번에 합성하는 단계 :: ', voice['engine'], flush=True)
        subprocess.run(command, cwd=base, check=True)
    work = base / '.tools/qwen3_runs' / output.stem
    shutil.copy2(work / 'narration.wav', output.with_suffix('.wav'))
    shutil.copy2(work / 'generation.json', output.with_suffix('.json'))
    meta = json.loads(output.with_suffix('.json').read_text(encoding='utf-8'))
    assert meta['model'] == 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'
    assert meta['generation_settings']['non_streaming_mode'] is True
    assert meta['post_synthesis_speed_change'] is False
    print('연속 나레이션과 Qwen3 생성 기록을 보관하는 단계 :: ', meta['duration_seconds'], flush=True)
