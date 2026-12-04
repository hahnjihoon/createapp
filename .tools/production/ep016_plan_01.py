import json
import math
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_016'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
pools = [
    [('mine', 0), ('mine', 2), ('mine', 3), ('science', 0), ('science', 2), ('science', 3)],
    [('camp_ext', 0), ('camp_ext', 1), ('camp_ext', 2), ('camp_ext', 3), ('science', 1)],
    [('base_life', 0), ('base_life', 1), ('base_life', 2), ('base_life', 3), ('storm', 0), ('storm', 1), ('storm', 2)],
    [('adaptation', 1), ('storm', 3), ('adaptation', 0), ('adaptation', 2), ('adaptation', 3)],
    [('migration', 0), ('migration', 1), ('migration', 2), ('migration', 3), ('icecave', 0), ('icecave', 1), ('icecave', 2), ('icecave', 3)],
    [('underwater', 0), ('underwater', 1), ('underwater', 2), ('underwater', 3), ('ending', 1)],
    [('rescue', 0), ('diary', 1), ('diary', 2), ('rescue', 1), ('rescue', 2), ('rescue', 3), ('diary', 0), ('diary', 3)],
    [('ending', 0), ('ending', 2), ('ending', 3)],
]
labels = {
    ('science', 0): 'SCP-016 · 병원체 분석', ('science', 2): '고스트레스 상황 · 숙주 DNA 재작성', ('science', 3): '신체 재구성 · 의학적 상상도',
    ('camp_ext', 1): '남극 극지 연구기지', ('camp_ext', 3): '고대 얼음층 · 미세 조직 발견',
    ('base_life', 0): '기지 인원: 32명', ('base_life', 3): '감염 확인: 32명', ('storm', 0): '외부 지원: 불가능', ('storm', 2): '난방시설 정지',
    ('adaptation', 0): '저온 환경 적응 · 창작 설정', ('adaptation', 1): '연구원 음성 기록', ('adaptation', 2): '손가락 사이의 막 형성', ('adaptation', 3): '감염자별 체온 분포 · 재구성',
    ('migration', 0): '감염 확인 후 10일', ('migration', 1): '생존자 이동 개시', ('migration', 2): '이동 방향: 빙하 아래', ('icecave', 3): '빙하 하부의 지하 수역',
    ('underwater', 2): '수중 생활에 적응한 형태 · 창작 설정', ('underwater', 3): '서로 다른 변이 형태',
    ('diary', 1): '회수된 영상 일지 · 창작 재연', ('diary', 3): '빙하 아래 · 미확인 생체 신호',
}
motion_types = {
    'mine': 'dust', 'science': 'micro', 'camp_ext': 'snow', 'base_life': 'breath', 'storm': 'blizzard', 'adaptation': 'snow',
    'migration': 'snow', 'icecave': 'ice', 'underwater': 'water', 'rescue': 'snow', 'diary': 'signal', 'ending': 'water',
}
assets = {}
p['shots'] = []
used = set()
for scene, pool in zip(p['scenes'], pools):
    start, end = round(scene['start'] * 30), round(scene['end'] * 30)
    seconds = (end - start) / 30
    minimum = math.ceil((end - start) / 120)
    maximum = (end - start) // 60
    count = min(len(pool), maximum, max(minimum, round(seconds / 2.7)))
    if count < minimum:
        raise RuntimeError('장면 이미지 추가 필요: ' + str(scene['id']) + ' ' + str(seconds))
    indices = [round(i * (len(pool) - 1) / (count - 1)) for i in range(count)] if count > 1 else [0]
    layout = [pool[i] for i in indices]
    if scene['id'] == 3:
        required = [('base_life', 0), ('base_life', 3), ('storm', 0)]
        selected = set(layout)
        for key in required:
            if key not in selected:
                for index in range(len(layout) - 1, -1, -1):
                    if layout[index] not in required:
                        selected.remove(layout[index])
                        layout[index] = key
                        selected.add(key)
                        break
        layout.sort(key=pool.index)
    bounds = [round(start + (end - start) * i / count) for i in range(count + 1)]
    for index, (name, pose) in enumerate(layout):
        if (name, pose) in used:
            raise RuntimeError('같은 이미지 재사용: ' + str((name, pose)))
        used.add((name, pose))
        assets[name] = {'path': 'images/source/' + name + '_01.png', 'type': 'atlas', 'grid': [2, 2]}
        a, b = bounds[index:index + 2]
        if not 60 <= b - a <= 120:
            raise RuntimeError('2~4초 컷 길이 확인 필요: ' + str((scene['id'], a, b)))
        number = len(p['shots']) + 1
        stem = 'cut_' + str(number).zfill(2) + '_' + name + '_01'
        shot = {'id': number, 'scene': scene['id'], 'name': name, 'pose': pose, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'gif': 'gifs/' + stem + '.gif', 'motion': motion_types[name], 'label': labels.get((name, pose), '')}
        if name == 'ending' and pose == 0:
            shot['motion'] = 'orbital'
        if name == 'science':
            shot['reconstruction_label'] = '분석용 재구성 · 실제 현미경·의료 자료 아님'
        elif scene['id'] >= 2:
            shot['reconstruction_label'] = '남극 집단 감염 사건 · 창작 재연'
        if name == 'base_life' and pose == 3:
            shot['graphic'] = 'infection'
        elif name == 'science' and pose == 2:
            shot['graphic'] = 'dna'
        elif name == 'diary' and pose == 3:
            shot['graphic'] = 'sonar'
        else:
            shot['graphic'] = None
        p['shots'].append(shot)
p['visual_policy']['unique_final_images'] = len(p['shots'])
(root / 'assets_01.json').write_text(json.dumps(assets, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP13 빠른 컷 구성 저장하는 단계 :: ', len(p['shots']), p['duration_seconds'], flush=True)
