import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_18901'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
p['shots'] = []
for scene in p['scenes']:
    lines = {c['line']: c for c in captions if c['scene'] == scene['id']}
    if scene['id'] == 1:
        times = [scene['start'], 3.6, lines[2]['start'], scene['end']]
    elif scene['id'] in [2, 3]:
        times = [scene['start'], lines[2]['start'], lines[3]['start'], scene['end']]
    elif scene['id'] == 4:
        times = [scene['start'], lines[1]['start'], lines[2]['start'], scene['end']]
    elif scene['id'] == 5:
        times = [scene['start'], lines[1]['start'] + 2.1, lines[2]['start'], lines[4]['start'], scene['end']]
    else:
        times = [scene['start'], lines[2]['start'], lines[3]['start'], lines[4]['start'], scene['end']]
    bounds = [round(t * 30) for t in times]
    definitions = [s for s in p['shot_definitions'] if s['scene'] == scene['id']]
    if len(bounds) != len(definitions) + 1 or any(b <= a for a, b in zip(bounds, bounds[1:])):
        raise RuntimeError('영상 컷 배치 확인 필요')
    for index, definition in enumerate(definitions):
        a, b = bounds[index:index + 2]
        stem = 'shot_' + str(definition['id']).zfill(2) + '_' + definition['name'] + '_01'
        shot = {**definition, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'reconstruction_label': '비공식 창작 · 사건 재연'}
        if definition['name'] in ['cctv', 'airfield', 'containment', 'robot']:
            shot['end_image'] = 'references/' + definition['name'] + '_empty_01.png'
        if definition['name'] == 'cctv':
            shot['change_at'] = round(lines[1]['end'] - shot['start'] - .25, 3)
            shot['transition'] = 'instant'
        elif definition['name'] == 'airfield':
            shot['change_at'] = round(lines[3]['end'] - shot['start'] + .6, 3)
            shot['transition'] = 'instant'
        elif definition['name'] in ['containment', 'robot']:
            shot['change_at'] = 2.0 if definition['name'] == 'containment' else 1.1
            shot['transition'] = 'melt'
            shot['melt_image'] = 'references/' + definition['name'] + '_melt_01.png'
        if definition['name'] == 'sundew':
            shot['end_image'] = 'images/shot_13_trapped_01.png'
            shot['change_at'] = max(.8, (b - a) / 30 - .8)
            shot['transition'] = 'dissolve'
        if definition['name'] == 'dissolve':
            shot['begin_image'] = 'references/car_intact_01.png'
            shot['change_at'] = round(lines[3]['start'] - shot['start'] - .4, 3)
            shot['transition'] = 'fall'
        p['shots'].append(shot)
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP20 6개 장면·20컷 배치하는 단계 :: ', p['duration_seconds'], [(s['id'], round(s['end']-s['start'],2)) for s in p['shots']], flush=True)
