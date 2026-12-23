import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--scenes', type=Path, required=True)
parser.add_argument('--output-dir', type=Path, required=True)
parser.add_argument('--spoken-map', type=Path)
parser.add_argument('--asr-map', type=Path)
parser.add_argument('--model-path', type=Path)
parser.add_argument('--media-python', type=Path)
parser.add_argument('--ffmpeg', type=Path)
parser.add_argument('--check-only', action='store_true')
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[3]
SCRIPTS = Path(__file__).resolve().parent
REFERENCE = SCRIPTS.parent / 'voice'
profile = json.loads((REFERENCE / 'profile.json').read_text(encoding='utf-8'))
prompt_path = REFERENCE / profile['voice_clone_prompt']
prompt_sha = hashlib.sha256(prompt_path.read_bytes()).hexdigest()
assert prompt_sha == profile['clone_prompt_sha256']
assert hashlib.sha256((REFERENCE / profile['reference_audio']).read_bytes()).hexdigest() == profile['reference_sha256']
assert profile['method'] == 'generate_voice_clone' and profile['voice_tempo_factor'] == 1.0
OUTPUT = options.output_dir.resolve()
assert OUTPUT != SCRIPTS.parent and SCRIPTS.parent not in OUTPUT.parents
CACHE = OUTPUT
media_python = (options.media_python or BASE / '.tools/media/Scripts/python.exe').resolve()
ffmpeg = (options.ffmpeg or BASE / '.tools/bin/ffmpeg.exe').resolve()
snapshot = (options.model_path or BASE / ('.tools/qwen3_models/models--Qwen--Qwen3-TTS-12Hz-1.7B-Base/snapshots/' + profile['model_revision'])).resolve()
assert media_python.is_file(), media_python
assert ffmpeg.is_file(), ffmpeg
assert (snapshot / 'config.json').is_file(), snapshot
assert (snapshot / 'model.safetensors').is_file(), snapshot
scenes = json.loads(options.scenes.read_text(encoding='utf-8'))
assert isinstance(scenes, list) and scenes
assert len({scene['scene'] for scene in scenes}) == len(scenes)
spoken_map = json.loads(options.spoken_map.read_text(encoding='utf-8')) if options.spoken_map else {}
assert isinstance(spoken_map, dict)
asr_map = json.loads(options.asr_map.read_text(encoding='utf-8')) if options.asr_map else {}
assert isinstance(asr_map, dict)
requests = []
for scene in scenes:
    group, display_group, size = [], [], 0
    assert scene['sentences'] and all(isinstance(value, str) and value.strip() for value in scene['sentences'])
    for sentence in scene['sentences']:
        spoken = sentence
        for original, pronunciation in spoken_map.items():
            spoken = spoken.replace(original, pronunciation)
        length = len(re.sub(r'\s', '', spoken))
        if group and size + length > profile['chunking']['target_maximum_nonspace_characters']:
            requests.append({'scene': scene['scene'], 'sentences': group, 'display_sentences': display_group})
            group, display_group, size = [], [], 0
        group.append(spoken)
        display_group.append(sentence)
        size += length
    if group:
        requests.append({'scene': scene['scene'], 'sentences': group, 'display_sentences': display_group})
normalization_replacements = [['SCP', '에스씨피'], ['scp', '에스씨피'], ['에스시피', '에스씨피'], ['에던', '에단'], ['되어', '돼'], ['14명', '열네명'], ['2명', '두명'], ['1명', '한명']]
for original, pronunciation in spoken_map.items():
    normalization_replacements.insert(0, [original, pronunciation])
    match = re.fullmatch(r'SCP-(\d+)', original, re.IGNORECASE)
    if match:
        digits = match.group(1)
        normal = pronunciation.replace('에스씨피', '').strip()
        normalization_replacements.insert(0, [digits, normal])
normalization_replacements = sorted(asr_map.items(), key=lambda pair: len(pair[0]), reverse=True) + normalization_replacements
normalization_replacements = [list(pair) for pair in normalization_replacements]
if options.check_only:
    print('승인 기준 파일과 실행 경로를 확인하는 단계 :: ', len(scenes), len(requests), prompt_sha, flush=True)
    sys.exit(0)
OUTPUT.mkdir(parents=True, exist_ok=True)
request_record = {'source_scenes': str(options.scenes.resolve()), 'source_scenes_sha256': hashlib.sha256(options.scenes.read_bytes()).hexdigest(), 'scenes': scenes, 'spoken_map': spoken_map, 'profile': profile, 'model_path': str(snapshot), 'generation_settings': profile['generation'], 'clone_prompt_sha256': prompt_sha, 'seed': profile['seed'], 'tempo_factor': 1.0, 'narration_crossfade': False, 'narration_fade_out': False, 'units': requests}
request_path = CACHE / 'synthesis_request.json'
if request_path.exists():
    assert json.loads(request_path.read_text(encoding='utf-8')) == request_record, '기존 출력 폴더의 원고나 설정이 다릅니다 새 출력 폴더를 사용하십시오'
else:
    request_path.write_text(json.dumps(request_record, ensure_ascii=False, indent=2), encoding='utf-8')
if asr_map:
    (CACHE / 'asr_normalization.json').write_text(json.dumps({'source': str(options.asr_map.resolve()), 'equivalent_spellings': asr_map, 'changes_synthesis_input': False}, ensure_ascii=False, indent=2), encoding='utf-8')
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel
settings = dict(profile['generation'])
torch.set_num_threads(profile['runtime']['torch_num_threads'])
model = Qwen3TTSModel.from_pretrained(snapshot, device_map=profile['runtime']['device_map'], dtype=torch.bfloat16, attn_implementation=profile['runtime']['attn_implementation'], local_files_only=True)
prompt = torch.load(prompt_path, map_location='cpu', weights_only=False)
reference, rate = sf.read(REFERENCE / profile['reference_audio'], dtype='float32')
with torch.inference_mode():
    embedding = model.model.extract_speaker_embedding(audio=reference, sr=rate).float().cpu().reshape(-1)
reference_embedding = embedding / embedding.norm()
accepted, serial = [], 0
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
        synthesis_text = text + profile['ending_guard']['separator'] + profile['ending_guard']['text']
        item = {**request, 'text': text, 'synthesis_text': synthesis_text, 'trailing_context': profile['ending_guard']['text'], 'normalization_replacements': normalization_replacements, 'ffmpeg': str(ffmpeg), 'seed': 35, 'generation_settings': settings, 'raw_wave': str(unit.with_suffix('.context_raw.wav')), 'target_wave': str(unit.with_suffix('.wav')), 'clone_prompt_sha256': prompt_sha}
        unit.with_suffix('.input.json').write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
        torch.manual_seed(profile['seed'])
        torch.cuda.manual_seed_all(profile['seed'])
        with torch.inference_mode():
            waves, rate = model.generate_voice_clone(text=synthesis_text, language='Korean', voice_clone_prompt=prompt, **settings)
        assert rate == 24000 and len(waves) == 1
        samples = np.asarray(waves[0], dtype=np.float32)
        sf.write(unit.with_suffix('.context_raw.wav'), samples, rate, subtype='FLOAT')
        metadata.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
    review_path = unit.with_suffix('.review.json')
    saved_split = False
    next_metadata = OUTPUT / f'unit_{serial + 1:03}.json'
    if len(request['sentences']) > 1 and next_metadata.exists():
        child = json.loads(next_metadata.read_text(encoding='utf-8'))
        saved_split = child['scene'] == request['scene'] and child['sentences'] == request['sentences'][:len(request['sentences']) // 2]
    if asr_map:
        item['normalization_replacements'] = normalization_replacements
        metadata.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
        if review_path.exists():
            prior_review = json.loads(review_path.read_text(encoding='utf-8'))
            if not saved_split and not prior_review['passed'] and prior_review.get('normalization_replacements') != normalization_replacements:
                previous_review = unit.with_suffix('.review_before_numeric_normalization.json')
                if not previous_review.exists():
                    previous_review.write_bytes(review_path.read_bytes())
                review_path.unlink()
    if saved_split:
        middle = len(request['sentences']) // 2
        requests[:0] = [{'scene': request['scene'], 'sentences': request['sentences'][:middle], 'display_sentences': request['display_sentences'][:middle]}, {'scene': request['scene'], 'sentences': request['sentences'][middle:], 'display_sentences': request['display_sentences'][middle:]}]
        print('저장된 문장 분할 이력을 이어가는 단계 :: ', request['scene'], serial, flush=True)
        continue
    if not review_path.exists():
        subprocess.run([str(media_python), '-X', 'utf8', '-u', str(SCRIPTS / 'review_clone.py'), str(metadata)], check=True)
    review = json.loads(review_path.read_text(encoding='utf-8'))
    if not review['passed']:
        if len(request['sentences']) == 1:
            raise RuntimeError(('한 문장의 끝까지 확인이 필요합니다', item, review))
        middle = len(request['sentences']) // 2
        requests[:0] = [{'scene': request['scene'], 'sentences': request['sentences'][:middle], 'display_sentences': request['display_sentences'][:middle]}, {'scene': request['scene'], 'sentences': request['sentences'][middle:], 'display_sentences': request['display_sentences'][middle:]}]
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
    (CACHE / 'accepted_units.json').write_text(json.dumps(accepted, ensure_ascii=False, indent=2), encoding='utf-8')
    print('문장 끝과 같은 화자를 확인한 원본을 보존하는 단계 :: ', request['scene'], serial, len(samples) / rate, min(similarities), flush=True)
(CACHE / 'synthesis_complete.json').write_text(json.dumps({'units': len(accepted), 'elapsed_seconds': time.monotonic() - started, 'tempo_factor': 1.0, 'clone_prompt_sha256': prompt_sha, 'model': profile['model'], 'model_revision': profile['model_revision'], 'direct_audio_listening': False}, indent=2), encoding='utf-8')
del model
if torch.cuda.is_available():
    torch.cuda.empty_cache()
subprocess.run([str(media_python), '-X', 'utf8', str(SCRIPTS / 'prepare_narration.py'), '--output-dir', str(OUTPUT), '--ffmpeg', str(ffmpeg)], check=True)
subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'check_speaker.py'), '--output-dir', str(OUTPUT), '--model-path', str(snapshot)], check=True)
print('승인한 방식의 전체 나레이션을 저장하는 단계 :: ', OUTPUT / 'narration.mp3', flush=True)
