import hashlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[2]
OUTPUT = ROOT / 'audio/cloned_units_05'
CACHE = ROOT / '.production/revision_05'
REFERENCE = ROOT / 'references/scp1861_voice_05'
OUTPUT.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)
REFERENCE.mkdir(parents=True, exist_ok=True)
source_reference = ROOT.parent / 'scp_3008_20261215/references/scp1861_voice_24'
for name in ['voice_clone_prompt.pt', 'reference_voice_24.wav', 'reference_text_24.txt', 'reference_manifest_24.json']:
    target = REFERENCE / name.replace('_24', '_05')
    if not target.exists():
        shutil.copy2(source_reference / name, target)
prompt_path = REFERENCE / 'voice_clone_prompt.pt'
prompt_sha = hashlib.sha256(prompt_path.read_bytes()).hexdigest()
assert prompt_sha == '7ff2e84cdf14eab9fb1daece037db7158802d51f99529876814681e4acac2ff4'
profile = json.loads((BASE / '.tools/production/voice_profiles/qwen3_native_20261217/profile.json').read_text(encoding='utf-8'))
settings = dict(profile['generation'])
settings.update(non_streaming_mode=False, max_new_tokens=1024)
scenes = json.loads((ROOT / 'script/scenes_01.json').read_text(encoding='utf-8'))
requests = []
for scene in scenes:
    group, size = [], 0
    for sentence in scene['sentences']:
        spoken = sentence.replace('SCP-3456', '에스씨피 삼사오육')
        length = len(re.sub(r'\s', '', spoken))
        if group and size + length > 150:
            requests.append({'scene': scene['scene'], 'sentences': group})
            group, size = [], 0
        group.append(spoken)
        size += length
    if group:
        requests.append({'scene': scene['scene'], 'sentences': group})
(CACHE / 'synthesis_request_05.json').write_text(json.dumps({'authorization': '주인님이 SCP-3008에서 승인한 복제 음색으로 SCP-3456을 재제작하고 배속 없이 말끝과 호흡을 끝까지 보존하도록 지시하셨습니다', 'source_script_sha256': hashlib.sha256((ROOT / 'script/source_script_01.txt').read_bytes()).hexdigest(), 'clone_prompt_sha256': prompt_sha, 'seed': 35, 'generation_settings': settings, 'tempo_factor': 1.0, 'narration_crossfade': False, 'narration_fade_out': False, 'units': requests}, ensure_ascii=False, indent=2), encoding='utf-8')
torch.set_num_threads(2)
snapshot = BASE / '.tools/qwen3_models/models--Qwen--Qwen3-TTS-12Hz-1.7B-Base/snapshots/fd4b254389122332181a7c3db7f27e918eec64e3'
model = Qwen3TTSModel.from_pretrained(snapshot, device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa', local_files_only=True)
prompt = torch.load(prompt_path, map_location='cpu', weights_only=False)
reference, rate = sf.read(REFERENCE / 'reference_voice_05.wav', dtype='float32')
with torch.inference_mode():
    embedding = model.model.extract_speaker_embedding(audio=reference, sr=rate).float().cpu().reshape(-1)
reference_embedding = embedding / embedding.norm()
accepted, serial = [], 0
old_accepted_path = CACHE / 'accepted_units_before_tail_guard_05.json'
old_accepted = json.loads(old_accepted_path.read_text(encoding='utf-8')) if old_accepted_path.exists() else []
started = time.monotonic()
while requests:
    request = requests.pop(0)
    serial += 1
    unit = OUTPUT / f'unit_{serial:03}'
    text = ' '.join(request['sentences'])
    metadata = unit.with_suffix('.json')
    if metadata.exists():
        item = json.loads(metadata.read_text(encoding='utf-8'))
        assert item['text'] == text
        samples, rate = sf.read(item['raw_wave'], dtype='float32')
    else:
        print('승인한 복제 음색으로 원래 속도로 합성하는 단계 :: ', request['scene'], serial, len(text), flush=True)
        cached = None
        for previous in old_accepted:
            if previous['text'] != text:
                continue
            previous_wave = ROOT / 'audio/cloned_units_05_before_tail_guard' / Path(previous['raw_wave']).name
            previous_samples, previous_rate = sf.read(previous_wave, dtype='float32')
            if float(np.sqrt(np.mean(previous_samples[-1200:].astype(np.float64) ** 2))) < 10 ** (-50 / 20):
                cached = previous
                break
        if cached:
            shutil.copy2(previous_wave, unit.with_suffix('.wav'))
            previous_review = previous_wave.with_suffix('.review.json')
            shutil.copy2(previous_review, unit.with_suffix('.review.json'))
            item = {**request, 'text': text, 'seed': 35, 'generation_settings': settings, 'raw_wave': str(unit.with_suffix('.wav')), 'clone_prompt_sha256': prompt_sha, 'complete_quiet_ending_reused': True, 'previous_source': str(previous_wave)}
            samples, rate = sf.read(unit.with_suffix('.wav'), dtype='float32')
            metadata.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
        else:
            synthesis_text = text + '\n\n다음 기록을 확인하겠습니다.'
            item = {**request, 'text': text, 'synthesis_text': synthesis_text, 'trailing_context': '다음 기록을 확인하겠습니다.', 'seed': 35, 'generation_settings': settings, 'raw_wave': str(unit.with_suffix('.context_raw.wav')), 'target_wave': str(unit.with_suffix('.wav')), 'clone_prompt_sha256': prompt_sha}
            unit.with_suffix('.input.json').write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
            torch.manual_seed(35)
            torch.cuda.manual_seed_all(35)
            with torch.inference_mode():
                waves, rate = model.generate_voice_clone(text=synthesis_text, language='Korean', voice_clone_prompt=prompt, **settings)
            assert rate == 24000 and len(waves) == 1
            samples = np.asarray(waves[0], dtype=np.float32)
            sf.write(unit.with_suffix('.context_raw.wav'), samples, rate, subtype='FLOAT')
            metadata.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
    review_path = unit.with_suffix('.review.json')
    if not review_path.exists():
        subprocess.run([str(BASE / '.tools/media/Scripts/python.exe'), '-X', 'utf8', '-u', str(ROOT / 'review_clone_05.py'), str(metadata)], check=True)
    review = json.loads(review_path.read_text(encoding='utf-8'))
    if not review['passed']:
        if len(request['sentences']) == 1:
            raise RuntimeError(('한 문장의 끝까지 확인이 필요합니다', item, review))
        middle = len(request['sentences']) // 2
        requests[:0] = [{'scene': request['scene'], 'sentences': request['sentences'][:middle]}, {'scene': request['scene'], 'sentences': request['sentences'][middle:]}]
        print('문장 끝을 보존하도록 구간을 줄여 다시 합성하는 단계 :: ', request['scene'], serial, flush=True)
        continue
    if item.get('target_wave'):
        if item['raw_wave'] != item['target_wave']:
            item['generation_raw_wave'] = item['raw_wave']
        item['raw_wave'] = item['target_wave']
        item['complete_target_ends_before_trailing_context'] = True
        samples, rate = sf.read(item['raw_wave'], dtype='float32')
    assert np.isfinite(samples).all()
    similarities = []
    for seconds in np.linspace(0, max(0, len(samples) / rate - 8), max(1, int(len(samples) / rate / 6))):
        clip = samples[round(seconds * rate):round((seconds + 8) * rate)]
        with torch.inference_mode():
            embedding = model.model.extract_speaker_embedding(audio=clip, sr=rate).float().cpu().reshape(-1)
        embedding = embedding / embedding.norm()
        similarities.append(float(torch.dot(embedding, reference_embedding)))
    assert min(similarities) >= .80, (serial, similarities)
    item.update(unit=serial, sample_rate=rate, raw_samples=len(samples), raw_duration_seconds=len(samples) / rate, reference_cosines=similarities, minimum_reference_cosine=min(similarities), raw_sha256=hashlib.sha256(unit.with_suffix('.wav').read_bytes()).hexdigest(), source_samples_preserved=True, tempo_factor=1.0, narration_fade_out=False, narration_crossfade=False)
    metadata.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
    accepted.append(item)
    (CACHE / 'accepted_units_05.json').write_text(json.dumps(accepted, ensure_ascii=False, indent=2), encoding='utf-8')
    print('문장 끝과 같은 화자를 확인한 원본을 보존하는 단계 :: ', request['scene'], serial, len(samples) / rate, min(similarities), flush=True)
(CACHE / 'synthesis_complete_05.json').write_text(json.dumps({'units': len(accepted), 'elapsed_seconds': time.monotonic() - started, 'tempo_factor': 1.0, 'clone_prompt_sha256': prompt_sha, 'model': 'Qwen/Qwen3-TTS-12Hz-1.7B-Base', 'model_revision': 'fd4b254389122332181a7c3db7f27e918eec64e3', 'direct_audio_listening': False}, indent=2), encoding='utf-8')
print('원래 속도의 전체 복제 음성을 완성하는 단계 :: ', len(accepted), flush=True)
