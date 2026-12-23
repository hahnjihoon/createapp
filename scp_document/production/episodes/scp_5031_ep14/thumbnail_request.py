import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('number', type=int, choices=[1, 2, 3])
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
common = ('Create ONE finished landscape 16:9 YouTube film thumbnail with integrated exact Korean typography, intended for 3840x2160. '
          'Photorealistic live-action psychological mystery, strong mobile-readable subject and dark/light contrast, no gore or injury. '
          'No split panels, no grid, no arrows, no logos, no extra text. Keep all letters within a 7 percent safe margin. '
          'Typography must be dynamic and asymmetric with stepped baselines, clear large size differences, a slight confident tilt, thick dark outline and deep dimensional shadow. '
          'Use ONLY WHITE letters with strong RED emphasis; absolutely no yellow lettering. Do not stack similarly sized centered lines. '
          'Place lettering to follow gaze and light direction while preserving hands, flower, face and the key event. '
          'Creature identity: tiny bowed featureless dark head with no neck, long dry ash-gray leathery ribbed torso; two upper arms each split into three forearms for exactly six hands; crescent bony tail, hovering, no legs or feet. '
          'A close shot can legitimately keep other arms outside frame, never omit arms on a visible full torso. No glowing eyes or new facial features. ')
if options.number == 1:
    description = ('Dramatic close composition: the creatures ONE attached gray clawed hand dominates the RIGHT foreground delicately holding a single intact WHITE LILY by its green stem. '
                   'Its bowed featureless head and ribbed shoulder loom softly in the upper RIGHT background, only a partial upper-body portrait, all other arms outside crop. '
                   'Cold dark institutional concrete at LEFT turns into a soft warm rim light around the flower at RIGHT. The fragile white flower is luminous and sharply legible against the creature, not magical. '
                   'Reserve the LEFT half for exactly TWO Korean phrases: smaller WHITE “살인 대신” at upper left on a slight upward tilt; much larger RED “꽃을 들었다” below it, stepped slightly right with bold black outline and shadow. '
                   'These are the ONLY words. No quotation marks in the artwork. The claw and flower must remain unobscured.')
    references = ['images/creature_reference.png', 'images/scene_09_02.png']
elif options.number == 2:
    description = ('A completely different full-figure dramatic two-shot: Maria at LEFT in navy coat white shirt charcoal trousers black flats faces the complete hovering creature at RIGHT across a respectful open space. '
                   'Human full body legs and shoes visible, natural hands; the creature has exactly SIX attached forearms visibly separated and a full crescent tail, no legs. '
                   'It holds ONE white lily in one existing hand near the center; the other five hands hang separately. Strong diagonal perspective, cold cell doorway behind left and warm greenhouse light from right. '
                   'The human is small beside the creature but their meeting fills the image, both faces and flower clearly readable. '
                   'Typography at upper LEFT and across a clear lower LEFT zone: smaller WHITE “괴물을 만든 건” at a slight tilt; much larger RED “인간이었다” offset lower and right, bold outline and deep shadow. '
                   'Only those exact Korean words. Keep typography clear of both bodies feet face and flower.')
    references = ['images/cast_reference.png', 'images/creature_reference.png', 'images/scene_13_02.png']
else:
    description = ('A completely different intimate overhead-oblique hospitality composition: a plain WHITE PLATE of spaghetti with red tomato sauce forms a strong diagonal in the RIGHT half. '
                   'ONE attached gray clawed forearm enters from upper RIGHT supporting the plate from below, while ONE natural human receiving hand with navy sleeve white cuff enters from lower LEFT toward the opposite rim. '
                   'Only hands and forearms, no visible torsos missing limbs. Both grips physically coherent and not touching each other. Same cylindrical vase of white flowers softly blurred at far upper right, warm dining light and cream tablecloth. '
                   'Hands and the offered meal are large and immediately legible, not a distant dining-room establishing shot. '
                   'Leave an uncluttered DARK upper LEFT zone for smaller WHITE “괴물의” and much larger RED “첫 초대” stepping diagonally down and right beneath it, bold black outline and deep dimensional shadow. '
                   'Only those exact Korean words, no quote marks, no extra text. Do not cover receiving hand, claws or pasta plate.')
    references = ['images/creature_reference.png', 'images/scene_12_05.png']
prompt = common + description
path = EPISODE / 'script' / f'thumbnail_{options.number:02}.prompt.txt'
path.write_text(prompt, encoding='utf-8')
request = {'number': options.number, 'prompt': prompt,
           'reference_images': [str(EPISODE / value) for value in references]}
path.with_suffix('.request.json').write_text(json.dumps(request, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(request, ensure_ascii=False))
