import json
import math
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_173'
p = json.loads((root / 'project_03.json').read_text(encoding='utf-8'))
pools = [
    [('containment', 0), ('containment', 1), ('eyes', 0), ('containment', 3), ('containment', 2)],
    [('eyes', 2), ('eyes', 3), ('protocol', 0), ('protocol', 1), ('eyes', 1), ('protocol', 2), ('protocol', 3)],
    [('city', 0), ('city', 1), ('city', 2), ('city', 3), ('positions', 0), ('positions', 1)],
    [('platform', 0), ('platform', 1), ('platform', 2), ('platform', 3), ('positions', 2), ('positions', 3), ('panic', 2)],
    [('panic', 0), ('panic', 1), ('panic', 3), ('control', 0), ('control', 1), ('control', 3)],
    [('aftermath', 0), ('aftermath', 1), ('aftermath', 2), ('control', 2), ('aftermath', 3), ('records', 0), ('records', 1), ('records', 2), ('records', 3)],
]
if p['scenes'][0]['end'] - p['scenes'][0]['start'] > 20:
    pools[0].insert(3, pools[1].pop())
labels = {
    ('containment', 1): '재질: 콘크리트 · 철근 · 도색 흔적', ('containment', 2): 'SCP-173 · OBJECT CLASS: EUCLID',
    ('protocol', 0): '격리실 진입: 최소 3명', ('protocol', 1): '최소 2명 · 직접 시선 유지', ('protocol', 2): '눈을 깜빡이기 전 서로 알릴 것', ('protocol', 3): '직접 시선 · 구조 설명용 재구성',
    ('city', 1): '운송 차량 사고 · 창작 사건', ('city', 2): '격리 장치 파손 · 개체 이탈', ('positions', 0): '역내 감시 기록 · 창작 재연', ('positions', 1): '계단 아래에서 재포착',
    ('platform', 0): '마지막 열차', ('positions', 3): '이전보다 가까워진 조각상',
    ('panic', 3): '비상 통화 연결', ('control', 0): '지하철 관제센터', ('control', 2): '모니터 속 기록 영상', ('control', 3): '시선 단절',
    ('aftermath', 0): '다음 역 · 승강장', ('records', 1): '승객의 마지막 통화 기록',
}
assets = {}
used = set()
p['shots'] = []
for scene, layout in zip(p['scenes'], pools):
    first, last = round(scene['start'] * 30), round(scene['end'] * 30)
    count = len(layout)
    if not 60 * count <= last - first <= 120 * count:
        minimum, maximum = math.ceil((last - first) / 120), (last - first) // 60
        count = min(len(layout), maximum)
        if count < minimum:
            raise RuntimeError('새 이미지 추가 필요: ' + str((scene['id'], (last - first) / 30)))
        indices = [round(i * (len(layout) - 1) / (count - 1)) for i in range(count)] if count > 1 else [0]
        layout = [layout[i] for i in indices]
    bounds = [round(first + (last - first) * i / len(layout)) for i in range(len(layout) + 1)]
    for index, (name, pose) in enumerate(layout):
        if (name, pose) in used:
            raise RuntimeError('이미지 재사용: ' + str((name, pose)))
        used.add((name, pose))
        assets[name] = {'path': 'images/source/' + name + '_01.png', 'type': 'atlas', 'grid': [2, 2]}
        a, b = bounds[index:index + 2]
        if not 60 <= b - a <= 120:
            raise RuntimeError('2~4초 컷 길이 확인 필요: ' + str((scene['id'], a, b)))
        number = len(p['shots']) + 1
        stem = 'cut_' + str(number).zfill(2) + '_' + name + ('_02' if scene['id'] == 4 else '_01')
        shot = {'id': number, 'scene': scene['id'], 'name': name, 'pose': pose, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'gif': 'gifs/' + stem + '.gif', 'label': labels.get((name, pose), ''), 'motion': 'rain' if name == 'city' else 'intercom' if name == 'panic' and pose == 3 else 'screen' if name == 'records' and pose == 1 else 'none'}
        if scene['id'] >= 3:
            shot['reconstruction_label'] = '마지막 열차 사건 · 제공 대본 기반 창작 재연'
        elif name == 'protocol' and pose == 3:
            shot['reconstruction_label'] = '격리 절차 · 설명용 재구성'
        if (name, pose) == ('eyes', 0):
            shot['blink_out'] = True
        if (name, pose) == ('control', 3):
            shot['cut_out'] = True
        shot['graphic'] = 'sightline' if (name, pose) == ('protocol', 3) else None
        p['shots'].append(shot)
p['visual_policy']['unique_final_images'] = len(p['shots'])
p['visual_policy']['statue_reference'] = 'references/statue_reference_01.png'
p['visual_policy']['passenger_reference'] = 'images/source/platform_01.png'
p['visual_policy']['direct_vs_monitor'] = '원작의 직접 시선 규정을 바탕으로 한 창작 사건의 연출. CCTV와 간접 관찰의 모든 조건을 원작의 확정 사실로 일반화하지 않음.'
(root / 'assets_01.json').write_text(json.dumps(assets, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_03.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP14 장면 구성 저장하는 단계 :: ', len(p['shots']), p['duration_seconds'], flush=True)
