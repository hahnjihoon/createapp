import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6824'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
W, H = 3840, 2160
fonts = {size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size) for size in [40, 48, 52, 58, 64, 72, 80, 84, 96, 110, 128, 176, 224]}

if stage == 'plan':
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    photos = json.loads((root / p.get('final_photo_plan', 'prompts/photo_plan_01.json')).read_text(encoding='utf-8'))['photos']
    cmap = {(c['scene'], c['line']): c for c in captions}
    banks = {
        1: [('발생 지역', '미국 몬태나주 산악 지대', '현장 증거', '거대한 발자국 · 검은 털'), ('검출된 유전 정보', '인간 DNA', '사건 처리', '재단으로 이관')],
        2: [('현장 요원', 'ETHAN COLE / FA-027', '공동 조사자', 'NORA ELLIS / FR-026'), ('조사 분야', '현장 조사 · 변칙 생물학', '임무', '유전적 단서 공동 분석')],
        3: [('사망자', 'THOMAS HALE / 39', '사후 상태', '인간의 신체'), ('보안 영상', '공격 당시 비인간 형태', '사망 직후', '인간으로 복귀')],
        4: [('가족 관계', 'CALEB REED / 33 · 토머스의 조카', '공통 단서', '여러 세대의 보름달 기록'), ('기록의 성격', '가족 내부에서 이어진 경고', '조사 절차', '동의하에 검체 채취')],
        5: [('유전 형질', '10번 염색체 · 선천성 우성 형질', '발현 시기', '사춘기 이후'), ('전파 방식', '물림에 의한 감염 아님', '등록 번호', 'SCP-6824')],
        6: [('보름달 대응', '케일럽의 자발적 격리', '현장 지원', '기존 지원팀 취소'), ('지원 인력', '신원 미상 부대로 대체', '마지막 경고', '오늘 밤에는 가까이 오지 마십시오.')],
        7: [('변형 관측', '눈 · 손 · 골격 · 피모', '현장 대응', '관측 유지 / 안전 거리 확보'), ('변형 완료', '검은 늑대인간', '식별 특징', '찢어진 녹색 관리원 재킷 / 목걸이 없음')],
        8: [('첫 번째 구조', '에단이 노라를 위험 구역에서 인양', '부상 부위', '노라 · 왼쪽 어깨'), ('자료 회수', '관측 데이터 보존', '추가 징후', '서로 다른 방향의 울음소리')],
        9: [('일반 손상', '매우 빠른 회복', '동족에 의한 손상', '정상적인 회복 속도'), ('두 번째 구조', '노라가 비상 셔터를 작동', '부상 부위', '에단 · 오른쪽 전완'), ('은회색 개체', '검은 식별 목걸이 / SCP 표식', '검은 개체', '케일럽 / 목걸이 없음')],
        10: [('출동 부대', 'MTF OMEGA-4', '부대명', 'DRACULA’S ANGELS'), ('현장 상황', '두 개체의 공격 중단', '처리 절차', '지정 관리 시설로 이송')],
        11: [('OBJECT CLASS', 'THAUMIEL', '재단 운용', '변칙 개체를 활용한 특수 임무'), ('통제관', '흡혈성 존재 / 뱀파이어', '감독 권한', 'O5-2'), ('조사 권한', '추가 열람 거부', '현장 조사', '종료 명령')],
        12: [('생존 상태', '에단 · 노라 · 케일럽 생존', '치료 기록', '오른쪽 전완 / 왼쪽 어깨'), ('공동 보고서', '관측 내용 제출', '추가 기록', '상위 권한으로 삭제 및 제한')],
        13: [('배치 승인', '사건 및 공동 조사 이전', '공동 임무', '에단 콜 · 노라 엘리스'), ('관찰 대상', '두 사람의 협력과 보호 반응', '다음 단계', '목적 미공개')]
    }
    shots = []
    for scene in p['scenes']:
        sid = scene['id']
        start = 0 if sid == 1 else scene['start']
        end = scene['end'] + .12 if sid != 13 else next(x['start'] for x in p['special_segments'] if x['type'] == 'black_transition')
        local = []
        for photo in [x for x in photos if x['scene'] == sid]:
            item = dict(photo)
            anchor = {'observer_red_eyes': 8.6, 'next_phase_terminal': 6.8}.get(photo['name'], photo['line'])
            c = cmap.get((sid, int(anchor)), next(c for c in reversed(captions) if c['scene'] == sid and c['line'] < 200))
            item.update({'cue': c['start'] + (anchor - int(anchor)) * (c['end'] - c['start']), 'priority': 5})
            local.append(item)
        minimum, maximum = (2, 4) if sid in [7, 8, 9] else (4, 7)
        count = max(len(banks[sid]), math.ceil((end - start) / maximum) - len(local))
        for i in range(count):
            a, av, b, bv = banks[sid][i % len(banks[sid])]
            cue = start + (end - start) * (i + 1) / (count + 1)
            layout, priority = 'record', 2
            if sid == 5 and i == 0:
                layout, priority = 'chromosomes', 8
                cue = cmap[(sid, 2)]['start']
            if sid == 11:
                cue = cmap[(sid, [6, 10, 13][i % 3])]['start'] if (sid, [6, 10, 13][i % 3]) in cmap else cue
            if sid == 13:
                layout = 'timeline' if i == 0 else 'record'
                cue = cmap[(sid, 6)]['start'] if i == 0 else cmap[(sid, 5)]['start']
            name = f'record_{sid:02d}_{i:02d}'
            local.append({'scene': sid, 'name': name, 'type': 'graphic', 'layout': layout, 'cue': cue, 'priority': priority, 'rows': [[a, av], [b, bv]], 'image': 'images/g_' + name + '_01.png'})
        if sid in [12, 13]:
            name = 'case_report' if sid == 12 else 'pairing_evaluation'
            target = max(c['line'] for c in captions if c['scene'] == sid and c['line'] < 200) - 1 if sid == 12 else 7
            local.append({'scene': sid, 'name': name, 'type': 'graphic', 'layout': name, 'cue': cmap[(sid, target)]['start'], 'priority': 9, 'image': 'images/g_' + name + '_01.png'})
        local.sort(key=lambda s: s['cue'])
        while len(local) > math.floor((end - start) / minimum):
            choices = [i for i, x in enumerate(local) if x['type'] == 'graphic' and x['priority'] < 7]
            if not choices:
                raise RuntimeError('장면 최소 길이 확보 필요: ' + str(sid))
            local.pop(min(choices, key=lambda i: min(abs(local[i]['cue'] - x['cue']) for j, x in enumerate(local) if i != j)))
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
            shots.append(shot)
            cursor = stop
    opening = next(x for x in p['special_segments'] if x['type'] == 'opening')
    for shot in shots:
        if shot['scene'] == 1 and shot['end'] > opening['start']:
            shot['end'] = round(opening['start'] * 30) / 30
    shots = [s for s in shots if s['end'] > s['start']]
    shots.append({'scene': 0, 'name': 'opening', 'type': 'card', 'image': 'references/opening_card_01.png', 'start': round(opening['start'] * 30) / 30, 'end': round(p['scenes'][1]['start'] * 30) / 30})
    black = next(x for x in p['special_segments'] if x['type'] == 'black_transition')
    shots.append({'scene': 13, 'name': 'black_transition', 'type': 'card', 'image': 'references/black_transition_01.png', 'start': black['start'], 'end': p['body_end']})
    shots.append({'scene': 14, 'name': 'ending', 'type': 'card', 'image': 'references/ending_card_01.png', 'start': p['body_end'], 'end': p['duration_seconds']})
    shots.sort(key=lambda s: s['start'])
    for index, shot in enumerate(shots):
        shot['id'] = index
        shot['frames'] = round((shot['end'] - shot['start']) * 30)
        if shot['type'] != 'graphic':
            continue
        image = Image.new('RGB', (W, H), '#0a141c')
        d = ImageDraw.Draw(image)
        accent = '#b99be5' if shot['scene'] >= 11 else '#a9c9cb'
        d.text((240, 190), 'SCP: FIELD FILES  /  EP.05  /  SCP-6824', font=fonts[52], fill='#a9bcbf')
        d.line((240, 310, 3600, 310), fill='#32454b', width=3)
        d.text((240, 450), p['scenes'][shot['scene'] - 1]['title'], font=fonts[84], fill='white')
        if shot['layout'] == 'chromosomes':
            for pair in range(23):
                x = 400 + (pair % 12) * 265
                y = 800 + (pair // 12) * 500
                color = '#b99be5' if pair == 9 else '#91a9b5'
                length = 110 - pair * 2
                for offset in [-30, 30]:
                    d.line((x + offset - 18, y, x + offset + 18, y + length * 2), fill=color, width=17)
                    d.line((x + offset + 18, y, x + offset - 18, y + length * 2), fill=color, width=17)
                d.text((x, y + 300), str(pair + 1), font=fonts[48], fill=color, anchor='mm')
                if pair == 9:
                    d.rounded_rectangle((x - 100, y - 70, x + 100, y + 360), radius=20, outline=color, width=5)
            d.text((240, 620), '10번 염색체 · 선천성 우성 형질 / 물림에 의한 감염 아님', font=fonts[64], fill='white')
            d.text((240, 1760), '유전 형질 분석 기록 · 10번 염색체 · 모식도', font=fonts[40], fill='#a9bcbf')
        elif shot['layout'] == 'timeline':
            d.line((700, 1150, 3150, 1150), fill='#8babb3', width=10)
            for x, label, value in [(950, '사건 발생 이전', '공동 배치 승인'), (2900, '사건 발생 이후', '공동 조사 · 상호 구조')]:
                d.ellipse((x - 25, 1125, x + 25, 1175), fill=accent)
                d.text((x, 900), label, font=fonts[64], fill=accent, anchor='mm')
                d.text((x, 1390), value, font=fonts[80], fill='white', anchor='mm')
            d.text((240, 1780), '배치의 실제 목적 · 다음 단계 · 관찰자의 정체 / 미공개', font=fonts[58], fill='#afc3c7')
        elif shot['layout'] in ['case_report', 'pairing_evaluation']:
            rows = ['SCP FOUNDATION / CLASSIFIED FIELD REPORT', 'OBJECT: SCP-6824 / OBJECT CLASS: THAUMIEL', 'FIELD AGENT: FA-027 / FIELD RESEARCHER: FR-026', 'GENETIC ANOMALY: CONFIRMED', 'TRANSFORMATION: OBSERVED', 'SUBJECT TRANSFER: COMPLETED', 'FIELD INVESTIGATION: CLOSED', 'SUPPLEMENTARY RECORDS: RESTRICTED'] if shot['layout'] == 'case_report' else ['EYES ONLY — O5 CLEARANCE', 'SUBJECT A: ETHAN COLE / FA-027', 'SUBJECT B: NORA ELLIS / FR-026', 'PAIRING EVALUATION: COMPLETED', 'MUTUAL PROTECTIVE RESPONSE: CONFIRMED', 'NEXT PHASE: AUTHORIZED']
            for j, text in enumerate(rows):
                d.text((300, 730 + j * 150), text, font=fonts[58], fill=accent if 'THAUMIEL' in text or 'NEXT PHASE' in text else 'white')
        else:
            for j, (label, value) in enumerate(shot['rows']):
                y = 800 + j * 470
                d.rectangle((240, y - 40, 252, y + 300), fill=accent)
                d.text((310, y), label, font=fonts[58], fill=accent)
                rows, row = [], ''
                for word in value.split():
                    candidate = (row + ' ' + word).strip()
                    if row and fonts[80].getlength(candidate) > 2900:
                        rows.append(row)
                        row = word
                    else:
                        row = candidate
                if row:
                    rows.append(row)
                for k, text in enumerate(rows[:3]):
                    d.text((310, y + 125 + k * 100), text, font=fonts[80], fill=accent if text == 'THAUMIEL' else 'white')
        image.save(root / shot['image'])
    logo = Image.open(root / 'references/scp_logo_01.png').convert('RGBA')
    for name in ['opening', 'ending', 'black_transition']:
        image = Image.new('RGBA', (W, H), 'black')
        d = ImageDraw.Draw(image)
        if name in ['opening', 'ending']:
            mark = ImageOps.contain(logo, (280, 280), method=Image.Resampling.LANCZOS)
            image.alpha_composite(mark, (1920 - mark.width // 2, 360))
        rows = [('SCP: FIELD FILES', 820, 128), ('EPISODE 05', 1010, 64), ('SCP-6824', 1220, 110), ('늑대인간', 1420, 96), (p['english_title'], 1600, 64)] if name == 'opening' else [('SCP-6824', 820, 128), (p['english_title'], 1040, 80), ('OBJECT CLASS : THAUMIEL', 1260, 72), ('기밀 기록 종료', 1450, 64), ('SECURE. CONTAIN. PROTECT.', 1630, 64), ('확보. 격리. 보호.', 1770, 64)] if name == 'ending' else []
        for text, y, size in rows:
            if text == 'OBJECT CLASS : THAUMIEL':
                font, prefix = fonts[size], 'OBJECT CLASS : '
                x = 1920 - font.getlength(text) / 2
                d.text((x, y), prefix, font=font, fill='white', anchor='lm')
                d.text((x + font.getlength(prefix), y), 'THAUMIEL', font=font, fill='#b99be5', anchor='lm')
            else:
                d.text((1920, y), text, font=fonts[size], fill='white', anchor='mm')
        image.convert('RGB').save(root / ('references/' + name + ('_card_01.png' if name != 'black_transition' else '_01.png')))
    p['shots'] = shots
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 5화 장면과 자료 배치하는 단계 :: ', len(shots), {t: sum(s['type'] == t for s in shots) for t in ['photo', 'graphic', 'card']}, flush=True)

if stage == 'thumbnail':
    image = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (W, H), method=Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    for y in range(1150, H):
        d.line((0, y, W, y), fill=(0, 0, 0, int(210 * (y - 1150) / (H - 1150))))
    image = Image.alpha_composite(image, shade)
    mark = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (140, 140), method=Image.Resampling.LANCZOS)
    image.alpha_composite(mark, (210, 145))
    d = ImageDraw.Draw(image)
    for xy, text, size, color in [((400, 180), 'SCP: FIELD FILES  ·  EP.05', 64, 'white'), ((210, 1300), 'SCP-6824', 224, 'white'), ((210, 1615), p['subtitle'], 176, 'white'), ((220, 1935), p['tagline'], 96, '#e6c06d')]:
        d.text(xy, text, font=fonts[size], fill=color, stroke_width=6, stroke_fill='#080d10')
    d.text((220, 1200), 'OBJECT CLASS : ', font=fonts[52], fill='white', stroke_width=3, stroke_fill='black')
    d.text((220 + fonts[52].getlength('OBJECT CLASS : '), 1200), 'THAUMIEL', font=fonts[52], fill='#b99be5', stroke_width=3, stroke_fill='black')
    image.convert('RGB').save(root / p['deliverables']['thumbnail'], optimize=True)
    print('FIELD FILES 5화 썸네일 저장하는 단계 :: ', root / p['deliverables']['thumbnail'], flush=True)
