import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from safetensors import safe_open
from qwen_tts.core.models.configuration_qwen3_tts import Qwen3TTSSpeakerEncoderConfig
from qwen_tts.core.models.modeling_qwen3_tts import Qwen3TTSSpeakerEncoder, mel_spectrogram

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[2]
torch.set_num_threads(2)
snapshot = BASE / '.tools/qwen3_models/models--Qwen--Qwen3-TTS-12Hz-1.7B-Base/snapshots/fd4b254389122332181a7c3db7f27e918eec64e3'
configuration = json.loads((snapshot / 'config.json').read_text(encoding='utf-8'))
encoder = Qwen3TTSSpeakerEncoder(Qwen3TTSSpeakerEncoderConfig(**configuration['speaker_encoder_config']))
with safe_open(snapshot / 'model.safetensors', framework='pt', device='cpu') as weights:
    encoder.load_state_dict({key.removeprefix('speaker_encoder.'): weights.get_tensor(key) for key in weights.keys() if key.startswith('speaker_encoder.')})
encoder = encoder.eval().to('cuda')
reference_path = ROOT / 'references/scp1861_voice_05/reference_voice_05.wav'
reference, ref_rate = sf.read(reference_path, dtype='float32')
assert ref_rate == 24000
with torch.inference_mode():
    mels = mel_spectrogram(torch.from_numpy(reference).unsqueeze(0), n_fft=1024, num_mels=128, sampling_rate=24000, hop_size=256, win_size=1024, fmin=0, fmax=12000).transpose(1, 2)
    embedding = encoder(mels.to('cuda'))[0].float().cpu().reshape(-1)
reference_embedding = embedding / embedding.norm()
started, screened = time.monotonic(), set()
while not (ROOT / 'audio/generation_05.json').exists():
    assert time.monotonic() - started < 10800
    for metadata in sorted((ROOT / 'audio/cloned_scenes_05').glob('scene_??.json')):
        if metadata.name in screened:
            continue
        item = json.loads(metadata.read_text(encoding='utf-8'))
        clip, rate = sf.read(item['raw_wave'], dtype='float32')
        assert rate == 24000
        cosine = []
        for seconds in np.linspace(0, max(0, len(clip) / rate - 8), max(1, int(len(clip) / rate / 6))):
            samples = clip[round(seconds * rate):round((seconds + 8) * rate)]
            with torch.inference_mode():
                mels = mel_spectrogram(torch.from_numpy(samples).unsqueeze(0), n_fft=1024, num_mels=128, sampling_rate=24000, hop_size=256, win_size=1024, fmin=0, fmax=12000).transpose(1, 2)
                embedding = encoder(mels.to('cuda'))[0].float().cpu().reshape(-1)
            embedding = embedding / embedding.norm()
            cosine.append(float(torch.dot(embedding, reference_embedding)))
        metadata.with_name(metadata.stem + '_speaker.json').write_text(json.dumps({'scene': item['scene'], 'reference_cosines': cosine, 'minimum': min(cosine), 'automatic_screening_only': True}, indent=2), encoding='utf-8')
        print('장면별 복제 화자를 기준 음성과 대조하는 단계 :: ', item['scene'], min(cosine), flush=True)
        screened.add(metadata.name)
    time.sleep(2)
generation = json.loads((ROOT / 'audio/generation_05.json').read_text(encoding='utf-8'))
voice, rate = sf.read(ROOT / 'audio/narration_prepared_05.wav', dtype='float32')
if voice.ndim == 2:
    voice = voice.mean(axis=1)
embeddings, records = [], []
last_start = max(0, len(voice) / rate - 8)
window_starts = sorted(set(np.arange(0, last_start, 6).tolist() + [last_start]))
for seconds in window_starts:
    clip = voice[round(seconds * rate):round((seconds + 8) * rate)]
    with torch.inference_mode():
        mels = mel_spectrogram(torch.from_numpy(clip).unsqueeze(0), n_fft=1024, num_mels=128, sampling_rate=24000, hop_size=256, win_size=1024, fmin=0, fmax=12000).transpose(1, 2)
        embedding = encoder(mels.to('cuda'))[0].float().cpu().reshape(-1)
    embedding = embedding / embedding.norm()
    embeddings.append(embedding)
    record = {'start_seconds': float(seconds), 'end_seconds': float(seconds + len(clip) / rate), 'reference_cosine_similarity': float(torch.dot(embedding, reference_embedding))}
    records.append(record)
    print('전 구간 화자 특징을 기준 음성과 대조하는 단계 :: ', round(seconds, 2), round(record['reference_cosine_similarity'], 4), flush=True)
matrix = torch.stack(embeddings) @ torch.stack(embeddings).T
pairs = matrix[~torch.eye(len(embeddings), dtype=torch.bool)]
report = {'reference': generation['reference_audio'], 'method': 'Qwen Base speaker-encoder cosine comparison on overlapping eight-second windows covering the entire narration', 'window_seconds': 8, 'stride_seconds': 6, 'full_duration_covered': True, 'windows': records, 'minimum_reference_cosine': min(r['reference_cosine_similarity'] for r in records), 'median_reference_cosine': float(np.median([r['reference_cosine_similarity'] for r in records])), 'minimum_pairwise_cosine': float(pairs.min()), 'median_pairwise_cosine': float(pairs.median()), 'perceptual_identity_guaranteed': False, 'direct_audio_listening': False}
np.savez(ROOT / 'audio/speaker_embeddings_05.npz', reference=reference_embedding.numpy(), windows=torch.stack(embeddings).numpy(), starts=np.asarray(window_starts))
report['manual_followup_required'] = report['minimum_reference_cosine'] < .65 or report['minimum_pairwise_cosine'] < .7
(ROOT / 'audio/speaker_consistency_05.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('화자 일관성 대조 기록을 저장하는 단계 :: ', report['minimum_reference_cosine'], report['minimum_pairwise_cosine'], flush=True)
