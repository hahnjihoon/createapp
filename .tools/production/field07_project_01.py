import asyncio
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import edge_tts
import numpy as np

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_7589_vs_6824'
stage = sys.argv[1]
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')

if stage == 'setup':
    source_path = Path('C:/Users/ais_j/.codex/attachments/69895588-e8bc-4b7c-98b2-3160be4b18bd/Pasted text.txt')
    if (root / 'project_01.json').exists():
        raise RuntimeError('기존 7화 프로젝트를 초기화하지 않습니다.')
    for folder in ['audio', 'images', 'references', 'prompts', 'exports', '.production']:
        (root / folder).mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_path, root / 'source_script_01.txt')
    source = source_path.read_text(encoding='utf-8')
    parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
    scenes = []
    for i in range(1, len(parts), 3):
        sid, title, body = int(parts[i]), parts[i + 1], parts[i + 2]
        if sid > 12:
            continue
        timing = re.search(r'재생 구간:\s*(\d+):(\d+)\s*~\s*(\d+):(\d+)', body)
        start, end = int(timing[1]) * 60 + int(timing[2]), int(timing[3]) * 60 + int(timing[4])
        narration = body.split('[나레이션]', 1)[1].split('[음향]', 1)[0].strip()
        units = [{'line': j, 'text': ' '.join(t.split()), 'origin': 'provided_script', 'speaker': 'NARRATOR'} for j, t in enumerate(re.split(r'\n\s*\n', narration), 1) if t.strip()]
        scenes.append({'id': sid, 'title': title, 'start': start, 'end': end, 'units': units, 'source_directions': body.split('[화면 연출]', 1)[1].split('[나레이션]', 1)[0].strip(), 'source_sound': body.split('[음향]', 1)[1].strip()})
    p = {'series': 'SCP: FIELD FILES', 'episode': '07', 'revision': '01', 'title': 'SCP: FIELD FILES EP.07 — SCP-7589 VS SCP-6824', 'tagline': '피의 전쟁 : 인간의 반격', 'english_title': 'BLOOD WAR : THE HUMAN COUNTERATTACK', 'width': 3840, 'height': 2160, 'fps': 30, 'duration_seconds': 840, 'body_end': 825, 'scenes': scenes, 'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(), 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+0%', 'pitch': '-16Hz', 'direction': '한 명의 차분한 남성 나레이터. 문장별 잘게 끊는 생성 대신 장면의 문맥을 이어 낭독. 직접 대사와 인물별 목소리 없음. 기계적인 고속 낭독과 긴 무음 금지.'}, 'editorial_policy': '직전 요청대로 불필요한 반복·이동·반응 컷을 줄이고 의미 단위로 화면을 유지한다. 원문 14분 구성과 사건은 유지한다. 카메라 떨림과 전체 일렁임 없음.', 'image_policy': '신규 16:9 실사 이미지. 원본과 편집 후 각 컷의 시작·중간·끝을 개별 검수한다. 걷는 인물의 양쪽 다리와 발, 앉은 인물의 하체와 가림 관계를 확인한다. 인체 덧그리기나 비율 왜곡으로 화면을 채우지 않는다.', 'render_encoder': 'h264_nvenc', 'deliverables': {'final': 'exports/scp_field_files_ep07_scp7589_vs_scp6824_01.mp4', 'thumbnail': 'exports/thumbnail_field_ep07_scp7589_vs_scp6824_01.png'}}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    old = base / 'scp_document/video/scp_7589'
    for name in ['character_master_01.png', 'nora_master_01.png', 'dracula_master_01.png', 'crown_master_01.png', 'white_wolf_master_01.png', 'black_wolf_master_01.png', 'varga_master_01.png', 'caleb_master_01.png', 'castle_master_01.png', 'basin_master_01.png', 'mine_master_01.png', 'scp_logo_01.png', 'ending_sound_01.wav', 'GeneralUser-GS.sf2', 'GeneralUser-GS_LICENSE.txt']:
        shutil.copy2(old / 'references' / name, root / 'references' / name)
    shutil.copy2(old / 'images/s15_25_overlook_arrival_v01_02.png', root / 'references/ep06_protective_clothing_01.png')
    shutil.copy2(old / 'images/s15_28_dracula_frontline_v01_02.png', root / 'references/dracula_crowned_master_01.png')
    aliases = {'SCP-7589-1A': '에스씨피 칠오팔구 다시 일 에이', 'SCP-7589-1B': '에스씨피 칠오팔구 다시 일 비', 'SCP-7589-1': '에스씨피 칠오팔구 다시 일', 'SCP-7589-2': '에스씨피 칠오팔구 다시 이', 'SCP-7589': '에스씨피 칠오팔구', 'SCP-6824': '에스씨피 육팔이사'}
    (root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / 'narration_script_01.txt').write_text('\n\n'.join('SCENE %02d · %s\n\n%s' % (s['id'], s['title'], '\n\n'.join(u['text'] for u in s['units'])) for s in scenes), encoding='utf-8')
    common = 'Use case: photorealistic-natural. One full-bleed 16:9 live-action cinematic photograph, real skin, hair, fabric, architecture and physical proportions. No illustration, animation, game look, text, labels, borders, watermark or letterboxing. '
    masters = [
        {'name': 'ethan_field_master', 'image': 'references/ethan_field_master_01.png', 'references': ['references/character_master_01.png', 'references/ep06_protective_clothing_01.png'], 'prompt': common + 'Input 1 is the EXACT ETHAN COLE actor face reference. Input 2 supplies ONLY the black protective vest and charcoal jacket worn by the male actor. ONE adult man, same exact face, short dark brown hair, blue-gray eyes, faint LEFT eyebrow scar, clean shaven. Charcoal field jacket OVER black shirt, black sleeveless protective utility vest with pouches OVER the jacket, black cargo trousers, boots and gloves. Plain white fabric wrap on RIGHT forearm; black analog watch LEFT wrist; earpiece RIGHT ear. Neutral grounded standing pose, arms slightly separated from torso, both hands naturally relaxed. FULL BODY from complete head to both complete boot soles, including both anatomically normal legs, correct knees, ankles and feet. Both boots on the same flat snowy ground, generous 10 percent empty margin above head and below boots; never crop any body part. Single person ONLY, no duplicate, no other faces, no action, no weapon held. Moonlit snowy Carpathian setting softly out of focus. A practical costume-continuity photograph, not a pose of aggression.'},
        {'name': 'nora_field_master', 'image': 'references/nora_field_master_01.png', 'references': ['references/nora_master_01.png', 'references/ep06_protective_clothing_01.png'], 'prompt': common + 'Input 1 is the EXACT NORA ELLIS actress face reference. Input 2 supplies ONLY the black protective vest and navy jacket worn by the female actor. ONE adult woman, same exact face, EMERALD GREEN eyes, dark chestnut LOW PONYTAIL, small natural beauty mark BELOW HER RIGHT eye. Navy field jacket over gray technical shirt, BLACK sleeveless protective utility vest with pouches OVER jacket, black cargo trousers, black boots and gloves. Small clean white cloth dressing on RIGHT hand; silver-rim black watch RIGHT wrist; earpiece LEFT ear. Neutral grounded standing pose, arms slightly separated from torso, hands relaxed. FULL BODY from complete head to both complete boot soles, both anatomically normal legs, knees, ankles and feet. Both boots on same flat snowy ground; 10 percent empty margin above head and below boots. Single person ONLY, no duplicate, no other faces, no weapon held. Moonlit snowy Carpathian setting softly out of focus. Practical costume-continuity photograph.'},
        {'name': 'suppression_device_master', 'image': 'references/suppression_device_master_01.png', 'references': [], 'prompt': common + 'One fictional portable Foundation field instrument, practical matte BLACK rectangular handheld box 23cm long, 14cm wide, 8cm thick, rounded reinforced corners, small central circular BLUE emitter behind a glass lens, three small metallic buttons on one side and a thick black carrying grip. Fine realistic scuffs, no text, no display lettering, no weapon barrel, no spikes. Single device alone on a dark gray workbench, three-quarter product detail under neutral soft light. Restrained cyan status light. This is a reusable fictional scientific prop.'},
        {'name': 'hydro_exterior_master', 'image': 'references/hydro_exterior_master_01.png', 'references': ['references/basin_master_01.png'], 'prompt': common + 'Input 1 fixes the same snowy Carpathian basin geography: medieval castle far WEST/LEFT high rim, pine forest and mine on EAST/RIGHT rim, small southern village. NEW location on EAST shore of frozen reservoir: abandoned 1930s hydroelectric power station, squat gray concrete turbine building, three tall narrow steel-framed windows, rusted outdoor penstock, low service doorway, concrete spillway descending toward basin. One coherent wide establishing view, full building and surrounding frozen water visible, no map or collage. Deep NIGHT and FULL MOON, cold silver-blue snow, restrained eerie red light from two interior windows. No people or creatures.'},
        {'name': 'hydro_interior_master', 'image': 'references/hydro_interior_master_01.png', 'references': ['references/hydro_exterior_master_01.png'], 'prompt': common + 'Input 1 is reference for the SAME old concrete hydroelectric plant architecture. Interior of its tall turbine hall at NIGHT, three narrow steel-framed windows, old gray generator housings and rusted pipes. In the center stands ONE modern fictional resonance relay: 3m tall black and steel CYLINDER with a circular top cage and SIX irregular BLACK CRYSTALS mounted evenly around its central waist. Dim RED light glows between crystals, grounded industrial cables run to a waist-high control panel with physical controls and no readable lettering. A clear safe walkway around it, structurally coherent room, overhead lamps locally warm, moonlight at windows. Wide 16:9 master set photograph. ZERO people or creatures, no extra machines resembling the central relay.'},
        {'name': 'bridge_master', 'image': 'references/bridge_master_01.png', 'references': ['references/castle_master_01.png'], 'prompt': common + 'Input 1 fixes the exact medieval castle. A realistic old stone approach bridge from southern rocky path to that castle gate, roughly 35m long and 4m wide, three stone arches spanning a deep narrow gorge with dark water and floating ice far below, waist-high stone parapets on both sides, flat snow-dusted stone walking deck. Grounded wide three-quarter camera shows bridge deck, arches, depth of gorge, and castle beyond in ONE coherent perspective. Completely intact at this point. NIGHT, full moon and cold blue-silver lighting, a few warm wall torches. No people, no creatures, no vehicles, no lettering.'}
    ]
    (root / 'prompts/master_plan_01.json').write_text(json.dumps({'tool': 'built-in image_gen', 'images': masters}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 7화 원문과 고정 기준 준비하는 단계 :: ', len(scenes), sum(len(s['units']) for s in scenes), root, flush=True)

if stage in ['audio_base', 'audio_fit']:
    p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
    variant = 'base' if stage == 'audio_base' else 'fit'
    jobs = []
    for s in p['scenes']:
        spoken = '\n\n'.join(u['text'] for u in s['units'])
        for old in sorted(aliases, key=len, reverse=True):
            spoken = spoken.replace(old, aliases[old])
        jobs.append({'scene': s['id'], 'text': spoken, 'rate': '+0%' if variant == 'base' else s['voice_rate']})

    async def main():
        semaphore = asyncio.Semaphore(3)

        async def generate(job):
            audio_path = root / '.production' / ('s%02d_%s_source_01.mp3' % (job['scene'], variant))
            events_path = audio_path.with_suffix('.json')
            if audio_path.exists() and events_path.exists() and audio_path.stat().st_size > 1000:
                return
            async with semaphore:
                for attempt in range(6):
                    try:
                        events = []
                        request = edge_tts.Communicate(job['text'], p['voice']['name'], rate=job['rate'], pitch=p['voice']['pitch'], boundary='WordBoundary', connect_timeout=15, receive_timeout=60)
                        with audio_path.open('wb') as output:
                            async for chunk in request.stream():
                                if chunk['type'] == 'audio':
                                    output.write(chunk['data'])
                                else:
                                    events.append(chunk)
                        if audio_path.stat().st_size < 1000:
                            raise RuntimeError('음성 응답 없음')
                        events_path.write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
                        print('FIELD FILES 7화 문맥을 이어 나레이션 생성하는 단계 :: ', job['scene'], variant, job['rate'], flush=True)
                        return
                    except Exception as error:
                        print('FIELD FILES 7화 음성 연결 재시도하는 단계 :: ', job['scene'], attempt + 1, type(error).__name__, flush=True)
                        await asyncio.sleep(attempt + 1)
                raise RuntimeError('음성 생성 실패: ' + str(job['scene']))

        results = await asyncio.gather(*(generate(j) for j in jobs), return_exceptions=True)
        failures = [str(r) for r in results if isinstance(r, Exception)]
        if failures:
            raise RuntimeError(str(failures))

    asyncio.run(main())
    durations = []
    for job in jobs:
        path = root / '.production' / ('s%02d_%s_source_01.mp3' % (job['scene'], variant))
        raw = subprocess.run([ff, '-v', 'error', '-i', str(path), '-f', 'f32le', '-ar', '48000', '-ac', '1', 'pipe:1'], stdout=subprocess.PIPE, check=True).stdout
        data = np.frombuffer(raw, dtype=np.float32).copy()
        np.save(path.with_name(path.stem.replace('_source', '_pcm') + '.npy'), data)
        events = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
        words = [e for e in events if e['type'] == 'WordBoundary']
        durations.append({'scene': job['scene'], 'rate': job['rate'], 'seconds': len(data) / 48000, 'first_word': words[0]['offset'] / 10000000, 'last_word_end': (words[-1]['offset'] + words[-1]['duration']) / 10000000, 'words': len(words)})
    (root / '.production' / ('audio_durations_%s_01.json' % variant)).write_text(json.dumps(durations, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 7화 자연 낭독 길이 확인하는 단계 :: ', variant, sum(d['seconds'] for d in durations), durations, flush=True)

if stage == 'assemble':
    import wave

    p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
    source_audio = []
    captions = []
    offset = 0
    for s in p['scenes']:
        data = np.load(root / '.production' / ('s%02d_fit_pcm_01.npy' % s['id']))
        events = json.loads((root / '.production' / ('s%02d_fit_source_01.json' % s['id'])).read_text(encoding='utf-8'))
        words = [e for e in events if e['type'] == 'WordBoundary']
        char_spans = []
        cursor = 0
        for w in words:
            clean = re.sub(r'[\W_]+', '', html.unescape(w['text']))
            char_spans.append((cursor, cursor + len(clean), w))
            cursor += len(clean)
        all_text = ''.join(re.sub(r'[\W_]+', '', html.unescape(w['text'])) for w in words)
        expected = '\n\n'.join(u['text'] for u in s['units'])
        for old in sorted(aliases, key=len, reverse=True):
            expected = expected.replace(old, aliases[old])
        if all_text != re.sub(r'[\W_]+', '', expected):
            raise RuntimeError('음성 경계와 원문 일치 확인 필요: ' + str(s['id']))
        cursor = 0
        for u in s['units']:
            spoken = u['text']
            for old in sorted(aliases, key=len, reverse=True):
                spoken = spoken.replace(old, aliases[old])
            length = len(re.sub(r'[\W_]+', '', spoken))
            active = [w for a, b, w in char_spans if b > cursor and a < cursor + length]
            a = offset + round(active[0]['offset'] / 10000000 * 48000)
            b = offset + round((active[-1]['offset'] + active[-1]['duration']) / 10000000 * 48000)
            captions.append({'scene': s['id'], 'line': u['line'], 'text': u['text'], 'origin': 'provided_script', 'speaker': 'NARRATOR', 'raw_start': a, 'raw_end': b})
            cursor += length
        source_audio.append(data)
        offset += len(data)
    raw = np.concatenate(source_audio)
    target = round(p['body_end'] * 48000)
    leading, trailing = 4800, 7200
    extra = target - len(raw) - leading - trailing
    if extra < 0:
        raise RuntimeError('자연 낭독이 본편 목표 길이를 넘습니다.')
    joins = []
    for a, b in zip(captions, captions[1:]):
        gap = b['raw_start'] - a['raw_end']
        point = (a['raw_end'] + b['raw_start']) // 2
        weight = 1.5 if a['scene'] != b['scene'] else 1.25 if len(a['text']) < 25 else 1.0
        capacity = max(0, round(1.65 * 48000) - gap)
        joins.append({'point': point, 'weight': weight, 'capacity': capacity, 'samples': 0})
    if sum(j['capacity'] for j in joins) < extra:
        raise RuntimeError('긴 무음 없이 목표 길이를 맞출 수 없습니다.')
    remaining = extra
    while remaining:
        candidates = [j for j in joins if j['samples'] < j['capacity']]
        weight = sum(j['weight'] for j in candidates)
        before = remaining
        for j in candidates:
            amount = min(remaining, j['capacity'] - j['samples'], max(1, round(before * j['weight'] / weight)))
            j['samples'] += amount
            remaining -= amount
            if not remaining:
                break
    pieces = [np.zeros(leading, dtype=np.float32)]
    cursor = 0
    for j in joins:
        part = raw[cursor:j['point']].copy()
        if j['samples']:
            fade = min(240, len(part))
            part[-fade:] *= np.linspace(1, 0, fade)
        pieces.append(part)
        pieces.append(np.zeros(j['samples'], dtype=np.float32))
        cursor = j['point']
        if j['samples']:
            fade = min(240, len(raw) - cursor)
            raw[cursor:cursor + fade] *= np.linspace(0, 1, fade)
    pieces.extend([raw[cursor:], np.zeros(trailing, dtype=np.float32)])
    body = np.concatenate(pieces)
    if len(body) != target:
        raise RuntimeError('나레이션 길이 오류')
    for c in captions:
        c['start'] = (leading + c['raw_start'] + sum(j['samples'] for j in joins if j['point'] <= c['raw_start'])) / 48000
        c['end'] = (leading + c['raw_end'] + sum(j['samples'] for j in joins if j['point'] < c['raw_end'])) / 48000
        del c['raw_start'], c['raw_end']
    for i, s in enumerate(p['scenes']):
        group = [c for c in captions if c['scene'] == s['id']]
        s['start'] = 0 if i == 0 else (next(c for c in reversed(captions) if c['scene'] == p['scenes'][i - 1]['id'])['end'] + group[0]['start']) / 2
        if i:
            p['scenes'][i - 1]['end'] = s['start']
        s['end'] = p['body_end']
        for u, c in zip(s['units'], group):
            u['start'], u['end'] = c['start'], c['end']
    gain = min(3, .84 / max(.001, float(np.max(np.abs(body)))), .115 / max(.001, float(np.sqrt(np.mean(body * body)))))
    body *= gain
    full = np.zeros(round(p['duration_seconds'] * 48000), dtype=np.float32)
    full[:len(body)] = body
    with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(48000)
        output.writeframes((np.clip(full, -.95, .95) * 32767).astype(np.int16).tobytes())
    run = longest = 0
    for i in range(0, len(body), 2400):
        quiet = float(np.sqrt(np.mean(body[i:i + 2400] ** 2))) < .002
        run = run + 1 if quiet else 0
        longest = max(longest, run)
    gap = max(b['start'] - a['end'] for a, b in zip(captions, captions[1:]))
    if gap >= 2 or longest * .05 >= 2:
        raise RuntimeError('긴 나레이션 공백 확인 필요: ' + str((gap, longest * .05)))
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / '.production/narration_record_01.json').write_text(json.dumps({'units': len(captions), 'source_units_preserved': True, 'single_narrator': True, 'dialogue_units': 0, 'voice_rate': '-8%', 'whole_scene_synthesis': True, 'speech_time_stretch': False, 'additional_breath_seconds': extra / 48000, 'maximum_caption_gap': gap, 'maximum_quiet_seconds': longest * .05, 'body_seconds': len(body) / 48000, 'gain': gain}, ensure_ascii=False, indent=2), encoding='utf-8')
    subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/narration_01.mp3')], check=True)
    subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-t', '18', '-c:a', 'libmp3lame', '-b:a', '48k', '-ar', '24000', str(root / '.production/narration_preview_01.mp3')], check=True)
    print('FIELD FILES 7화 원문 나레이션과 호흡 배치하는 단계 :: ', len(captions), len(body) / 48000, gap, longest * .05, flush=True)

if stage in ['register', 'accept']:
    name, generated = sys.argv[2:4]
    plans = []
    for filename in ['master_plan_01.json', 'photo_plan_01.json', 'visual_fix_plan_01.json']:
        path = root / 'prompts' / filename
        if path.exists():
            plans.extend(json.loads(path.read_text(encoding='utf-8'))['images'])
    item = next(x for x in plans if x['name'] == name)
    target = root / item['image']
    if target.exists():
        raise RuntimeError('기존 이미지를 덮어쓰지 않습니다: ' + str(target))
    shutil.copy2(generated, target)
    path = root / 'prompts/generation_manifest_01.json'
    manifest = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'tool': 'built-in image_gen', 'episode': '07', 'images': []}
    manifest['images'].append({**item, 'generated_path': generated, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    if stage == 'accept':
        note = sys.argv[4]
        review_path = root / '.production/image_reviews_01.json'
        reviews = json.loads(review_path.read_text(encoding='utf-8'))
        reviews['images'].append({'name': name, 'approved': True, 'source_viewed_individually': True, 'framing': item.get('framing', 'poster'), 'notes': note})
        review_path.write_text(json.dumps(reviews, ensure_ascii=False, indent=2), encoding='utf-8')
        queue_path = root / '.production/review_queue_01.json'
        if queue_path.exists():
            queue = json.loads(queue_path.read_text(encoding='utf-8'))
            queue = [x for x in queue if x['name'] != name]
            queue_path.write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 7화 생성 이미지 보관하는 단계 :: ', name, target, flush=True)
