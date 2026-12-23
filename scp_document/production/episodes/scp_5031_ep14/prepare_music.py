import hashlib
import json
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
PREVIOUS = BASE / 'scp_document/video/scp_5888_ep13'
sources = json.loads((PREVIOUS / 'music/credits.json').read_text(encoding='utf-8'))
credits = []
for track in sources:
    if track['title'] not in ['Long Note Two', 'Clean Soul', 'Blue Feather', 'Almost in F']:
        continue
    source = PREVIOUS / track['file']
    destination = EPISODE / track['file']
    assert destination.resolve().is_relative_to(EPISODE.resolve())
    with source.open('rb') as file:
        assert hashlib.file_digest(file, 'sha256').hexdigest() == track['sha256']
    if destination.exists():
        with destination.open('rb') as file:
            assert hashlib.file_digest(file, 'sha256').hexdigest() == track['sha256']
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    track['reuse_scope'] = 'Previously downloaded licensed music only; no previous episode images or outputs reused.'
    credits.append(track)
assert len(credits) == 4
(EPISODE / 'music/credits.json').write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding='utf-8')
print('사용할 음원과 공개 크레딧을 보존하는 단계 :: ', len(credits), flush=True)
