import json
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
previous = EPISODE / 'audio/revision_01'
output = EPISODE / 'audio/revision_02'
output.mkdir(exist_ok=True)
mapping = {'SCP-5888': '에스씨피 오 팔 팔 팔', 'SCP': '에스씨피'}
(EPISODE / 'script/spoken_map_02.json').write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding='utf-8')
for serial in range(1, 6):
    for source in previous.glob(f'unit_{serial:03}.*'):
        destination = output / source.name
        if destination.exists():
            continue
        if source.suffix == '.json':
            text = source.read_text(encoding='utf-8').replace(str(previous).replace('\\', '\\\\'), str(output).replace('\\', '\\\\'))
            destination.write_text(text, encoding='utf-8')
        else:
            shutil.copy2(source, destination)
print('통과한 원본을 보존하고 번호 발음만 구분하는 단계 :: ', output, flush=True)
