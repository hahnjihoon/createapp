import hashlib
import json
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
SOURCE = Path('C:/Users/ais_j/.codex/attachments/472fedba-6393-455e-8dbf-940b3dc0937e/Pasted text.txt')
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
for name in ['source', 'script', 'images', 'audio/revision_01', 'music', 'motion', 'timeline', 'exports', 'review', 'work/segments']:
    (EPISODE / name).mkdir(parents=True, exist_ok=True)
original_copy = EPISODE / 'source/제공_원고_원본.txt'
if original_copy.exists():
    assert original_copy.read_bytes() == SOURCE.read_bytes()
else:
    shutil.copy2(SOURCE, original_copy)
original = SOURCE.read_text(encoding='utf-8-sig')
sections = list(re.finditer(r'^SCENE (\d+)\. (.+)$', original, re.MULTILINE))
assert len(sections) == 15
story_scenes, utterances, shots = [], [], []
for index, match in enumerate(sections[:14]):
    block = original[match.end():sections[index + 1].start()]
    clock = re.search(r'(\d{2}):(\d{2})\s*-\s*(\d{2}):(\d{2})', block)
    first = int(clock[1]) * 60 + int(clock[2])
    last = int(clock[3]) * 60 + int(clock[4])
    visual, rest = block.split('음향', 1)
    sound, narration = rest.split('나레이션', 1)
    narration = narration.strip().replace('containment report', '격리 보고서')
    narration = narration.replace('말을 배울 수는 없었습니다.', '아직 말로 소통하지는 못했습니다.')
    narration = narration.replace('그리고 그 판단은, 오랜 시간 동안 바뀌지 않았습니다.', '이 판단은 오랜 시간 동안 바뀌지 않았습니다.')
    narration = narration.replace('먹이를 던지듯 넣는 대신, 식사를 건네기 시작했습니다.', '먹이를 던져 넣는 대신, 차분하게 식사를 건넸습니다.')
    sentences = [value.strip() for value in re.findall(r'[^.!?]+[.!?]+|[^.!?]+$', narration) if value.strip()]
    descriptions = list(re.finditer(r'^컷 ([1-5])\.\s*\n', visual, re.MULTILINE))
    assert len(descriptions) == 5
    scene_number = int(match[1])
    story_scenes.append({'scene': scene_number, 'title': match[2], 'first_seconds': first, 'last_seconds': last,
                         'sentences': sentences, 'sound_direction': sound.strip(), 'visual_direction': visual.strip()})
    for sentence_index, sentence in enumerate(sentences, 1):
        utterances.append({'scene': len(utterances) + 1, 'story_scene': scene_number, 'sentence': sentence_index,
                           'title': match[2], 'sentences': [sentence], 'pause_before': .85})
    for shot_index, description in enumerate(descriptions):
        end = descriptions[shot_index + 1].start() if shot_index + 1 < len(descriptions) else len(visual)
        text = visual[description.end():end].strip()
        text = text.replace('아주 미세한 핸드헬드 떨림을 줘서 현장감을 만듭니다.', '흔들림 없는 안정적인 카메라 이동으로 현장감을 만듭니다.')
        shot = int(description[1])
        shots.append({'id': f'scene_{scene_number:02}_{shot:02}', 'scene': scene_number, 'shot': shot,
                      'description': text, 'file': f'images/scene_{scene_number:02}_{shot:02}.png', 'status': 'pending'})
assert len(shots) == 70
(EPISODE / 'script/story_scenes.json').write_text(json.dumps(story_scenes, ensure_ascii=False, indent=2), encoding='utf-8')
(EPISODE / 'script/scenes.json').write_text(json.dumps(utterances, ensure_ascii=False, indent=2), encoding='utf-8')
(EPISODE / 'script/spoken_map.json').write_text(json.dumps({'SCP-5031': '에스씨피 오 공 삼 일', 'SCP': '에스씨피'}, ensure_ascii=False, indent=2), encoding='utf-8')
manifest_path = EPISODE / 'script/image_manifest.json'
if not manifest_path.exists():
    manifest_path.write_text(json.dumps(shots, ensure_ascii=False, indent=2), encoding='utf-8')
record_path = EPISODE / 'production_record.json'
if not record_path.exists():
    record = {'episode': 'FIELD FILES EP.14', 'scp': 'SCP-5031', 'source_author': 'PeppersGhost',
              'source_url': 'https://scp-wiki.wikidot.com/scp-5031', 'source_web_verified': '2026-12-23',
              'license': 'CC BY-SA 3.0', 'original_preserved': True,
              'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              'resolution': [3840, 2160], 'fps': 30, 'target_seconds': 1200, 'ending_seconds': 15,
              'narration_source': 'provided adaptation; no added explanatory padding',
              'voice_profile': 'scp_document/production/voice/profile.json', 'voice_tempo_factor': 1.0,
              'narration_fade_out': False, 'narration_crossfade': False,
              'visual_policy': 'User-directed unhurried action and environmental-sound passages between completed sentences; stable movement, no mesh ripple or shake',
              'synthesis_unit': 'complete individual sentence, same canonical clone and seed 35, protected ending',
              'source_edits': [{'from': '말을 배울 수는 없었습니다.', 'to': '아직 말로 소통하지는 못했습니다.',
                                'reason': 'The original story eventually includes a first spoken word; describe the current learning stage.'},
                               {'from': 'containment report', 'to': '격리 보고서', 'reason': 'Natural Korean narration.'}],
              'adaptation_disclosure_required': 'Named staff, flower/greenhouse/birthday sequences and visible creature reconstruction follow the supplied dramatic adaptation, not literal original records.',
              'permanent_protagonists': False, 'story_scene_count': 14, 'shots': 70, 'thumbnail_count': 3,
              'thumbnail_format': 'PNG', 'direct_listening_performed': False, 'final_output_complete': False,
              'resource_policy': {'gpu_synthesis_processes': 1, 'image_generation_in_flight': 1,
                                  'encoding_processes': 1, 'checkpoint_each_segment': True, 'minimum_free_disk_gib': 25},
              'browser_or_player_opened': False, 'git_commit_or_push_performed': False}
    record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('제공 원고와 화면 중심 제작 입력을 보존하는 단계 :: ', len(story_scenes), len(utterances), len(shots), sum(len(sentence) for scene in story_scenes for sentence in scene['sentences']), flush=True)
