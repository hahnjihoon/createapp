import hashlib
import json
import shutil
import time
from pathlib import Path

import requests
from huggingface_hub import HfApi

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
DESTINATION = BASE / '.tools/ltx_models/direct'
assert shutil.disk_usage(BASE).free > 60 * 1024 ** 3
jobs = []
sources = [('Lightricks/LTX-Video', '8984fa25007f376c1a299016d0957a37a2f797bb'),
           ('PixArt-alpha/PixArt-XL-2-1024-MS', 'b89adadeccd9ead2adcb9fa2825d3fabec48d404')]
for repo, revision in sources:
    info = HfApi().model_info(repo, revision=revision, files_metadata=True)
    for item in info.siblings:
        if repo.startswith('Lightricks'):
            selected = item.rfilename in ['ltxv-2b-0.9.6-distilled-04-25.safetensors', 'LTX-Video-Open-Weights-License-0.X.txt']
            folder = DESTINATION
        else:
            selected = item.rfilename.startswith(('text_encoder/', 'tokenizer/'))
            folder = DESTINATION / 'pixart'
        if not selected:
            continue
        checksum = item.lfs.sha256 if item.lfs else None
        jobs.append({'repo': repo, 'revision': revision, 'file': item.rfilename, 'bytes': item.size,
                     'sha256': checksum, 'target': str(folder / item.rfilename)})
for item in jobs:
    target = Path(item['target'])
    assert target.resolve().is_relative_to(DESTINATION.resolve())
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        assert target.stat().st_size == item['bytes']
        continue
    partial = target.with_suffix(target.suffix + '.part')
    offset = partial.stat().st_size if partial.exists() else 0
    print('영상 모델 자료를 순서대로 받는 단계 :: ', item['file'], offset, item['bytes'], flush=True)
    url = 'https://huggingface.co/' + item['repo'] + '/resolve/' + item['revision'] + '/' + item['file']
    headers = {'Range': f'bytes={offset}-'} if offset else {}
    started = time.monotonic()
    with requests.get(url, headers=headers, stream=True, timeout=(15, 45)) as response:
        assert response.status_code == (206 if offset else 200), (item['file'], response.status_code)
        if offset:
            assert response.headers['Content-Range'].startswith(f'bytes {offset}-')
        written, report_at = offset, offset + 256 * 1024 ** 2
        with partial.open('ab' if offset else 'wb') as output:
            for chunk in response.iter_content(1024 * 1024):
                if chunk:
                    output.write(chunk)
                    written += len(chunk)
                    if written >= report_at:
                        print('영상 모델 자료를 저장하는 단계 :: ', item['file'], round(written / item['bytes'] * 100, 1), flush=True)
                        report_at = written + 256 * 1024 ** 2
    assert partial.stat().st_size == item['bytes'], (item['file'], partial.stat().st_size)
    with partial.open('rb') as file:
        checksum = hashlib.file_digest(file, 'sha256').hexdigest()
    if item['sha256']:
        assert checksum == item['sha256'], item['file']
    partial.replace(target)
    print('영상 모델 자료의 저장을 확인하는 단계 :: ', item['file'], round(time.monotonic() - started, 1), flush=True)
(EPISODE / 'work/local_motion_models.json').write_text(json.dumps({'checkpoint': str(DESTINATION / 'ltxv-2b-0.9.6-distilled-04-25.safetensors'),
    'text_encoder': str(DESTINATION / 'pixart'), 'license': str(DESTINATION / 'LTX-Video-Open-Weights-License-0.X.txt'),
    'downloads': jobs}, indent=2), encoding='utf-8')
print('로컬 동작 영상 모델 준비를 완료하는 단계 :: ', len(jobs), flush=True)
