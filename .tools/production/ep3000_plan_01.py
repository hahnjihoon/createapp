import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_3000'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
graphics = {'biochem': 'sample', 'seventh_place': 'manifest', 'faces': 'faces', 'archive': 'match', 'quarantine': 'assessment', 'ward': 'shared_memory'}
p['shots'] = []
for scene in p['scenes']:
    lines = {c['line']: c for c in captions if c['scene'] == scene['id'] and c['type'] == 'narration'}
    anchors = {1: [2], 2: [2], 3: [2], 4: [2, 3], 5: [3], 6: [3], 7: [4]}[scene['id']]
    bounds = [round(scene['start'] * 30)] + [round(lines[line]['start'] * 30) for line in anchors] + [round(scene['end'] * 30)]
    definitions = [definition for definition in p['shot_definitions'] if definition['scene'] == scene['id']]
    if len(bounds) != len(definitions) + 1 or any(bounds[i + 1] <= bounds[i] for i in range(len(bounds) - 1)):
        raise RuntimeError('장면 전환 구성 확인 필요: ' + str(scene['id']))
    for index, definition in enumerate(definitions):
        a, b = bounds[index:index + 2]
        name = definition['name']
        stem = 'shot_' + str(definition['id']).zfill(2) + '_' + name + '_01'
        shot = {'id': definition['id'], 'scene': scene['id'], 'name': name, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'label': definition['label'], 'graphic': graphics.get(name), 'motion': 'marine_snow' if name in ['descent', 'secretion', 'last_eye'] else 'rain' if name in ['horizon', 'launch', 'fishing1971'] else 'dust' if name in ['first_memory', 'second_memory'] else 'none', 'reconstruction_label': '원작 개체 설정 · 설명용 재구성' if scene['id'] <= 2 else '3000-19 · 독립 창작 재연'}
        if name in ['launch', 'seventh_place']:
            shot['image'] = 'images/shot_' + str(definition['id']).zfill(2) + '_' + name + '_02.png'
        if name == 'quarantine':
            shot['image'] = 'images/shot_12_quarantine_02.png'
            shot['clip'] = 'clips/shot_12_quarantine_02.mp4'
        if name == 'faces':
            shot['image'] = 'images/shot_09_faces_02.png'
            shot['clip'] = 'clips/shot_09_faces_02.mp4'
        if name in ['faces', 'archive']:
            shot['sketch'] = 'references/fisher_sketch_01.png'
        if name == 'archive':
            shot['archive_photo'] = 'references/fisher_archive_01.png'
        if name == 'ward':
            shot['drawing'] = 'references/memory_drawing_01.png'
        if name == 'second_memory':
            shot['previous_image'] = 'images/shot_12_quarantine_02.png'
            shot['dissolve_seconds'] = .65
            shot['clip'] = 'clips/shot_13_second_memory_02.mp4'
        p['shots'].append(shot)
p['visual_policy']['unique_primary_images'] = 15
p['visual_policy']['physical_crew_count'] = 6
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [shot['image'] for shot in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP19 7개 장면·15컷 저장하는 단계 :: ', p['duration_seconds'], len(p['shots']), flush=True)
