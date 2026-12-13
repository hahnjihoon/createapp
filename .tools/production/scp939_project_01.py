import hashlib
import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_939_ep38'
for folder in ('audio/continuous', 'references', 'images', 'clips', 'exports', 'prompts/image_records', '.production'):
    (root / folder).mkdir(parents=True, exist_ok=True)

rows = [
    (1, 'victim', '문 좀 열어 주세요. 안에 갇혔어요.'),
    (1, 'narrator', '격리동의 전원이 끊긴 뒤, 잠긴 문 안에서 구조 요청이 들렸습니다.'),
    (2, 'agent', '민석 씨, 들리세요? 문에서 조금만 물러나세요.'),
    (2, 'victim', '다쳤어요. 혼자서는, 나갈 수가 없어요.'),
    (2, 'narrator', '분명 함께 근무하던 동료의 목소리였습니다.'),
    (3, 'narrator', '동료의 맥박은, 영이었습니다. 독립된 두 센서가, 모두 같은 결과를 보냈습니다.'),
    (3, 'agent', '이상하네요. 이 문, 아까도 본 것 같은데요.'),
    (4, 'narrator', '요원은 비상 마스크를 썼지만, 이 복도에 들어온 순간은 기억하지 못했습니다.'),
    (4, 'narrator', '몸에 달린 카메라를 되돌리자, 같은 문 앞에서 같은 목소리를 듣던 자신이 나타났습니다.'),
    (4, 'agent', '생체 신호 소실 확인. 이 문은, 절대 열면 안 됩니다.'),
    (5, 'narrator', '기록 속에서는 물러났지만, 지금은 다시 문을 열려 하고 있었습니다.'),
    (5, 'victim', '문 좀 열어 주세요. 안에 갇혔어요.'),
    (5, 'agent', '민석 씨라면, 제 이름을 말해 보세요.'),
    (5, 'victim', '다쳤어요. 혼자서는, 나갈 수가 없어요.'),
    (6, 'narrator', '대답은 돌아오지 않았습니다. 관찰창에, 눈이 없는 붉은 머리가 비쳤습니다. 사람의 목소리가, 그 턱에서 흘러나왔습니다.'),
    (7, 'agent', '관제실, 구조 요청 취소합니다. 조명 확보하고, 철수하겠습니다.'),
    (7, 'narrator', '투광등이 켜지자, 형체가 어둠 속으로 물러났습니다. 요원은, 밝은 복도로 빠져나왔습니다.'),
    (8, 'narrator', '이 개체는, 케테르 등급의 SCP-939입니다. 눈이 없는 붉은 포식자로, 무리를 지어 움직입니다.'),
    (8, 'narrator', '희생자의 목소리로, 다음 먹잇감을 유인합니다. 음성 분석으로도, 원래 목소리와 구별할 수 없습니다.'),
    (9, 'narrator', '내쉬는 숨은, 새로운 기억의 형성을 방해합니다. 노출이 끝나도, 영향은 평균 삼십 분 더 이어집니다.'),
    (9, 'narrator', '밝은 빛은 피합니다. 하지만 목소리가 들린다고, 생존자가 있는 것은 아닙니다.'),
    (10, 'narrator', '닫힌 문 너머에서, 마지막으로 그 동료의 목소리가 들렸습니다.'),
    (10, 'victim', '문 좀 열어 주세요.'),
]
shots = [
    ('문 너머의 구조 요청', '정전된 격리동 복도의 잠긴 관찰창 문 붉은 비상등 작은 창 너머는 완전한 어둠 인물과 개체는 보이지 않음'),
    ('동료의 목소리', '한국인 여성 구조 요원이 밀폐형 비상 마스크와 남색 방호복을 입고 잠긴 문 앞에서 듣는 전신 양발이 보임'),
    ('두 개의 맥박 센서', '여성 요원의 장갑 낀 손과 손목 통신 단말기 두 개의 독립 생체 신호 표시 화면 의도된 손 클로즈업'),
    ('자신이 남긴 기록', '여성 요원 어깨 너머 신체 카메라 기록을 확인하는 휴대 단말기 재생 화면에는 같은 문 앞 자신의 모습'),
    ('같은 목소리 같은 문', '여성 요원 옆얼굴과 닫힌 문 관찰창 어둠에 귀 기울이며 잠금장치에서 손을 떼는 의도된 상반신'),
    ('관찰창의 붉은 머리', '밀폐 관찰창 안쪽에 드러난 눈 없는 붉은 포식자 머리 매끈한 피부 눈구멍이 전혀 없음 희미한 붉은 긴 이빨'),
    ('밝은 쪽으로 철수', '여성 요원이 비상 투광등이 켜진 복도 출구로 물러남 전신 양발이 완전히 보이고 문 안의 개체는 문 밖으로 나오지 않음'),
    ('많은 목소리', '어두운 격리 관찰실의 붉은 SCP939 두 개체 전신 네 다리 발끝과 등 가시가 모두 보임 밝은 바깥 복도와 격리 유리'),
    ('기억을 남기지 않는 숨', '격리실 유리 뒤 붉은 SCP939 한 개체의 옆모습 전신 몸통과 네 발이 자연스럽게 연결됨 깨끗한 공기 기억 물질을 연기나 색으로 표현하지 않음'),
    ('열리지 않은 문', '밝은 대피 복도 끝 단단히 닫힌 기밀문 인물 없이 빈 공간 관찰창 내부는 다시 어둡고 희미한 붉은 윤곽만 남음'),
]
utterances = []
for i, (shot, voice, text) in enumerate(rows, 1):
    spoken = text.replace('SCP-939', '에스씨피 구삼구')
    utterances.append({'id': i, 'shot': shot, 'voice': voice, 'text': text, 'spoken': spoken})

previous = json.loads((base / 'scp_document/shorts/scp_662/project_01.json').read_text(encoding='utf-8'))
voices = {
    'narrator': dict(previous['voices']['narrator'], label='나레이터'),
    'victim': dict(previous['voices']['agent'], label='문 안의 목소리'),
    'agent': {'label': '구조 요원', 'reference_origin': 'scp_458_ep20_5/references/voice_researcher_01.wav'},
}
for role, origin, original_role in (
    ('narrator', 'scp_662', 'narrator'),
    ('victim', 'scp_662', 'agent'),
    ('agent', 'scp_458_ep20_5', 'researcher'),
):
    for ext in ('wav', 'txt', 'json'):
        shutil.copy2(base / f'scp_document/shorts/{origin}/references/voice_{original_role}_01.{ext}', root / f'references/voice_{role}_01.{ext}')
    voices[role]['reference'] = f'references/voice_{role}_01.wav'
    version = '02' if role == 'narrator' else '01'
    voices[role]['continuous_text'] = f'audio/continuous/{role}_full_{version}.txt'
    voices[role]['continuous_audio'] = f'audio/continuous/scp939_{role}_full_{version}.mp3'
    voices[role]['reference_sha256'] = hashlib.sha256((root / voices[role]['reference']).read_bytes()).hexdigest()
    (root / voices[role]['continuous_text']).write_text('\n\n'.join(u['spoken'] for u in utterances if u['voice'] == role) + '\n', encoding='utf-8')

shot_rows = []
for i, (title, visual) in enumerate(shots, 1):
    shot_rows.append({'id': i, 'title': title, 'visual': visual, 'image': f'images/shot_{i:02d}_01.png', 'clip': f'clips/shot_{i:02d}_01.mp4'})

p = {
    'episode': 38, 'episode_kind': '정규 쇼츠', 'scp_number': '939', 'english_title': 'With Many Voices', 'korean_title': '많은 목소리',
    'title': 'EP38 SCP 기밀 다큐멘터리 | SCP-939 With Many Voices 많은 목소리',
    'subtitle': '죽은 동료가 문을 열어 달라고 합니다',
    'width': 1080, 'height': 1920, 'fps': 30, 'requested_duration_seconds': 140, 'ending_seconds': 5,
    'subtitle_size': 84, 'subtitle_baseline_reference_size': 42, 'subtitle_scale_policy': '2026-12-10 확정한 2배 크기를 유지하며 더 이상 배수로 확대하지 않습니다.',
    'safe_area': {'left': 100, 'right': 880, 'top': 300, 'bottom': 1220},
    'dialogue_explicitly_authorized': True, 'engine': 'Qwen3-TTS 1.7B Base voice clone', 'voices': voices, 'utterances': utterances, 'shots': shot_rows,
    'exports': {'video': 'ep38_scp939_01.mp4', 'thumbnail': 'thumbnail_ep38_scp939_01.png'},
    'audio_speed_processing': 1.0,
    'duration_policy': '2분 20초 전후를 목표로 전체 연속 녹음의 실제 길이에 맞춰 편집합니다. 합성 후 가속 감속과 분량 채우기용 무음을 적용하지 않습니다.',
    'voice_policy': '승인된 중후한 남성 나레이터와 인물별 기준 음색을 고정합니다. 화자별 전체 원고를 한 번에 연속 합성하며 문장별 합성을 하지 않습니다. 대화 순서 배치 시 원음의 문장 끝 받침과 지정 쉼표의 쉼을 보존합니다.',
    'source_attribution': {'title': 'SCP-939', 'author': 'Adam Smascher and EchoFourDelta', 'url': 'https://scp-wiki.wikidot.com/scp-939', 'license': 'CC BY-SA 3.0'},
    'adaptation_note': '원작의 눈 없는 붉은 군집 포식자, 희생자 음성 모방, 독립 맥박계 두 개, 기억 형성 방해 물질과 평균 30분의 잔류 영향, 밝은 빛에 대한 기피를 바탕으로 구성한 창작 사건 재연입니다. 민석이라는 동료와 여성 구조 요원, 정전 뒤 잠긴 문과 신체 카메라 기록은 이번 영상의 각색입니다. 질문에 답하지 못하는 장면은 발화 이해 여부가 미확인인 원작과 충돌하지 않도록 동일한 구조 요청의 반복으로 묘사합니다.',
    'continuity': '복구된 세계의 공식 달력 2026년 이후 사건입니다. 939는 잠긴 문 내부에 머무르며 문을 열거나 물리적으로 통과하지 않습니다. 투광등은 후반 철수 때 켜집니다. 기억 영향은 마스크 착용 뒤에도 즉시 사라지지 않습니다.',
}
source = p['title'] + '\n부제: ' + p['subtitle'] + '\n\n1080×1920 9:16 30FPS H.264/AAC 50MB 이내\n목표 약 2분 20초\n사건과 대화를 먼저 전개하고 뒤에서 개체의 특성을 짧게 설명합니다\n\n'
for shot in shot_rows:
    source += f"SCENE {shot['id']:02d} {shot['title']}\n화면: {shot['visual']}\n\n"
    for u in utterances:
        if u['shot'] == shot['id']:
            source += voices[u['voice']]['label'] + '\n' + u['text'] + '\n\n'
source += '고정 엔딩\n흰색 SCP 로고\nSCP-939\nWITH MANY VOICES\nOBJECT CLASS: KETER\nKETER는 붉은색\nSECURE. CONTAIN. PROTECT.\n확보. 격리. 보호.\n\n썸네일\nSCP 기밀 다큐멘터리\nEP38\nSCP-939\n많은 목소리\n죽은 동료의 목소리\n'
(root / 'source_script_01.txt').write_text(source, encoding='utf-8')
p['source_sha256'] = hashlib.sha256((root / 'source_script_01.txt').read_bytes()).hexdigest()
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join(voices[u['voice']]['label'] + '\n' + u['text'] for u in utterances) + '\n', encoding='utf-8')
shutil.copy2(base / '.tools/production/field_files/common_01/scp_logo_01.png', root / 'references/scp_logo_01.png')
(root / 'prompts/character_plan_01.json').write_text(json.dumps({
    'agent': 'Korean woman age 42, black hair neatly tied low, mature calm features, navy sealed protective coverall, charcoal tactical vest, chest camera, black gloves and boots, transparent full-face emergency respirator. Same woman and identical equipment in every shot. Full standing body and both feet inside the central composition whenever not a deliberate closeup.',
    'scp939': 'Nonhuman quadrupedal pack predator, translucent deep red smooth moist skin, elongated blind head with absolutely no eyes and no eye sockets, large jaw with long faint red luminous teeth, low dorsal ridge with narrow spines, four anatomically joined limbs with clawed feet. No fur, no dog face, no human torso, no glowing eyes, no gore.',
    'location': 'Industrial subterranean bio-containment corridor, steel airtight door with narrow reinforced observation glass, damp concrete, blackout emergency red practical lighting, later cool white emergency floodlights. Portrait 9:16 full composition. No fake letterboxing or grid.'
}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('EP38 대본과 화자별 연속 원고를 준비하는 단계 :: ', len(utterances), sum(len(u['spoken']) for u in utterances), flush=True)
for role in voices:
    print('화자별 원고 분량을 확인하는 단계 :: ', role, sum(len(u['spoken']) for u in utterances if u['voice'] == role), flush=True)
