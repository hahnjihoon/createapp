import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_6717'
for folder in ['audio', 'images', 'references', 'prompts', 'exports', '.production/tools']:
    (root / folder).mkdir(parents=True, exist_ok=True)
source_path = Path('C:/Users/ais_j/.codex/attachments/2d3a8b9a-291c-4ca0-be98-17ad87bd0fdb/Pasted text.txt')
source = source_path.read_text(encoding='utf-8')
shutil.copy2(source_path, root / 'source_script_01.txt')
parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
scenes = []
for index in range(1, len(parts), 3):
    number, title, body = int(parts[index]), parts[index + 1], parts[index + 2]
    if number == 14:
        continue
    blocks = re.findall('“(.*?)”', body[body.index('나레이션'):], re.S)
    units = []
    for block in blocks:
        for paragraph in re.split(r'\n\s*\n', block.strip()):
            text = ' '.join(paragraph.split())
            if text:
                units.append({'type': 'narration', 'line': sum(u['type'] == 'narration' for u in units) + 1, 'text': text, 'origin': 'provided_script'})
                if (number, units[-1]['line']) in [(5, 4), (12, 5)]:
                    units.append({'type': 'anomaly', 'duration': 3.4, 'text': "I don't recognize you.", 'subtitle': '당신을 알아보지 못하겠습니다.'})
    scenes.append({'id': number, 'title': title, 'units': units})
project = {'series': 'SCP: FIELD FILES', 'episode': '04', 'scp_number': '6717', 'revision': '01', 'title': 'SCP: FIELD FILES EP.04 — SCP-6717', 'subtitle': '인간을 흉내 내는 마을', 'english_title': 'THE TOWN THAT IMITATES HUMANS', 'tagline': '이곳에는 진짜 인간이 없다', 'object_class': 'EUCLID', 'width': 3840, 'height': 2160, 'fps': 30, 'minimum_duration': 600, 'maximum_duration': 1200, 'source_target_duration': 900, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'deliverables': {'final': 'exports/scp_field_files_ep04_scp6717_01.mp4', 'thumbnail': 'exports/thumbnail_field_ep04_scp6717_01.png'}, 'encoding': {'codec': 'H.264/AAC', 'quality': 'CQ19 / p6', 'size_policy': '가로형 4K 장편 품질 기준'}, 'visual_policy': '초반 밝은 1950년대 파스텔 마을. 실사풍 정지 화면과 자료 화면을 전환. 일반 4~7초, 긴박한 장면 2~4초. 일렁임·떨림·워핑 없음. 남녀 주민별 동일 얼굴 유지.', 'timing_policy': '원문 전체와 기존 음색·속도 보존. 기존 단서 분석 해설로 15분 목표. 일반 나레이션 사이 공백 2초 미만. 명시된 변칙 음성 2구간과 마지막 도시 2초·보고서·15초 엔딩 별도.', 'adaptation': 'SCENE01~07은 SCP-6717 원작 발견·탐사 기록 각색. SCENE08~13은 주인님 제공 자체 창작 추가 조사와 미스터리 결말.'}
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-6717-2': '에스씨피 육칠일칠 다시 이', 'SCP-6717-1': '에스씨피 육칠일칠 다시 일', 'SCP-6717': '에스씨피 육칠일칠', '1997년': '천구백구십칠 년', '1998년': '천구백구십팔 년', '2026년': '이천이십육 년', '29년': '이십구 년', '12미터': '십이 미터', '1950년대': '천구백오십 년대'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
fixed = base / '.tools/production/field_files/characters/ETHAN_COLE_FA027'
shutil.copy2(fixed / 'identity_master_01.png', root / 'references/character_master_01.png')
shutil.copy2(fixed / 'profile_01.txt', root / 'references/ETHAN_COLE_FA027_profile_01.txt')
shared = base / '.tools/production/field_files/common_01'
shutil.copy2(shared / 'scp_logo_01.png', root / 'references/scp_logo_01.png')
shutil.copy2(shared / 'ending_sound_01.wav', root / 'references/ending_sound_01.wav')
shutil.copy2(shared / 'ffmpeg-win-x86_64-v7.1.exe', root / '.production/tools/ffmpeg-win-x86_64-v7.1.exe')
audio = (base / '.tools/production/field03_audio_01.py').read_text(encoding='utf-8').replace('scp_document/video/scp_093', 'scp_document/video/scp_6717')
audio = audio.replace("asyncio.run(main())", "jobs.append({'key': 'anomaly', 'text': \"I don't recognize you.\", 'voice': 'en-US-ChristopherNeural', 'rate': '+0%', 'pitch': '-12Hz'})\nasyncio.run(main())")
audio = audio.replace("body_end = round((cursor + 5) * 30) / 30", "special.append({'type': 'final_city', 'start': round(cursor * 30) / 30, 'end': round(cursor * 30) / 30 + 2})\nspecial[-2] = {'type': 'final_report', 'start': round(cursor * 30) / 30 + 2.4, 'end': round(cursor * 30) / 30 + 6.4}\nbody_end = round((cursor + 6.4) * 30) / 30")
audio = audio.replace("voice = np.concatenate(pieces)", "(root / '.production/candidate_captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')\nvoice = np.concatenate(pieces)")
(base / '.tools/production/field04_audio_01.py').write_text(audio, encoding='utf-8')
print('FIELD FILES 4화 원문 준비하는 단계 :: ', len(scenes), [(s['id'], sum(u['type'] == 'narration' for u in s['units'])) for s in scenes], flush=True)
