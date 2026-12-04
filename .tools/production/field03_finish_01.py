import html
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_093'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
ff = imageio_ffmpeg.get_ffmpeg_exe()
compatible = list((root / '.production/tools').glob('*v7*.exe'))
if compatible:
    ff = str(compatible[0])
W, H, sr = 3840, 2160, 48000
fonts = {size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size) for size in [40, 48, 52, 58, 64, 72, 80, 84, 96, 110, 128, 176, 224]}

if stage == 'select':
    captions = json.loads((root / '.production/candidate_captions_01.json').read_text(encoding='utf-8'))
    originals = [c for c in captions if c['line'] < 200]
    extras = [c for c in captions if c['line'] >= 200]
    base_duration = sum(c['end'] - c['start'] + .14 for c in originals) + .24 + 13 * .12 + 1.35 + 5 + 15
    wanted = round((1160 - base_duration) * 100)
    targets = [40, 80, 110, 110, 130, 110, 120, 80, 60, 90, 80, 70, 65]
    chosen = set()
    scene_options = []
    deficits = [max(0, target - sum(c['end'] - c['start'] + .14 for c in originals if c['scene'] == sid)) for sid, target in enumerate(targets, 1)]
    for sid in range(1, 14):
        options = {0: ()}
        for c in [c for c in extras if c['scene'] == sid]:
            cost = round((c['end'] - c['start'] + .14) * 100)
            for total, selected in list(options.items())[::-1]:
                options.setdefault(total + cost, selected + ((sid, c['line']),))
        desired = wanted * deficits[sid - 1] / sum(deficits)
        ranked = sorted(options, key=lambda x: abs(x - desired))[:8]
        scene_options.append([(cost, options[cost], ((cost - desired) / 100) ** 2) for cost in ranked])
    states = {0: (0, ())}
    for options in scene_options:
        next_states = {}
        for total, (penalty, selected) in states.items():
            for cost, keys, delta in options:
                new = total + cost
                if new > wanted + 2000:
                    continue
                score = penalty + delta
                if new not in next_states or score < next_states[new][0]:
                    next_states[new] = (score, selected + keys)
        states = next_states
    best = min(states, key=lambda x: abs(x - wanted) * 1000 + states[x][0])
    selected = set(states[best][1])
    for scene in p['scenes']:
        scene['units'] = [u for u in scene['units'] if u['line'] < 200 or (scene['id'], u['line']) in selected]
    p['selected_supplemental_units'] = len(selected)
    p['timing_selection'] = {'target_seconds': 1160, 'estimated_seconds': base_duration + best / 100, 'original_units': len(originals), 'selected_analysis_units': len(selected)}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 3화 목표 길이 해설 선택하는 단계 :: ', p['timing_selection'], flush=True)

if stage == 'apply_revisions':
    revisions = json.loads((root / 'prompts/continuity_revisions_02.json').read_text(encoding='utf-8'))['photos']
    fixes = {s['name']: s for s in revisions}
    for shot in p['shots']:
        if shot['name'] in fixes:
            shot['image'] = fixes[shot['name']]['image']
    plan = json.loads((root / 'prompts/photo_plan_01.json').read_text(encoding='utf-8'))
    plan['photos'] = [fixes.get(s['name'], s) for s in plan['photos']]
    (root / 'prompts/photo_plan_02.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    p['final_photo_plan'] = 'prompts/photo_plan_02.json'
    p['visual_continuity_revision'] = '02'
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 3화 격리실과 지하 시설 수정 반영하는 단계 :: ', len(fixes), flush=True)

if stage == 'plan':
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    photos = json.loads((root / p.get('final_photo_plan', 'prompts/photo_plan_01.json')).read_text(encoding='utf-8'))['photos']
    anchors = {
        1: [1, 2, 2.5, 3, 3.5, 4],
        2: [1, 1.5, 2, 4, 5, 6, 8, 10, 13],
        3: [1, 2, 3, 4, 5, 6, 9, 10, 12, 13, 14],
        4: [1, 2, 3, 4, 5, 6, 7, 9, 12, 13],
        5: [1, 2, 6, 3, 7, 8, 4, 5, 9, 10, 11, 12, 14, 16],
        6: [1, 4, 4.5, 6, 7, 8, 9, 10, 11, 13],
        7: [1, 2, 4, 5, 7, 7.5, 8, 9, 11, 13, 17],
        8: [1, 3, 2, 2.5, 3.5, 4, 5, 6, 7],
        9: [1, 3, 4, 5, 6, 7, 8],
        10: [1, 2, 3, 3.5, 4, 5, 6, 7, 9, 12, 15],
        11: [1, 2, 3, 3.25, 3.7, 7, 9, 10, 11, 13],
        12: [1, 2, 3, 3.5, 4, 5, 6, 7, 8, 8.5, 10, 9, 11, 12],
        13: [1, 2, 3, 4, 5, 6, 7, 8, 8.5]
    }
    factbanks = {
        1: [('E-093', '문명 흔적 / 생존 인류 미확인', '귀환 수단', '원반 + 거울 + 연결 유지')],
        2: [('SCP-093', '지름 7.62cm / 진사 유사 석재', '발견 기록', '1968년 / 홍해 연안'), ('BLUE / GREEN / VIOLET', '최초 세 탐사 / 각기 다른 환경', 'YELLOW / RED', '대규모 시설 / 추가 탐사 중단'), ('거울 접촉', '소지자의 차원 진입', '색상 결정 원리', '미해결')],
        3: [('기록 화면', '청색 기운', '탐사자 인식', '색상 변화 없음'), ('영상 속 인영', '37명', '육안 관측', '발견되지 않음'), ('지하 시설', '침구 / 식량 / 물', '갈색 오염', '성분 및 기원 미확인'), ('안전 케이블', '비정상적 움직임', '귀환 위험', '장비 통제 불안정')],
        4: [('생활 흔적', '가족 / 식량 / 피난 시설', '현재 상태', '생존자 미확인'), ('건축과 가구', '1950년대 양식', '전자 장비', '시대와 맞지 않는 발전 수준'), ('농경지', '거대 생명체 2개체', '농가 주변', '수백 명의 영상 속 인영'), ('일기장', '개인의 마지막 기록', '신문', '재난 당시의 사회 기록')],
        5: [('도시 문명', '고층 건물 / 첨단 차량', '인간 활동', '확인되지 않음'), ('의료 시설', '인간 크기의 실험 수조', '반복 용어', '정화'), ('지원 요원', '귀환 과정에서 실종', '회수 현장', '장비만 남음'), ('ANOMALOUS SUBSTANCE', '갈색 오염 물질', 'ORIGIN', 'UNKNOWN'), ('FAITHFUL OS', 'PURIFICATION RECORDS', '실험 목적', '자료 분석 중')],
        6: [('시설 규모', '지상 115층 / 지하 115층', '핵심 관측 지점', 'B110'), ('엘리베이터 영상', '14명의 인영', '연구원 인식', '혼자 있다고 인식'), ('실험용 수조', '수천 개 / 다수 파손', '아래층 관측', '거대 인간형 생명체'), ('발생 원인', '인간의 실험 관여 가능성', '확정 여부', '미확인')],
        7: [('원통형 시설', '다수의 동일 원반', '중앙 장치', '원반과 연결되는 광선'), ('SIGNAL INTERRUPTION', '00:01:48', 'SUBJECT STATUS', 'DECEASED'), ('ALL FURTHER TESTING', 'SUSPENDED', '자료 열람', 'CLEARANCE LEVEL 4'), ('동일 원반', '유일한 개체 아님', '연결 범위', '장소인지 세계인지 미확인')],
        8: [('회수 보고서', '1972년으로 기록', '작성자 상태', '후반부 진술 불안정'), ('신의 눈물', '의료 / 종교적 정화', '작용 원리', '확정되지 않음'), ('과거 문명 장면', '회수 자료 기반 추정 재현', '역사적 사실', '전체 확인되지 않음'), ('거대 생명체의 기원', '한때 인간이었을 가능성', '현재 분류', '보고서 작성자의 해석')],
        9: [('SPECIAL EXPLORATION', 'AUTHORIZED', 'FIELD AGENT', 'ETHAN COLE / FA-027'), ('EXPLORATION 006', 'COLOR: VIOLET', 'PRIMARY OBJECTIVE', 'IDENTIFY SIGNAL SOURCE'), ('통상 추가 탐사', '중단 상태', '이번 임무', '특별 재승인 / 제한적 조사')],
        10: [('귀환 지점', '안전 케이블로 연결', '목표 지점', '도심 통신 시설'), ('현장 카메라', '수많은 인간형 인영', '에단의 육안', '동일 위치에 보이지 않음'), ('인영들의 시선', '통신 시설 방향', '신호의 의미', '미확인')],
        11: [('거울별 관측', '설원 / 사막 / 해안 / 철도역', '공간의 관계', '동일 세계 여부 미확인'), ('EXTERNAL CONNECTION', 'DETECTED', 'OBSERVER STATUS', 'ACTIVE'), ('GATE SYNCHRONIZATION', 'IN PROGRESS', '탐사 판단', '중단 / 자료 회수 / 귀환')],
        12: [('현장 상황', '거대 생명체 접근', '통제실 상황', '거울 연결 불안정'), ('우선 목표', '자료를 가지고 귀환', '귀환 조건', '연결이 닫히기 전 통과')],
        13: [('EXPLORATION 006', 'COMPLETED', 'AGENT STATUS', 'ALIVE'), ('회수 자료의 촬영 시점', '정확한 연도 미확정', '시설 배치', '현재 격리실과 일치'), ('EXTERNAL OBSERVATION', 'SUSPECTED', 'INVESTIGATION STATUS', 'UNRESOLVED')]
    }
    selected = []
    caption_map = {(c['scene'], c['line']): c for c in captions}
    for scene in p['scenes']:
        sid = scene['id']
        start = 0 if sid == 1 else scene['start']
        end = scene['end'] + .12
        if sid == 13:
            end = next(s['start'] for s in p['special_segments'] if s['type'] == 'final_report')
        local = []
        source = [x for x in photos if x['scene'] == sid]
        for photo, anchor in zip(source, anchors[sid]):
            line = int(anchor)
            c = caption_map.get((sid, line), next(c for c in reversed(captions) if c['scene'] == sid))
            item = dict(photo)
            item['cue'] = c['start'] + (c['end'] - c['start']) * (anchor - line)
            item['priority'] = 5
            local.append(item)
        local.sort(key=lambda x: x['cue'])
        minimum, maximum = (2, 4) if sid == 12 else (4, 7)
        required = math.ceil((end - start) / maximum)
        bank = factbanks[sid]
        supplements = [c for c in captions if c['scene'] == sid and c['line'] >= 200]
        count = max(len(bank), required - len(local))
        for index in range(count):
            a, av, b, bv = bank[index % len(bank)]
            cue = supplements[index]['start'] if index < len(supplements) else start + (end - start) * (index + 1) / (count + 1)
            if index >= len(bank):
                c = min([c for c in captions if c['scene'] == sid], key=lambda c: abs(c['start'] - cue))
                a, av, b, bv = '탐사 기록', scene['title'], '관측 내용', c['text']
            name = f'record_{sid:02d}_{index:02d}'
            local.append({'scene': sid, 'name': name, 'type': 'graphic', 'cue': cue, 'priority': 2, 'rows': [[a, av], [b, bv]], 'image': 'images/g_' + name + '_01.png'})
        local.sort(key=lambda x: x['cue'])
        while len(local) > math.floor((end - start) / minimum):
            candidates = [i for i, x in enumerate(local) if x['type'] == 'graphic']
            if not candidates:
                break
            local.pop(min(candidates, key=lambda i: min(abs(local[i]['cue'] - x['cue']) for j, x in enumerate(local) if i != j)))
        cursor = start
        for index, shot in enumerate(local):
            remaining = len(local) - index - 1
            if remaining:
                lo = max(cursor + minimum, end - remaining * maximum)
                hi = min(cursor + maximum, end - remaining * minimum)
                stop = max(lo, min(hi, local[index + 1]['cue']))
            else:
                stop = end
            shot.update({'start': round(cursor * 30) / 30, 'end': round(stop * 30) / 30})
            selected.append(shot)
            cursor = stop
    opening = next(s for s in p['special_segments'] if s['type'] == 'opening')
    for shot in selected:
        if shot['scene'] == 1 and shot['end'] > opening['start']:
            shot['end'] = round(opening['start'] * 30) / 30
    selected = [s for s in selected if s['end'] > s['start']]
    selected.append({'scene': 0, 'name': 'opening', 'type': 'card', 'image': 'references/opening_card_01.png', 'start': round(opening['start'] * 30) / 30, 'end': round(p['scenes'][1]['start'] * 30) / 30})
    report = next(s for s in p['special_segments'] if s['type'] == 'final_report')
    selected.append({'scene': 13, 'name': 'final_report', 'type': 'card', 'image': 'references/final_report_card_01.png', 'start': report['start'], 'end': p['body_end']})
    selected.append({'scene': 14, 'name': 'ending', 'type': 'card', 'image': 'references/ending_card_01.png', 'start': p['body_end'], 'end': p['duration_seconds']})
    selected.sort(key=lambda x: x['start'])
    for i, shot in enumerate(selected):
        shot['id'] = i
        shot['frames'] = round((shot['end'] - shot['start']) * 30)
        if shot['type'] != 'graphic':
            continue
        im = Image.new('RGB', (W, H), '#0a1119')
        d = ImageDraw.Draw(im)
        accent = {3: '#84b5dc', 4: '#87b597', 5: '#b2a0d4', 6: '#d6c47b', 7: '#ca8e87'}.get(shot['scene'], '#a5bcc8')
        d.text((240, 190), 'SCP: FIELD FILES  /  EP.03  /  SCP-093', font=fonts[52], fill='#9badb9')
        d.line((240, 310, 3600, 310), fill='#2a3a49', width=3)
        d.text((240, 455), p['scenes'][shot['scene'] - 1]['title'], font=fonts[84], fill='white')
        for j, (label, value) in enumerate(shot['rows']):
            y = 800 + j * 480
            d.rectangle((240, y - 40, 252, y + 310), fill=accent)
            d.text((310, y), label, font=fonts[58], fill=accent)
            rows, row = [], ''
            for word in value.split():
                test = (row + ' ' + word).strip()
                if fonts[80].getlength(test) > 2900 and row:
                    rows.append(row)
                    row = word
                else:
                    row = test
            if row:
                rows.append(row)
            for k, line in enumerate(rows[:3]):
                d.text((310, y + 125 + k * 100), line, font=fonts[80], fill='white')
        d.line((240, 1830, 3600, 1830), fill='#253746', width=3)
        d.text((240, 1760), f'ARCHIVE  {shot["scene"]:02d}  /  RECORD ANALYSIS', font=fonts[40], fill='#738b9b')
        im.save(root / shot['image'])
    logo = Image.open(root / 'references/scp_logo_01.png').convert('RGBA')
    for name in ['opening', 'ending', 'final_report']:
        im = Image.new('RGBA', (W, H), 'black')
        d = ImageDraw.Draw(im)
        if name != 'final_report':
            mark = ImageOps.contain(logo, (280, 280), method=Image.Resampling.LANCZOS)
            im.alpha_composite(mark, (1920 - mark.width // 2, 360))
        rows = [('SCP: FIELD FILES', 820, 128), ('EPISODE 03', 1010, 64), ('SCP-093', 1220, 110), ('홍해의 물체', 1420, 96), ('RED SEA OBJECT', 1600, 64)] if name == 'opening' else [('SCP-093', 820, 128), ('RED SEA OBJECT', 1040, 80), ('OBJECT CLASS : EUCLID', 1260, 72), ('기밀 기록 종료', 1450, 64), ('SECURE. CONTAIN. PROTECT.', 1630, 64), ('확보. 격리. 보호.', 1770, 64)] if name == 'ending' else [('SCP FOUNDATION', 410, 96), ('CLASSIFIED FIELD REPORT', 590, 64), ('OBJECT: SCP-093  /  OBJECT CLASS: EUCLID', 850, 58), ('EXPLORATION 006: COMPLETED', 1050, 64), ('FIELD AGENT: FA-027  /  AGENT STATUS: ALIVE', 1210, 58), ('CONTAINMENT STATUS: CONTAINED', 1390, 58), ('EXTERNAL OBSERVATION: SUSPECTED', 1570, 58), ('INVESTIGATION STATUS: UNRESOLVED', 1770, 64)]
        for text, y, size in rows:
            if text == 'OBJECT CLASS : EUCLID':
                prefix, grade, font = 'OBJECT CLASS : ', 'EUCLID', fonts[size]
                x = 1920 - font.getlength(prefix + grade) / 2
                d.text((x, y), prefix, font=font, fill='white', anchor='lm')
                d.text((x + font.getlength(prefix), y), grade, font=font, fill='#dfc078', anchor='lm')
            else:
                d.text((1920, y), text, font=fonts[size], fill='#dfc078' if 'UNRESOLVED' in text else 'white', anchor='mm')
        im.convert('RGB').save(root / f'references/{name}_card_01.png')
    p['shots'] = selected
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 3화 화면과 자료 배치하는 단계 :: ', len(selected), {t: sum(s['type'] == t for s in selected) for t in ['photo', 'graphic', 'card']}, flush=True)

if stage == 'thumbnail':
    im = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (W, H), method=Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(1190, H):
        sd.line((0, y, W, y), fill=(0, 0, 0, int(195 * (y - 1190) / (H - 1190))))
    im = Image.alpha_composite(im, shade)
    mark = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (140, 140), method=Image.Resampling.LANCZOS)
    im.alpha_composite(mark, (210, 145))
    d = ImageDraw.Draw(im)
    for xy, text, size, color in [((400, 180), 'SCP: FIELD FILES  ·  EP.03', 64, 'white'), ((210, 1320), 'SCP-093', 224, 'white'), ((210, 1600), '홍해의 물체', 224, 'white'), ((220, 1930), '신을 믿었던 세계의 최후', 96, '#e6c06d')]:
        d.text(xy, text, font=fonts[size], fill=color, stroke_width=6, stroke_fill='#070b0e')
    d.text((220, 1220), 'OBJECT CLASS : ', font=fonts[52], fill='white', stroke_width=3, stroke_fill='black')
    d.text((220 + fonts[52].getlength('OBJECT CLASS : '), 1220), 'EUCLID', font=fonts[52], fill='#e6c06d', stroke_width=3, stroke_fill='black')
    im.convert('RGB').save(root / p['deliverables']['thumbnail'], optimize=True)
    print('FIELD FILES 3화 별도 썸네일 저장하는 단계 :: ', root / p['deliverables']['thumbnail'], flush=True)

if stage == 'sound':
    rng = np.random.default_rng(3093)
    duration = p['duration_seconds']
    old = json.loads((base / 'scp_document/video/scp_18905/project_01.json').read_text(encoding='utf-8'))
    with wave.open(str(base / 'scp_document/video/scp_18905/audio/mix_01.wav'), 'rb') as tail:
        tail.setpos(round(old['body_end'] * sr))
        ending = np.frombuffer(tail.readframes(15 * sr), dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768
    effects = []
    for shot in p['shots']:
        if shot['name'] in ['arm_between_towers', 'giant_arm_skyline', 'giant_outside_building', 'arm_on_facade', 'cars_pushed_aside', 'red_observatory', 'ethan_mirror_escape']:
            t = np.arange(sr, dtype=np.float32) / sr
            fx = (.035 * np.sin(2 * np.pi * (34 * t + 8 * t * np.exp(-t * 8))) + .008 * rng.normal(size=len(t))) * np.exp(-t * 6)
            effects.append((round(shot['start'] * sr), fx))
    peak = 0
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as narration, wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sr)
        for a in range(0, round(duration * sr), sr * 2):
            b = min(round(duration * sr), a + sr * 2)
            t = np.arange(a, b, dtype=np.float32) / sr
            spoken = np.frombuffer(narration.readframes(b - a), dtype=np.int16).astype(np.float32) / 32768
            bed = np.zeros(len(t), dtype=np.float32)
            for scene in p['scenes']:
                sid = scene['id']
                mask = (t >= (0 if sid == 1 else scene['start'])) & (t < scene['end'] + .12)
                if not np.any(mask):
                    continue
                z = t[mask] - scene['start']
                chord = np.floor(z / 12).astype(int) % 4
                roots = np.array([36.708, 32.703, 38.891, 34.648], dtype=np.float32)[chord]
                phase = 2 * np.pi * roots * z
                music = .0035 * np.sin(phase) + .002 * np.sin(phase * 1.5 + .17 * np.sin(z))
                noise = rng.normal(0, .0009, len(z)).astype(np.float32)
                if sid in [1, 10, 12]:
                    beat = np.mod(z, .48 if sid == 12 else .7)
                    music += .009 * np.sin(2 * np.pi * 53 * z) * np.exp(-beat * 25)
                    music += .002 * np.sin(phase * 8) * np.sin(np.pi * np.mod(z, 1.4) / 1.4) ** 2
                    noise += rng.normal(0, .0015, len(z)).astype(np.float32) * np.exp(-beat * 50)
                elif sid == 4:
                    beat = np.mod(z + (np.floor(z / 11) % 3) * .23, 2.9)
                    music += .005 * np.sin(2 * np.pi * 220 * 2 ** ((np.floor(z / 2.9) % 5 - 3) / 12) * z) * np.exp(-beat * 3)
                elif sid in [6, 7, 9, 11]:
                    music += .002 * np.sin(2 * np.pi * (97 * z + .3 * np.sin(z * 1.7)))
                    music += .0025 * np.sin(2 * np.pi * 49 * z) * (.5 + .5 * np.sin(z * .8))
                elif sid == 8:
                    music += .0025 * (np.sin(phase * 6) + .5 * np.sin(phase * 9) + .3 * np.sin(phase * 12)) * np.sin(np.pi * np.mod(z, 9) / 9) ** 2
                elif sid in [3, 5]:
                    noise *= 2.3 * (.6 + .4 * np.sin(z * .6))
                    music += .0015 * np.sin(2 * np.pi * 146.83 * z)
                if sid == 13:
                    music *= 0
                    noise *= .5
                fade = np.minimum(1, np.maximum(0, z) / .8) * np.minimum(1, np.maximum(0, scene['end'] + .12 - t[mask]) / .8)
                bed[mask] = (music + noise) * fade
            if float(np.sqrt(np.mean(spoken ** 2))) > .004:
                bed *= .52
            stereo = np.column_stack([spoken + bed, spoken + bed * .94])
            for start, fx in effects:
                ea, eb = max(a, start), min(b, start + len(fx))
                if eb > ea:
                    stereo[ea - a:eb - a] += fx[ea - start:eb - start, None]
            final = t >= p['body_end']
            if np.any(final):
                ids = np.minimum(len(ending) - 1, np.maximum(0, np.arange(a, b)[final] - round(p['body_end'] * sr)))
                stereo[final] = ending[ids]
            peak = max(peak, float(np.max(np.abs(stereo))))
            output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
    subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    print('FIELD FILES 3화 장면별 음악과 기존 엔딩음 저장하는 단계 :: ', peak, flush=True)

if stage in ['prepare', 'render']:
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    events = []
    for c in captions:
        rows, row = [], ''
        for word in c['text'].split():
            candidate = (row + ' ' + word).strip()
            if row and fonts[84].getlength(candidate) > 3060:
                rows.append(row)
                row = word
            else:
                row = candidate
        if row:
            rows.append(row)
        groups = [rows[i:i + 2] for i in range(0, len(rows), 2)]
        weights = [len(''.join(g)) for g in groups]
        cursor = c['start']
        for group, weight in zip(groups, weights):
            end = cursor + (c['end'] - c['start']) * weight / sum(weights)
            events.append((cursor, end, 'Caption', r'{\pos(1920,1940)}' + r'\N'.join(group)))
            cursor = end
    for scene in p['scenes']:
        events.append((scene['start'] + .1, min(scene['end'], scene['start'] + 4), 'Header', r'{\pos(240,175)}' + str(scene['id']).zfill(2) + '  |  ' + scene['title']))
        if 3 <= scene['id'] <= 7:
            events.append((scene['start'] + .2, min(scene['end'], scene['start'] + 7), 'Fact', r'{\pos(260,1620)}' + '과거 탐사 기록 각색 · ' + ['BLUE', 'GREEN', 'VIOLET', 'YELLOW', 'RED'][scene['id'] - 3]))
        if scene['id'] == 8:
            events.append((scene['start'] + .2, scene['end'], 'Recon', r'{\pos(3580,175)}회수 자료 기반 추정 재현'))
        if scene['id'] == 9:
            events.append((scene['start'] + .2, scene['start'] + 7, 'Fact', r'{\pos(260,1620)}EXPLORATION 006 · 시리즈 신규 창작'))
    srt = []
    ass = '''[Script Info]
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,84,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
Style: Header,Malgun Gothic,58,&H00D9E5E8,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,7,240,240,180,1
Style: Fact,Malgun Gothic,52,&H00AFD5D8,&H000000FF,&H00060606,&HA0000000,-1,0,0,0,100,100,0,0,3,3,1,7,260,260,0,1
Style: Recon,Malgun Gothic,40,&H00D9E5E8,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,9,240,240,180,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for start, end, style, text in sorted(events):
        stamps, longstamps = [], []
        for seconds in [start, end]:
            value = round(seconds * 100)
            hh, value = divmod(value, 360000)
            mm, value = divmod(value, 6000)
            ss, cs = divmod(value, 100)
            stamps.append(f'{hh}:{mm:02d}:{ss:02d}.{cs:02d}')
            value = round(seconds * 1000)
            hh, value = divmod(value, 3600000)
            mm, value = divmod(value, 60000)
            ss, ms = divmod(value, 1000)
            longstamps.append(f'{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}')
        ass += 'Dialogue: 1,' + ','.join(stamps) + ',' + style + ',,0,0,0,,' + text + '\n'
        if style == 'Caption':
            clean = re.sub(r'\{[^}]*\}', '', text).replace(r'\N', '\n')
            srt.append(str(len(srt) + 1) + '\n' + ' --> '.join(longstamps) + '\n' + clean + '\n')
    (root / '.production/captions_01.ass').write_text(ass, encoding='utf-8')
    (root / 'exports/subtitles_01.srt').write_text('\n'.join(srt), encoding='utf-8')
    concat = ['ffconcat version 1.0']
    frames = root / '.production/frames'
    frames.mkdir(exist_ok=True)
    for shot in p['shots']:
        source = root / shot['image']
        if not source.exists():
            raise RuntimeError('장면 이미지 누락: ' + str(source))
        target = frames / ('%03d.png' % shot['id'])
        identity = frames / ('%03d.source' % shot['id'])
        signature = shot['image'] + ':' + str(source.stat().st_mtime_ns)
        if not target.exists() or target.stat().st_mtime < source.stat().st_mtime or not identity.exists() or identity.read_text(encoding='utf-8') != signature:
            im = ImageOps.fit(Image.open(source).convert('RGB'), (W, H), method=Image.Resampling.LANCZOS)
            im.save(target, compress_level=2)
            identity.write_text(signature, encoding='utf-8')
        concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30', 'duration %.9f' % (shot['frames'] / 30)])
    concat.extend(["file '" + target.as_posix() + "'", 'option framerate 30'])
    (root / '.production/images_01.ffconcat').write_text('\n'.join(concat) + '\n', encoding='utf-8')
    if stage == 'prepare':
        print('FIELD FILES 3화 한국어 자막과 4K 화면 준비하는 단계 :: ', len(p['shots']), flush=True)
        sys.exit(0)
    final = root / p['deliverables']['final']
    command = [ff, '-y', '-v', 'warning', '-f', 'concat', '-safe', '0', '-i', str(root / '.production/images_01.ffconcat'), '-i', str(root / 'audio/mix_01.wav'), '-vf', 'fps=30,setsar=1,ass=.production/captions_01.ass', '-t', str(p['duration_seconds']), '-r', '30', '-fps_mode', 'cfr', '-c:v', 'h264_nvenc', '-preset', 'p6', '-tune', 'hq', '-rc', 'vbr', '-cq', '19', '-b:v', '0', '-profile:v', 'high', '-level:v', '5.1', '-pix_fmt', 'yuv420p', '-g', '180', '-threads', '8', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-progress', str(root / '.production/render_progress_01.txt'), '-stats_period', '2', str(final)]
    command[command.index('-vf') + 1] += ",noise=alls=1:allf=t+u:enable='gte(t," + str(p['body_end']) + ")'"
    print('FIELD FILES 3화 4K 장편 인코딩하는 단계 :: ', p['duration_seconds'], len(p['shots']), flush=True)
    subprocess.run(command, cwd=root, check=True)
    p['encoding']['actual_bytes'] = final.stat().st_size
    p['encoding']['encoder'] = 'h264_nvenc / CQ19 / p6'
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 3화 완성 영상 저장하는 단계 :: ', final.stat().st_size, flush=True)

if stage == 'verify':
    video = root / p['deliverables']['final']
    metadata = subprocess.run([ff, '-hide_banner', '-i', str(video), '-t', '0', '-f', 'null', '-'], capture_output=True, text=True)
    if metadata.returncode:
        raise RuntimeError(metadata.stderr)
    video_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Video:' in x)
    audio_line = next(x.strip() for x in metadata.stderr.splitlines() if 'Audio:' in x)
    if '3840x2160' not in video_line or '30 fps' not in video_line or 'h264' not in video_line or 'aac' not in audio_line:
        raise RuntimeError(video_line + '\n' + audio_line)
    measured = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', metadata.stderr)
    duration = int(measured[1]) * 3600 + int(measured[2]) * 60 + float(measured[3])
    if abs(duration - 1160) > .1 or duration >= 1200:
        raise RuntimeError('최종 영상 길이 오류: ' + str(duration))
    if Image.open(root / p['deliverables']['thumbnail']).size != (3840, 2160):
        raise RuntimeError('썸네일 크기 오류')
    command = [ff, '-nostdin', '-v', 'error', '-xerror', '-hwaccel', 'cuda', '-i', str(video), '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-', '-progress', str(root / '.production/verification_progress_01.txt'), '-stats_period', '2']
    print('FIELD FILES 3화 완성 영상 전체 디코딩 확인하는 단계 :: ', duration, flush=True)
    decoded = subprocess.run(command, capture_output=True, text=True)
    if decoded.returncode:
        command.remove('-hwaccel')
        command.remove('cuda')
        decoded = subprocess.run(command, capture_output=True, text=True)
    (root / '.production/decode_error_01.log').write_text(decoded.stderr, encoding='utf-8')
    if decoded.returncode:
        raise RuntimeError(decoded.stderr)
    progress = (root / '.production/verification_progress_01.txt').read_text(encoding='utf-8')
    frames = int(re.findall(r'(?m)^frame=(\d+)', progress)[-1])
    if frames != 34800:
        raise RuntimeError('프레임 수 오류: ' + str(frames))
    review = Image.new('RGB', (1920, 1620), 'black')
    targets = ['mirror_containment', 'blue_37_figures', 'b110_observation', 'ethan_mirror_escape', 'final_report', 'ending']
    for index, name in enumerate(targets):
        shot = next(s for s in p['shots'] if s['name'] == name)
        stamp = (shot['start'] + shot['end']) / 2
        frame = root / ('.production/review_' + name + '_01.jpg')
        subprocess.run([ff, '-y', '-v', 'error', '-ss', str(stamp), '-i', str(video), '-frames:v', '1', '-vf', 'scale=960:540', '-q:v', '2', str(frame)], check=True)
        review.paste(Image.open(frame), ((index % 2) * 960, (index // 2) * 540))
    review.save(root / '.production/final_review_01.jpg', quality=94)
    record = json.loads((root / '.production/production_record_01.json').read_text(encoding='utf-8'))
    record['final_verification'] = {'full_decode_exit_code': 0, 'decoded_frames': frames, 'duration_seconds': duration, 'video_stream': video_line, 'audio_stream': audio_line, 'thumbnail_size': [3840, 2160], 'video_bytes': video.stat().st_size}
    (root / '.production/production_record_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 3화 전체 재생 오류 확인 완료하는 단계 :: ', frames, duration, video.stat().st_size, flush=True)

if stage == 'publish':
    video = root / p['deliverables']['final']
    thumb = root / p['deliverables']['thumbnail']
    if not video.exists() or not thumb.exists():
        raise RuntimeError('영상 또는 필수 썸네일 누락')
    duration = p['duration_seconds']
    length = f'{int(duration // 60)}분 {duration % 60:.2f}초'
    size = f'{video.stat().st_size / 1000000:.2f} MB'
    title = p['title'] + ' — ' + p['subtitle']
    style = "body{margin:0;background:#0b121a;color:#e9eef1;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1240px;margin:auto;padding:28px}a{color:#b9d9df}video,.cover{width:100%;height:auto}.box{background:#14222e;padding:20px;margin:24px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:15px}figure{margin:0}figure img{width:100%}figcaption{font-size:14px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(title) + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + html.escape(title) + '</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 3840×2160 · 16:9 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" poster="' + thumb.name + '" src="' + video.name + '"></video><p><a href="' + video.name + '" download>완성 영상 MP4</a> · <a href="' + thumb.name + '" download>4K 썸네일 PNG</a> · <a href="subtitles_01.srt" download>한국어 자막 SRT</a> · <a href="upload_text_01.txt">유튜브 업로드 정보</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="' + thumb.name + '"><img class="cover" src="' + thumb.name + '"></a>'
    body += '<div class="box">원문 나레이션 164개 구절을 모두 보존하고, 같은 남성 음색·+13% 속도·-16Hz로 기존 단서를 분석하는 해설 ' + str(p['selected_supplemental_units']) + '개를 보완했습니다. 서로 다른 실사풍 정지 장면과 자료 화면으로 전환하며 화면 전체 일렁임·워핑·떨림은 사용하지 않습니다. 원본 생성 이미지를 4K 영상에 맞게 확대했습니다.</div>'
    body += '<div class="box">다섯 색상의 탐사는 SCP-093 원작을 각색했습니다. 여섯 번째 탐사와 최종 반전은 제공 대본의 신규 창작입니다. 과거 문명은 회수 자료 기반 추정 재현으로 표시합니다. SCP-093의 근본 원인과 마지막 인영의 정체는 미해결로 유지합니다.</div>'
    body += '<p><a href="../images/gallery_01.html">장면 전체 보기</a> · <a href="../prompts/photo_plan_02.json">내장 image_gen 생성 프롬프트</a> · <a href="../source_script_01.txt">제공 대본 원문</a> · <a href="../narration_script_01.txt">최종 나레이션</a> · <a href="../credits_01.txt">출처 및 라이선스</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots']:
        relative = '../' + shot['image']
        cards.append('<figure><a href="' + relative + '"><img src="' + relative + '" loading="lazy"></a><figcaption>' + str(shot['scene']).zfill(2) + ' · ' + html.escape(shot['name']) + ' · ' + f'{shot["start"]:.2f}–{shot["end"]:.2f}s' + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>FIELD FILES EP.03 장면</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
    upload = source[source.index('영상 제목\n', source.index('7. 유튜브 업로드 정보')) + len('영상 제목\n'):source.index('8. 최종 영상 시간 구성')].strip()
    upload = upload.replace('영상 설명란\n', '').replace('SCP Foundation+1', '').strip()
    (root / 'exports/upload_text_01.txt').write_text(upload + '\n', encoding='utf-8')
    credits = 'SCP: FIELD FILES EP.03 — SCP-093 / 홍해의 물체 / RED SEA OBJECT\n대본·신규 창작: 주인님 제공 원문\n원작 SCP-093: Unknown Author / 개정 NekoChris\n탐사 기록 및 회수 자료: NekoChris\nhttps://scp-wiki.wikidot.com/scp-093\nhttps://scp-wiki.wikidot.com/scp-093-blue-test\nhttps://scp-wiki.wikidot.com/scp-093-green-test\nhttps://scp-wiki.wikidot.com/scp-093-violet-test\nhttps://scp-wiki.wikidot.com/scp-093-yellow-test\nhttps://scp-wiki.wikidot.com/scp-093-red-test\nhttps://scp-wiki.wikidot.com/scp-093-recovered-materials\nSCP 로고: Aelanna / far2\n장면 이미지와 썸네일 배경: 내장 image_gen / 프롬프트는 prompts 폴더 보관\n정확한 문구·자료 화면·자막·음향·편집: 자체 제작\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +13% / -16Hz\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n본 영상 역시 원작의 파생 저작물로서 CC BY-SA 3.0 라이선스로 공개됩니다.\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n' + length + ' · ' + size + '\n영상: ' + video.name + '\n썸네일: ' + thumb.name + '\n안내: 00_LATEST.html\n', encoding='utf-8')
    print('FIELD FILES 3화 최종 결과물 안내 저장하는 단계 :: ', length, size, flush=True)
