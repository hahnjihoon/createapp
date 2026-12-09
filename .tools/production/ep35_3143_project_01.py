import hashlib
import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_3143_ep35'
for folder in ('images', 'audio', 'clips', 'exports', 'references', 'prompts', '.production'):
    (root / folder).mkdir(parents=True, exist_ok=True)
source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
aliases = {'SCP-3143': '에스씨피 삼일사삼', 'SCP-3043': '에스씨피 삼공사삼',
           '2005년 12월 14일': '이천오 년 십이월 십사일', '제95기지': '제구십오 기지'}
sections = re.split(r'^## SCENE (\d{2})\. ', source, flags=re.M)[1:]
scenes = []
punctuation = {
    '자신의 이름조차 잊어버린 그녀에게 남아 있던 기억은, 문서를 수정하던 중 들려온 타자기 소리뿐이었습니다.':
        '자신의 이름조차 잊어버린 그녀에게 남아 있던 기억은 문서를 수정하던 중 들려온 타자기 소리뿐이었습니다.',
    '이동하던 중, 루이스는 중요한 사실을 기억해 냈습니다.':
        '이동하던 중 루이스는 중요한 사실을 기억해 냈습니다.',
    '머피 로는 진실을 확인하기 위해 기지 책임자 어거스트를 찾아갔습니다.':
        '머피 로는 진실을 확인하기 위해, 기지 책임자 어거스트를 찾아갔습니다.',
    '경비원들의 공격을 뚫고 빠져나온 머피 로는, 루이스마저 사라졌다는 사실을 확인했습니다.':
        '경비원들의 공격을 뚫고 빠져나온 머피 로는 루이스마저 사라졌다는 사실을 확인했습니다.',
    '루이스가 그 능력을 발견하자 그녀의 존재를 지우려 했고, 어거스트까지 조종해 머피 로를 제거하려 했습니다.':
        '루이스가 그 능력을 발견하자, 그녀의 존재를 지우려 했고, 어거스트까지 조종해 머피 로를 제거하려 했습니다.',
    '궁지에 몰린 SCP-3043은 자신의 기록과 모든 사람의 기억을 지우겠다며 협상을 시도했습니다.':
        '궁지에 몰린 SCP-3043은 자신의 기록과 모든 사람의 기억을 지우겠다며, 협상을 시도했습니다.',
    '그가 재단을 구한 것인지, 자신이 재단을 구했다는 이야기를 만든 것인지는 끝내 밝혀지지 않았습니다.':
        '그가 재단을 구한 것인지, 자신이 재단을 구했다는 이야기를 만든 것인지는, 끝내 밝혀지지 않았습니다.',
}
for number, section in zip(sections[::2], sections[1::2]):
    speech = section.split('**나레이션:**', 1)[1].split('---', 1)[0].strip()
    sentences = []
    for sentence in (line.strip() for line in speech.splitlines() if line.strip()):
        sentence = punctuation.get(sentence, sentence)
        spoken = sentence
        for before, after in aliases.items():
            spoken = spoken.replace(before, after)
        sentences.append({'text': sentence, 'spoken': spoken})
    scenes.append({'id': int(number), 'title': section.splitlines()[0], 'sentences': sentences,
                   'start': 0, 'end': 0})
assert len(scenes) == 7
murphy = ('Murphy Law is ONE consistent 44-year-old handsome rugged white American man, strong square jaw, '
          'short dark hair, light stubble, grey eyes, black fedora, white shirt, black tie, black long coat '
          'and brown leather shoulder pistol holster. Cold bold private detective, closed mouth. ')
lewis = ('Dr Michelle Lewis is ONE consistent 42-year-old Black woman with dark brown skin, intelligent strong '
         'face, shoulder-length natural black hair neatly pinned back, dark modest blouse under grey tailored '
         'jacket, small Foundation identity badge, deeply confused by altered memory, closed mouth. ')
august = ('August is ONE short adult man with deep brown skin, completely shaved head, small silver eyebrow '
          'and ear piercings, expensive black suit and white shirt. Menacing crime boss bearing. ')
typewriter = ('SCP-3043 is ONE authentic black 1937 Olympia Elite portable manual typewriter, compact rectangular '
              'black enamel body, round glass keys, exposed mechanical typebars, horizontal platen and cream '
              'paper, no monitor, no electricity, no impossible extra keyboards. ')
common = ('Use case: photorealistic-natural. Create ONE new cinematic production photograph, full-bleed '
          '1080x1920 portrait 9:16, not a collage or panels. Hyperreal serious noir crime investigation and '
          'surreal horror. Important faces, hands, full bodies when shown, and essential props must fit inside '
          'x100..880 and y300..1130 of the 1080x1920 frame; lower 40% is environmental foreground reserved for '
          'subtitles/UI, upper 15% is architecture. Compose a wide environmental shot with small human figures '
          'when standing or walking: head near y360, both shoes above y1100. Natural connected anatomy, two '
          'arms and two legs per person, realistic hands, correct seating and occlusion. No cropped feet on '
          'walking figures, no extra fingers, no fused bodies, no dialogue, no graphic wounds, no watermark, '
          'no captions or readable text unless explicitly requested. ')
definitions = [
    (1, 'city_rewrite', murphy + 'Rainstorm in a lively contemporary American downtown at night. Murphy walks '
     'toward the camera among a few pedestrians, full body and shoes visible in the upper middle. A subtle '
     'boundary follows him: foreground modern parked cars and glass facades retain muted realistic color, '
     'street immediately behind him has become 1930s sedans and stone buildings in strict monochrome. This '
     'is one physically coherent continuous street, no split screen, no magical beam. Wet reflections and headlights.', []),
    (1, 'assigned_roles', 'Same rainy street, two adults: a modern policeman at the color edge and a civilian '
     'further inside the monochrome area, now costumed as a 1930s detective and dark suited gangster. Show '
     'coherent natural adult figures in period roles, both shoes visible above y1100, pedestrians calmly '
     'follow new roles. One connected street, damp clothing, period cars behind, no duplicated limbs.', [1]),
    (1, 'alley', murphy + 'Low camera long shot in a narrow rain-soaked 1930s alley, Murphy confidently walks '
     'forward with both legs and shoes fully visible, small in the frame. Strong distant backlight, cigarette '
     'smoke beside his face, wet cobblestones and deep shadows. Strict classic black and white noir.', [1]),
    (2, 'site95', 'Year 2005 Site-95 records office at night, authentic early LCD monitor and beige PC. '
     'One seated employee freezes with both hands resting naturally on desk. On the monitor a plain '
     'classified document is being overwritten. Faint modern cold color on near furniture, far side of '
     'office becomes classic monochrome film. No futuristic holograms. Document text is small and illegible.', []),
    (2, 'lewis_arrives', lewis + murphy + 'Wide long shot inside a 1930s detective office during a rainstorm. '
     'Lewis opens the door and steps inside, baffled; Murphy is standing beside his desk to the side. '
     'Both complete figures including shoes are visible and small, upper-middle, no body below y1100. '
     'Rainy window, venetian blinds, smoky practical desk light, strict monochrome.', [1]),
    (2, 'identity_badge', lewis + murphy + 'Medium two-shot in same detective office. Murphy looks down at '
     'the badge clipped to Lewis jacket WITHOUT touching her chest; Lewis holds its lower edge with one '
     'natural hand and stares at it in shock. Badge portrait and short name M. LEWIS, no other readable '
     'text. Faces centered around y550, badge around y900. Monochrome noir, coherent hands.', [1,5]),
    (3, 'car_escape', murphy + lewis + 'Black 1930s sedan speeds through rain at night. View through '
     'front windscreen: Murphy at LEFT-HAND DRIVE steering wheel, Lewis in passenger seat, faces clearly '
     'separate, two natural hands at the wheel, rain beads, city headlights behind. Cabin and two faces '
     'occupy upper safe middle. Strict monochrome. No extra driver or duplicate car.', [1,5]),
    (3, 'keter_file', 'Close cinematic photograph of a real cream paper classified file on a dark desk. '
     'Only readable text is SCP-3043, SAFE crossed out once, and KETER stamped below. A mechanical '
     'typebar shadow falls across paper, surrounding smaller rows erased and faded. Dramatic black and '
     'white memory image, paper fills upper safe region, no people, no floating digital UI.', []),
    (3, 'mansion_gate', murphy + 'Rainy night at a luxurious 1930s mansion with tall iron gate, two distant '
     'armed adult guards wearing dark suits stand by gate. Murphy has exited his black sedan and approaches. '
     'Full-body long shot with all figures small and shoes visible in upper-middle; wet driveway foreground. '
     'Strict black and white. Cinematic crime investigation.', [1]),
    (4, 'august_office', august + murphy + 'Wide luxurious mansion office, expensive wood furniture and '
     'large rainy window. August stands behind his desk, Murphy stands facing him, two adult suited '
     'bodyguards wait by the wall. Four separate coherent figures, full bodies and shoes where not '
     'naturally occluded by desk. No floating torsos, physically correct desk legs and floor. Monochrome.', [1]),
    (4, 'guards_attack', murphy + august + 'Same mansion office, a restrained realistic action photograph: '
     'one suited guard lunges toward Murphy, who deflects the forearm; second guard steps around overturned '
     'chair. August remains behind desk. Distinct coherent bodies, natural elbows and hands, no fused '
     'limbs, no gore. Fallen glass on floor, no airborne bodies. Wide shot, strict monochrome.', [1,10]),
    (4, 'desk_gunfire', murphy + august + 'Same mansion office moments after a gunshot, two guards lie '
     'unconscious on floor without visible wounds, their bodies coherent and separate. Small fresh '
     'splintered impacts on wooden desk. Murphy holds a realistic period pistol lowered at his side '
     'and confronts August across the desk. August recoils. No graphic injury. Wide monochrome noir.', [1,10]),
    (4, 'empty_passenger', murphy + 'Outside rainy mansion, open passenger door of same black 1930s '
     'sedan reveals EMPTY front passenger seat. Murphy stands outside staring into empty seat. Naturally '
     'connected car door, bench seat, dashboard and steering wheel; no person reflected inside. His full '
     'figure and shoes visible above y1100, wet driveway foreground, strict monochrome.', [1,7]),
    (5, 'lewis_workspace', murphy + 'Murphy enters Lewis former records workspace, now a dark 1930s '
     'office. Scattered cream documents lift in a draft. One high-backed office chair at center with '
     'back facing camera conceals its seat. Murphy full body and shoes visible upper-middle; plausible '
     'wood floor and desk. Strict monochrome noir, no readable document text.', [1]),
    (5, 'typewriter_reveal', typewriter + 'Close environmental reveal: high-backed dark office chair '
     'has been turned toward camera and the seat supports the whole typewriter, keys face viewer. '
     'Two typebars are raised naturally as if self-typing, cream paper in platen. No human hands. '
     'Chair legs and seat are physically connected, no floating typewriter. Strict monochrome noir; '
     'machine centered around y750 and entirely above y1100.', []),
    (5, 'controlled_lewis', lewis + murphy + 'In shadowy records office Lewis stands with one period '
     'pistol held in a proper two-handed grip, arms extended toward Murphy whose shoulder is only '
     'at frame edge. Her fingers and hands anatomically correct, fearful confused eyes. Her full body '
     'and shoes visible, small in upper-middle, steady camera. Strict monochrome, no shot fired.', [1,5]),
    (6, 'typing_frenzy', typewriter + 'Extreme detailed close photograph of same machine now on dark '
     'wooden desk in same office. Several mechanical typebars clash just above keys, one long cream '
     'sheet curls upward from platen, scattered documents surround it with disordered small type. '
     'No readable dialogue or large text. Machine intact. Strict black and white, machine completely '
     'visible within upper safe area, no human hands.', [15]),
    (6, 'lewis_released', lewis + 'Wide full-body photograph in same records office. Lewis is crouched '
     'naturally by desk, both hands pressing her temples, two bent legs and both shoes correctly '
     'connected and visible. Period pistol lies separate on floor beside her. Intact black typewriter '
     'on nearby desk keeps typing. No injury, pain and confusion. Strict monochrome, all key subjects '
     'above y1100.', [5,15]),
    (6, 'typewriter_shot', murphy + typewriter + 'Wide three-quarter view across office desk. Murphy '
     'stands at left with one period pistol aimed at typewriter at right. Typewriter is freshly '
     'damaged by TWO bullet impacts on black front housing, bent typebars, broken keys, small metal '
     'fragments and a faint puff of smoke, NO explosive fireball, no human injury. Coherent arms and '
     'hands, realistic gun, head-to-shoes Murphy within upper-middle. Strict monochrome.', [1,15]),
    (7, 'color_restored', 'Same Site-95 records office in 2005 restored to realistic muted modern COLOR. '
     'Two adult staff in ordinary work clothing regain awareness and look around, natural separate '
     'bodies and hands, full feet visible when standing. Authentic LCD computers, steel desks and '
     'fluorescent lamps. Calm eerie aftermath, no detective in this image.', [4]),
    (7, 'the_end', typewriter + 'Forensic close view of damaged typewriter with exactly TWO bullet '
     'impact dents on its front, bent typebars and still keys. One cream sheet in platen carries '
     'only the exact legible phrase THE END in black monospaced letters. Real modern muted COLOR '
     'has returned, steel evidence table and soft cold light. Machine and words above y1100.', [15,19]),
    (7, 'harbor', murphy + 'Wide long shot of a foggy harbor at night. Murphy walks away toward '
     'darkness, complete small figure with both shoes above y1100. In the distant background a '
     'small group of Foundation senior officials and agents observe him from beside modern parked '
     'cars. Harbor background has restrained cold modern COLOR but Murphy and a local patch of '
     'fog remain monochrome. Wet wooden pier and mooring ropes, one continuous scene.', [1]),
]
shots = []
for index, (scene, name, prompt, refs) in enumerate(definitions, 1):
    shots.append({'id': index, 'scene': scene, 'name': name, 'image': f'images/shot_{index:02d}_{name}_01.png',
                  'clip': f'clips/shot_{index:02d}_{name}_01.mp4', 'prompt': common + prompt,
                  'reference_shots': refs, 'frames': 0})
thumbnail = (common + murphy + lewis + typewriter + 'Create a hyperreal vertical noir movie POSTER '
             'BACKGROUND with NO typography. Murphy stands centrally holding a period pistol lowered, '
             'typewriter in foreground ejects papers and individual type characters which subtly '
             'bend the architecture of rainy 1930s city behind. Lewis is visible behind him looking '
             'terrified. Strong black and white contrast with restrained deep RED rim light only. '
             'Murphy face around x480 y600, typewriter around x490 y900; do not fill areas y300..470 '
             'or y1000..1220 with faces, those areas are reserved for exact Korean title added later. '
             'This is one continuous cinematic scene, no panels, no captions, no lettering.')
project = {'episode': '35', 'special_edition': False, 'regular_episode_number': 35,
           'scp_number': '3143', 'title': 'EP.35 SCP 기밀 다큐멘터리 | SCP-3143 머피 로 Murphy Law',
           'subtitle': '현실을 다시 쓰는 두 개체의 전쟁',
           'source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
           'width': 1080, 'height': 1920, 'fps': 30, 'safe_rect': [100, 300, 880, 1220],
           'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+22%', 'pitch': '-16Hz'},
           'sentence_gap_seconds': .14, 'comma_gap_seconds': .12, 'ending_seconds': 4,
           'timing_policy': '원문 전체를 +22%로 문장별 녹음. 지정 쉼표에서 실제 호흡. 합성 후 속도 변경과 분량 채우기용 무음 없음.',
           'punctuation_policy': '2026-12-09 주인님 지시에 따라 문맥에 맞게 쉼표를 추가·삭제한 발화 원고로 녹음하며, 제공 원문은 그대로 보관합니다.',
           'scenes': scenes, 'shots': shots,
           'thumbnail_prompt': thumbnail, 'thumbnail_references': [1,5,15],
           'encoding': {'minimum_bytes': 45000000, 'maximum_bytes': 50000000, 'target_bytes': 48000000,
                        'audio_kbps': 128, 'mode': 'H.264 VBR 2-Pass'},
           'exports': {'video': 'scp_document_ep35_scp3143_01.mp4', 'thumbnail': 'thumbnail_ep35_scp3143_01.png'}}
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join(' '.join(s['text'] for s in scene['sentences']) for scene in scenes)+'\n', encoding='utf-8')
(root / 'narration_delivery_01.txt').write_text('\n\n'.join('\n'.join(s['spoken'] for s in scene['sentences']) for scene in scenes)+'\n', encoding='utf-8')
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(root / 'punctuation_revision_01.json').write_text(json.dumps(punctuation, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(root / 'prompts/image_prompts_01.json').write_text(json.dumps(shots, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(root / 'prompts/thumbnail_prompt_01.txt').write_text(thumbnail+'\n', encoding='utf-8')
shutil.copy2(base / '.tools/production/field_files/common_01/scp_logo_01.png', root / 'references/scp_logo_01.png')
print('EP35 대본과 제작 기준을 준비하는 단계 :: ', len(scenes), len(shots), sum(len(s['sentences']) for s in scenes), flush=True)
