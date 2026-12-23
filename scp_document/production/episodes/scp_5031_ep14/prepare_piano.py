import hashlib
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
folder = EPISODE / 'music/piano_samples'
folder.mkdir(parents=True, exist_ok=True)
revision = 'c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e'
prefix = 'Chordophones/Zithers/Grand Piano, Kawai/Sustains/'
files = ['LICENSE', 'README.md'] + [prefix + f'GPiano_sus_{note}_v2_rr1_Player.wav' for note in ['C4', 'D4', 'E4']]
records = []
for remote in files:
    source = f'https://raw.githubusercontent.com/sgossner/VCSL/{revision}/' + quote(remote, safe='/')
    destination = folder / Path(remote).name
    if not destination.exists():
        with urlopen(source, timeout=30) as response:
            data = response.read()
        assert len(data) > 1000, remote
        destination.write_bytes(data)
    with destination.open('rb') as file:
        checksum = hashlib.file_digest(file, 'sha256').hexdigest()
    records.append({'source': source, 'file': str(destination.relative_to(EPISODE)), 'sha256': checksum})
(folder / 'credits.json').write_text(json.dumps({'title': 'VCSL Kawai grand piano single-note samples',
    'author': 'Versilian Studios LLC', 'repository': 'https://github.com/sgossner/VCSL',
    'revision': revision, 'license': 'CC0 1.0', 'license_url': 'https://creativecommons.org/publicdomain/zero/1.0/',
    'use': 'Original isolated notes and a three-note learning pattern; no existing melody reproduced.',
    'files': records}, ensure_ascii=False, indent=2), encoding='utf-8')
print('피아노 단음 원본과 사용 근거를 보존하는 단계 :: ', len(records) - 2, flush=True)
