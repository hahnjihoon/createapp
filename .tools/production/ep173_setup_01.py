import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_173'
for name in ['images/source', 'audio', 'clips', 'gifs', 'exports', 'references', 'prompts', '.production']:
    (root / name).mkdir(parents=True, exist_ok=True)
scenes = [
    ('움직이는 조각상', [
        '콘크리트와 철근으로 만들어진 정체불명의 조각상.',
        '누군가 바라보고 있는 동안에는 움직이지 않습니다.',
        '그러나 시선이 끊기는 순간, 빠르게 이동하여 인간을 공격합니다.',
        '재단 관리 번호 SCP-173.',
        '인간의 눈 깜빡임조차 허락하지 않는 존재입니다.'
    ]),
    ('인간의 본능이 약점이 되다', [
        '재단은 최소 세 명의 인원이 함께 격리실에 들어가도록 규정하고 있습니다.',
        '그중 두 명은 반드시 조각상을 직접 응시해야 합니다.',
        '눈을 깜빡이기 전에는 서로에게 알려야 합니다.',
        '하지만 어느 날, 이 규칙을 알지 못하는 일반인이 조각상과 마주하게 됩니다.'
    ]),
    ('도심으로 나온 조각상', [
        '이번 사건은 심야에 발생한 재단의 운송 차량 사고에서 시작됩니다.',
        '파손된 격리 장치에서 SCP-173이 사라졌습니다.',
        '그리고 얼마 후, 인근 지하철역의 감시카메라에서 조각상이 발견되었습니다.',
        '마지막 열차가 도착하기 직전이었습니다.'
    ]),
    ('마지막 승객', [
        '마지막 열차에 탑승한 한 남성.',
        '그는 객실 안에 놓인 조각상을 발견했습니다.',
        '처음에는 누군가 버리고 간 조형물이라고 생각했습니다.',
        '그러나 잠시 휴대전화를 확인하고 고개를 들었을 때.',
        '조각상은 이전보다 훨씬 가까운 곳에 서 있었습니다.'
    ]),
    ('제발 같이 봐주세요', []),
    ('아무도 보고 있지 않았다', [
        '관제센터의 직원들은 분명 조각상을 보고 있었습니다.',
        '하지만 그들이 바라본 것은 조각상이 아니라 모니터 속 영상이었습니다.',
        '그 객실에서 조각상을 직접 바라보던 사람은 단 한 명뿐이었습니다.',
        '그리고 그는 마지막 순간, 자신이 혼자가 아니라고 믿었습니다.'
    ]),
]
dialogue = [
    {'id': 'passenger_panic', 'scene': 5, 'after_line': 0, 'text': '저게 움직여요. 제가 눈을 감을 때마다 가까워진다고요!', 'caption_prefix': '', 'type': 'dialogue', 'voice': 'ko-KR-InJoonNeural', 'rate': '+12%', 'pitch': '+2Hz'},
    {'id': 'controller_reply', 'scene': 5, 'after_line': 0, 'text': '저희도 CCTV로 확인하고 있습니다. 다음 역까지 조금만 버티세요.', 'caption_prefix': '', 'type': 'transmission', 'voice': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+12%', 'pitch': '-8Hz'},
    {'id': 'passenger_check', 'scene': 5, 'after_line': 0, 'text': '지금 저 말고도 저걸 보고 있는 거죠?', 'caption_prefix': '', 'type': 'dialogue', 'voice': 'ko-KR-InJoonNeural', 'rate': '+10%', 'pitch': '+0Hz'},
    {'id': 'controller_confirm', 'scene': 5, 'after_line': 0, 'text': '네. 계속 보고 있습니다.', 'caption_prefix': '', 'type': 'transmission', 'voice': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+10%', 'pitch': '-8Hz'},
    {'id': 'passenger_last', 'scene': 6, 'after_line': 4, 'text': '그럼... 이제 눈 좀 감아도 되겠네요.', 'caption_prefix': '', 'type': 'transmission', 'voice': 'ko-KR-InJoonNeural', 'rate': '+8%', 'pitch': '-4Hz'},
]
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.14', 'subtitle': 'SCP-173 – 조각상', 'tagline': '마지막 열차에는 아무도 눈을 감을 수 없었다.',
    'episode': '14', 'scp_number': '173', 'revision': '01', 'duration_seconds': 120, 'maximum_duration_seconds': 140,
    'width': 1080, 'height': 1920, 'fps': 30, 'format': 'MP4 H.264 / AAC',
    'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1150},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+18%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.07, 'extra_sentence_pause_seconds': .042},
    'encoding': {'codec': 'libx264', 'mode': 'VBR 2-Pass', 'max_size_bytes': 50000000, 'nominal_video_bitrate_kbps': 2250, 'audio_bitrate_kbps': 128, 'increase_to_fill_size': False},
    'visual_policy': {'full_frame_ripple': False, 'mesh_warp': False, 'motion_interpolation': False, 'camera_jitter': False, 'reuse_image_across_cuts': False, 'cut_seconds_min': 2, 'cut_seconds_max': 4, 'statue_movement_on_screen': False, 'transition': '하드 컷과 시야 차단 뒤 위치 변화. 조각상의 이동·보행·모핑을 보여주지 않음.'},
    'audio_policy': {'scene_gap_seconds': .14, 'fill_to_fixed_duration': False, 'never_slow_voice': True, 'final_silence_seconds': 2.1},
    'scenes': [{'id': i, 'title': title, 'start': 0, 'end': 0, 'lines': lines, 'tail_seconds': .82 if i == 5 else 0} for i, (title, lines) in enumerate(scenes, 1)],
    'dialogue': dialogue, 'shots': [], 'deliverables': {'final': 'exports/scp_document_ep14_scp173_01.mp4', 'video_only': 'exports/video_only_01.mp4'},
    'statue_bible': '독자 디자인, 높이 1.85m. 둥근 머리가 아닌 좁고 긴 오각형 돌 머리, 얼굴 중앙에 세로로 깊은 홈 하나. 눈·입·붉은 얼굴 무늬 없음. 왼쪽으로 12도 기울어진 머리, 비대칭 직사각 콘크리트 몸통, 한쪽 팔은 몸 옆에 붙은 가는 돌 띠, 반대쪽 팔은 골반에서 끝나는 짧은 쐐기. 길이가 다른 두 각진 기둥 다리. 오른쪽 어깨의 바랜 황토색 띠, 왼쪽 허벅지의 흐린 청록색 얼룩, 왼쪽 관자 균열과 녹슨 철근. 모든 장면에서 동일한 고정 자세.',
    'passenger_bible': '34세 한국인 남성, 짧고 단정한 검은 머리, 수염 없음, 짙은 회색 코트, 남색 셔츠, 검은 바지, 검은 메신저 가방, 검은 스마트폰.',
    'attribution': {'work': 'SCP-173', 'author': 'Moto42', 'source': 'https://scp-wiki.wikidot.com/scp-173', 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'fiction': '운송 사고·마지막 지하철·승객·관제센터 사건은 제공 대본 기반 창작 재연. 모니터 관찰이 직접 시선을 대신하지 못한다는 결말은 이 각색의 연출이며 원문이 CCTV 작동 조건을 확정한 것으로 표현하지 않음.', 'design': '기존 SCP-173 원본 사진과 조각상 외형을 사용하거나 복제하지 않고 독자적인 조각상으로 제작.'}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-173': '에스씨피 일칠삼', 'CCTV': '씨씨티비', 'SCP': '에스씨피'}, ensure_ascii=False, indent=2), encoding='utf-8')
script = [p['title'], p['subtitle'], p['tagline'], '제공 대본 기반 지하철 창작 사건 / 남성 음성 / 조각상 이동 직접 묘사 금지', '']
for scene in p['scenes']:
    script.append('SCENE ' + str(scene['id']).zfill(2) + '. ' + scene['title'])
    for index in range(len(scene['lines']) + 1):
        script.extend(d['text'] for d in dialogue if d['scene'] == scene['id'] and d['after_line'] == index)
        if index < len(scene['lines']):
            script.append(scene['lines'][index])
(root / 'source_script_01.txt').write_text('\n\n'.join(script), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_016/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep016_audio_01.py').read_text(encoding='utf-8')
audio = audio.replace('scp_document/scp_016', 'scp_document/scp_173').replace('SCP-016', 'SCP-173').replace('EP13', 'EP14')
audio = audio.replace('cursor+.65', 'cursor+3.35').replace('if duration>165:', 'if duration>140:')
start = audio.index('    raw=subprocess.run([ffmpeg', audio.index('for source in sources:'))
end = audio.index('    pieces=[]', start)
processing = audio[start:end]
audio = audio[:start] + '    if len(source["audio"]):\n' + ''.join('    ' + line + '\n' for line in processing.splitlines()) + '    else:\n        audio=np.zeros(0,dtype=np.float64)\n' + audio[end:]
audio = audio.replace('    voice=np.concatenate(pieces)', '    tail=scene.get("tail_seconds",0)\n    if tail:\n        pieces.append(np.zeros(round(tail*sample_rate)))\n        local+=tail\n    voice=np.concatenate(pieces)')
(base / '.tools/production/ep173_audio_01.py').write_text(audio, encoding='utf-8')
print('EP14 제작 설정 저장하는 단계 :: ', root, flush=True)
