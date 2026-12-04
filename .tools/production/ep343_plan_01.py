import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_343'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
dialogues = {entry['id']: entry for entry in p['dialogue']}
p['shots'] = []
for scene in p['scenes']:
    lines = {c['line']: c for c in captions if c['scene'] == scene['id'] and c['type'] == 'narration'}
    if scene['id'] == 1:
        changes = [lines[2]['start']]
    elif scene['id'] == 2:
        changes = [dialogues['research_question']['start']]
    elif scene['id'] == 3:
        changes = [lines[2]['start'], lines[3]['start']]
    elif scene['id'] == 4:
        changes = [dialogues['research_time']['start']]
    elif scene['id'] == 5:
        changes = [lines[2]['start']]
    elif scene['id'] == 6:
        changes = [lines[1]['start']]
    else:
        changes = [dialogues['research_last']['start'], dialogues['god_last']['start']]
    bounds = [round(scene['start'] * 30)] + [round(value * 30) for value in changes] + [round(scene['end'] * 30)]
    definitions = [d for d in p['shot_definitions'] if d['scene'] == scene['id']]
    if len(definitions) + 1 != len(bounds) or any(bounds[i + 1] <= bounds[i] for i in range(len(bounds) - 1)):
        raise RuntimeError('장면 전환 구성 확인 필요: ' + str(scene['id']))
    for index, definition in enumerate(definitions):
        a, b = bounds[index:index + 2]
        name = definition['name']
        stem = 'shot_' + str(definition['id']).zfill(2) + '_' + name + '_01'
        p['shots'].append({'id': definition['id'], 'scene': scene['id'], 'name': name, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'label': definition['label'], 'motion': 'none', 'graphic': name if name in ['control', 'rooftop', 'records'] else None, 'reconstruction_label': '원작 발견·체류 기록 재구성' if scene['id'] == 1 else '제공 대본 기반 독립 창작 재연'})
        if name == 'prague':
            p['shots'][-1]['clip'] = 'clips/shot_01_prague_02.mp4'
        if name == 'resumed_city':
            p['shots'][-1]['image'] = 'images/shot_13_resumed_city_04.png'
            p['shots'][-1]['clip'] = 'clips/shot_13_resumed_city_03.mp4'
        if name == 'earth':
            p['shots'][-1]['image'] = 'images/shot_11_earth_02.png'
            p['shots'][-1]['clip'] = 'clips/shot_11_earth_02.mp4'
freeze_start = next(shot['start'] for shot in p['shots'] if shot['name'] == 'frozen_coffee')
resume = next(shot['start'] for shot in p['shots'] if shot['name'] == 'resumed_city')
if abs(resume - freeze_start - 60) > 1 / 300:
    raise RuntimeError('정지 구간 60초 오차 확인 필요: ' + str(resume - freeze_start))
p['experiment'] = {'freeze_start': freeze_start, 'resume': resume, 'elapsed_seconds': resume - freeze_start, 'freeze_frames': round((resume - freeze_start) * 30), 'watch_progress': '연구원 시계만 영상 경과에 맞춰 진행. 외부 시계는 고정.'}
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'active_images': [shot['image'] for shot in p['shots']], 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP17 7개 장면·16컷·60초 구간 저장하는 단계 :: ', p['duration_seconds'], p['experiment'], flush=True)
