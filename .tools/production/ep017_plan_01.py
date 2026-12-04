import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_017'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
p['shots'] = []
for scene in p['scenes']:
    lines = {c['line']: c for c in captions if c['scene'] == scene['id']}
    start, end = scene['start'], scene['end']
    definitions = [s for s in p['shot_definitions'] if s['scene'] == scene['id']]
    if scene['id'] == 1:
        times = [start, 2.7, end]
    elif scene['id'] == 2:
        definitions = [definitions[0], definitions[2], definitions[1]]
        times = [start, lines[4]['start'], lines[5]['start'], end]
    elif scene['id'] == 3:
        times = [start, lines[2]['start'] - .5, lines[2]['start'] + 3.0, end]
    elif scene['id'] == 4:
        times = [start, start + 1.1, lines[2]['start'], end]
    elif scene['id'] == 5:
        times = [start, lines[2]['start'], lines[2]['start'] + 3.0, end]
    elif scene['id'] == 6:
        times = [start, lines[2]['start'], lines[4]['start'] - 1.8, end]
    else:
        times = [start, lines[2]['start'], lines[3]['start'] - 2.0, end]
    bounds = [round(t * 30) for t in times]
    if any(b <= a for a, b in zip(bounds, bounds[1:])):
        raise RuntimeError('컷 배치 확인 필요: ' + str(scene['id']))
    for i, definition in enumerate(definitions):
        a, b = bounds[i:i + 2]
        stem = 'shot_' + str(definition['id']).zfill(2) + '_' + definition['name'] + '_01'
        shot = {**definition, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4'}
        if shot['name'] == 'deployment':
            shot['image'] = 'images/shot_09_deployment_03.png'
        if shot['name'] in ['deployment', 'absorption']:
            shot['clip'] = 'clips/' + stem.replace('_01', '_02') + '.mp4'
        if shot['name'] in ['metal_test', 'absorption']:
            shot['end_image'] = 'references/' + shot['name'] + '_after_01.png'
            shot['mid_image'] = 'references/' + shot['name'] + '_smoke_01.png'
        p['shots'].append(shot)
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP21 장면과 컷 배치하는 단계 :: ', p['duration_seconds'], [(s['id'], round(s['end'] - s['start'], 2)) for s in p['shots']], flush=True)
