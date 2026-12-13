import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['prepare', 'voices', 'breath', 'female'])
options = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_939_ep38'
path = root / 'project_02.json'

if options.stage == 'prepare':
    p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    original_timing = json.loads((root / '.production/timeline_01.json').read_text(encoding='utf-8'))
    narrator_review = json.loads((root / '.production/speech_narrator_01.json').read_text(encoding='utf-8'))
    previous_rows = {row['id']: row for row in original_timing['cues'] if row['voice'] == 'narrator'}
    for row in narrator_review['utterances']:
        source = previous_rows[row['id']]
        row['source_start'] = source['source_start_sample'] / 48000
        row['source_end'] = source['source_end_sample'] / 48000
    for folder in ('.production/revision_02', 'clips/revision_02', 'references/revision_02'):
        (root / folder).mkdir(parents=True, exist_ok=True)
    (root / '.production/revision_02/speech_narrator_01.json').write_text(json.dumps(narrator_review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    p['revision'] = 2
    p['revision_request'] = '나레이션은 보존하고 남녀 대사 모두 자연스럽고 긴박한 영화 대사 연기로 다시 합성합니다. 기계음처럼 들리는 음색과 효과를 사용하지 않습니다.'
    p['exports'].update(video='ep38_scp939_02.mp4')
    p['narrator_preserved_sha256'] = hashlib.sha256((root / 'audio/continuous/scp939_narrator_full_02.wav').read_bytes()).hexdigest()
    p['dialogue_design'] = {
        'victim': {
            'seed': 939211,
            'label': '민석의 목소리를 흉내 낸 구조 요청',
            'description': 'A Korean male screen actor aged thirty-eight, speaking fluent native Seoul Korean as a trapped injured coworker pleading to a rescuer just outside a door. A recognizably adult masculine low-mid speaking voice with real chest resonance, a little throat texture and clear consonants. Emotionally believable urgent scene dialogue: he is frightened and trying to stay composed, a little short of breath between complete phrases, leaning forward to make himself heard. Speak to the person outside, not to an audience. Smooth connected Korean syllables, quick natural intent, small spontaneous pitch and intensity changes and human imperfect timing. Let each plea be one connected thought. Keep words clear and sentence endings audible. Natural short pauses at punctuation. One consistent male voice throughout. Clean dry close dialogue recording. No monotone reading, robotic or metallic timbre, vocoder, radio coloration, synthetic echo, singing, exaggerated bass, whisper-only delivery, sobbing or constant shouting.'
        },
        'agent': {
            'seed': 939227,
            'label': '여성 구조 요원',
            'description': 'A Korean female screen actor aged thirty-five, fluent native Seoul Korean, a clear naturally feminine middle-register speaking voice with solid chest support and a slightly husky ordinary texture. Play a trained female responder talking to an injured colleague through a door, then realizing danger and calling for withdrawal. Genuine tense focused scene dialogue, alert and a little breathless, speaking to a person nearby. The first question is concerned and immediate, the puzzled line is quieter and searching, the warning is firm, the final withdrawal report is urgent and decisive. Let the emotion come through intention and natural quick phrasing rather than loudness. Smooth connected Korean diction, small spontaneous pitch variations, real short breaths, finish every word plainly. Natural short pauses at commas. One consistent adult female voice. Clean dry close dialogue recording. No narration cadence, mechanical syllable pacing, metallic timbre, vocoder, radio filter, echo, customer-service cheer, high childish squeaks, breathy whispering or theatrical screaming.'
        }
    }
    for role, design in p['dialogue_design'].items():
        voice = p['voices'][role]
        voice.update(seed=design['seed'], label=design['label'], description=design['description'], continuous_text=f'audio/continuous/{role}_full_02.txt', continuous_audio=f'audio/continuous/scp939_{role}_full_02.mp3', engine='Qwen3-TTS 1.7B VoiceDesign direct continuous performance', baseline_policy='화자별 전체 대사를 한 번에 설계·합성한 원음을 고정 기준으로 보관하며 문장별 재설계를 하지 않습니다.')
        text = '\n\n'.join(u['spoken'] for u in p['utterances'] if u['voice'] == role)
        (root / voice['continuous_text']).write_text(text + '\n', encoding='utf-8')
    for shot in p['shots']:
        shot['clip'] = f"clips/revision_02/shot_{shot['id']:02d}_02.mp4"
    p['engine'] = 'Narrator: original Qwen3-TTS Base preserved; dialogue: Qwen3-TTS VoiceDesign'
    path.write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    shutil.copy2(root / 'exports/00_LATEST.html', root / 'exports/00_VERSION_01.html')
    print('나레이션 보존과 대사 재제작 입력을 준비하는 단계 :: ', p['narrator_preserved_sha256'], flush=True)

if options.stage == 'breath':
    p = json.loads(path.read_text(encoding='utf-8'))
    voice = p['voices']['victim']
    voice['continuous_text'] = 'audio/continuous/victim_full_03.txt'
    voice['continuous_audio'] = 'audio/continuous/scp939_victim_full_03.mp3'
    description = p['dialogue_design']['victim']['description']
    direction = ' In both occurrences of 혼자서는, leave a short clearly audible quiet breath after the comma before continuing 나갈 수가 없어요. Keep the rest as fluid urgent conversation rather than reading isolated words.'
    if direction not in description:
        p['dialogue_design']['victim']['description'] = description + direction
    voice['description'] = p['dialogue_design']['victim']['description']
    text = '\n\n'.join(u['spoken'] for u in p['utterances'] if u['voice'] == 'victim')
    (root / voice['continuous_text']).write_text(text.replace(', ', ',\n') + '\n', encoding='utf-8')
    path.write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('남성 대사의 지정 쉼을 보완하는 단계 :: ', voice['continuous_text'], flush=True)

if options.stage == 'female':
    p = json.loads(path.read_text(encoding='utf-8'))
    voice = p['voices']['agent']
    voice['continuous_text'] = 'audio/continuous/agent_full_03.txt'
    voice['continuous_audio'] = 'audio/continuous/scp939_agent_full_03.mp3'
    description = 'A native Korean woman in her late thirties with a clear naturally feminine medium speaking pitch and grounded chest resonance. A Korean screen actor in a tense rescue scene: she speaks directly to a trapped colleague, discovers something is wrong, then urgently orders withdrawal. Immediate concerned questions and firm decisive responses, emotionally present and genuinely alert, with natural conversational pitch changes and small breaths. Connected fluent standard Korean, full clear consonants and complete endings. Urgent intention without rushed or slurred articulation. Articulate 관제실 and 조명 확보하고 and 철수하겠습니다 clearly at ordinary conversational speed. Take a short distinct breath at every comma, especially after 이 문, and 조명 확보하고,. One consistent adult female voice for all lines. Clean dry close dialogue recording. No announcer or documentary narration cadence, monotone reading, robotic or metallic quality, radio filter, echo, high childish voice, whispering or screaming.'
    p['dialogue_design']['agent']['description'] = description
    voice['description'] = description
    text = '\n\n'.join(u['spoken'] for u in p['utterances'] if u['voice'] == 'agent')
    (root / voice['continuous_text']).write_text(text.replace(', ', ',\n') + '\n', encoding='utf-8')
    path.write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('여성 대사의 발음과 호흡 지시를 보완하는 단계 :: ', voice['continuous_text'], flush=True)

if options.stage == 'voices':
    p = json.loads(path.read_text(encoding='utf-8'))
    for role, design in p['dialogue_design'].items():
        output = root / p['voices'][role]['continuous_audio']
        if not output.exists():
            print('영화 대사 연기로 화자 전체를 합성하는 단계 :: ', role, flush=True)
            subprocess.run([
                str(base / '.tools/qwen3/Scripts/python.exe'), '-X', 'utf8', str(base / '.tools/production/qwen3_narrate_01.py'),
                '--text-file', str(root / p['voices'][role]['continuous_text']), '--output', str(output),
                '--voice-description', design['description'], '--seed', str(design['seed']), '--local-only'
            ], cwd=base, check=True)
        work = base / '.tools/qwen3_runs' / output.stem
        shutil.copy2(work / 'narration.wav', output.with_suffix('.wav'))
        shutil.copy2(work / 'generation.json', output.with_suffix('.json'))
        version = output.stem.rsplit('_', 1)[1]
        for extension, source in (('wav', output.with_suffix('.wav')), ('txt', root / p['voices'][role]['continuous_text']), ('json', output.with_suffix('.json'))):
            shutil.copy2(source, root / f'references/revision_02/voice_{role}_{version}.{extension}')
        voice = p['voices'][role]
        voice['reference'] = f'references/revision_02/voice_{role}_{version}.wav'
        voice['reference_text'] = (root / voice['continuous_text']).read_text(encoding='utf-8').strip()
        voice['reference_sha256'] = hashlib.sha256(output.with_suffix('.wav').read_bytes()).hexdigest()
        metadata = json.loads(output.with_suffix('.json').read_text(encoding='utf-8'))
        assert metadata['post_synthesis_speed_change'] is False
        print('인물별 연속 대사 원음을 보관하는 단계 :: ', role, metadata['duration_seconds'], flush=True)
    assert hashlib.sha256((root / 'audio/continuous/scp939_narrator_full_02.wav').read_bytes()).hexdigest() == p['narrator_preserved_sha256']
    path.write_text(json.dumps(p, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
