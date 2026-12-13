import hashlib
import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_529_ep40'
for folder in ['audio', 'references', 'images', 'exports', 'prompts', '.production', '.production/review']:
    (root / folder).mkdir(parents=True, exist_ok=True)

rows = [
    (1, 'narrator', '몸의 절반이 없어도, 멀쩡히 살아가는 고양이가 있습니다.', ['몸의 절반이 없어도', '멀쩡히 살아가는 고양이가 있습니다']),
    (1, 'narrator', 'SCP-529, 반쪽고양이 조시입니다. 회색 얼룩무늬의 작은 암컷입니다. 갈비뼈 뒤에서 몸이 끝납니다.', ['SCP529', '반쪽고양이 조시입니다', '회색 얼룩무늬의 작은 암컷입니다', '갈비뼈 뒤에서 몸이 끝납니다']),
    (2, 'agent', '나머지 반쪽은 어디 있나요?', ['나머지 반쪽은 어디 있나요']),
    (2, 'researcher', '검사해 봐도, 그 자리는 비어 있습니다.', ['검사해 봐도', '그 자리는 비어 있습니다']),
    (2, 'narrator', '새까만 단면에는, 상처나 내부 장기가 보이지 않습니다. 검은 면은 만지면 살짝 눌리기도 합니다. 투명한 뒷몸이 숨어 있는 것도 아닙니다.', ['새까만 단면에는', '상처나 내부 장기가', '보이지 않습니다', '검은 면은 만지면', '살짝 눌리기도 합니다', '투명한 뒷몸이', '숨어 있는 것도 아닙니다']),
    (2, 'narrator', '그런데도 조시는 건강합니다. 두 앞발로 걷고, 평범하게 밥을 먹습니다.', ['그런데도 조시는 건강합니다', '두 앞발로 걷고', '평범하게 밥을 먹습니다']),
    (3, 'narrator', '다정하게 반응하다가도, 싫으면 발톱을 세웁니다. 할퀸 자국에는 이상이 없었습니다.', ['다정하게 반응하다가도', '싫으면 발톱을 세웁니다', '할퀸 자국에는 이상이 없었습니다']),
    (3, 'narrator', '재단은 조시를 가두지 않고, 시설 아래층을 자유롭게 돌아다니도록 했습니다.', ['재단은 조시를 가두지 않고', '시설 아래층을 자유롭게', '돌아다니도록 했습니다']),
    (4, 'narrator', '다만, 꼭 지켜야 할 규칙이 있습니다.', ['다만 꼭 지켜야 할 규칙이 있습니다']),
    (4, 'agent', '치즈 한 조각쯤은 괜찮겠죠?', ['치즈 한 조각쯤은 괜찮겠죠']),
    (4, 'researcher', '안 됩니다. 치즈는 금지입니다.', ['안 됩니다 치즈는 금지입니다']),
    (4, 'narrator', '조시는 치즈를 좋아하지만, 충분히 받지 못하면 괴로워합니다. 그래서 치즈를 주면 안 됩니다.', ['조시는 치즈를 좋아하지만', '충분히 받지 못하면', '괴로워합니다', '그래서 치즈를 주면 안 됩니다']),
    (4, 'narrator', '조시의 등급은 안전입니다. 몸이 반쪽이어도, 조시에게 필요한 것은 평범한 고양이의 하루였습니다.', ['조시의 등급은 안전입니다', '몸이 반쪽이어도', '조시에게 필요한 것은', '평범한 고양이의 하루였습니다']),
]
utterances = []
for index, (shot, voice, text, chunks) in enumerate(rows, 1):
    utterances.append({'id': index, 'shot': shot, 'voice': voice, 'text': text, 'spoken': text.replace('SCP-529', '에스씨피 오이구'), 'caption_chunks': chunks})
voices = {
    'narrator': {'label': '나레이터', 'seed': 35, 'reference_text': '기록을 확인했습니다.', 'approval': '2026-12-12 사용자가 이 PC에서 만든 중후한 남성 샘플 음색 사용을 명시적으로 승인했습니다.'},
    'agent': {'label': '여성 요원', 'seed': 40529, 'reference_text': '절차를 먼저 확인하겠습니다.', 'description': 'A native Korean woman around thirty with a clear, natural mid-range voice. Speak politely, calmly, and conversationally, like a thoughtful junior field researcher. Even volume, subtle curiosity, short natural breaths, no announcer cadence, no dramatic acting, no whispering.'},
    'researcher': {'label': '남성 연구원', 'seed': 40530, 'reference_text': '확인된 결과만 말씀드리겠습니다.', 'description': 'A native Korean man around forty with an ordinary, slightly dry medium baritone, clearly distinct from an elderly deep narrator. Calm, concise, polite everyday explanation with natural breaths. No theatrical acting, no fear, no booming bass, no announcer cadence.'},
}
for name, config in voices.items():
    config['continuous_audio'] = f'audio/{name}_continuous_02.wav' if name == 'narrator' else f'audio/{name}_continuous_01.wav'
    config['reference_audio'] = f'references/voice_{name}_01.wav'
    config['reference_transcript'] = f'references/voice_{name}_01.txt'
    whole = '\n\n'.join(row['spoken'] for row in utterances if row['voice'] == name)
    (root / f'audio/{name}_script_01.txt').write_text(whole + '\n', encoding='utf-8')
reference = base / '.tools/qwen3_runs/setup_voice_sample_01'
shutil.copy2(reference / 'narration.wav', root / voices['narrator']['reference_audio'])
shutil.copy2(reference / 'narration.txt', root / voices['narrator']['reference_transcript'])
shutil.copy2(reference / 'generation.json', root / 'references/voice_narrator_origin_01.json')
shots = [
    {'id': 1, 'title': '절반만 있는 고양이', 'image': 'images/shot_01_01.png'},
    {'id': 2, 'title': '투명한 몸이 아닙니다', 'image': 'images/shot_02_01.png'},
    {'id': 3, 'title': '평범한 고양이의 하루', 'image': 'images/shot_03_01.png'},
    {'id': 4, 'title': '치즈는 금지입니다', 'image': 'images/shot_04_01.png'},
]
p = {'episode': 40, 'scp_number': '529', 'title': 'EP40 SCP 기밀 다큐멘터리 | SCP-529 Josie the Half-Cat 반쪽고양이 조시', 'requested_duration_seconds': 90, 'width': 1080, 'height': 1920, 'fps': 30, 'ending_seconds': 4, 'voices': voices, 'utterances': utterances, 'shots': shots, 'caption_font_size': 84, 'caption_baseline_size': 42, 'caption_safe_area': [100, 1220, 880, 1610], 'source': {'title': 'SCP-529', 'author': 'Unknown Author', 'url': 'https://scp-wiki.wikidot.com/scp-529', 'korean_url': 'https://scpko.wikidot.com/scp-529', 'korean_translator': 'Dr Devan', 'license': 'CC BY-SA 3.0'}, 'adaptation_note': '요원과 연구원의 대화 및 장면 배치는 원작 설정에 기반한 재연입니다. 원작의 사진은 사용하지 않습니다.', 'post_synthesis_speed_change': False, 'direct_audio_listening': False, 'exports': {'video': 'EP40_SCP529_01.mp4', 'thumbnail': 'EP40_SCP529_thumbnail_01.png'}}
p['exports'].update({'video': 'EP40_SCP529_02.mp4', 'subtitles_ass': 'subtitles_02.ass', 'subtitles_srt': 'subtitles_02.srt'})
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
script = 'EP40 SCP-529 반쪽고양이 조시\n목표 약 1분 30초 / 1080×1920 / 30FPS\n\n'
for shot in shots:
    script += f"SCENE {shot['id']:02d} · {shot['title']}\n"
    for row in utterances:
        if row['shot'] == shot['id']:
            script += voices[row['voice']]['label'] + ' :: ' + row['text'] + '\n'
    script += '\n'
script += '고정 엔딩 4초\nSCP-529\nJOSIE THE HALF-CAT\nOBJECT CLASS: SAFE\nSECURE. CONTAIN. PROTECT.\n확보. 격리. 보호.\n\n썸네일 문구\n몸은 반쪽인데\n멀쩡합니다\n'
(root / 'source_script_01.txt').write_text(script, encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join(voices[row['voice']]['label'] + '\n' + row['spoken'] for row in utterances) + '\n', encoding='utf-8')
(root / 'source_attribution_01.txt').write_text('원작: SCP-529\n저자: Unknown Author\nhttps://scp-wiki.wikidot.com/scp-529\n한국어 참고: https://scpko.wikidot.com/scp-529 (Dr Devan 번역)\n원작 및 본 각색 영상: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n장면 이미지: 내장 image_gen으로 새로 생성\n요원·연구원 대화와 장면 구성은 각색입니다\n', encoding='utf-8')
upload = p['title'] + '\n\n몸의 절반이 없는데도 건강하게 지내는 고양이 조시가 있습니다.\n재단 안을 자유롭게 돌아다니는 조시에게, 직원들이 치즈를 주면 안 되는 이유를 확인합니다.\n\n#SCP #SCP529 #반쪽고양이 #조시 #SCP기밀다큐멘터리 #Shorts\n'
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
print('EP40 제작 원고를 준비하는 단계 :: ', {name: len((root / f'audio/{name}_script_01.txt').read_text(encoding='utf-8')) for name in voices}, flush=True)
