import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_231'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
definitions = p['shot_definitions']
p['shots'] = []
for scene in p['scenes']:
    lines = {c['line']: c for c in captions if c['scene'] == scene['id'] and c['type'] == 'narration'}
    if scene['id'] == 1:
        changes = [lines[2]['start'], lines[3]['start']]
    elif scene['id'] == 2:
        changes = [lines[2]['start'], lines[3]['start']]
    elif scene['id'] == 3:
        changes = [lines[2]['start'], lines[4]['start']]
    elif scene['id'] == 4:
        identity = lines[4]
        phrase = identity['text'].split('두 달간', 1)[0]
        fraction = len(phrase.replace(' ', '')) / len(identity['text'].replace(' ', ''))
        changes = [identity['start'], identity['start'] + (identity['end'] - identity['start']) * fraction]
    else:
        changes = [lines[2]['start'], lines[3]['start']]
    bounds = [round(scene['start'] * 30)] + [round(x * 30) for x in changes] + [round(scene['end'] * 30)]
    if not all(bounds[i + 1] > bounds[i] for i in range(3)):
        raise RuntimeError('장면 경계 확인 필요: ' + str(scene['id']))
    for index in range(3):
        definition = definitions[(scene['id'] - 1) * 3 + index]
        number, name = definition['id'], definition['name']
        a, b = bounds[index:index + 2]
        stem = 'shot_' + str(number).zfill(2) + '_' + name + '_01'
        motion = 'rain' if name == 'warehouse' else 'beacon' if name in ['procedure_door', 'final_door'] else 'dust' if name in ['cult_records', 'procedure_records'] else 'none'
        graphic = 'files' if name == 'seven_files' else 'status' if name == 'disaster' else 'clock' if name == 'procedure_door' else None
        shot = {'id': number, 'scene': scene['id'], 'name': name, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'label': definition['label'], 'motion': motion, 'graphic': graphic}
        shot['reconstruction_label'] = '원작 기록 · 설명용 재구성'
        if name in ['ultrasound', 'disaster', 'earth']:
            shot['reconstruction_label'] = '원작 설명용 · 상징적 재구성'
        p['shots'].append(shot)
if len(p['shots']) != 15 or any(sum(s['scene'] == scene['id'] for s in p['shots']) != 3 for scene in p['scenes']):
    raise RuntimeError('5개 장면·15개 이미지 구성 확인 필요')
p['visual_policy']['unique_final_images'] = len(p['shots'])
p['visual_policy']['cut_rule'] = '장면마다 3장. 나레이션의 의미가 바뀌는 지점에 맞춰 전환하며 이전 편의 2~4초 컷 규칙은 적용하지 않음.'
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP15 대사 기준 15장 구성 저장하는 단계 :: ', len(p['shots']), p['duration_seconds'], flush=True)
