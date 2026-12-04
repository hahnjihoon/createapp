import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_096_vs_682'
for folder in ['images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production']:
    (root / folder).mkdir(parents=True, exist_ok=True)
original = Path('C:/Users/ais_j/.codex/attachments/219e93ca-da36-4fd8-8135-9b99c5d2c72d/Pasted text.txt').read_text(encoding='utf-8')
shutil.copy2(Path('C:/Users/ais_j/.codex/attachments/219e93ca-da36-4fd8-8135-9b99c5d2c72d/Pasted text.txt'), root / 'source_script_01.txt')
sections = re.split(r'\nSCENE (\d{2})\. ', original)[1:]
scenes = []
for number, section in zip(sections[0::2], sections[1::2]):
    title = section.splitlines()[0]
    body = section.split('\n5. 공통 엔딩', 1)[0]
    speech = re.findall(r'(?:마지막 )?나레이션\s*\n"([^"]+)"', body)
    bounds = re.search(r'시간: (\d\d):(\d\d)~(\d\d):(\d\d)', body)
    times = [int(bounds[1]) * 60 + int(bounds[2]), int(bounds[3]) * 60 + int(bounds[4])]
    lines = [line for paragraph in speech for line in re.split(r'(?<=[.!?])\s+', paragraph.strip())]
    scenes.append({'id': int(number), 'title': title, 'start': times[0], 'end': times[1], 'lines': lines, 'source_section': body})
assert len(scenes) == 6 and len(scenes[-1]['lines']) == 6
definitions = [
    (1, '096_cell', 'SCP-096 — EUCLID', 'Only SCP-096, crouched facing the wall in a cold dark steel containment cell. The long bony arms and narrow joints catch an overhead strip light. Three-quarter full body, no visible face. Empty air above and below.'),
    (1, '682_acid', 'SCP-682 — KETER', 'Only SCP-682, rising head and broad shoulders above murky yellow-green acid inside a vast subterranean containment tank. Its full thick front legs and receding heavy tail are visible, industrial walkways establish scale. Faint pale regeneration seams, intact skin.'),
    (2, 'arena', 'TERMINATION EXPERIMENT', 'Intact immense circular underground concrete test arena, heavy overhead industrial lamps, steel gantries, giant sealed doors. SCP-682 crouches on right, on left a closed featureless metal transport container tall enough for SCP-096. Establishing shot, great distance between them.'),
    (2, 'trigger', '변칙 반응 발생', 'Same intact vast underground arena. Open transport container on left, SCP-096 just outside it bending forward covering its face with long hands and trembling, SCP-682 has turned its huge wedge head to look directly at 096. Heavy front leg lifting to combat stance. Clear eyeline and spatial continuity.'),
    (3, 'charge', '전투 초기 · SCP-096 우세', 'Same underground arena. Decisive dynamic action: pale skeletal SCP-096 lunges horizontally from left onto the shoulder of massive SCP-682 before its raised paw can strike. Cloud of concrete grit at 096 takeoff, collision bending nearby railings, accurate thin long limbs. Both creatures clearly visible.'),
    (3, 'neck_attack', 'SCP-682 신체 손상 증가', 'Same arena partially damaged. SCP-096 grips the huge neck of SCP-682 with long fingers, clinging on top and striking repeatedly, while 682 twists and sweeps its muscular tail into a concrete column. Column breaks into chunks, air filled with dust. Cracked scales and pale bruised patches only, no blood.'),
    (3, 'gate_crash', '재생 속도를 앞서는 연속 공격', 'SCP-682 is driven backwards against a gigantic buckled steel containment gate by the relentless much thinner SCP-096 attacking its front shoulder. Bent steel panels and torn mounting bolts fly outward. Strongly show 096 initiative, 682 off balance. More damage than previous arena image.'),
    (4, 'wall_throw', '격리 시설 붕괴', 'SCP-682 counterattacks in collapsing underground arena, huge head and jaw just having thrown the intact thin SCP-096 sideways against a fractured concrete barrier. 096 is bracing with one long hand on rubble and starting to rise. Falling ceiling catwalk and broken industrial lamp behind. No wounds, no dismemberment.'),
    (4, 'industrial', '격리 실패 · 전투 구역 확대', 'Connected cavernous underground industrial hall, red emergency lights, pipes and huge steel beams. SCP-096 uses a diagonal fallen column to leap onto SCP-682 back while 682 shoulders through collapsing gantries. Distinct active maneuver, sparks, dust and progressively demolished structures.'),
    (4, 'quarry_exit', '재단 직접 개입 중단', 'High wide establishing camera at a vast mountain open-pit quarry, tens-of-metres high rock terraces, distant enormous excavator and demolished industrial entrance. SCP-682 has burst from the collapsed entrance, and pale SCP-096 leaps through debris behind it. Cloudy late afternoon. Both creatures modest scale within immense landscape.'),
    (5, 'adaptation', 'SCP-682 — 적응 진행', 'Several hours later at same ruined quarry under dark crimson sunset. Show SCP-682 lowered and breathing heavily in three-quarter side view, entire massive head and front quarters visible. Thick overlapping charcoal protective scales are visibly rebuilding around its neck and back, front legs slightly heavier. No horns, spikes or new organs. SCP-096 a small distant silhouette. Intact non-graphic skin.'),
    (5, 'blocked', '반복 공격에 대한 저항 증가', 'Same quarry dusk, SCP-096 long fingers hit the newly reinforced broad neck plates of SCP-682 and fail to penetrate. 682 predicts movement and rotates its massive shoulder into 096, knocking the slender creature sideways onto rocky ground. Coherent contact, dust plume, visible thickened neck armor, grounded physical impact.'),
    (5, 'reversal', '전투 우세 역전', 'Night in same quarry, storm clouds and a single bolt of lightning. Newly thick-scaled SCP-682 advances steadily from right, while the same emaciated pale SCP-096 retreats left stumbling but still attempting an attack. Mud, ruined excavator and broken steel in background. Dominance has clearly reversed, both creatures intact.'),
    (6, 'final_impact', '최후의 충돌', 'Heavy downpour at centre of same quarry at night. Final charge impact: massive SCP-682 lowers its body and uses huge front leg and shoulder to intercept SCP-096 as it lunges toward it. Thin white creature driven toward muddy ground, great fan of puddle water and rock debris from impact, lightning rim. Clear anatomy, no gore.'),
    (6, 'submission', 'SCP-096 — 제압 · 생존', 'Rain easing in same ruined quarry. SCP-682 lifting its huge front paw after pinning SCP-096. The pale emaciated SCP-096 is alive, withdrawn from combat, sitting and curling up beneath a tall quarry wall on left, both long hands covering face. 682 standing to right watchfully, great body scale difference. No triumphant human expressions.'),
    (6, 'winner', 'SCP-682 — 승리 · 제거 실험 실패', 'Dawn after storm in same devastated quarry. Low grounded camera, SCP-682 stands alone in foreground centre-right with immense regenerated charcoal scales and pale battle scuffs. Farther left under rock wall the still living SCP-096 huddles covering face, much smaller. Faint shafts of sunlight through spent storm clouds, flooded rubble and wrecked industrial structures. Quiet conclusive dominance, no extra fantasy anatomy.'),
]
p = {'episode': '30', 'scp_number': '096_vs_682', 'revision': '01', 'title': 'SCP 기밀 다큐멘터리 EP.30', 'subtitle': 'SCP-096 VS SCP-682', 'tagline': '멈출 수 없는 자와 죽일 수 없는 자', 'duration_seconds': 160, 'body_end': 157, 'width': 1080, 'height': 1920, 'fps': 30, 'safe_area': {'left': 100, 'right': 200, 'top': 300, 'bottom': 700}, 'subtitle_anchor': {'x': 490, 'y': 1150}, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+13%', 'pitch': '-16Hz'}, 'scenes': scenes, 'shots': [], 'deliverables': {'final': 'exports/scp_document_ep30_scp096_vs_scp682_01.mp4', 'thumbnail': 'exports/thumbnail_ep30_scp096_vs_scp682_01.png'}, 'encoding': {'max_size_bytes': 50000000, 'increase_to_fill_size': False}, 'visual_policy': {'cuts_per_scene': [2, 2, 3, 3, 3, 3], 'full_frame_ripple': False, 'mesh_warp': False, 'camera_jitter': False}, 'fiction': '27시간 충돌 및 재접촉 회피 기록을 바탕으로 전투 과정·장소·신체 적응·최종 승패를 창작한 비공식 팬메이드 각색'}
p['shots'].append({'id': 0, 'scene': 0, 'name': 'thumbnail', 'image': p['deliverables']['thumbnail'], 'clip': 'clips/shot_00_thumbnail_01.mp4', 'start': 0, 'end': 1, 'frames': 30})
weights = {1: [.5, .5], 2: [.48, .52], 3: [.30, .40, .30], 4: [.34, .36, .30], 5: [.34, .33, .33], 6: [.30, .30, .40]}
for index, (scene_id, name, label, description) in enumerate(definitions, 1):
    scene = scenes[scene_id - 1]
    existing = [s for s in p['shots'] if s['scene'] == scene_id]
    slot = len(existing)
    start = scene['start'] if not existing else existing[-1]['end']
    end = scene['end'] if slot == len(weights[scene_id]) - 1 else round((start + (scene['end'] - scene['start']) * weights[scene_id][slot]) * 30) / 30
    p['shots'].append({'id': index, 'scene': scene_id, 'name': name, 'label': label, 'description': description, 'image': f'images/shot_{index:02d}_{name}_01.png', 'clip': f'clips/shot_{index:02d}_{name}_01.mp4', 'start': start, 'end': end, 'frames': round((end - start) * 30)})
p['shots'].append({'id': 17, 'scene': 7, 'name': 'ending', 'image': 'references/ending_card_01.png', 'clip': 'clips/shot_17_ending_01.mp4', 'start': 157, 'end': 160, 'frames': 90})
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join('\n'.join(s['lines']) for s in scenes), encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps({'SCP-096': '에스씨피 공구육', 'SCP-682': '에스씨피 육팔이', '096': '공구육', '27시간': '이십칠 시간'}, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(base / 'scp_document/shorts/scp_095/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
upload = original.split('8. 유튜브 제목\n', 1)[1].split('\n\n\n\n', 1)[0]
(root / 'exports/upload_text_01.txt').write_text(upload, encoding='utf-8')
print('EP30 원문·16컷·제작 설정 저장하는 단계 :: ', root, [len(' '.join(s['lines'])) for s in scenes], flush=True)
