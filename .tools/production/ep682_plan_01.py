import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_682'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
graphics = {'telemetry': 'telemetry', 'adaptation': 'adaptation', 'briefing': 'briefing', 'empty_lab': 'isolation', 'hope': 'test_log', 'detection': 'detection', 'observer': 'alert', 'voice_log': 'record'}
p['shots'] = []
for scene in p['scenes']:
    lines = {c['line']: c for c in captions if c['scene'] == scene['id'] and c['type'] == 'narration'}
    anchors = {1: [3], 2: [3], 3: [2], 4: [2, 3], 5: [2, 4], 6: [2], 7: [2, 4], 8: [3]}[scene['id']]
    bounds = [round(scene['start'] * 30)] + [round(lines[line]['start'] * 30) for line in anchors] + [round(scene['end'] * 30)]
    definitions = [definition for definition in p['shot_definitions'] if definition['scene'] == scene['id']]
    if len(bounds) != len(definitions) + 1 or any(bounds[i + 1] <= bounds[i] for i in range(len(bounds) - 1)):
        raise RuntimeError('장면 전환 구성 확인 필요: ' + str(scene['id']))
    for index, definition in enumerate(definitions):
        a, b = bounds[index:index + 2]
        name = definition['name']
        stem = 'shot_' + str(definition['id']).zfill(2) + '_' + name + '_01'
        shot = {'id': definition['id'], 'scene': scene['id'], 'name': name, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'label': definition['label'], 'graphic': graphics.get(name), 'motion': 'vapor' if name in ['acid', 'aftermath'] else 'dust' if name == 'wall' else 'none', 'reconstruction_label': '원작 개체 설정 · 설명용 재구성' if scene['id'] <= 2 else 'ZERO-LIFE 사건 · 독립 창작 재연'}
        if name == 'regeneration':
            shot['healed_image'] = 'references/regeneration_healed_01.png'
        if name == 'pause':
            shot['image'] = 'images/shot_15_pause_02.png'
        if name == 'detection':
            shot['clip'] = 'clips/shot_12_detection_02.mp4'
        p['shots'].append(shot)
p['visual_policy']['unique_final_images'] = 19
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [shot['image'] for shot in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP18 8개 장면·19컷 저장하는 단계 :: ', p['duration_seconds'], len(p['shots']), flush=True)
