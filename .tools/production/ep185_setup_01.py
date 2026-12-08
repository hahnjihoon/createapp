import hashlib
import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_3143'
for folder in ('images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production'):
    (root / folder).mkdir(parents=True, exist_ok=True)
source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
sections = re.split(r'^# SCENE (\d{2})\. ', source, flags=re.M)[1:]
aliases = {'SCP-3143': '에스씨피 삼일사삼', '1930년대': '천구백삼십 년대',
           '2005년': '이천오 년', '제95기지': '제구십오 기지', '2분': '이 분',
           '3시간': '세 시간', '.44 구경': '사십사 구경', 'THE END.': '디 엔드.'}
scenes = []
for number, section in zip(sections[::2], sections[1::2]):
    speech = re.split(r'\*\*나레이션[^\n]*\*\*', section, maxsplit=1)[1].split('---', 1)[0].strip()
    sentences = []
    for sentence in (line.strip() for line in speech.splitlines() if line.strip()):
        spoken = sentence
        for before, after in aliases.items():
            spoken = spoken.replace(before, after)
        sentences.append({'text': sentence, 'spoken': spoken})
    scenes.append({'id': int(number), 'title': section.splitlines()[0].split(' (')[0],
                   'sentences': sentences, 'start': 0, 'end': 0})
assert len(scenes) == 7
definitions = [
    (1, 'archive', 'Modern Foundation records archive, steel shelves and classified paper files, a close desk folder with offset typewritten rows apparently rearranging themselves. Cool restrained teal practical light. No people needed, tactile paper and archival environment.'),
    (1, 'cctv', 'Modern Foundation CCTV control station, bank of flat monitors showing a corridor turning into scratched monochrome celluloid footage. One seated adult male security operator seen from rear with complete natural torso and arms. Monitors clustered in upper middle.'),
    (1, 'city_detective', 'Rainy contemporary American city street at night, wet asphalt, restrained muted color. The exact reference detective stands as an ominous real distant silhouette under an awning, coat and fedora recognizable, full body and both feet present. Atmospheric impression of a noir character overtaking a modern city. No giant floating face.'),
    (2, 'office_master', 'Identity master: same 45-year-old rugged white American private detective in charcoal fedora, white shirt, dark tie, worn suit, long trenchcoat and leather shoulder holster, leaning seated on the corner of a wooden office desk. Venetian blind stripes, rainy window, complete naturally connected knees and legs. Black and white film noir.'),
    (2, 'face', 'Close portrait of EXACT same detective actor and fedora as reference. Rugged square jaw, grey eyes, short dark hair and subtle beard stubble, calm cold perceptive gaze, cigarette smoke drifting beside mouth, natural pores. Black and white film noir, face centered in safe region, no duplicate face.'),
    (2, 'desk', 'Authentic 1930s detective desk still life: one realistic .44 revolver lying safely on wood, whisky tumbler, closed case folder, black rotary telephone and rain-damp sheets. Hard Venetian blind light, smoke, physically coherent separate objects. Strict black and white, no hands, no legible lettering.'),
    (3, 'server', 'Year 2005 secure server room, physically authentic 2000s server racks, ethernet cables, older LCD monitors with several plain document windows and faint illegible text. Cold blue grey fluorescent lighting, no modern curved screens or futuristic holograms. Quiet impossible document rewrite.'),
    (3, 'researcher', 'Year 2005 records workstation, white male Foundation researcher about 40, short brown hair, glasses, pale shirt and dark cardigan, alarmed by several document windows on an early LCD monitor. Three quarter upper-body scene with coherent hands on desk. Cold practical color, no gibberish large captions.'),
    (3, 'typing_hall', 'Dim secure facility corridor in 2005 with half of fluorescent fixtures dark. One adult white male employee in grey work clothes investigates a distant open door illuminated by a desk lamp and typewriter silhouette. Complete walking figure with two legs and two visible feet wholly in safe upper middle, wide composition.'),
    (4, 'alarm', 'Modern secure facility corridor under red emergency practical lamps. Two adult white employees in plain work clothing abruptly halt mid-motion, faces worried, fully natural body connections and feet. Foreground papers suspended only subtly as if a film frame stopped, no flying bodies. Tense frozen moment, restrained red color.'),
    (4, 'dead_monitors', 'Empty surveillance control room, a compact group of eight security monitors are filled with black and white analog static and one is completely dead. Detailed 2005 surveillance console and office chair, no human. Strict desaturated monochrome film texture, ominous practical light.'),
    (4, 'aftermath', 'After an unexplained three hour memory gap, two adult white facility staff awaken confused among scattered paperwork and a toppled chair in a secure records office. One seated upright on floor with two natural legs and feet fully visible, another kneeling with coherent limbs. No injuries or blood. Faint cigarette haze, ordinary recovered muted color.'),
    (5, 'lab_noir', 'A single physically coherent room caught between modern Foundation laboratory and 1930s private detective office: steel laboratory bench recedes into wood desk, rainy sash window and Venetian blinds, vague neon glow outside with NO lettering, thin smoke. Left side restrained modern cold color, right side authentic monochrome, no split panel border.'),
    (5, 'woman_client', 'A white female researcher about 35 with brown hair pinned back, white lab coat over modest dark clothing, stands bewildered in unfamiliar 1930s detective office with Venetian blinds and rain behind her. Full body head to shoes, complete arms hands legs and feet, placed upper-middle with ample room. Strict black and white film noir.'),
    (5, 'detective_files', 'EXACT reference Murphy Law detective actor, fedora and trenchcoat with shoulder holster, seated behind a 1930s desk, naturally turning a case file with two anatomically correct hands, acting as master of a former laboratory now office. A few modern specimen containers remain at edge. Black and white, meaningful calm posture.'),
    (5, 'assigned_roles', 'Three adult western Foundation employees forced into noir roles on the same crime scene: anxious client in lab coat, weary witness seated on a stool, severe man in 1930s suit by doorway. Distinct separate bodies, no extra limbs, complete coherent legs and feet. All key figures grouped upper-middle, black and white cinematic staging, nobody speaking or injured.'),
    (6, 'bullet_typewriter', 'Forensic close scene of one authentic 1937 heavy black mechanical typewriter alone in a dim evidence room. TWO clearly visible deformed .44 copper lead projectiles embedded in separate dents on the FRONT metal body, not cartridges and not loose bullets. Thin residual smoke, real keys and carriage, restored restrained color, no text.'),
    (6, 'the_end', 'Same authentic 1937 black typewriter and dark evidence desk, one cream sheet protrudes from platen with EXACT legible two words THE END typed near bottom of visible sheet in simple black monospaced type. Paper and words in safe upper middle, scattered case documents and wet dark coat edge nearby, no person, no other readable lettering.'),
    (7, 'return_hall', 'Long modern Foundation corridor gradually losing cold color toward deep monochrome at far end. The EXACT fedora and long coat detective silhouette stands distant inside doorway with complete legs and shoes, small unsettling presence, no glowing eyes. Full portrait architectural composition, no special powers or attack.'),
    (7, 'ringing_phone', 'Close upper-middle still life of an old black rotary telephone on dark wood desk, subtly off-center handset as if ringing, beside a manila case folder with EXACT label SCP-3143 in small clear monospaced type. Rainy office window, smoky noir atmosphere, strict black and white. No hands or people.'),
]
common = ('Create ONE photorealistic cinematic production still, vertical 9:16 full bleed portrait 1080x1920. '
          'Not collage, not multiple panels. Main subject, faces, hands and key props must be wholly within '
          'x10%-80%, y17%-60%; surrounding architecture extends across entire image, lower third mainly atmosphere/floor. '
          'Anatomically correct adult humans only, no cropped feet when a full walking or standing figure is shown. '
          'Real photographic materials, pores and lighting, serious classified documentary and metaphysical film noir horror. '
          'No illustration, animation, game render, CGI look, graphic injury, captions, watermark or logos. '
          'No readable text unless the scene explicitly specifies exact words. ')
shots = []
for index, (scene, name, prompt) in enumerate(definitions, 1):
    shots.append({'id': index, 'scene': scene, 'name': name, 'image': f'images/shot_{index:02d}_{name}_01.png',
                  'clip': f'clips/shot_{index:02d}_{name}_01.mp4', 'prompt': common + prompt,
                  'identity_reference': index in (3, 5, 15, 19), 'frames': 0})
project = {'episode': '18.5', 'special_edition': True, 'regular_episode_number': None,
           'scp_number': '3143', 'title': 'EP.18.5 SCP 기밀 다큐멘터리 | SCP-3143 머피 로 Murphy Law',
           'subtitle': '현실을 흑백 범죄 영화로 바꾸는 탐정', 'source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
           'width': 1080, 'height': 1920, 'fps': 30, 'safe_rect': [100, 300, 880, 1220],
           'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+15%', 'pitch': '-16Hz',
                     'reason': '이번 제공 대본의 10~15% 빠른 낭독 지시 우선'},
           'sentence_gap_seconds': .14, 'comma_gap_seconds': .11, 'ending_seconds': 3,
           'timing_policy': '실제 자연스러운 문장별 녹음 길이, 지정 쉼표에서 호흡. 목표 150초에 맞춘 속도 변경·내용 증감·무음 늘리기 없음.',
           'scenes': scenes, 'shots': shots,
           'encoding': {'minimum_bytes': 45000000, 'maximum_bytes': 55000000, 'target_bytes': 50000000,
                        'nominal_video_kbps': 2250, 'audio_kbps': 128, 'mode': 'H.264 VBR 2-Pass'},
           'exports': {'video': 'scp_document_ep18_5_scp3143_01.mp4', 'thumbnail': 'thumbnail_ep18_5_scp3143_01.png'}}
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join(' '.join(s['text'] for s in scene['sentences']) for scene in scenes)+'\n', encoding='utf-8')
(root / 'narration_delivery_01.txt').write_text('\n\n'.join('\n'.join(s['spoken'] for s in scene['sentences']) for scene in scenes)+'\n', encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(root / 'prompts/image_prompts_01.json').write_text(json.dumps(shots, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
shutil.copy2(base / '.tools/production/field_files/common_01/scp_logo_01.png', root / 'references/scp_logo_01.png')
print('EP18.5 대본과 제작 기준을 준비하는 단계 :: ', len(scenes), len(shots), sum(len(s['sentences']) for s in scenes), flush=True)
