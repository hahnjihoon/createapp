import json
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_18901'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
timing = json.loads((root / '.production/narration_timing_01.json').read_text(encoding='utf-8'))
targets = [21, 22, 22, 22, 25, 21.21]
heads = [1.3, .4, .5, 2.4, .25, .35]
pauses = [{'1': .65, '2': .3}, {'1': .45, '2': .5, '3': .35}, {'1': .35, '2': .6, '3': .5}, {'1': 1.1, '2': .45, '3': .35}, {'1': .65, '2': .45, '3': .55}, {'1': .4, '2': .3, '3': .35}]
for index, scene in enumerate(p['scenes']):
    speech = timing[index]['speech_end'] - timing[index]['speech_start']
    extra = targets[index] - speech - (.14 if index < 5 else 0)
    scene['head_seconds'] = heads[index]
    scene['after_line_pause_seconds'] = pauses[index]
    scene['tail_seconds'] = round(extra - heads[index] - sum(pauses[index].values()), 6)
    if scene['tail_seconds'] < 0:
        raise RuntimeError('관측 시간 배치 확인 필요')
p['visual_policy']['hold_reason'] = '차량 소실 전후와 실제 차량 대조, 비행기 복제, 열린 눈의 최면, 터널의 생체 변화, 공동의 규모, 점액질 포획과 마지막 차량을 같은 컷에서 관찰한다. 추가 대사나 컷 없이 원음 속도 유지.'
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
audio_path = base / '.tools/production/ep18901_audio_01.py'
source = audio_path.read_text(encoding='utf-8')
source = source.replace('pieces.extend([chunk,np.zeros(round(.042*sample_rate))])', 'pause = .042 + scene.get("after_line_pause_seconds", {}).get(str(i + 1), 0)\n        pieces.extend([chunk,np.zeros(round(pause*sample_rate))])')
source = source.replace('local+=len(chunk)/sample_rate+.042', 'local+=len(chunk)/sample_rate+pause')
audio_path.write_text(source, encoding='utf-8')
print('EP20 소실·최면·공동 관측 시간 배치하는 단계 :: ', [s['tail_seconds'] for s in p['scenes']], flush=True)
