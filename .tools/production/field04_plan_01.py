import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6717'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
W, H = 3840, 2160
fonts = {size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size) for size in [40, 48, 52, 58, 64, 72, 80, 84, 96, 110, 128, 176, 224]}

if stage == 'plan':
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    photos = json.loads((root / p.get('final_photo_plan', 'prompts/photo_plan_01.json')).read_text(encoding='utf-8'))['photos']
    cmap = {(c['scene'], c['line']): c for c in captions}
    banks = {
        1: [('지역', '미국 애리조나 / 모하비 카운티', '외형', '1950년대 교외 마을')],
        2: [('최초 발견', '1997.10.13', '현재 조사', '2026 / FA-027'), ('OBSERVATION POST', '249-C', 'BEHAVIORAL DEVIATION', 'DETECTED')],
        3: [('최초 탐사', '1997.11.26 / MTF EPSILON-6', '탐사 인원', '4명'), ('식생과 비둘기', '플라스틱 모형', '가로 시설물', '스티로폼 / 비기능성'), ('주택 내부', '가구 없음', '동일 외형', '남성끼리 / 여성끼리 일치')],
        4: [('노동', '결과물 확인되지 않음', '화폐', '초록색 종이 / DOLLAR'), ('식품', '캔 속 회색 물질', '생활 형태', '기능보다 행동의 재현'), ('낮 시간', '출근 / 버튼 입력 / 식사', '밤 시간', '빈 집 바닥에서 정지')],
        5: [('중앙 건물', '높이 약 15m / 창문까지 회색', '주민 반응', '집단적인 접근과 적대 행동'), ('관측 표정', '정상적인 인간 외형 유지', '행동', '다수 개체가 같은 조건에 반응'), ('개체 분류', 'SCP-6717-1', '내부 구조', '정상적인 인간 장기 없음'), ('탐사 결과', '긴급 철수', '중앙 건물의 역할', '추가 조사 필요')],
        6: [('두 번째 탐사', '1998 / MTF NU-9', '잠입 기간', '나흘'), ('위장 조건', '외모 / 복장 / 일과', '요원 기록', '피로 / 혼란 / 방향 감각 저하'), ('주민들의 공통 반응', '회색 건물에 대한 위협', '건물의 목적', '미확인')],
        7: [('SCP-6717-2', '거대한 검은 난형 물체', '크기', '높이 약 12m / 폭 약 8m'), ('ESTIMATED MASS', '600 METRIC TONS', 'ORIGIN', 'UNKNOWN'), ('관측 내용', '내부 인간형 형체 / 성장', '표현 방식', '열화상·방사선 영상의 실루엣'), ('전력 공급', '내부 온도 유지', '마을과 주민의 목적', '보호·은폐 가설 / 미확정')],
        8: [('전체 주택', '약 500개', '기존 빈 주택', '약 200개'), ('기존 주민', '동일한 얼굴 / 1950년대 복장', '새 주민', '서로 다른 얼굴 / 현대 복장'), ('추가 조사', '연구 책임자 승인', '현장 인력', '에단 콜 + 지원 요원 2명')],
        9: [('새 생활용품', '소파 / TV / 식탁 / 휴대전화', '검사 결과', '정상 기능이 없는 모형'), ('과거의 모방', '1950년대 일상', '현재의 모방', '휴대전화 / 현대인의 동작'), ('외부인의 접근', '통제 중', '학습 경로', '미확인')],
        10: [('통상 일요일 일정', '교회에서 두 시간', '이번 관측', '종료 시간이 지나도 정지'), ('주민들의 시선', '중앙 회색 건물', '동시 계측', '내부 수치 불안정'), ('ROUTINE DEVIATION', 'CONFIRMED', 'FIELD PERSONNEL', 'ALERT')],
        11: [('알의 외관', '손상 없음 / 닫힌 상태', '내부 관측', '손 움직임 / 머리 위치 변화'), ('부화 여부', '판단 불가', '주민 반응', '동시에 중앙 건물로 이동'), ('시간 계측', '동기화 불일치', '현장 판단', '긴급 철수')],
        12: [('긴급 철수', '에단 + 지원 요원 2명', '인원 상태', '전원 생존'), ('주민 이동', '서로 다른 위치에서 동일 행동', '정지 위치', '마을 경계선'), ('현장 진입', '추가 진입 중단', '격리', '유지')],
        13: [('기록 순서', '마을의 동작이 먼저', '후속 관측', '외부 도시에서 같은 동작'), ('EXTERNAL MANIFESTATION', 'UNCONFIRMED', '시민들의 정체', '미공개 / 판단 불가'), ('CONTAINMENT STATUS', 'ACTIVE', 'FIELD INVESTIGATION', 'CLOSED')]
    }
    shots = []
    for scene in p['scenes']:
        sid = scene['id']
        start = 0 if sid == 1 else scene['start']
        end = scene['end'] + .12 if sid != 13 else next(x['start'] for x in p['special_segments'] if x['type'] == 'final_city')
        local = []
        for photo in [x for x in photos if x['scene'] == sid and x['name'] != 'city_final_watch']:
            item = dict(photo)
            anchor = photo['line']
            c = cmap.get((sid, int(anchor)), next(c for c in reversed(captions) if c['scene'] == sid))
            item.update({'cue': c['start'] + (anchor - int(anchor)) * (c['end'] - c['start']), 'priority': 5})
            local.append(item)
        minimum, maximum = (2, 4) if sid in [5, 12] else (4, 7)
        extras = [c for c in captions if c['scene'] == sid and c['line'] >= 200]
        count = max(len(banks[sid]), math.ceil((end - start) / maximum) - len(local))
        for i in range(count):
            a, av, b, bv = banks[sid][i % len(banks[sid])]
            cue = extras[i]['start'] if i < len(extras) else start + (end - start) * (i + 1) / (count + 1)
            if i >= len(banks[sid]):
                c = min([c for c in captions if c['scene'] == sid], key=lambda c: abs(c['start'] - cue))
                a, av, b, bv = '현장 기록', scene['title'], '관측 내용', c['text']
            layout = 'record'
            if sid in [7, 11] and i == 2:
                layout = 'thermal'
                c = cmap[(sid, 4)]
                cue = c['start'] + .3
            if sid == 13 and i == 0:
                layout = 'timeline'
            name = f'record_{sid:02d}_{i:02d}'
            local.append({'scene': sid, 'name': name, 'type': 'graphic', 'layout': layout, 'cue': cue, 'priority': 7 if layout == 'thermal' else 2, 'rows': [[a, av], [b, bv]], 'image': 'images/g_' + name + '_01.png'})
        local.sort(key=lambda s: s['cue'])
        while len(local) > math.floor((end - start) / minimum):
            choices = [i for i, x in enumerate(local) if x['type'] == 'graphic' and x['priority'] < 7]
            if not choices:
                break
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
    city = next(x for x in p['special_segments'] if x['type'] == 'final_city')
    city_shot = dict(next(x for x in photos if x['name'] == 'city_final_watch'))
    city_shot.update({'start': city['start'], 'end': city['end']})
    shots.append(city_shot)
    report = next(x for x in p['special_segments'] if x['type'] == 'final_report')
    shots.append({'scene': 13, 'name': 'black_transition', 'type': 'card', 'image': 'references/black_transition_01.png', 'start': city['end'], 'end': report['start']})
    shots.append({'scene': 13, 'name': 'final_report', 'type': 'card', 'image': 'references/final_report_card_01.png', 'start': report['start'], 'end': p['body_end']})
    shots.append({'scene': 14, 'name': 'ending', 'type': 'card', 'image': 'references/ending_card_01.png', 'start': p['body_end'], 'end': p['duration_seconds']})
    shots.sort(key=lambda s: s['start'])
    for index, shot in enumerate(shots):
        shot['id'] = index
        shot['frames'] = round((shot['end'] - shot['start']) * 30)
        if shot['type'] != 'graphic':
            continue
        image = Image.new('RGB', (W, H), '#0a141c')
        d = ImageDraw.Draw(image)
        accent = '#aac7b9' if shot['scene'] < 5 else '#d6bd81'
        d.text((240, 190), 'SCP: FIELD FILES  /  EP.04  /  SCP-6717', font=fonts[52], fill='#a9bcbf')
        d.line((240, 310, 3600, 310), fill='#32454b', width=3)
        d.text((240, 450), p['scenes'][shot['scene'] - 1]['title'], font=fonts[84], fill='white')
        if shot['layout'] == 'thermal':
            heat = Image.new('L', (1260, 1070), 0)
            hd = ImageDraw.Draw(heat)
            shift = 0 if shot['scene'] == 7 else 55
            hd.ellipse((400 + shift, 225, 650 + shift, 475), fill=220)
            hd.line([(520 + shift, 445), (700, 590), (720, 770), (490, 840), (350, 690)], fill=205, width=155, joint='curve')
            hd.line([(660, 555), (430, 590), (390 + shift, 475)], fill=238, width=85, joint='curve')
            heat = heat.filter(ImageFilter.GaussianBlur(32))
            rng = np.random.default_rng(671700 + shot['scene'])
            values = np.asarray(heat).astype(np.float32) / 255
            yy, xx = np.mgrid[0:1070, 0:1260]
            oval = ((xx - 630) / 620) ** 2 + ((yy - 535) / 520) ** 2 < 1
            values = np.clip(values + oval * .045 + rng.normal(0, .007, values.shape), 0, 1)
            palette = np.array([[4, 10, 19], [13, 34, 66], [71, 32, 100], [169, 44, 72], [232, 109, 42], [255, 216, 126]], dtype=np.float32)
            level = values * (len(palette) - 1)
            low = np.floor(level).astype(int)
            high = np.minimum(low + 1, len(palette) - 1)
            rgb = palette[low] * (1 - (level - low)[..., None]) + palette[high] * (level - low)[..., None]
            thermal = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
            image.paste(thermal, (1290, 670))
            d.rectangle((1290, 670, 2550, 1740), outline='#4e6c77', width=3)
            for x, y in [(1310, 690), (2490, 690), (1310, 1680), (2490, 1680)]:
                d.line((x, y, x + 40, y), fill='#89a6ad', width=3)
                d.line((x, y, x, y + 40), fill='#89a6ad', width=3)
            d.text((290, 850), 'INTERNAL SCAN', font=fonts[64], fill=accent)
            d.text((290, 1040), '인간형 형체', font=fonts[72], fill='white')
            d.text((290, 1190), '자세와 위치 비교', font=fonts[58], fill='#b7c8cc')
            d.text((2760, 940), 'SCP-6717-2', font=fonts[72], fill='white')
            d.text((2760, 1130), '정체 미확인', font=fonts[64], fill=accent)
            d.text((240, 1780), '관측 영상의 개략적 재현 · 실제 내부 모습과 신원은 확인되지 않음', font=fonts[48], fill='#b5c3c9')
        elif shot['layout'] == 'timeline':
            d.line((680, 1130, 3190, 1130), fill='#8babb3', width=10)
            for x, label, value in [(900, '먼저 기록된 행동', 'SCP-6717 내부'), (2960, '이후 같은 동작', '외부 도시')]:
                d.ellipse((x - 25, 1105, x + 25, 1155), fill='#e0bf78')
                d.text((x, 900), label, font=fonts[64], fill=accent, anchor='mm')
                d.text((x, 1360), value, font=fonts[80], fill='white', anchor='mm')
            d.text((240, 1730), '원본과 모방의 방향 · 미확정 / 외부 시민들의 정체 · 미확인', font=fonts[58], fill='#afc3c7')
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
                for k, line in enumerate(rows[:3]):
                    d.text((310, y + 125 + k * 100), line, font=fonts[80], fill='white')
        image.save(root / shot['image'])
    logo = Image.open(root / 'references/scp_logo_01.png').convert('RGBA')
    for name in ['opening', 'ending', 'final_report', 'black_transition']:
        image = Image.new('RGBA', (W, H), 'black')
        d = ImageDraw.Draw(image)
        if name in ['opening', 'ending']:
            mark = ImageOps.contain(logo, (280, 280), method=Image.Resampling.LANCZOS)
            image.alpha_composite(mark, (1920 - mark.width // 2, 360))
        rows = [('SCP: FIELD FILES', 820, 128), ('EPISODE 04', 1010, 64), ('SCP-6717', 1220, 110), ('인간을 흉내 내는 마을', 1420, 96), (p['english_title'], 1600, 64)] if name == 'opening' else [('SCP-6717', 820, 128), (p['english_title'], 1040, 80), ('OBJECT CLASS : EUCLID', 1260, 72), ('기밀 기록 종료', 1450, 64), ('SECURE. CONTAIN. PROTECT.', 1630, 64), ('확보. 격리. 보호.', 1770, 64)] if name == 'ending' else [('SCP FOUNDATION', 380, 96), ('CLASSIFIED FIELD REPORT', 560, 64), ('OBJECT: SCP-6717  /  OBJECT CLASS: EUCLID', 810, 58), ('FIELD AGENT: ETHAN COLE  /  AGENT ID: FA-027', 1010, 58), ('CONTAINMENT STATUS: ACTIVE', 1200, 64), ('SCP-6717-2 STATUS: UNDER OBSERVATION', 1380, 58), ('EXTERNAL MANIFESTATION: UNCONFIRMED', 1560, 58), ('FIELD INVESTIGATION: CLOSED', 1770, 64)] if name == 'final_report' else []
        for text, y, size in rows:
            if text == 'OBJECT CLASS : EUCLID':
                font, prefix = fonts[size], 'OBJECT CLASS : '
                x = 1920 - font.getlength(text) / 2
                d.text((x, y), prefix, font=font, fill='white', anchor='lm')
                d.text((x + font.getlength(prefix), y), 'EUCLID', font=font, fill='#dfc078', anchor='lm')
            else:
                d.text((1920, y), text, font=fonts[size], fill='#dfc078' if 'UNCONFIRMED' in text else 'white', anchor='mm')
        image.convert('RGB').save(root / ('references/' + name + ('_card_01.png' if name != 'black_transition' else '_01.png')))
    p['shots'] = shots
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 4화 장면과 관측 자료 배치하는 단계 :: ', len(shots), {t: sum(s['type'] == t for s in shots) for t in ['photo', 'graphic', 'card']}, flush=True)

if stage == 'thumbnail':
    image = ImageOps.fit(Image.open(root / 'references/thumbnail_background_01.png').convert('RGBA'), (W, H), method=Image.Resampling.LANCZOS)
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    for y in range(1150, H):
        d.line((0, y, W, y), fill=(0, 0, 0, int(200 * (y - 1150) / (H - 1150))))
    image = Image.alpha_composite(image, shade)
    mark = ImageOps.contain(Image.open(root / 'references/scp_logo_01.png').convert('RGBA'), (140, 140), method=Image.Resampling.LANCZOS)
    image.alpha_composite(mark, (210, 145))
    d = ImageDraw.Draw(image)
    for xy, text, size, color in [((400, 180), 'SCP: FIELD FILES  ·  EP.04', 64, 'white'), ((210, 1300), 'SCP-6717', 224, 'white'), ((210, 1615), p['subtitle'], 176, 'white'), ((220, 1935), p['tagline'], 96, '#e6c06d')]:
        d.text(xy, text, font=fonts[size], fill=color, stroke_width=6, stroke_fill='#080d10')
    d.text((220, 1200), 'OBJECT CLASS : ', font=fonts[52], fill='white', stroke_width=3, stroke_fill='black')
    d.text((220 + fonts[52].getlength('OBJECT CLASS : '), 1200), 'EUCLID', font=fonts[52], fill='#e6c06d', stroke_width=3, stroke_fill='black')
    image.convert('RGB').save(root / p['deliverables']['thumbnail'], optimize=True)
    print('FIELD FILES 4화 썸네일 저장하는 단계 :: ', root / p['deliverables']['thumbnail'], flush=True)
