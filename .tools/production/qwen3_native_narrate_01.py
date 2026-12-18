import argparse
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

BASE = Path(__file__).resolve().parents[2]
PROFILE = BASE / '.tools/production/voice_profiles/qwen3_native_20261217/profile.json'
profile = json.loads(PROFILE.read_text(encoding='utf-8'))
parser = argparse.ArgumentParser()
parser.add_argument('--text-file', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--tempo', type=float, default=profile['tempo_factor'])
options = parser.parse_args()
assert options.output.suffix.lower() == '.mp3'
text = options.text_file.read_text(encoding='utf-8-sig').strip()
assert text and options.tempo == profile['tempo_factor'] == 1.05
assert profile['seed'] == 35
instruction = profile['instruct']
assert hashlib.sha256(instruction.encode('utf-8')).hexdigest() == profile['instruct_sha256']
assert profile['instruct_sha256'] == 'c690fb5f88cd217c8ab8fed2dca134e2892907d7fd3800f33b0cd21e6b13cf44'
assert profile['model'] == 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
archive = BASE / '.tools/qwen3_runs' / options.output.stem
raw = archive / 'narration.wav'
assert not raw.exists() and not options.output.exists(), 'Use a new output name'
archive.mkdir(parents=True, exist_ok=True)
options.output.parent.mkdir(parents=True, exist_ok=True)
model_path = snapshot_download(profile['model'],revision=profile['model_revision'],cache_dir=str(BASE / '.tools/qwen3_models'),local_files_only=True,max_workers=1)
torch.set_num_threads(6)
torch.manual_seed(profile['seed'])
seeded_cpu_state = torch.get_rng_state().clone()
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(profile['seed'])
    seeded_cuda_states = [state.clone() for state in torch.cuda.get_rng_state_all()]
device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
print('지시형 Qwen3 모델을 불러오는 단계 :: ',profile['model'],device,flush=True)
model = Qwen3TTSModel.from_pretrained(model_path,device_map=device,dtype=dtype,attn_implementation='sdpa',local_files_only=True)
assert model.model.tts_model_type == 'voice_design'
cpu_rng_advanced_during_model_load = not torch.equal(torch.get_rng_state(),seeded_cpu_state)
cuda_rng_advanced_during_model_load = torch.cuda.is_available() and any(not torch.equal(before,after) for before,after in zip(seeded_cuda_states,torch.cuda.get_rng_state_all()))
torch.manual_seed(profile['seed'])
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(profile['seed'])
assert torch.equal(torch.get_rng_state(),seeded_cpu_state)
(archive / 'narration.txt').write_text(text + '\n',encoding='utf-8')
(archive / 'instruction.txt').write_text(instruction + '\n',encoding='utf-8')
(archive / 'synthesis_input.json').write_text(json.dumps({'method':'generate_voice_design','model':profile['model'],'model_revision':profile['model_revision'],'text':text,'instruct':instruction,'language':profile['language'],'seed':profile['seed'],'seed_reset_immediately_before_synthesis':True,'generation_settings':profile['generation']},ensure_ascii=False,indent=2),encoding='utf-8')
print('합성에 전달할 한국어 음색 지시문을 다시 입력하는 단계 :: ',instruction,flush=True)
print('합성에 전달할 전체 원고를 다시 입력하는 단계 :: ',text,flush=True)
started = time.perf_counter()
print('나레이션 전체를 한 번에 합성하는 단계 :: ',len(text),flush=True)
with torch.inference_mode():
    waves,rate = model.generate_voice_design(text=text,instruct=instruction,language=profile['language'],**profile['generation'])
assert len(waves) == 1
values = np.asarray(waves[0],dtype=np.float32)
assert values.ndim == 1 and values.size and np.isfinite(values).all()
sf.write(raw,values,rate,subtype='FLOAT')
saved,saved_rate = sf.read(raw,dtype='float32')
assert saved_rate == rate and np.array_equal(values,saved)
prepared = archive / 'narration_prepared.wav'
ffmpeg = BASE / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
analysis = subprocess.run([str(ffmpeg),'-nostdin','-hide_banner','-i',str(raw),'-af',f'atempo={options.tempo},{profile["loudness_normalization"]}:print_format=json','-f','null','NUL'],capture_output=True,text=True,encoding='utf-8',check=True)
normalization = json.loads(analysis.stderr[analysis.stderr.rfind('{'):analysis.stderr.rfind('}')+1])
(archive / 'loudness_measurement.json').write_text(json.dumps(normalization,ensure_ascii=False,indent=2),encoding='utf-8')
normalization_filter = f'loudnorm=I=-17:TP=-2:LRA=9:measured_I={normalization["input_i"]}:measured_TP={normalization["input_tp"]}:measured_LRA={normalization["input_lra"]}:measured_thresh={normalization["input_thresh"]}:offset={normalization["target_offset"]}:linear=true'
audio_filter = f'atempo={options.tempo},{normalization_filter}'
subprocess.run([str(ffmpeg),'-nostdin','-v','error','-n','-i',str(raw),'-af',audio_filter,'-ar',str(rate),'-ac','1','-c:a','pcm_s24le',str(prepared)],check=True)
subprocess.run([str(ffmpeg),'-nostdin','-v','error','-n','-i',str(prepared),'-c:a','libmp3lame','-b:a','128k',str(options.output)],check=True)
(archive / 'narration.txt').write_text(text + '\n',encoding='utf-8')
(archive / 'instruction.txt').write_text(instruction + '\n',encoding='utf-8')
record = {
    'profile_id':profile['profile_id'],'profile_manifest_sha256':hashlib.sha256(PROFILE.read_bytes()).hexdigest(),
    'model':profile['model'],'model_revision':profile['model_revision'],'model_snapshot':model_path,
    'method':'generate_voice_design','actual_style_input':instruction,'language':profile['language'],
    'manual_seed':profile['seed'],'generation_settings':profile['generation'],'text':text,
    'seed_reset_immediately_before_synthesis':True,'cpu_rng_advanced_during_model_load':cpu_rng_advanced_during_model_load,'cuda_rng_advanced_during_model_load':cuda_rng_advanced_during_model_load,
    'synthesis_call_count':1,'whole_text_in_one_call':True,'non_streaming_mode':profile['generation']['non_streaming_mode'],
    'narration_layers':1,'ms_edge_audio_used':False,'reference_voice_cloning_used':False,
    'sample_rate':rate,'duration_seconds':sf.info(prepared).duration,'source_duration_seconds':len(values)/rate,
    'clean_duration_seconds':len(values)/rate,'elapsed_seconds':time.perf_counter()-started,
    'tempo_factor':options.tempo,'tempo_control':f'pitch-preserving atempo={options.tempo}',
    'video_narration_start_seconds':profile['narration_start_seconds'],
    'post_synthesis_speed_change':True,'post_synthesis_pitch_change':False,'post_synthesis_inflection_change':False,
    'silence_removed':False,'speech_spliced':False,'loudness_normalization':profile['loudness_normalization'],'final_audio_filters':audio_filter,
    'model_waveform_bit_exact_in_raw_wav':True,'raw_and_prepared_files_identical':False,'instruct_sha256':profile['instruct_sha256'],
    'raw_wave':str(raw),'prepared_wave':str(prepared),'raw_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),
    'prepared_sha256':hashlib.sha256(prepared.read_bytes()).hexdigest(),'peak_amplitude':float(np.max(np.abs(values))),
    'output':str(options.output),'direct_audio_listening':False,'perceptual_voice_quality_verified':False,
}
(archive / 'generation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print('고정 지시문과 속도 및 음량을 적용해 저장하는 단계 :: ',options.tempo,prepared,record['duration_seconds'],flush=True)
