import json
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_939_ep38'
p = json.loads((root / 'project_03.json').read_text(encoding='utf-8'))
torch.set_num_threads(6)
model_id = 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'
local = snapshot_download(model_id, cache_dir=str(base / '.tools/qwen3_models'), local_files_only=True)
print('나레이션 음색의 구간별 일관성을 확인하는 단계 :: ', model_id, flush=True)
model = Qwen3TTSModel.from_pretrained(local, device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa')
with torch.inference_mode():
    reference = model.create_voice_clone_prompt(ref_audio=str(root / p['voices']['narrator']['reference']), x_vector_only_mode=True)[0].ref_spk_embedding.float().flatten()
    records = []
    for version in ('02', '03'):
        file = root / f'audio/continuous/scp939_narrator_full_{version}.wav'
        samples, rate = sf.read(str(file), dtype='float32')
        assert samples.ndim == 1 and np.isfinite(samples).all()
        duration = len(samples) / rate
        values = []
        first = None
        for fraction in (.05, .25, .45, .65, .85):
            start = fraction * (duration - 6)
            segment = samples[round(start * rate):round((start + 6) * rate)]
            vector = model.create_voice_clone_prompt(ref_audio=(segment, rate), x_vector_only_mode=True)[0].ref_spk_embedding.float().flatten()
            if first is None:
                first = vector
            values.append({'fraction': fraction, 'start': start, 'duration': 6, 'reference_speaker_cosine': float(torch.nn.functional.cosine_similarity(reference, vector, dim=0)), 'first_segment_speaker_cosine': float(torch.nn.functional.cosine_similarity(first, vector, dim=0))})
        record = {'version': version, 'file': file.relative_to(root).as_posix(), 'segments': values, 'minimum_reference_speaker_cosine': min(row['reference_speaker_cosine'] for row in values)}
        records.append(record)
        print('나레이션 구간별 음색 유사도를 기록하는 단계 :: ', version, [round(row['reference_speaker_cosine'], 3) for row in values], flush=True)
report = {'engine': 'Qwen3-TTS speaker encoder cosine similarity', 'reference': p['voices']['narrator']['reference'], 'recordings': records, 'direct_audio_listening': False, 'limitation': 'Automatic speaker identity consistency measurement only. This does not establish natural prosody or absence of audible artifacts.'}
(root / '.production/revision_03/voice_consistency_01.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
