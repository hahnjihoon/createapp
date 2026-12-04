import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_6824'
for directory in ['audio', 'images', 'references', 'prompts', 'exports', '.production/tools']:
    (root / directory).mkdir(parents=True, exist_ok=True)
source_path = Path('C:/Users/ais_j/.codex/attachments/54e91878-7b13-4a88-93f0-ef3a14b92395/Pasted text.txt')
source = source_path.read_text(encoding='utf-8')
shutil.copy2(source_path, root / 'source_script_01.txt')
parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
scenes = []
for i in range(1, len(parts), 3):
    sid, title, body = int(parts[i]), parts[i + 1], parts[i + 2]
    if sid == 14:
        continue
    units = []
    for block in re.findall('“(.*?)”', body[body.index('나레이션'):], re.S):
        for paragraph in re.split(r'\n\s*\n', block.strip()):
            text = ' '.join(paragraph.split())
            if text:
                units.append({'type': 'narration', 'line': len(units) + 1, 'text': text, 'origin': 'provided_script'})
    scenes.append({'id': sid, 'title': title, 'units': units})
p = {'series': 'SCP: FIELD FILES', 'episode': '05', 'scp_number': '6824', 'revision': '01', 'title': 'SCP: FIELD FILES EP.05 — SCP-6824', 'subtitle': '늑대인간', 'english_title': 'MUSIC OF THE NIGHT', 'tagline': '괴물을 지배하는 자들', 'object_class': 'THAUMIEL', 'class_color': '#b99be5', 'width': 3840, 'height': 2160, 'fps': 30, 'minimum_duration': 600, 'maximum_duration': 1200, 'source_target_duration': 900, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'deliverables': {'final': 'exports/scp_field_files_ep05_scp6824_01.mp4', 'thumbnail': 'exports/thumbnail_field_ep05_scp6824_01.png'}, 'encoding': {'codec': 'H.264/AAC', 'quality': 'CQ19 / p6', 'size_policy': '기존 4K 가로형 장편 품질 유지'}, 'visual_policy': '실사 이미지 기반. 일반 4~7초, 긴박한 장면과 단계별 변신 2~4초. 서로 다른 자세와 구도, 조명·안개·빗물로 사건 진행. 화면 전체 일렁임·메쉬 왜곡·카메라 떨림 없음.', 'timing_policy': '원문을 모두 살리고 기존 음색·속도 유지. 일반 음성 사이 공백 2초 미만. 필요한 단서 분석 해설을 보완해 15분 목표. 고정 엔딩 15초.', 'adaptation': 'SCP-6824의 유전성·재생·통제관·Omega-4·O5-2는 원작 기반. 케일럽·통제관의 구체 외형, 몬태나 사건과 에단·노라의 조사·관계·장기 복선은 주인님 창작. 원작의 재단 전 직원 소생 설정은 적용하지 않음.', 'continuity': {'ethan': 'ETHAN_COLE_FA027 기존 배우 유지. SCENE09부터 오른쪽 팔 부상. SCENE12~13 오른쪽 전완 붕대.', 'nora': 'NORA_ELLIS_FR026 EP05 최초 등장 영구 공동 주인공. 오른쪽 눈 아래 작은 점, 녹색 눈, 낮은 밤색 포니테일. SCENE08부터 왼쪽 어깨 부상, SCENE12 치료 패치. 은테 검정 시계 오른손목·이어피스 왼쪽 귀.', 'caleb': '33세, 짧은 검은 머리와 수염, 녹색 산림 재킷·갈색 작업 바지. 변신 뒤 검정·짙은 갈색 털, 같은 복장의 찢어진 잔재.', 'silver': '은회색 털, 왼쪽 귀의 오래된 찢어진 흔적, 검은 식별 목장치. 케일럽과 구분.', 'handler': '40대 중반 창백한 남성, 뒤로 넘긴 검은 머리, 검은 코트, 어두운 붉은 눈. SCENE11 전 정체를 공개하지 않음.'}}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-6824-1B': '에스씨피 육팔이사 다시 일 비', 'SCP-6824-1': '에스씨피 육팔이사 다시 일', 'SCP-6824': '에스씨피 육팔이사', 'SCP-6717': '에스씨피 육칠일칠', 'MTF Omega-4': '엠티에프 오메가 사', 'O5-2': '오 파이브 투', '39세': '서른아홉 살', '33세': '서른세 살', '26세': '스물여섯 살', '10번': '십 번'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
fixed = base / '.tools/production/field_files/characters'
shutil.copy2(fixed / 'ETHAN_COLE_FA027/identity_master_01.png', root / 'references/character_master_01.png')
shutil.copy2(fixed / 'ETHAN_COLE_FA027/profile_01.txt', root / 'references/ETHAN_COLE_FA027_profile_01.txt')
nora = fixed / 'NORA_ELLIS_FR026'
nora.mkdir(exist_ok=True)
profile = source[source.index('CHARACTER 02 — 노라 엘리스'):source.index('3. SCP-6824 및 주요 개체 고정 설정')].strip()
(nora / 'profile_01.txt').write_text(profile + '\n', encoding='utf-8')
shutil.copy2(nora / 'profile_01.txt', root / 'references/NORA_ELLIS_FR026_profile_01.txt')
shared = base / '.tools/production/field_files/common_01'
for name in ['scp_logo_01.png', 'ending_sound_01.wav']:
    shutil.copy2(shared / name, root / ('references/' + name))
shutil.copy2(shared / 'ffmpeg-win-x86_64-v7.1.exe', root / '.production/tools/ffmpeg-win-x86_64-v7.1.exe')
audio = (base / '.tools/production/field03_audio_01.py').read_text(encoding='utf-8').replace('scp_document/video/scp_093', 'scp_document/video/scp_6824')
a = audio.index("special.append({'type': 'final_report'")
b = audio.index('duration = body_end + 15', a)
audio = audio[:a] + "special.append({'type': 'black_transition', 'start': round(cursor * 30) / 30, 'end': round(cursor * 30) / 30 + .4})\nbody_end = round((cursor + .4) * 30) / 30\n\n" + audio[b:]
audio = audio.replace('voice = np.concatenate(pieces)', "(root / '.production/candidate_captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')\nvoice = np.concatenate(pieces)")
audio = audio.replace('duration = body_end + 15', "duration = body_end + 15\nif p.get('timing_selection') and abs(duration - 900) < .07:\n    duration = 900.0\n    body_end = 885.0\n    special[-1]['end'] = body_end")
(base / '.tools/production/field05_audio_01.py').write_text(audio, encoding='utf-8')
print('FIELD FILES 5화 원문과 공동 주인공 설정 준비하는 단계 :: ', len(scenes), sum(len(s['units']) for s in scenes), flush=True)
