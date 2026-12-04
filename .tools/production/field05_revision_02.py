import asyncio
import json
import math
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6824'
stage = sys.argv[1]
ff = str(root / '.production/tools/ffmpeg-win-x86_64-v7.1.exe')
sr = 48000

if stage == 'plan':
    original = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    p = json.loads(json.dumps(original))
    revisions = {
        (2, 4): '새 공동 조사자는 노라 엘리스였다.',
        (2, 11): '두 사람에게 남은 시간은 길지 않았다. 다음 보름달이 뜨기 전에, 이 털의 주인이 누구인지 찾아야 했다.',
        (3, 1): '현장에서 발견된 시신의 신원은 지역 주민 토머스 헤일로 확인되었다.',
        (4, 2): '케일럽 리드. 이 지역의 산림 관리원이었다.',
        (5, 2): '토머스와 케일럽의 검체에서 동일한 변칙 유전 형질이 확인된 것이다.',
        (6, 1): '보름달이 뜨는 날, 케일럽은 숲속 산림 관리 시설로 이동해 스스로 문을 잠갔다.',
        (6, 7): '에단과 노라는 시설 옆 관측실에서 감시 카메라로 케일럽을 지켜보았다. 지원팀이 도착할 때까지, 그를 혼자 남겨둘 수는 없었다.',
        (7, 13): '그러나 이름을 불러도 케일럽은 반응하지 않았다. 거대한 머리가 두 사람이 있는 관측창 쪽으로 돌아갔다.',
        (8, 10): '노라는 회수한 저장 장치를 확인하고, 곧바로 에단과 함께 출구 쪽으로 움직였다.',
        (9, 8): '에단이 몸을 일으키려는 순간, 노라가 비상 차단문을 향해 달렸다.',
        (10, 1): '두 개체의 충돌이 계속되던 중, 교체된 지원 부대가 마침내 현장에 도착했다.',
        (13, 1): '사건이 끝난 뒤, 에단 콜과 노라 엘리스는 정식 공동 조사자가 되었다는 통보를 받았다.',
    }
    additions = {
        2: [(9, '노라는 털과 검사 결과를 나란히 놓았다. 형태는 늑대인데, 유전 정보는 인간이었다. 두 사람은 이 모순을 설명할 사람부터 찾기로 했다.')],
        3: [(8, '영상은 끊기지 않았다. 거대한 몸이 쓰러진 바로 그 자리에 인간의 몸이 남아 있었다. 두 사람은 그 지점을 현장 사진과 다시 맞춰 보았다.')],
        4: [(4, '케일럽은 대답 대신 창밖을 바라보았다. 그가 두려워하는 것은 조사자들이 아니었다. 또다시 다가오는 보름달이었다.'), (9, '가족의 기록은 오래된 미신으로 끝나지 않았다. 같은 날짜와 같은 증상이 반복됐고, 그 마지막 줄에는 케일럽 자신의 기록이 남아 있었다.')],
        5: [(13, '객체 번호까지 확인했지만, 정작 필요한 이송 절차는 열리지 않았다. 재단은 알고 있었고, 현장에 있는 두 사람에게는 알려주지 않고 있었다.')],
        6: [(6, '이송 차량은 아직 도착하지 않았다. 해는 기울고 있었고, 케일럽을 인간의 모습으로 데려갈 수 있는 시간도 줄어들고 있었다.')],
        7: [(6, '녹색 관리원 재킷이 팽팽하게 당겨지다 찢어졌다. 화면 속 위치도, 남은 옷도 같았다. 눈앞의 존재는 분명 케일럽이었다.')],
        8: [(3, '철제 지지대가 휘어지자 관측실의 경고등도 켜졌다. 안전하다고 믿었던 벽 하나가, 이제는 두 사람의 퇴로까지 막고 있었다.')],
        9: [(3, '두 개체가 맞부딪힐 때마다 파편이 튀었다. 서로 싸우기 시작했다고 해서 안전해진 것은 아니었다. 두 사람은 그 사이에서 빠져나갈 길을 찾아야 했다.'), (15, '숲에서 나타난 두 번째 개체에는 처음부터 재단의 장치가 달려 있었다. 정체를 숨긴 지원 부대와 이 개체가 무관하다고 보기는 어려웠다.')],
        10: [(13, '목걸이와 부대 표식이 하나의 절차로 이어졌다. 이들은 낯선 괴물을 찾아온 사람들이 아니었다. 이미 관리하던 존재를 회수하고 있었다.')],
        11: [(7, '숲에서 본 목걸이도, 통제관 앞에서 멈춘 공격도 이제 설명이 됐다. 재단은 늑대인간을 가두는 데서 그치지 않고, 필요할 때 투입하고 있었다.')],
        12: [(5, '에단의 팔에는 아직 붕대가 감겨 있었다. 노라의 어깨에도 치료 흔적이 남았다. 화면에서 기록을 지운다고, 두 사람이 겪은 밤까지 없어지는 것은 아니었다.')],
        13: [(5, '승인 날짜는 에단이 몬태나로 파견되기 전이었다. 살아남은 뒤 내려진 인사 결정처럼 보였던 문서는, 처음부터 두 사람을 함께 지목하고 있었다.')],
    }
    for scene in p['scenes']:
        units = []
        for unit in scene['units']:
            if unit['line'] >= 200:
                continue
            item = dict(unit)
            key = (scene['id'], item['line'])
            if key in revisions:
                item['text'] = revisions[key]
                item['origin'] = 'requested_revision_02'
            units.append(item)
            for number, (after, text) in enumerate(additions.get(scene['id'], []), 301):
                if after == item['line']:
                    units.append({'type': 'narration', 'line': number, 'after': after, 'text': text, 'origin': 'story_revision_02'})
            if key == (9, 8):
                units.append({'type': 'narration', 'line': 350, 'after': 8, 'text': '에단, 오른쪽으로! 제가 문을 막을게요!', 'speaker': 'NORA ELLIS', 'voice': 'ko-KR-SunHiNeural', 'origin': 'direct_dialogue_02'})
        scene['units'] = units
        scene.pop('start', None)
        scene.pop('end', None)
    p.update({'revision': '02', 'voice': {'name': original['voice']['name'], 'rate': '+17%', 'pitch': '-16Hz'}, 'deliverables': {'final': 'exports/scp_field_files_ep05_scp6824_02.mp4', 'thumbnail': 'exports/thumbnail_field_ep05_scp6824_02.png', 'vertical_thumbnail': 'exports/thumbnail_ep05_scp6824_02.png'}, 'visual_policy': '실사 장면만 사용. 파트 구분, 검정 설명 화면, 글자만 있는 자료 화면 없음. 장면 내 핵심 단서에만 짧은 표기. 안정적인 미세 확대. 일렁임과 카메라 떨림 없음.', 'timing_policy': '같은 남성 음색, +17%, -16Hz. 반복 해설 정리. 긴박한 구간은 짧은 컷과 짧은 문장 간격. 10분 이상. 검정 전환 및 별도 엔딩 카드 없음.', 'revision_changes': {'removed_fullscreen_graphics': 34, 'removed_black_cards': 3, 'age_introductions_removed': 3, 'rewritten_original_units': len(revisions), 'story_bridge_units': sum(len(v) for v in additions.values()), 'dialogue_lines': 1}})
    for key in ['shots', 'duration_seconds', 'body_end', 'special_segments', 'selected_supplemental_units', 'timing_selection']:
        p.pop(key, None)
    (root / 'project_02.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 5화 수정 대본 준비하는 단계 :: ', p['revision_changes'], flush=True)

if stage == 'audio':
    p = json.loads((root / 'project_02.json').read_text(encoding='utf-8'))
    old = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    old_texts = {(s['id'], u['line']): u['text'] for s in old['scenes'] for u in s['units']}
    aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
    jobs = []
    for scene in p['scenes']:
        for unit in scene['units']:
            key = f"s{scene['id']:02d}_l{unit['line']:02d}"
            reuse = unit['text'] == old_texts.get((scene['id'], unit['line']))
            path = root / '.production' / (key + ('_source_01.mp3' if reuse else '_source_02.mp3'))
            jobs.append({'key': key, 'scene': scene['id'], 'unit': unit, 'reuse': reuse, 'path': path})

    async def main():
        semaphore = asyncio.Semaphore(3)

        async def generate(job):
            if job['path'].exists() and job['path'].stat().st_size > 1000:
                return
            spoken = job['unit']['text']
            for original in sorted(aliases, key=len, reverse=True):
                spoken = spoken.replace(original, aliases[original])
            dialogue = 'speaker' in job['unit']
            async with semaphore:
                for attempt in range(8):
                    try:
                        request = edge_tts.Communicate(spoken, job['unit'].get('voice', p['voice']['name']), rate='+15%' if dialogue else p['voice']['rate'], pitch='-2Hz' if dialogue else p['voice']['pitch'], connect_timeout=12, receive_timeout=24)
                        await asyncio.wait_for(request.save(str(job['path'])), timeout=38)
                        if job['path'].stat().st_size < 1000:
                            raise RuntimeError('음성 응답 없음')
                        print('FIELD FILES 5화 수정 음성 생성하는 단계 :: ', job['key'], flush=True)
                        return
                    except Exception as error:
                        print('FIELD FILES 5화 수정 음성 재시도하는 단계 :: ', job['key'], attempt + 1, type(error).__name__, flush=True)
                        await asyncio.sleep(1 + attempt)
                raise RuntimeError('수정 음성 생성 실패: ' + job['key'])

        await asyncio.gather(*(generate(job) for job in jobs))

    asyncio.run(main())
    captions = []
    pieces = [np.zeros(round(.16 * sr), dtype=np.float32)]
    cursor = .16
    for scene in p['scenes']:
        scene['start'] = cursor
        for job in [j for j in jobs if j['scene'] == scene['id']]:
            command = [ff, '-v', 'error', '-i', str(job['path'])]
            if job['reuse']:
                command += ['-af', 'atempo=1.0353982300884956']
            command += ['-f', 'f32le', '-ar', str(sr), '-ac', '1', 'pipe:1']
            audio = np.frombuffer(subprocess.run(command, stdout=subprocess.PIPE, check=True).stdout, dtype=np.float32).copy()
            live = np.flatnonzero(np.abs(audio) > .0025)
            if not len(live):
                raise RuntimeError('무음 음성: ' + job['key'])
            audio = audio[max(0, live[0] - round(.035 * sr)):min(len(audio), live[-1] + round(.055 * sr))]
            audio *= min(3.5, .12 / max(.001, float(np.sqrt(np.mean(audio * audio)))), .88 / max(.01, float(np.max(np.abs(audio)))))
            end = cursor + len(audio) / sr
            captions.append({'scene': scene['id'], 'line': job['unit']['line'], 'start': cursor, 'end': end, 'text': job['unit']['text'], 'speaker': job['unit'].get('speaker', 'NARRATOR')})
            gap = .085 if scene['id'] in [7, 8, 9] else .12
            if job['unit'].get('speaker'):
                gap = .14
            pieces.extend([audio, np.zeros(round(gap * sr), dtype=np.float32)])
            cursor = end + gap
        scene['end'] = cursor
        gap = .08 if scene['id'] in [6, 7, 8, 9] else .12
        pieces.append(np.zeros(round(gap * sr), dtype=np.float32))
        cursor += gap
    p['body_end'] = cursor
    p['duration_seconds'] = math.ceil((cursor + 4.2) * 30) / 30
    voice = np.concatenate(pieces)
    full = np.zeros(round(p['duration_seconds'] * sr), dtype=np.float32)
    full[:len(voice)] = voice
    if p['duration_seconds'] <= 600:
        raise RuntimeError('10분 이상 분량 확인 필요')
    with wave.open(str(root / 'audio/narration_02.wav'), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sr)
        output.writeframes((np.clip(full, -.98, .98) * 32767).astype(np.int16).tobytes())
    (root / 'project_02.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / '.production/captions_02.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / 'narration_script_02.txt').write_text('\n\n'.join('SCENE %02d · %s\n\n%s' % (s['id'], s['title'], '\n\n'.join(('노라: ' if u.get('speaker') else '') + u['text'] for u in s['units'])) for s in p['scenes']), encoding='utf-8')
    subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/narration_02.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/narration_02.mp3')], check=True)
    print('FIELD FILES 5화 수정 음성 배치하는 단계 :: ', p['duration_seconds'], len(captions), max(b['start'] - a['end'] for a, b in zip(captions, captions[1:])), flush=True)
