import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_3000'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
heads = [1.7, .35, .55, .45, .4, .45, .5]
tails = [2.7, 1.5, 3.5, 3.5, 3.0, 2.7, 1.4]
for scene, head, tail in zip(p['scenes'], heads, tails):
    scene['head_seconds'] = head
    scene['tail_seconds'] = tail
p['audio_policy']['semantic_holds'] = '해상과 심해의 공간, 빈자리, 같은 얼굴, 1971년 실종 기록, 따뜻한 기억의 여운을 관찰하는 같은 컷의 시간을 배치. 추가 컷과 음성 늘이기 없음.'
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP19 장면 관측 시간 배치하는 단계 :: ', sum(heads) + sum(tails), flush=True)
