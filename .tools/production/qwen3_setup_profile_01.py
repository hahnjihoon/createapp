import hashlib
import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
profile_path = base / '.tools/production/voice_profiles/scp7179_approved_20261216/profile.json'
profile = json.loads(profile_path.read_text(encoding='utf-8'))
for name, digest in [(profile['reference_audio'], profile['reference_sha256']), (profile['reference_text'], profile['text_sha256'])]:
    path = profile_path.parent / name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError('SCP-7179 고정 기준 파일을 확인해야 합니다: ' + str(path))
source = base / '.agents/skills/qwen3-narration'
target = Path.home() / '.codex/skills/qwen3-narration'
(target / 'agents').mkdir(parents=True, exist_ok=True)
for name in ['SKILL.md', 'agents/openai.yaml']:
    shutil.copyfile(source / name, target / name)
print('사용자와 프로젝트의 고정 음색 설정을 맞추는 단계 :: ', profile['profile_id'], profile['model_revision'], flush=True)
