import hashlib,json,re,shutil,subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

BASE=Path(__file__).resolve().parents[4]
E=BASE/'scp_document/video/scp_5031_ep14'
R=E/'review/long03'
W=E/'work/long03'
out=E/'exports'
meta=json.loads((W/'final_mux_complete.json').read_text(encoding='utf-8'))
t=json.loads((E/'timeline/timeline_03.json').read_text(encoding='utf-8'))
report=json.loads((R/'actual_frame_checks.json').read_text(encoding='utf-8'))
audio=json.loads((E/'audio/long03/mix.json').read_text(encoding='utf-8'))
speak=json.loads((E/'audio/long03/speaker_consistency.json').read_text(encoding='utf-8'))
assert report['completed'] and report['decoded_frames']==36000 and not report['caption_failures']
assert report['shot_positions_checked']==3*len(t['shots']) and report['captions_checked']==len(t['sentences'])
assert not speak['manual_followup_required'] and not report['flat_body_frames'] and not report['source_geometry_failures']
assert report['full_decode_errors']==0 and report['final_sha256']==meta['sha256']
assert len(list(out.glob('*thumbnail*.png')))==3 and not list(out.glob('*thumbnail*.jpg'))
final=Path(meta['file'])
with final.open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()==meta['sha256']
profile=json.loads((BASE/'scp_document/production/voice/profile.json').read_text(encoding='utf-8'))
for key,sha in [('reference_audio','reference_sha256'),('voice_clone_prompt','clone_prompt_sha256')]:
    assert hashlib.sha256((BASE/'scp_document/production/voice'/profile[key]).read_bytes()).hexdigest()==profile[sha]
check=R/'final_mix_check.f32'
subprocess.run([str(BASE/'.tools/bin/ffmpeg.exe'),'-v','error','-nostdin','-y','-i',str(final),'-map','0:a:0','-f','f32le','-ac','2','-ar','48000',str(check)],check=True)
master=np.memmap(check,dtype='<f4',mode='r').reshape(-1,2)
native=sf.SoundFile(str(E/'audio/long03/narration_timeline.wav'))
samples=sf.SoundFile(str(E/'audio/narration_visual_03.wav'))
records=[]
for u in t['unit_positions']:
    a,b=u['first_sample'],u['last_sample']
    with sf.SoundFile(str(Path(u['directory'])/'narration_prepared.wav')) as fp:
        fp.seek(u['source_first_sample'])
        body=fp.read(b-a,dtype='float32')
    samples.seek(a)
    assert np.array_equal(body,samples.read(b-a,dtype='float32'))
    native.seek(2*a)
    x=native.read(2*(b-a),dtype='float64').mean(axis=1)
    y=np.asarray(master[2*a:2*b],dtype=np.float64).mean(axis=1)
    score=float(np.corrcoef(x,y)[0,1])
    gain=float(np.dot(x,y)/np.dot(x,x))
    records.append(dict(unit=u['unit'],samples=b-a,source_identical=True,correlation=score,linear_gain=gain))
min_correlation=min(r['correlation'] for r in records)
min_gain=min(r['linear_gain'] for r in records)
max_gain=max(r['linear_gain'] for r in records)
(R/'final_voice_preservation.json').write_text(json.dumps(dict(checked=len(records),minimum_correlation=min_correlation,minimum_gain=min_gain,maximum_gain=max_gain,units=records),indent=2),encoding='utf-8')
assert min_correlation>.90 and min_gain>.92 and max_gain<1.08,(min_correlation,min_gain,max_gain)
del master
check.unlink()
page=(W/'00_LATEST.html').read_text(encoding='utf-8')
assert 'SCP5031_EP14_documentary_03.mp4' in page
for path in re.findall(r'(?:src|href|poster)="(.*?)"',page):
    assert (out/path).is_file(),path
record=E/'production_record.json'
if not (W/'previous_02.json').exists():
    shutil.copy2(record,W/'previous_02.json')
r=json.loads((W/'previous_02.json').read_text(encoding='utf-8'))
assert hashlib.sha256(next((E/'source').glob('*.txt')).read_bytes()).hexdigest()==r['source_sha256']
data={key:r[key] for key in ['episode','scp','source_author','source_url','source_web_verified','license','original_preserved','source_sha256','resolution','fps','ending_seconds','voice_profile','voice_tempo_factor','narration_fade_out','narration_crossfade','synthesis_unit','source_edits','adaptation_disclosure_required','permanent_protagonists','story_scene_count','thumbnail_count','thumbnail_format','direct_listening_performed','resource_policy']}
data.update(dict(latest_version='03',target_seconds=1200,actual_seconds=t['duration'],previous_revision='work/long03/previous_02.json',previous_status='Superseded: restore full longform, reference only the Short editing approach.',
    file=final.relative_to(E).as_posix(),sha256=meta['sha256'],final_output_complete=True,shots=len(t['shots']),
    narration_source='All 58 prepared sentences in order plus narration based on the provided stage directions. Same approved clone prompt, seed and original speed.',
    narration_units=len(records),original_units=58,supplementary_units=len(records)-58,
    voice_seconds=sum(r['samples'] for r in records)/24000,
    voice_script='script/long03/narration_03.txt',timeline='timeline/timeline_03.json',
    minimum_reference_cosine=speak['minimum_reference_cosine'],minimum_aac_correlation=min_correlation,
    effects=len(audio['effects']),piano_notes=len(audio['piano']),music=audio['music'],sound='audio/long03/mix.json',
    distinct_sources=len(set(row['asset_id'] for row in t['shots'])),motion_shots=sum(bool(row['source_motion']) for row in t['shots']),
    local_effect_shots=sum(bool(row['local_motion']) for row in t['shots']),subtitle_file='exports/SCP5031_EP14_subtitles_03.srt',
    visual_policy='Direct cuts, action-linked inserts, camera movement, accepted individual video takes and independent environment effects.',
    checks='review/long03/actual_frame_checks.json',preservation='review/long03/final_voice_preservation.json',
    complete_decode_frames=report['decoded_frames'],caption_count=len(t['captions']),aac_true_peak=report['final_aac_true_peak_dbtp']))
assert sum(u['group']=='revision_06' for u in t['unit_positions'])==58
data['direct_listening_performed']=True
data['listening_scope']='Selected raw utterances and edited excerpts, including the opening, ASR ambiguities, candle and final narration. Continuous coverage is from automated checks.'
data['motion_review']='review/long03/motion/selection_report.json'
data['speaker_windows']=len(speak['windows'])
data['action_timings']='audio/long03/mix.json'
data['supplemental_direction']='The supplied visual action was expanded into narration and connecting details for the full-length adaptation.'
data['image_sources']='script/long03/image_manifest.json'
data['shot_sample_count']=report['shot_positions_checked']
data['all_supplemental_timing_checked']=len(records)==172 and speak['full_duration_covered']
record.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
if not (W/'upload_text_previous_02.txt').is_file():
    shutil.copy2(out/'upload_text_01.txt',W/'upload_text_previous_02.txt')
(W/'upload_text_01.txt').replace(out/'upload_text_01.txt')
(W/'00_LATEST.html').replace(out/'00_LATEST.html')
print('최종 장편과 자막 및 재생 페이지를 확인하는 단계 :: ',final,meta['sha256'],min_correlation,min_gain,max_gain,flush=True)
