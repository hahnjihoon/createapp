import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_294'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
graphics = {'coffee': 'input_coffee', 'liquids': 'liquid_cycle', 'venom': 'input_venom', 'rules': 'safety', 'request': 'request', 'control': 'alerts', 'recognition': 'comparison'}
p['shots'] = []
for scene in p['scenes']:
    lines = {c['line']: c for c in captions if c['scene'] == scene['id'] and c['type'] == 'narration'}
    if scene['id'] == 1:
        changes = [lines[2]['start'], lines[4]['start']]
    elif scene['id'] == 2:
        changes = [lines[2]['start'], lines[3]['start']]
    elif scene['id'] == 3:
        changes = [lines[2]['start'], lines[4]['start']]
    elif scene['id'] == 4:
        changes = [lines[2]['start'], lines[4]['start']]
    elif scene['id'] == 5:
        changes = [lines[2]['start'], lines[3]['start']]
    else:
        changes = [lines[3]['start'], lines[4]['start']]
    bounds = [round(scene['start'] * 30)] + [round(value * 30) for value in changes] + [round(scene['end'] * 30)]
    if not all(bounds[i + 1] > bounds[i] for i in range(3)):
        raise RuntimeError('장면 전환 시점 확인 필요: ' + str(scene['id']))
    for index in range(3):
        definition = p['shot_definitions'][(scene['id'] - 1) * 3 + index]
        number, name = definition['id'], definition['name']
        a, b = bounds[index:index + 2]
        stem = 'shot_' + str(number).zfill(2) + '_' + name + '_01'
        motion = 'snow' if name == 'night' else 'dust' if name in ['lounge', 'empty'] else 'none'
        label = definition['label']
        shot = {'id': number, 'scene': scene['id'], 'name': name, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'label': label, 'motion': motion, 'graphic': graphics.get(name)}
        if name == 'strange_cup':
            shot['image'] = 'images/shot_09_strange_cup_02.png'
        if name == 'recognition':
            shot['image'] = 'images/shot_15_recognition_02.png'
        if name in ['supplies', 'mixture']:
            shot['image'] = 'images/shot_' + str(number).zfill(2) + '_' + name + '_02.png'
        shot['reconstruction_label'] = '원작 설정 · 기능 설명용 재구성' if scene['id'] <= 2 else '밀러 사건 · 제공 대본 기반 창작 재연'
        if name in ['liquids', 'venom', 'rules']:
            shot['reconstruction_label'] = '기능 설명용 요청 예시 · 재구성'
        if name == 'recognition':
            shot['comparison_image'] = 'images/shot_09_strange_cup_02.png'
            shot['comparison_reveal_offset'] = max(0, lines[4]['start'] - a / 30)
        p['shots'].append(shot)
if len(p['shots']) != 18 or any(sum(s['scene'] == scene['id'] for s in p['shots']) != 3 for scene in p['scenes']):
    raise RuntimeError('6개 장면·18장 구성 확인 필요')
p['visual_policy']['unique_final_images'] = 18
p['visual_policy']['cut_rule'] = '장면당 세 장. 나레이션 의미에 맞춰 전환하고, 첫 컵과 현재의 컵 비교에만 앞선 컵 사진을 작은 인셋으로 사용.'
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP16 대사 기준 18장 구성 저장하는 단계 :: ', len(p['shots']), p['duration_seconds'], flush=True)
