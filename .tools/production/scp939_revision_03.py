import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['prepare', 'voices'])
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_939_ep38'
project_path = root / 'project_03.json'
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')

if args.stage == 'prepare':
    previous = json.loads((root / 'project_02.json').read_text(encoding='utf-8'))
    p = json.loads(json.dumps(previous, ensure_ascii=False))
    for folder in ('.production/revision_03', 'clips/revision_03', 'references/revision_03'):
        (root / folder).mkdir(parents=True, exist_ok=True)
    rewrites = {
        1: '문 좀 열어 주세요. 여기 갇혀 있어요.',
        2: '정전된 격리동에서, 잠긴 문 너머로 구조 요청이 들렸습니다.',
        4: '다쳤어요. 혼자 나갈 수가 없어요.',
        5: '함께 근무하던 동료, 민석의 목소리였습니다.',
        6: '민석의 맥박은, 이미 끊겨 있었습니다. 독립된 두 센서가, 같은 결과를 보내고 있었습니다.',
        8: '요원은 마스크를 썼지만, 복도에 들어온 순간은 기억하지 못했습니다.',
        9: '카메라 기록 속에서도, 요원은 같은 문 앞에서 같은 목소리를 듣고 있었습니다.',
        11: '기록 속에서는 물러났지만, 지금은 그 문을 다시 열려 하고 있었습니다.',
        12: '문 좀 열어 주세요. 여기 갇혀 있어요.',
        14: '다쳤어요. 혼자 나갈 수가 없어요.',
        15: '관찰창에, 눈이 없는 붉은 생명체가 나타났습니다. 사람의 목소리가, 그 생명체의 입안에서 흘러나왔습니다.',
        17: '투광등이 켜지자, 생명체가 어둠 속으로 물러났습니다. 요원은, 불이 켜진 복도로 철수했습니다.',
        18: '이 생명체는, 케테르 등급의 SCP-939입니다. 눈이 없는 포식자로, 무리 지어 사냥합니다.',
        19: '희생자의 목소리로, 다음 먹잇감을 유인합니다. 음성을 분석해도, 실제 사람과 구별할 수 없습니다.',
        20: '개체의 숨을 들이마시면, 새로운 기억을 제대로 남기지 못합니다. 개체에게서 벗어나도, 영향은 평균 삼십 분 더 이어집니다.',
        21: '밝은 빛을 싫어해, 어둠 속에 숨습니다. 구조 요청이 들려도, 생존자가 있다는 뜻은 아닙니다.',
        22: '문 너머에서, 민석의 목소리가 다시 들렸습니다.',
    }
    for row in p['utterances']:
        if row['id'] in rewrites:
            row['text'] = rewrites[row['id']]
            row['spoken'] = row['text'].replace('SCP-939', '에스씨피 구삼구')
    assert [u for u in p['utterances'] if u['voice'] == 'agent'] == [u for u in previous['utterances'] if u['voice'] == 'agent']
    p['revision'] = 3
    p['revision_request'] = '후반 나레이션의 음색 변화와 기계적인 발화를 줄이고 전체 원고의 표현을 검수합니다. 민석의 헐떡임과 과장된 어절 끊김을 없앱니다. 여성 대사 원음은 보존합니다.'
    p['female_preserved_sha256'] = hashlib.sha256((root / 'audio/continuous/scp939_agent_full_03.wav').read_bytes()).hexdigest()
    p.pop('narrator_preserved_sha256', None)
    p['narrator_reference_policy'] = '주인님이 괜찮다고 하신 기존 EP38 나레이션 초반 3개 발화의 원음을 기준으로 고정하고 새 원고 전체를 한 번에 연속 합성합니다.'
    old_timing = json.loads((root / '.production/revision_02/timeline_01.json').read_text(encoding='utf-8'))
    original_narrator = root / 'audio/continuous/scp939_narrator_full_02.wav'
    early_rows = [c for c in old_timing['cues'] if c['voice'] == 'narrator'][:3]
    reference_end = early_rows[-1]['source_end_sample'] / 48000
    reference = root / 'references/revision_03/narrator_approved_early_01.wav'
    subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(original_narrator), '-t', str(reference_end), '-ar', '24000', '-ac', '1', '-c:a', 'pcm_s24le', str(reference)], check=True)
    reference_text = ' '.join(next(u['spoken'] for u in previous['utterances'] if u['id'] == c['id']) for c in early_rows)
    reference.with_suffix('.txt').write_text(reference_text + '\n', encoding='utf-8')
    p['voices']['narrator'].update(reference=reference.relative_to(root).as_posix(), reference_text=reference_text, reference_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(), continuous_text='audio/continuous/narrator_full_03.txt', continuous_audio='audio/continuous/scp939_narrator_full_03.mp3', seed=939315, engine='Qwen3-TTS 1.7B Base fixed early reference, full text non-streaming')
    description = 'A native Korean man aged thirty-eight with an ordinary clear low-mid male speaking voice. He asks a coworker nearby to open a locked door. Speak with focused urgency in a normal conversational voice, calm steady breath support and clear standard Korean pronunciation. Keep every sentence smoothly connected, including 혼자 나갈 수가 없어요, with ordinary vowel lengths and plain complete endings. Let the concern come from brisk purposeful speech and small natural pitch changes. Maintain the same adult male voice throughout. Clean dry dialogue recording. No panting, gasping, audible acted breaths, groaning, crying, yelling, whispering, exaggerated stress, punched isolated words, singing, robotic or metallic delivery.'
    p['voices']['victim'].update(description=description, continuous_text='audio/continuous/victim_full_04.txt', continuous_audio='audio/continuous/scp939_victim_full_04.mp3', seed=939341, engine='Qwen3-TTS 1.7B VoiceDesign connected dialogue without panting')
    p['dialogue_design']['victim'].update(description=description, seed=939341)
    for role in ('narrator', 'victim'):
        text = '\n\n'.join(u['spoken'] for u in p['utterances'] if u['voice'] == role)
        (root / p['voices'][role]['continuous_text']).write_text(text + '\n', encoding='utf-8')
    for shot in p['shots']:
        shot['clip'] = f"clips/revision_03/shot_{shot['id']:02d}_03.mp4"
    p['exports']['video'] = 'ep38_scp939_03.mp4'
    p['engine'] = 'Narrator: Qwen3-TTS Base with approved early reference and full-text conditioning; male dialogue: VoiceDesign without acted breathing; female dialogue preserved'
    p['timing_file'] = '.production/revision_03/timeline_01.json'
    source = p['title'] + '\n수정본 03\n목표 약 2분 20초 자연스러운 발화 길이 우선\n\n'
    for shot in p['shots']:
        source += f"SCENE {shot['id']:02d} {shot['title']}\n화면: {shot['visual']}\n\n"
        for row in p['utterances']:
            if row['shot'] == shot['id']:
                source += p['voices'][row['voice']]['label'] + '\n' + row['text'] + '\n\n'
    source += '고정 엔딩\n흰색 SCP 로고\nSCP-939\nWITH MANY VOICES\nOBJECT CLASS: KETER\nSECURE. CONTAIN. PROTECT.\n확보. 격리. 보호.\n'
    (root / 'source_script_03.txt').write_text(source, encoding='utf-8')
    p['source_script_file'] = 'source_script_03.txt'
    p['source_sha256'] = hashlib.sha256((root / 'source_script_03.txt').read_bytes()).hexdigest()
    (root / 'narration_script_03.txt').write_text('\n\n'.join(p['voices'][u['voice']]['label'] + '\n' + u['text'] for u in p['utterances']) + '\n', encoding='utf-8')
    female_review = json.loads((root / '.production/revision_02/speech_agent_01.json').read_text(encoding='utf-8'))
    (root / '.production/revision_03/speech_agent_01.json').write_text(json.dumps(female_review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    shutil.copy2(root / 'exports/00_LATEST.html', root / 'exports/00_VERSION_02.html')
    project_path.write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('전체 발화 원고와 초반 기준 음색을 준비하는 단계 :: ', sum(len(u['spoken']) for u in p['utterances'] if u['voice'] == 'narrator'), reference_end, flush=True)

if args.stage == 'voices':
    p = json.loads(project_path.read_text(encoding='utf-8'))
    for role in ('narrator', 'victim'):
        voice = p['voices'][role]
        output = root / voice['continuous_audio']
        if not output.exists():
            command = [str(base / '.tools/qwen3/Scripts/python.exe'), '-X', 'utf8', str(base / '.tools/production/qwen3_narrate_01.py'), '--text-file', str(root / voice['continuous_text']), '--output', str(output), '--local-only', '--seed', str(voice['seed'])]
            if role == 'narrator':
                command += ['--reference-audio', str(root / voice['reference']), '--reference-text', str((root / voice['reference']).with_suffix('.txt')), '--non-streaming', '--temperature', '.7', '--subtalker-temperature', '.7']
            else:
                command += ['--voice-description', voice['description'], '--temperature', '.75', '--subtalker-temperature', '.8']
            print('원고 전체를 고정 음색으로 다시 합성하는 단계 :: ', role, flush=True)
            subprocess.run(command, cwd=base, check=True)
        work = base / '.tools/qwen3_runs' / output.stem
        shutil.copy2(work / 'narration.wav', output.with_suffix('.wav'))
        shutil.copy2(work / 'generation.json', output.with_suffix('.json'))
        metadata = json.loads(output.with_suffix('.json').read_text(encoding='utf-8'))
        assert metadata['post_synthesis_speed_change'] is False
        if role == 'victim':
            for extension, source in (('wav', output.with_suffix('.wav')), ('txt', root / voice['continuous_text']), ('json', output.with_suffix('.json'))):
                shutil.copy2(source, root / f'references/revision_03/voice_victim_04.{extension}')
            voice['reference'] = 'references/revision_03/voice_victim_04.wav'
            voice['reference_text'] = (root / voice['continuous_text']).read_text(encoding='utf-8').strip()
            voice['reference_sha256'] = hashlib.sha256(output.with_suffix('.wav').read_bytes()).hexdigest()
        print('새 연속 녹음 원본을 보관하는 단계 :: ', role, metadata['duration_seconds'], flush=True)
    assert hashlib.sha256((root / 'audio/continuous/scp939_agent_full_03.wav').read_bytes()).hexdigest() == p['female_preserved_sha256']
    project_path.write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
