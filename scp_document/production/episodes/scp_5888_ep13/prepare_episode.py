import hashlib
import json
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
SOURCE = Path('C:/Users/ais_j/.codex/attachments/ed376f98-d765-4250-aaf6-5b613c97a6e6/Pasted text.txt')
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
for name in ['source', 'script', 'images', 'audio/revision_01', 'music', 'timeline', 'exports', 'review', 'work/segments']:
    (EPISODE / name).mkdir(parents=True, exist_ok=True)
original = SOURCE.read_text(encoding='utf-8-sig')
original_copy = EPISODE / 'source/제공_원고_원본.txt'
if original_copy.exists():
    assert original_copy.read_bytes() == SOURCE.read_bytes()
else:
    shutil.copy2(SOURCE, original_copy)
sections = list(re.finditer(r'^SCENE (\d+)\. (.+)$', original, re.MULTILINE))
assert len(sections) == 40
scenes, shots = [], []
identity = ('Continuity for any elderly man: SCP5888_OLD_KING, apparent late seventies, slender 177cm, '
            'pale gray-blue eyes, silver-gray hair, neatly trimmed short white beard, deep eye wrinkles, dignified gentle face. '
            'Modern Foundation: charcoal cardigan, ivory shirt, gray trousers. 1995 Tashkent: worn dark brown coat, cream shirt, gray trousers. '
            'Historical memories: same facial structure, eyes and hair contour, historically appropriate clothing. '
            'Researcher Griffin when specified: early forties adult man, brown hair, glasses, gray eyes, navy cardigan, ivory shirt, gray trousers. '
            '1980 photo woman: around seventy, silver-brown hair, warm smile, gray-blue coat, light scarf, leaning sideways on stone railing over Edinburgh-like city. '
            'Locket photo woman is DIFFERENT: adult twenties, neat early twentieth-century brown hair, light blouse, smiling black-and-white portrait. '
            'Never imply either woman is confirmed Moira. Final interview photo content MUST stay hidden.')
style = ('Use case: historical-scene. Asset type: one full-bleed landscape 16:9 cinematic frame for a 3840x2160 historical human mystery documentary. '
         'Photorealistic natural skin, practical light, convincing period materials, restrained emotions, sophisticated film color. '
         'One continuous camera composition, NOT a collage, NOT a storyboard, no panels or duplicated people. '
         'No captions, titles, labels, logos, watermarks, giant text, user interfaces, dialogue, speech bubbles, or speaking mouths. '
         'Leave the lower 22 percent visually quiet for narration captions without drawing a banner. '
         'Any visible body must have anatomically connected limbs and naturally formed hands, five fingers; full standing people include feet. '
         'Any skin aperture is a painless small smooth impossible dark void, NO blood, wounds, torn tissue or discomfort. '
         'War aftermath only, no gore. No supernatural glow on crystal, no magic glyphs. Use new fictional objects, never copies of SCP source photographs. ')
for index, match in enumerate(sections):
    end = sections[index + 1].start() if index + 1 < len(sections) else original.index('고정 엔딩.')
    block = original[match.end():end]
    scene_number = int(match.group(1))
    assert scene_number == index + 1
    visual_text, narration = block.split('나레이션.', 1)
    narration = narration.split('============================================================')[0].strip()
    narration = narration.replace('에스씨피 오팔팔팔', 'SCP-5888').replace('에스씨피 세계관', 'SCP 세계관')
    if scene_number == 1:
        narration = narration.replace('한 남자가 오래된 사진을 들고 있었습니다.', '이 남자는 몸에서 사진을 꺼냈습니다.', 1)
    sentences = re.findall(r'[^.!?]+[.!?]+|[^.!?]+$', narration)
    sentences = [sentence.strip() for sentence in sentences if sentence.strip()]
    assert ''.join(sentences).replace(' ', '') == narration.replace(' ', '')
    pause_before = .70
    if scene_number in [12, 15, 19, 23, 28, 31, 32, 37]:
        pause_before = .85
    if scene_number in [25, 27, 38, 39, 40]:
        pause_before = .90
    scenes.append({'scene': scene_number, 'title': match.group(2), 'sentences': sentences, 'pause_before': pause_before})
    descriptions = re.findall(r'^([1-4])\. (.+)$', visual_text, re.MULTILINE)
    assert len(descriptions) == 4, (scene_number, descriptions)
    for shot_number, description in descriptions:
        shot_number = int(shot_number)
        if scene_number == 1 and shot_number == 1:
            description = ('도입 첫 프레임부터 노인의 오른손 손바닥 위로 오래된 흰 테두리 사진이 반쯤 나오는 불가능한 순간을 크게 보여준다. '
                           '작고 매끈한 검은 공간과 온전한 피부이며 상처와 피는 없다. 사진은 뒷면만 보이고, 뒤편 창가 노인의 눈에 미세한 눈물이 보인다. '
                           '회색 자연광의 조용한 재단 생활 구역, 창밖 정원과 벤치가 흐릿하게 보인다. 손과 사진이 화면의 주 피사체다.')
        shots.append({'id': f'scene_{scene_number:02}_{shot_number:02}', 'scene': scene_number, 'shot': shot_number,
                      'description': description, 'prompt': style + identity + '\nPRIMARY SHOT REQUEST (follow this exactly): ' + description,
                      'file': f'images/scene_{scene_number:02}_{shot_number:02}.png', 'status': 'pending'})
assert len(shots) == 160
(EPISODE / 'script/scenes.json').write_text(json.dumps(scenes, ensure_ascii=False, indent=2), encoding='utf-8')
(EPISODE / 'script/spoken_map.json').write_text(json.dumps({'SCP-5888': '에스씨피 오팔팔팔', 'SCP': '에스씨피'}, ensure_ascii=False, indent=2), encoding='utf-8')
manifest_path = EPISODE / 'script/image_manifest.json'
if not manifest_path.exists():
    manifest_path.write_text(json.dumps(shots, ensure_ascii=False, indent=2), encoding='utf-8')
record = {'episode': 'FIELD FILES EP.13', 'scp': 'SCP-5888', 'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
          'source_author': 'ItsDenali', 'source_url': 'https://scp-wiki.wikidot.com/scp-5888', 'license': 'CC BY-SA 3.0',
          'original_preserved': True, 'source_web_verified': '2026-12-22', 'resolution': [3840, 2160], 'fps': 30,
          'target_minutes': 30, 'duration_policy': 'actual completed native-speed narration; no speed changes or forced padding',
          'voice_profile': 'scp_document/production/voice/profile.json', 'voice_method': 'generate_voice_clone', 'voice_tempo_factor': 1.0,
          'overrides': ['Provided obsolete VoiceDesign and 1.03 tempo replaced by 2026-12-21 approved clone at 1.0',
                        'First sentence and first shot expose the supplied bodily photo anomaly immediately; all original source preserved'],
          'scene_count': 40, 'required_scene_images': 160, 'ending_seconds': 15, 'permanent_protagonists': False,
          'resource_policy': {'local_gpu_synthesis_processes': 1, 'image_generation_in_flight': 1, 'encoding_processes': 1,
                              'render_unit': 'one shot or scene; checkpoint each finished segment', 'minimum_free_disk_gib': 25,
                              'no_all_frame_memory_load': True},
          'review_status': 'production_in_progress', 'direct_listening_performed': False, 'final_output_complete': False}
(EPISODE / 'production_record.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('제공 원고와 장면별 제작 입력을 보존하는 단계 :: ', len(scenes), len(shots), sum(len(s) for scene in scenes for s in scene['sentences']), flush=True)
