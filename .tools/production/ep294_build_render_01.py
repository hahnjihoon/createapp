from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep231_render_02.py').read_text(encoding='utf-8')
source = source.replace('scp_document/scp_231', 'scp_document/scp_294').replace('EP15', 'EP16')
source = source.replace("mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 18)", "mono = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 18)\nmono_large = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 27)\ninput_font = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 21)\nui_font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 19)")
source = source.replace("    clip = root / shot['clip']", "    if shot.get('comparison_image') and not (root / shot['comparison_image']).exists():\n        missing.append(Path(shot['comparison_image']).name)\n        continue\n    clip = root / shot['clip']")
source = source.replace("    print('EP16", "    earlier = ImageOps.fit(Image.open(root / shot['comparison_image']).convert('RGB'), (160, 214), method=Image.Resampling.LANCZOS, centering=(.46, .46)) if shot.get('comparison_image') else None\n    print('EP16", 1)
start = source.index("        if shot['graphic'] == 'files':")
end = source.index('        process.stdin.write(frame.tobytes())', start)
graphics = r'''        if shot['motion'] == 'snow':
            for px, py, z in zip(particle_x[:100], particle_y[:100], depth[:100]):
                x = 55 + (px + t * z * 18) % 330
                y = 205 + (py + t * z * 20) % 190
                draw.line((x, y, x + z * 2, y + z * 3), fill=(217, 231, 241, round(8 + z * 18)), width=1)
        if shot['graphic'] in ['input_coffee', 'input_venom', 'request', 'liquid_cycle']:
            draw.rounded_rectangle((83, 424, 570, 568), radius=5, fill=(8, 17, 22, 212), outline=(169, 183, 182, 180), width=1)
            draw.text((103, 445), 'INPUT', font=mono, fill=(186, 194, 185, 255), anchor='lm')
            if shot['graphic'] == 'input_coffee':
                text = 'COFFEE'[:max(1, min(6, int(t * 7) + 1))]
                draw.text((326, 503), text, font=mono_large, fill=(238, 219, 178, 255), anchor='mm')
            elif shot['graphic'] == 'input_venom':
                text = 'SPIDER VENOM'[:max(1, min(12, int(t * 12) + 1))]
                draw.text((326, 503), text, font=mono_large, fill=(222, 197, 153, 255), anchor='mm')
            elif shot['graphic'] == 'liquid_cycle':
                choices = ['WATER', 'MILK', 'TEA', 'BLOOD', 'MERCURY']
                choice = choices[min(4, int(fraction * 5))]
                draw.text((326, 503), choice, font=mono_large, fill=(226, 225, 208, 255), anchor='mm')
            else:
                lines = ['THE LAST DRINK CONSUMED', 'IN SITE-██ TONIGHT']
                typed = max(1, int(t * 17))
                for row, text in enumerate(lines):
                    visible = text[:max(0, min(len(text), typed))]
                    draw.text((103, 491 + row * 36), visible, font=input_font, fill=(237, 222, 183, 255), anchor='lm')
                    typed -= len(text) + 1
        if shot['graphic'] == 'safety':
            draw.rounded_rectangle((91, 329, 560, 594), radius=5, fill=(12, 21, 25, 216), outline=(167, 182, 184, 180), width=1)
            draw.rectangle((91, 329, 560, 371), fill=(113, 43, 39, 225))
            draw.text((326, 350), 'RESTRICTED INPUTS', font=input_font, fill=(242, 230, 222, 255), anchor='mm')
            for row, text in enumerate(['UNAPPROVED TESTS', 'AMBIGUOUS REQUESTS', 'HAZARDOUS LIQUIDS']):
                draw.text((118, 406 + row * 42), text, font=mono, fill=(216, 224, 225, 255), anchor='lm')
            draw.text((326, 558), 'LEVEL 2+  /  GUARDED ACCESS', font=mono, fill=(227, 213, 180, 255), anchor='mm')
        if shot['graphic'] == 'alerts':
            draw.rounded_rectangle((310, 350, 565, 542), radius=4, fill=(18, 16, 19, 220), outline=(173, 81, 70, 200), width=1)
            draw.text((438, 375), 'FACILITY ALERT', font=mono, fill=(237, 183, 160, 255), anchor='mm')
            for row, text in enumerate(['SECTION LOCKDOWN', 'WATER LINE OFFLINE', 'CAFETERIA SEALED']):
                draw.text((326, 418 + row * 45), text, font=mono, fill=(233, 207, 189, 255), anchor='lm')
        if earlier is not None and t >= shot.get('comparison_reveal_offset', 0):
            frame.paste(earlier, (85, 448))
            draw = ImageDraw.Draw(frame, 'RGBA')
            draw.rectangle((84, 447, 246, 663), outline=(179, 189, 183, 230), width=1)
            draw.rectangle((85, 418, 245, 447), fill=(8, 17, 22, 225))
            draw.text((165, 433), '처음 배출된 한 잔', font=ui_font, fill=(236, 226, 197, 255), anchor='mm')
'''
source = source[:start] + graphics + source[end:]
start = source.index('title_end = min(')
end = source.index('for start, end, style, text in events:', start)
events = r'''reveal = next(c['start'] for c in captions if c['scene'] == 1 and c['line'] == 3)
events.extend([
    (reveal, reveal + 3.0, 'Title', '{\\pos(490,535)\\fad(100,180)\\fs23}SCP FOUNDATION · CLASSIFIED DOCUMENTARY\\N{\\fs44}EP.16 — SCP-294\\N{\\fs35}커피 자판기'),
    (.15, 2.8, 'Credit', '{\\an7\\pos(125,330)}극사실주의 기밀 사건 브리핑'),
])
end_start = duration - 2.4
for scene in p['scenes'][1:]:
    events.append((scene['start'] + .1, scene['start'] + 2.5, 'Header', '{\\fad(100,180)}' + str(scene['id']).zfill(2) + ' | ' + scene['title']))
for shot in p['shots']:
    start, end = shot['start'] + .12, min(shot['end'] - .1, end_start)
    events.append((start, end, 'Credit', '{\\an7\\pos(125,388)}' + shot['reconstruction_label']))
    if shot['graphic'] not in ['input_coffee', 'input_venom', 'request', 'liquid_cycle', 'alerts']:
        events.append((start, end, 'Fact', '{\\pos(490,1010)\\fad(100,120)}' + shot['label']))
events.extend([
    (end_start, duration, 'Title', '{\\pos(490,637)\\fs58\\fad(120,0)}SCP-294'),
    (end_start, duration, 'Fact', '{\\pos(490,714)\\fs28}OBJECT CLASS: EUCLID'),
    (end_start, duration, 'Title', '{\\pos(490,826)\\fs28}당신이 입력하는 것은 질문이다.\\N하지만 그 기계는 이미 답을\\N알고 있을지도 모른다.'),
    (end_start, duration, 'Fact', '{\\pos(490,982)\\fs25}SECURE. CONTAIN. PROTECT.\\N확보. 격리. 보호.'),
    (end_start, duration, 'Credit', '{\\pos(490,1080)\\fs18}SCP-294 · Arcibi / SCP Wiki · CC BY-SA 3.0'),
])
'''
source = source[:start] + events + source[end:]
source = source.replace("final_candidate_02.mp4", "final_candidate_01.mp4").replace('captions_02.ass', 'captions_01.ass').replace('concat_02.txt', 'concat_01.txt').replace('sequence_02.mp4', 'sequence_01.mp4').replace('encode_pass_02', 'encode_pass_01').replace('encoding_02.json', 'encoding_01.json')
(base / '.tools/production/ep294_render_01.py').write_text(source, encoding='utf-8')
print('EP16 자판기 입력·컵 비교 편집 준비하는 단계 :: ', base / '.tools/production/ep294_render_01.py', flush=True)
