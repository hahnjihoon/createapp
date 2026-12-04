import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_096'
for folder in ['images/source', 'audio', 'clips', 'gifs', 'exports', 'references', 'prompts', '.production']:
    (root / folder).mkdir(parents=True, exist_ok=True)
attachment = Path('C:/Users/ais_j/.codex/attachments/dcc8ff65-1915-48ee-bf62-ec085ee58984/Pasted text.txt')
text = attachment.read_text(encoding='utf-8')
(root / 'source_script_01.txt').write_text(text, encoding='utf-8')
names = ['archive', 'anatomy', 'snowfield', 'behavior', 'exposure', 'pursuit', 'durability', 'prevention', 'containment', 'ending']
titles = ['얼굴을 보아서는 안 되는 개체', '비정상적인 신체 구조', '밝혀지지 않은 기원', '평상시의 행동', '네 개의 픽셀', '발동 조건과 추적 능력', '신체 내구성', '예방 방법과 알려진 한계', '격리 절차', '기밀 기록 종료']
sections = re.split(r'시간: (\d\d:\d\d)~(\d\d:\d\d)\n', text)[1:]
scenes = []
for i in range(0, len(sections), 3):
    start, end, body = sections[i:i + 3]
    narration = re.search(r'내레이션\s*"([^"]+)"', body).group(1)
    overlays = body.split('화면 표시\n', 1)[1].split('\n내레이션', 1)[0].strip().splitlines()
    values = []
    for stamp in [start, end]:
        minutes, seconds = map(int, stamp.split(':'))
        values.append(minutes * 60 + seconds)
    number = len(scenes)
    scenes.append({'id': number + 1, 'name': names[number], 'title': titles[number], 'start': values[0], 'end': values[1], 'source_start': values[0], 'source_end': values[1], 'lines': re.split(r'(?<=[.!?])\s+', narration), 'overlays': overlays})
p = {
    'title': 'SCP 기밀 다큐멘터리 EP.11', 'subtitle': 'SCP-096 – 부끄럼쟁이',
    'tagline': '네 개의 픽셀만으로도 시작되는 추적', 'episode': '11', 'scp_number': '096', 'revision': '01',
    'duration_seconds': 130, 'maximum_duration_seconds': 140, 'width': 1080, 'height': 1920, 'fps': 30,
    'format': 'MP4 H.264 / AAC', 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700},
    'subtitle_anchor': {'x': 490, 'y': 1110},
    'voice': {'engine': 'Microsoft Edge neural TTS', 'name': 'ko-KR-HyunsuMultilingualNeural', 'gender': 'male', 'rate': '+8%', 'pitch': '-16Hz', 'minimum_tempo_fit': 1.0, 'maximum_tempo_fit': 1.07, 'extra_sentence_pause_seconds': 0.042},
    'encoding': {'codec': 'libx264', 'mode': 'CRF 21; compress only above 50 MB', 'max_size_bytes': 50000000, 'audio_bitrate_kbps': 128},
    'visual_policy': {'ripple': False, 'mesh_warp': False, 'camera_jitter': False, 'reuse_image_across_cuts': False, 'cut_seconds_min': 2, 'cut_seconds_max': 4, 'style': '극사실적 기밀 분석 다큐멘터리 재연. 설명용 골격·측정 모형은 분석 모형으로 표시.'},
    'audio_policy': {'scene_gap_seconds': 0.14, 'fill_to_fixed_duration': False, 'never_slow_voice': True},
    'scenes': scenes, 'dialogue': [], 'shots': [],
    'deliverables': {'final': 'exports/scp_document_ep11_scp096_01.mp4', 'video_only': 'exports/video_only_01.mp4'},
    'attribution': {'work': 'SCP-096 / Incident 096-1-A / Document #096-1', 'author': 'Dr Dan', 'sources': ['https://scp-wiki.wikidot.com/scp-096', 'https://scp-wiki.wikidot.com/incident-096-1-a', 'https://scp-wiki.wikidot.com/document-096-1'], 'license': 'CC BY-SA 3.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/', 'reenactment': '제공 대본을 바탕으로 제작한 가상 재연. 실제 관측·감시·의료 영상이 아니며, 골격과 턱의 모형은 기능 설명용이다.'}
}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
aliases = {'SCP-096': '에스씨피 공구육', '2.38미터': '이 점 삼팔 미터', '1.5미터': '일 점 오 미터', '10,800미터': '일만 팔백 미터', '5미터': '오 미터', 'SCP': '에스씨피'}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/scp_087/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
audio = (base / '.tools/production/ep087_audio_01.py').read_text(encoding='utf-8')
audio = audio.replace('scp_document/scp_087', 'scp_document/scp_096').replace('SCP-087', 'SCP-096').replace('EP10', 'EP11')
audio = audio.replace('cursor+4.05', 'cursor+.65').replace('if duration>180:', 'if duration>140:').replace('3분 이내 대본 압축 필요', '2분 20초 이내 낭독 조정 필요')
(base / '.tools/production/ep096_audio_01.py').write_text(audio, encoding='utf-8')
print('EP11 제작 설정 저장하는 단계 :: ', root, flush=True)
