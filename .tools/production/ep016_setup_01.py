import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_016'
for name in ['images/source', 'audio', 'clips', 'gifs', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
scenes = [
    ('인간을 다시 설계하는 미생물', [
        '깊은 지하 탄광에서 최초로 발견된 정체불명의 병원체.',
        '재단 관리 번호 SCP-016.',
        '이 미생물은 숙주가 생존의 위기에 처하면 신체 구조 자체를 변화시킵니다.',
        '그러나 변화된 신체가 반드시 인간의 형태를 유지하는 것은 아닙니다.'
    ]),
    ('얼음 아래 잠들어 있던 것', [
        '어느 겨울, 남극의 한 연구기지에서 정체불명의 미생물이 발견되었습니다.',
        '분석 결과, 재단이 격리하고 있던 SCP-016과 동일한 변칙적 특성이 확인되었습니다.',
        '그러나 재단이 현장에 도착하기도 전에 기지의 통신이 끊어졌습니다.'
    ]),
    ('감염자 32명', [
        '기지에 머물던 서른두 명 모두에게서 감염이 확인되었습니다.',
        '설상가상으로 거대한 눈보라가 기지를 덮쳤고, 난방시설마저 정지했습니다.',
        '극한의 추위에 노출된 연구원들.',
        '그 순간, 미생물은 숙주의 신체를 변화시키기 시작했습니다.'
    ]),
    ('추위를 느끼지 않는 인간', [
        '감염자들의 신체는 서로 다른 방식으로 변화했습니다.',
        '누군가는 추위에 견딜 수 있는 피부를 갖게 되었고, 누군가는 어둠 속에서도 앞을 볼 수 있게 되었습니다.',
        '그들은 남극에서 살아남고 있었습니다.',
        '인간이 아닌 형태로 말입니다.'
    ]),
    ('빙하 아래로 향하는 사람들', [
        '감염이 확인된 지 열흘째.',
        '변이를 견뎌낸 생존자들은 연구기지를 떠나기 시작했습니다.',
        '그들은 구조를 요청하지 않았습니다.',
        '대신 모두가 같은 방향으로 이동했습니다.',
        '남극의 거대한 빙하 아래.',
        '인간이 살아갈 수 없는 차가운 물속이었습니다.'
    ]),
    ('빙하 아래의 새로운 생태계', [
        '일부 감염자에게서는 수중 생활에 적합한 신체 구조가 형성되었습니다.',
        '그들은 더 이상 인간에게 익숙한 환경을 필요로 하지 않았습니다.',
        '따뜻한 공기도, 난방시설도, 지상의 거주 공간도.',
        '미생물은 숙주를 치료한 것이 아니었습니다.',
        '전혀 다른 생명체로 바꾸고 있었습니다.'
    ]),
    ('아무도 구조를 원하지 않았다', [
        '연구기지에서 살아 있는 인간은 발견되지 않았습니다.',
        '그러나 빙하 아래에서는 정체불명의 생체 신호가 감지되었습니다.'
    ]),
    ('인류가 없는 남극', [
        '인간은 남극을 정복하려 했습니다.',
        '하지만 SCP-016은 인간을 남극에 적응시켰습니다.',
        '인간이라는 종을 포기하는 방식으로.'
    ]),
]
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.13', 'subtitle': 'SCP-016 – 의식이 있는 미생물',
    'tagline': '남극에서 인간이 사라지고 새로운 생명체가 탄생한 날', 'episode': '13', 'scp_number': '016', 'revision': '01',
    'duration_seconds': 150, 'maximum_duration_seconds': 165, 'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1150},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+18%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.07, 'extra_sentence_pause_seconds': .042, 'direction': '중후한 남성 음색. 대사 공백을 짧게 유지하고 늘어지는 낭독 없이 진행.'},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'target_size_bytes': 50000000, 'min_size_bytes': 45000000, 'max_size_bytes': 55000000, 'nominal_video_bitrate_kbps': 2500, 'audio_bitrate_kbps': 128, 'adjust_bitrate_for_duration': True},
    'visual_policy': {'full_frame_ripple': False, 'mesh_warp': False, 'motion_interpolation': False, 'camera_jitter': False, 'zoom_only_motion': False, 'reuse_image_across_cuts': False, 'cut_seconds_min': 2, 'cut_seconds_max': 4, 'motion': '화면 전체는 고정하고 눈보라·입김·수중 입자·분석 그래픽을 국소 합성. 과도한 일렁임을 사용하지 않음.'},
    'audio_policy': {'scene_gap_seconds': .14, 'fill_to_fixed_duration': False, 'never_slow_voice': True},
    'scenes': [{'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': lines} for i, (title, lines) in enumerate(scenes, 1)],
    'dialogue': [
        {'id': 'researcher_cold', 'scene': 4, 'after_line': 0, 'text': '이상해요. 밖에 있는데도 춥지가 않아요.', 'caption_prefix': '', 'type': 'dialogue', 'voice': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+14%', 'pitch': '-10Hz'},
        {'id': 'researcher_diary', 'scene': 7, 'after_line': 0, 'text': '우리를 찾지 마세요. 이제 여기가 우리 집이에요.', 'caption_prefix': '', 'type': 'transmission', 'voice': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+12%', 'pitch': '-20Hz'},
    ],
    'shots': [], 'deliverables': {'final': 'exports/scp_document_ep13_scp016_01.mp4', 'video_only': 'exports/video_only_01.mp4'},
    'attribution': {'work': 'SCP-016', 'author': 'DrClef', 'source': 'https://scp-wiki.wikidot.com/scp-016', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '남극 집단 감염, 32명, 기지 고립, 저온 적응, 빙하 이주와 영상 일지는 제공 대본에 따른 창작 사건이다. 남극 사건을 원작 실험 기록으로 단정하지 않는다.'},
    'character_bible': {'female_researcher': '32세 한국인 여성, 짧은 검은 단발, 주황색 방한복, 진회색 기능성 내피, 남색 바지, 검은 장갑. 변이 후 회백색 피부와 어두운 눈, 내피와 바지 유지.', 'male_researcher': '40세 한국인 남성, 짧은 검은 머리와 옅은 수염, 남색 방한복, 회색 기능성 내피, 검은 바지. 노출을 피하고 외투를 벗은 뒤에도 내피 착용.'}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-016': '에스씨피 공일육', 'SCP': '에스씨피'}, ensure_ascii=False, indent=2), encoding='utf-8')
script = [p['title'], p['subtitle'], p['tagline'], '제공 대본 기반 창작 사건 / 남성 음성 / 빠른 컷 전환 / 과도한 일렁임 금지', '']
for scene in p['scenes']:
    script.extend(['SCENE ' + str(scene['id']).zfill(2) + '. ' + scene['title']])
    for entry in p['dialogue']:
        if entry['scene'] == scene['id']:
            script.append(entry['text'])
    script.extend(scene['lines'] + [''])
(root / 'source_script_01.txt').write_text('\n\n'.join(script), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_096/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep096_audio_01.py').read_text(encoding='utf-8')
audio = audio.replace('scp_document/scp_096', 'scp_document/scp_016').replace('SCP-096', 'SCP-016').replace('EP11', 'EP13')
audio = audio.replace('if duration>140:', 'if duration>165:').replace('2분 20초 이내 낭독 조정 필요', '재생 시간에 맞춰 낭독 조정 필요')
(base / '.tools/production/ep016_audio_01.py').write_text(audio, encoding='utf-8')
print('EP13 제작 설정 저장하는 단계 :: ', root, flush=True)
