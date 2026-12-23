import argparse
import hashlib
import json
import re
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('id')
parser.add_argument('--correction', action='store_true')
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
storyboard = json.loads(Path(__file__).with_name('storyboard.json').read_text(encoding='utf-8'))
manifest_path = EPISODE / 'script/image_manifest.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
item = next(shot for shot in manifest if shot['id'] == options.id)
scene, shot = item['scene'], item['shot']
board = storyboard[str(scene)]
description = board['shots'][shot - 1]
if scene == 29 and shot == 1:
    description = ('NEW CAMERA POSITION: medium-wide LATERAL view along a narrow garden terrace elsewhere in the SAME fictional arch city. '
                   'Four clothed slender nonhuman adult residents of the same fin-headed species quietly tend plants and pass a folded cloth between neighbors. '
                   'One coherent ordinary-life composition. Full bodies and feet, connected hands. Organic arches are distant behind them. '
                   'Do not repeat the reference foreground couple, their poses, large pool, central walkway or frontal camera. No monumental foreground stone.')
if scene == 29 and shot == 2:
    description = ('NEW CAMERA POSITION: HIGH OBLIQUE BIRDS-EYE view down over a now EMPTY broad garden and terraces in the SAME fictional organic arch city. '
                   'An impossible profusion of flowers covers nearly every garden path, terrace and water edge. Distant architectural lights are dark and unlit under an uncanny overcast sky. '
                   'No suns visible. No actual residents, no foreground couple, no bodies or victims, no explosions. Entirely different elevated camera from the reference.')
if scene == 30 and shot == 1:
    description = ('NEW CAMERA POSITION: low CLOSE still life of small dust-covered abandoned crafted objects beneath ONE broken organic arch in the SAME fictional lost city. '
                   'A plain worn vessel, folded decayed textile and an unfamiliar small carved keepsake lie on cracked stone, quiet natural light. '
                   'The ruined arch is softly out of focus behind. No wide city panorama, no large pool, no bench from the reference, no book, no bones, no people.')
if scene == 30 and shot == 2:
    description = ('MUCH LATER, wide natural landscape where grasses, shrubs and young trees have completely reclaimed the fictional city. '
                   'Only LOW weathered traces of strange organic foundations remain among the grass, all lower than knee height. '
                   'No standing arches, towers, intact buildings, pool, paving or furniture. No people. Quiet ordinary daylight, one natural landscape, no fantasy glow.')
if scene == 35 and shot == 1:
    description = ('CLOSE still life from a low side angle: a PALM-SIZED very worn abstract HUMAN figurine on a dusty plain shelf beneath a faded rough handmade sketch of its outline. '
                   'The anonymous figure has a simple oval human head, a plain robe shape and an indistinct blank tablet at its side. '
                   'No animal head, beak, halo, disk, crown, real religious icon or identifiable deity. The handmade depictions are nearly forgotten, no magical dissolving effect. '
                   'No tall stone stele, no reference-table arrangement, no actual people or readable text.')
if scene == 34 and shot == 4:
    description = ('TIGHT HEAD-AND-SHOULDERS CLOSE PORTRAIT of the SAME old king sitting at the SAME ROUND WOODEN interview TABLE in Site-19. '
                   'His deeply wrinkled solemn face and white beard fill the upper two-thirds; his right hand holding the SAME small muted-green crystal is visible only near the lower edge. '
                   'A narrow edge of the interview tabletop is visible; background courtyard window is softly out of focus. '
                   'He remains seated in the same plain wooden interview chair, NOT a fabric armchair. No full-body view, no knees or shoes, no new chair, no side table, no change of location.')
if scene == 38 and shot == 3:
    description = ('WIDE ESTABLISHING SHOT in a modest ancient-style village lane: two ordinary adults quietly help each other carry one large wicker basket containing a few pieces of rough firewood. '
                   'Camera is far enough away that both people occupy only SIXTY-FIVE PERCENT of image height. Their ENTIRE heads including any hair bun or topknot and both complete shoes are visible. '
                   'The upper FIFTEEN PERCENT is background only, and the lower TWELVE PERCENT is empty ground below their feet. '
                   'Natural load-bearing arms and hands, coherent walking legs and basket occlusion, ordinary period clothes, no food, packaging or modern tools. '
                   'Anonymous symbolic humane reconstruction, no named individuals, no portrait framing and no cropped top of head.')
if scene == 39 and shot == 1:
    description += ' Wide camera includes clear space above the old king entire head and ground below both shoes, with all standing body parts inside the frame.'
if scene == 39 and shot == 3:
    description = ('MEDIUM CLOSE PORTRAIT from chest up of the SAME old king STILL STANDING UPRIGHT BESIDE the courtyard window after rising in the preceding shot. '
                   'He turns his head slightly away from the window toward the OFFSCREEN interviewer, peaceful gray-blue eyes and very slight smile, warm natural light along the short white beard. '
                   'Only this old man is visible. His torso is vertical and standing, no seated posture, no table and no chair anywhere in frame. '
                   'Intentional chest-up portrait crop, not a full-body composition, closed mouth and ordinary charcoal cardigan with ivory shirt.')
if scene == 40 and shot in [1, 3, 4]:
    description += ' The old king remains STANDING UPRIGHT by the window throughout this closing scene, no seated pose and no chair beside him.'
if scene == 40 and shot == 4:
    description = ('FINAL SHOT, COMPLETELY DIFFERENT CLOSE CAMERA: look PAST the standing old king through the courtyard window. '
                   'Only a VERY SOFT OUT-OF-FOCUS partial edge of his silver hair, cheek profile and one shoulder occupies the RIGHTMOST TEN PERCENT of the foreground. '
                   'This is an intentional close over-the-shoulder crop, NOT a full-body view or a portrait of the man. Do not show his whole head, torso, legs or feet. '
                   'The MAIN SUBJECT, filling the remaining ninety percent, is the SHARP ordinary green courtyard beyond the glass, an EMPTY slatted wooden bench, leaves and warm afternoon light. '
                   'Focus is on the bench and everyday garden, not the person. No other people, no photograph, no text, no glowing effects and no fade baked into the image. '
                   'Quiet hopeful everyday life continues; one coherent photographic composition with physically believable window perspective and no impossible reflection.')
context = board['context']
if scene == 37 and shot == 1:
    context = ('PRESENT-DAY Site-19 interview at the round wooden table. The old king closes his eyes and relaxes his empty right hand. '
               'The green crystal has vanished and the photograph has NOT YET been created. NO photograph, paper, crystal or memory object is visible. '
               'Both hands are empty; modern charcoal cardigan, ivory shirt, courtyard window, ordinary quiet natural light.')
if scene == 36 and shot in [3, 4]:
    context = ('PRESENT-DAY Site-19 humane interview room with round wooden table and courtyard window. '
               'Old king in charcoal cardigan and ivory shirt, Griffin in navy cardigan and rectangular glasses if requested. '
               'Restrained tension settling into calm, no security violence. No visible green crystal, tray or gemstone in these two shots. '
               'Only the exact requested objects and people, no extra props.')
if scene == 21 and shot < 4:
    context = ('WORLD WAR ONE, 1914-1918, a plain timber rest billet far behind the Western Front. '
               'Every person wears period WWI wool clothing or uniform, including the old king. '
               'Oil lamps, plain wooden furnishings, no electric lights, no modern doorway or security devices, no emblems. '
               'This is one continuous historical scene, no present-day Site-19 room. No combat, injuries, or invented family relationships.')
if scene == 26 and shot == 3:
    context = ('A separate explanatory scientific visualization of distributed human memory, NOT an SCP object or an event in the story. '
               'Neutral seamless dark slate backdrop, no room, furniture, table, books, frames or objects. '
               'A medically plausible intact brain model with subtle thin neural pathways only, no magical light rays, no sci-fi hologram projector, no interface or writing.')
if 'Site-19' in description or ('modern' in description.lower() and any(word in description.lower() for word in ['old king', 'records worker', 'table', 'room', 'light'])):
    context = ('PRESENT-DAY Site-19 humane living/recording room. Modern ordinary furnishings and natural window light. '
               'If present, the old king wears CHARCOAL CARDIGAN, IVORY SHIRT and gray trousers; Griffin wears NAVY cardigan. '
               'Historical objects are props ONLY: never put the people or room into a historical costume or medieval setting. '
               'The exact requested artifact details remain visible in the modern room.')
references, roles = [], []
if re.search(r'old king|old man|old man\x27s|elderly man|wrinkled|RIGHT palm|RIGHT hand', description, re.IGNORECASE) or scene == 5:
    references.append(EPISODE / 'images/scene_01_03.png')
    roles.append('Reference ' + str(len(references)) + ' is ONLY the old king facial and hand identity, NOT its room, pose, camera angle or objects. Match silver-gray hair, neat short white beard, pale gray-blue eyes and dignified late-seventies fine features. Use the clothing and setting requested for THIS scene.')
if 'Griffin' in description and options.id != 'scene_04_04':
    reference = EPISODE / 'images/scene_04_04.png'
    if reference.exists():
        references.append(reference)
        roles.append('Reference ' + str(len(references)) + ' identifies Griffin as the BROWN-haired, rectangular-glasses, clean-shaven younger man in NAVY cardigan. Do not copy its old king pose or room composition.')
if (scene == 23 and shot == 2) or (scene == 24 and shot != 2) or (scene == 38 and shot == 2):
    reference = EPISODE / 'images/scene_24_02.png'
    assert reference.exists(), reference
    references.append(reference)
    roles.append('Reference ' + str(len(references)) + ' is the elderly 1980 PHOTO WOMAN identity, coat, scarf and stone railing. If the requested frame shows a photo, she appears ONLY INSIDE that small photograph, never as an extra real foreground person.')
if (scene == 19 and shot == 2) or (scene == 20 and shot == 4) or (scene == 38 and shot == 2):
    reference = EPISODE / ('images/scene_20_04.png' if scene == 38 else 'images/scene_19_03.png')
    assert reference.exists(), reference
    references.append(reference)
    roles.append('Reference ' + str(len(references)) + ' is ONLY the YOUNG locket woman identity. Her face appears as a tiny black-and-white portrait INSIDE the silver locket; do not insert her as a full-size person.')
    if scene == 38:
        roles.append('Use that SAME small oval silver locket with its worn engraved frame and the same young portrait. Do not copy the trench background; the three objects now lie on one modern wooden tabletop.')
if scene == 11 and shot <= 3:
    references.append(EPISODE / 'images/scene_09_03.png')
    roles.append('Reference ' + str(len(references)) + ' establishes ONLY the fictional Mesopotamian mudbrick city architecture and period clothes. Do not copy its people, composition or market activity unless explicitly requested; an empty scene must remain empty.')
if scene == 27 and shot == 3:
    references.append(EPISODE / 'images/scene_27_02.png')
    roles.append('Reference ' + str(len(references)) + ' establishes the exact preceding room, table, hands and the former photo position. The SAME table is now empty at that photo position; no photo remains anywhere in this new shot. Use a closer view centered on the empty place and calm hands, with no disappearance glow.')
if scene == 16 and shot in [2, 3, 4]:
    references.append(EPISODE / 'images/scene_15_01.png')
    roles.append('Reference ' + str(len(references)) + ' establishes ONLY Item-38, the SMALL PAINTING: ornamental aged gold frame, wild green-gray mountain valley, enormous NATURAL ROCK ARCH, a distant row of slender adults in opaque pale-gray robes. Keep the SAME painting composition and figure poses. No castle. Do not insert the elderly man from this painting-reference photo unless the exact shot requests him.')
if (scene == 28 and shot == 4) or (scene == 29 and shot <= 3) or (scene == 30 and shot <= 2):
    references.append(EPISODE / ('images/scene_29_03.png' if scene == 30 else 'images/scene_28_03.png'))
    roles.append('Reference ' + str(len(references)) + ' establishes ONLY the fictional nonhuman city architecture, arch shapes, materials and landscape. Keep that same civilization, with the particular intact or ruined state requested. Do not copy people into an empty scene.')
if (scene == 28 and shot == 2) or (scene == 29 and shot == 4):
    references.append(EPISODE / ('images/scene_28_02.png' if scene == 29 else 'images/scene_28_01.png'))
    roles.append('Reference ' + str(len(references)) + ' establishes ONLY the SAME small black carved stone, its seven-centimeter scale, shape and incised motifs. Do not enlarge it into a tablet or change its material.')
if (scene == 32 and shot in [2, 3]) or (scene in [33, 34] and shot == 4) or (scene == 36 and shot in [1, 2]):
    references.append(EPISODE / 'images/scene_32_01.png')
    roles.append('Reference ' + str(len(references)) + ' establishes ONLY the SAME small muted-green crystal shape, size and mineral texture. No emitted light or runes. Do not copy the black palm aperture: every other appearance has fully intact normal skin.')
if scene == 39 and shot == 4:
    references.append(EPISODE / 'images/scene_31_01.png')
    roles.append('Reference ' + str(len(references)) + ' identifies ONLY the SAME small black practical camcorder with flip-out screen on its compact tabletop tripod. Keep that recording-camera design. Do not copy the reference people poses: the old king is now standing by the window in the soft background, and this shot is focused close on Griffin hand switching the camera off.')
prompt = ('Create ONE full-bleed 16:9 landscape cinematic film frame, intended for 3840x2160, '
          'photorealistic historical human mystery drama, natural anatomy, restrained real human expressions, tactile period materials, believable practical light. '
          'ONE continuous composition, NOT panels, collage, montage or storyboard. '
          'Show ONLY the people and objects explicitly requested. No titles, captions, giant writing, labels, logos, watermark, UI or speech bubbles. '
          'Mouths closed, nobody visibly performing speech. Principal standing/walking figures must be head-to-toe with both shoes inside the frame and a margin of ground below; '
          'close-ups of hands or portraits may use intentional natural photographic framing. Connected arms, hands, pelvis, legs, coherent chair/table occlusion, five fingers. '
          'Keep lower 22 percent composition visually quiet for captions without any drawn banner. No gore, injury, magic glow, fantasy glyphs or fake source photograph copies.\n'
          + '\n'.join(roles) + '\nMANDATORY TIME, PLACE AND CONTINUITY: ' + context
          + '\nEXACT SINGLE SHOT TO CREATE, taking priority over input image composition: ' + description)
if scene in [9, 10, 11, 12, 13, 14, 15, 16]:
    prompt += ('\nPeriod details in any historical scene: quill/reed pens or irregular charcoal twigs, no marker pens, manufactured ballpoints, modern metal-ferrule paintbrushes, paint tubes or plastic. '
               'Do not add food unless the exact requested shot calls for a meal, market, grain or food preparation. Never show potatoes, tomatoes, maize, bell peppers or pumpkins in these pre-1500 scenes.')
if scene in [15, 16]:
    prompt += '\nAll painted or distant humanoid figures are ADULTS fully dressed in long opaque pale-gray robes covering their entire bodies, with only heads and hands visible. The painter is an adult over twenty-five in ordinary fully covering Renaissance work clothes.'
if options.id in ['scene_16_04', 'scene_20_01', 'scene_23_04', 'scene_25_02', 'scene_26_02', 'scene_26_03', 'scene_27_01', 'scene_29_02', 'scene_29_03', 'scene_30_01', 'scene_30_02', 'scene_32_04', 'scene_34_02', 'scene_35_01', 'scene_35_02', 'scene_36_03', 'scene_38_02', 'scene_40_02']:
    prompt += '\nThis exact shot is an OBJECT OR ENVIRONMENT shot: absolutely NO actual people, human faces or human bodies in the room/scene. People represented INSIDE an explicitly requested photograph, painting or carving are allowed only as those small depictions. Do not copy full-size people from reference images.'
if options.id == 'scene_35_03':
    prompt += ' The overlooked small stone is an abstract eroded human oval-headed form, no recognizable real religious icon, cross, halo, animal head or crown.'
if scene >= 37:
    prompt += '\nNo green crystal, gemstone or object tray is visible anywhere after its disappearance. Show a photograph ONLY when the EXACT SINGLE SHOT explicitly requests one; do not add a photo to any other shot. The final interview photograph, if explicitly requested, must show ONLY its blank back; never reveal its image content. Earlier known memory photographs are allowed only in the separate scene_38_02 still life.'
    if options.id != 'scene_37_02':
        prompt += '\nEvery visible hand and forearm has fully intact ordinary skin, no aperture, opening, dark oval, wound or creation effect in this shot.'
if scene >= 39 and options.id not in ['scene_39_02', 'scene_40_02']:
    prompt += '\nContinuity: the old king has already risen and now remains STANDING by the courtyard window. Never seat him back at the interview table in these closing shots. Griffin may remain seated when explicitly requested.'
if options.correction:
    correction = json.loads(Path(__file__).with_name('corrections.json').read_text(encoding='utf-8'))[options.id]
    if correction['edit_existing']:
        references = [EPISODE / item['file']]
        prompt = ('Edit the existing image, which is the ONLY edit target. Preserve faces, identities, natural hands, anatomy, clothing, setting, composition, camera, light, frame ratio and all unmentioned elements exactly. '
                  'Change ONLY these specified details: ' + correction['instruction'] + '\nNo new text, watermark, panel layout or extra objects.')
    else:
        prompt += '\nCORRECTION THAT MUST BE FOLLOWED: ' + correction['instruction']
    for additional in correction.get('extra_references', []):
        reference = EPISODE / additional
        if reference not in references:
            references.append(reference)
item['prompt'] = prompt
item['reference_images'] = [str(reference) for reference in references]
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
prompt_path = EPISODE / 'script' / (options.id + '.prompt.txt')
if prompt_path.exists() and prompt_path.read_text(encoding='utf-8') != prompt:
    prior = prompt_path.read_bytes()
    history = EPISODE / 'script/prompt_history'
    history.mkdir(exist_ok=True)
    (history / (options.id + '_' + hashlib.sha256(prior).hexdigest()[:12] + '.txt')).write_bytes(prior)
prompt_path.write_text(prompt, encoding='utf-8')
arguments = {'prompt': prompt, 'transparent_background': False}
if references:
    arguments['referenced_image_paths'] = [str(reference) for reference in references]
print(json.dumps({'id': options.id, 'args': arguments}, ensure_ascii=False))
