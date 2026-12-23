import hashlib
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
runner = Path(__file__).with_name('motion.py')
plan_path = EPISODE / 'script/motion_plan_02.json'
prefix = 'Realistic restrained live-action film. Fixed camera, exact original scene, exact same people, exact same body and object count. One small continuous physical action, no transitions, no graphics, no text, no blue markings, no additional humans or hands, rigid background, no rippling or morphing. '
actions = [
    ('scene_01_03', 81, 'The existing visible gray claw fingertips flex slightly once and stop. The hand remains attached to the same arm in the darkness behind the window. Everything else stays still.'),
    ('scene_02_01', 81, 'The gloved hand slowly slides the rigid metal tray a short distance forward along the floor. All food stays on the same rectangular tray. Do not reveal any person.'),
    ('scene_02_05', 81, 'The existing gray fingers gently lift the one potato piece already held between them by two centimeters. One hand only, original continuous wrist and arm, no additional action.'),
    ('scene_04_05', 97, 'The existing attached gray hand lowers the top bowl onto the original bowl stack by one centimeter, then stops. Same number of rigid ceramic bowls throughout. No other body enters.'),
    ('scene_05_03', 81, 'The existing clawed fingers carefully rotate the already broken short red crayon piece by a few degrees. The second piece stays separate on the paper. Crayon pieces never join.'),
    ('scene_10_02', 81, 'The existing gray fingertip depresses the one white piano key by a few millimeters and holds it down. The key is one rigid straight piece rotating at its rear hinge. No release, no melting, all other keys stay still.'),
    ('scene_11_02', 97, 'The woman moves the existing clear glass flower vase down onto the table by two centimeters, then rests her hands beside it. Her same face, full body and clothes remain unchanged. No new person enters.'),
    ('scene_13_04', 81, 'The woman makes one very small slow farewell movement with the entire already raised hand as one coherent shape, then holds it. Keep her fingers in their original arrangement. Same woman and room, no speaking.')]
plan = []
for index, (shot, frames, action) in enumerate(actions):
    prompt = prefix + action
    plan.append({'id': shot, 'image': f'images/{shot}.png', 'prompt': prompt,
                 'prompt_sha256': hashlib.sha256(prompt.encode('utf-8')).hexdigest(),
                 'frames': frames, 'seed': 503214 + index})
plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
with (EPISODE / 'work/recut02/motion_prompts.log').open('w', encoding='utf-8') as log:
    subprocess.run([sys.executable, str(runner), 'encode', '--plan', str(plan_path)], stdout=log, stderr=log, check=True)
for item in plan:
    target = EPISODE / 'motion' / f"{item['id']}_seed{item['seed']}_{item['frames']}f.json"
    if target.is_file():
        continue
    print('짧은 실제 동작을 하나씩 생성하는 단계 :: ', item['id'], flush=True)
    with (EPISODE / 'work/recut02' / (item['id'] + '_motion.log')).open('w', encoding='utf-8') as log:
        subprocess.run([sys.executable, str(runner), 'generate', '--plan', str(plan_path), '--shot', item['id'],
                        '--frames', str(item['frames']), '--seed', str(item['seed']), '--width', '960', '--height', '544'],
                       stdout=log, stderr=log, check=True)
print('새 동작 후보 생성을 마치는 단계 :: ', len(plan), flush=True)
