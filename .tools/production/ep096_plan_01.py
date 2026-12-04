import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_096'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
labels = [
    ['SCP FOUNDATION', 'CLASSIFIED DOCUMENTARY', 'EP.11 — SCP-096', 'OBJECT CLASS: EUCLID'],
    ['신장 2.38m · 팔 길이 각각 약 1.5m', '근육량: 극히 적음', '피부 색소: 극소량 · 체모: 없음', '턱 개방 범위: 일반 인간의 약 4배'],
    ['기원: 불명', '탄생 경위: 불명', '자연 서식지: 기밀', '극저온 회수 기록 · 떨림 관측 없음'],
    ['평상시 상태: 온순', '고등 지적 능력: 미확인', '벽 주변을 반복적으로 이동', '시각 기능: 불명'],
    ['사진 관측: 발동', '직접 관측 · 사진 · 영상 모두 발동', '4픽셀 노출 사례 확인', '노출 후 울음 · 비명 · 얼굴 가림'],
    ['추적 개시: 노출 후 약 1~2분', '기록 이동 속도: 35km/h 이상', '심해 접근 기록: 10,800m', '목표 위치 파악 원리: 불명'],
    ['물리적 저지: 매우 어려움', '신체 손상 상태에서도 활동 가능', '골격 내구성: 극도로 높음', '강력한 충격에도 골격 유지 사례'],
    ['사진과 그림의 반응 차이', '직접 그린 그림: 반응 없음', '사진: 반응 발생 · 그림: 반응 없음', '예방 방법: 얼굴 노출 차단'],
    ['격리 등급: Euclid · 밀폐 강철 큐브', '격리실 5m × 5m × 5m · 매주 검사', '영상 감시: 금지 · 압력·레이저 감지', '격리 구조 · 외부 통제 중심'],
    ['SCP-096 — THE SHY GUY', 'OBJECT CLASS: EUCLID', '기밀 기록 종료', 'SECURE. CONTAIN. PROTECT.'],
]
assets = {}
p['shots'] = []
for scene, values in zip(p['scenes'], labels):
    name = scene['name']
    assets[name] = {'path': 'images/source/' + name + '_01.png', 'type': 'atlas', 'grid': [2, 2]}
    first, last = round(scene['start'] * 30), round(scene['end'] * 30)
    bounds = [round(first + (last - first) * i / 4) for i in range(5)]
    for pose in range(4):
        number = len(p['shots']) + 1
        a, b = bounds[pose:pose + 2]
        if not 60 <= b - a <= 120:
            raise RuntimeError('컷 길이 확인 필요: ' + str(number))
        stem = 'cut_' + str(number).zfill(2) + '_' + name + '_01'
        shot = {'id': number, 'scene': scene['id'], 'name': name, 'pose': pose, 'start': a / 30, 'end': b / 30, 'frames': b - a, 'image': 'images/' + stem + '.png', 'clip': 'clips/' + stem + '.mp4', 'gif': 'gifs/' + stem + '.gif', 'label': values[pose]}
        if (name == 'anatomy' and pose == 3) or (name == 'durability' and pose in [2, 3]) or (name == 'containment' and pose == 3):
            shot['illustration_label'] = '기능 설명용 분석 모형'
        if name == 'snowfield':
            shot['illustration_label'] = '저온 회수 기록의 가상 재연 · 장소 미상'
        if name == 'behavior':
            shot['illustration_label'] = '가상 재연 · 실제 감시 영상 아님'
        shot['safe_plate'] = (name == 'anatomy') or (name == 'durability' and pose in [2, 3]) or (name == 'ending' and pose in [0, 1]) or (name == 'exposure' and pose == 3) or (name == 'prevention' and pose in [1, 2, 3])
        shot['graphic'] = 'measurement' if name == 'anatomy' and pose == 0 else 'pixels' if name == 'exposure' and pose == 2 else 'pressure' if name == 'behavior' and pose == 2 else 'laser' if name == 'containment' and pose == 2 else None
        p['shots'].append(shot)
p['visual_policy']['unique_final_images'] = len(p['shots'])
p['visual_policy']['unique_source_views'] = len(p['shots'])
p['visual_policy']['motion'] = '새로운 이미지 컷마다 측정선·검출선·분석 그래픽을 편집으로 삽입. 전체 화면 일렁임과 왜곡 없음.'
(root / 'assets_01.json').write_text(json.dumps(assets, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
prompts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted((root / 'prompts').glob('*_01.json'))]
(root / 'image_prompts_01.json').write_text(json.dumps({'generator': 'built-in image_gen', 'prompts': prompts}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP11 컷 구성 저장하는 단계 :: ', len(p['shots']), p['duration_seconds'], flush=True)
