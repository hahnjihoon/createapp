import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_343'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
for scene in p['scenes']:
    if scene['id'] in [3, 5]:
        scene['tail_seconds'] = 3.8
    if scene['id'] == 4:
        scene['tail_seconds'] = 2.4
    if scene['id'] == 6:
        scene['head_seconds'] = 5.333333333333333
p['audio_policy']['timing_note'] = '정지한 파도·도시·지구를 관찰하고 손목시계를 확인하는 동일 컷의 여운을 사용하여 정지부터 재개까지 실제 60초를 구성. 추가 장면이나 음성 늘이기 없음.'
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP17 정지 구간 60초 구성하는 단계 :: ', [s.get('tail_seconds', 0) for s in p['scenes']], flush=True)
