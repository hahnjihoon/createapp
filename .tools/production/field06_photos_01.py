import json
import math
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_7589'
stage = sys.argv[1]
common = 'Use case: photorealistic-natural. ONE new full-bleed widescreen 16:9 live-action cinematic photograph. Photorealistic practical sets, human skin, hair and fur, coherent physical scale. NOT animation, CGI, game art, painting, collage or panels. No text, captions, numbers, watermarks, borders or letterboxing. Bottom 15 percent composition quiet for later subtitles. No gore, open wounds, exposed tissue or nudity. All victims and infected people are adults. Vampires look like living HUMAN adults with pale skin, dark red irises and subtle sharp canines, NEVER zombies, rotting corpses or demons. Werewolves are giant BIPEDAL muscular wolf-HUMAN creatures, NEVER ordinary wolves. Nobody mouths the narrator. Only the specifically requested characters and actions. '

if stage == 'masters':
    items = [
        ('dracula_master', 'Only one fictional eastern-European male actor, apparent mid-forties, very pale natural skin, long sharp angular face and pronounced cheekbones, long aquiline nose, clean shaven, deep dark crimson eyes, medium-length jet-black hair swept back with a pronounced widows peak. Distinguished, intelligent and intimidating, emotionally controlled. A completely different actor from the unnamed EP05 handler. Expensive long BLACK wool coat over black shirt and trousers. BLACK signet ring with SILVER engraved motif on his RIGHT hand. Medium three-quarter portrait in a real Gothic stone castle hall with candles; both hands naturally visible. No crown worn yet, no fangs exposed, no historic Dracula actor likeness.', [], 'references/dracula_master_01.png', '.tools/production/field_files/characters/SCP7589_DRACULA/identity_master_01.png'),
        ('varga_master', 'Only one fictional large heavily built WHITE man, apparent early forties, short SILVER-GRAY hair, thick dark-gray beard, AMBER-BROWN eyes, one long old healed SCAR crossing HIS LEFT cheek and brow (viewer right). Broad square rugged face, BLACK leather work jacket over dark practical work clothes, no insignia, no collar. Standing inside a snowy abandoned Carpathian mine entrance, full upper body and face clear, stern restrained leader. NOT Ethan, NOT Caleb, NOT Dracula. Real ordinary human anatomy.', [], 'references/varga_master_01.png', '.tools/production/field_files/characters/ADRIAN_VARGA_WHITE_WOLF/identity_human_01.png'),
        ('crown_master', 'One practical prop artifact photographed on a dark burgundy velvet cushion in candlelit Gothic castle: ancient BLACKENED metal open circlet crown, six short angular points, engraved irregular archaic motifs that do not form legible writing, one large central faceted DARK CRIMSON oval jewel. A restrained faint red glow at the jewel, realistic tarnished black metal and weight. Medium close three-quarter angle, whole crown visible. No person, no skull ornaments, no floating objects, no text.', [], 'references/crown_master_01.png', '.tools/production/field_files/props/BLOOD_CROWN_SCP7589_2/identity_master_01.png'),
        ('village_master', 'Continuity location photograph of one ordinary Romanian Transylvanian mountain village: narrow wet cobblestone main street, weathered cream and gray two-story stone houses with steep red tile roofs, small medieval stone church with one square bell tower on LEFT, a modern hospital wing farther down RIGHT, pine-covered Carpathian slopes and distant dark Gothic castle on high cliff. Cold rain at blue hour, realistic working town with warm window lights, no ornate fantasy city, no readable signs, no prominent people.', [], 'references/village_master_01.png', None),
        ('castle_master', 'Continuity location photograph of a massive realistic medieval Transylvanian castle on a Carpathian cliff: dark weathered stone walls, THREE tall narrow square towers and ONE round western tower, central arched iron gate, eastern balcony over a snowy mountain basin, warm candlelit narrow windows, conifer slopes. Night, thin local fog and cloud-filtered moonlight. No people, no flying creatures, no fantasy impossible geometry, no readable signs. Wide establishing camera.', [], 'references/castle_master_01.png', None),
        ('mine_master', 'Continuity location photograph: abandoned Carpathian mine on opposite side of a mountain basin from distant three-square-tower Gothic castle. Wide timber-and-stone tunnel mouth cut into snowy pine slope, rusted narrow gauge tracks, two stationary mining wagons, a small weathered timber service hut on RIGHT, dim practical fires inside. Late cold afternoon, realistic abandoned industrial setting, no people, no monsters, no lettering.', [], 'references/mine_master_01.png', None),
        ('basin_master', 'Continuity geography photograph: wide snowy Carpathian mountain BASIN surrounded by dark conifer forest, viewed from a rocky southern overlook. Three-square-tower Gothic CASTLE atop cliff on LEFT WEST rim, abandoned MINE opening with timber huts across on RIGHT EAST rim, small inhabited village lights along the LOWER SOUTH valley. One rough road curves from foreground village toward basin. Moonlit grounded real landscape, no armies, no monsters, no map, no labels, no text.', [], 'references/basin_master_01.png', None),
        ('patient_master', 'Only one ordinary adult Romanian man with short dark-blond hair, light gray eyes and light stubble, natural pale skin, average build, fully clothed in simple light-gray hospital pyjamas with bare hands. Lying awake on a metal clinical bed in cold blue fluorescent mortuary room, covered waist-down by opaque WHITE sheet. Dark RED irises just beginning, human expression of confusion, mouth closed, no zombie or decay. Camera medium waist-up to lock face, no wounds, no tubes inside body, no nudity.', [], 'references/patient_master_01.png', None),
        ('vampire_woman_master', 'One adult pale Romanian woman, distinct from Nora, sharp triangular face, short straight BLACK bob haircut, DARK RED irises, slim tall build, long plain black coat over dark clothes, subtle small sharp canines, otherwise entirely human realistic anatomy. Standing still on an ordinary wet red-tiled village rooftop with rain, composed watchful expression, cold blue hour. Medium portrait face clear. No gore, no horns, no zombie decay, no huge grin.', [], 'references/vampire_woman_master_01.png', None),
    ]
    images = []
    for name, description, references, image, permanent in items:
        images.append({'name': name, 'description': description, 'prompt': common + description, 'references': references, 'image': image, 'permanent_copy': permanent})
    images.append({'name': 'white_wolf_master', 'description': 'Exact ADRIAN VARGA fully transformed identity.', 'references': ['references/varga_master_01.png'], 'image': 'references/white_wolf_master_01.png', 'permanent_copy': '.tools/production/field_files/characters/ADRIAN_VARGA_WHITE_WOLF/identity_werewolf_01.png', 'prompt': common + 'Input image 1 is ADRIAN VARGA identity reference ONLY. Transform that exact man into his fully transformed 3.2-meter BIPEDAL WHITE/SILVER werewolf state. Keep his unique long healed SCAR across HIS LEFT face (viewer right), golden eyes, massive muscular HUMANLIKE torso, broad shoulders, long arms ending in BLACK claws, digitigrade hind legs, long wolf muzzle and coarse WHITE fur mixed with SILVER. He is distinctly larger than normal 2.7m werewolves, but NOT building-sized. Torn BLACK leather jacket and dark work-trouser remnants, no collar or green ranger jacket. Full body three-quarter practical cinematic creature photograph beside the snowy abandoned mine entrance and a normal human-size doorway for scale. Natural threatening but not talking pose. No gore or floating snow effects obscuring anatomy.'})
    (root / 'prompts/master_plan_01.json').write_text(json.dumps({'tool': 'built-in image_gen', 'images': images}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 고정 얼굴과 장소 설계하는 단계 :: ', len(images), flush=True)

if stage == 'plan':
    p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    cmap = {(c['scene'], c['line']): c for c in captions}
    roles = {
        'e': ('character_master_01.png', 'ONLY exact ETHAN_COLE_FA027 actor identity, dark brown short hair, blue-gray eyes, clean shaven, left eyebrow scar. CHARCOAL field jacket, black shirt/cargo trousers/boots/gloves, BLACK watch LEFT wrist, earpiece RIGHT ear. Ordinary human, no superpowers.'),
        'n': ('nora_master_01.png', 'ONLY exact NORA_ELLIS_FR026 actress identity, EMERALD GREEN eyes, dark chestnut LOW ponytail, small natural mole BELOW HER RIGHT EYE. NAVY field jacket, GRAY technical shirt, black cargo trousers/boots/gloves, silver-rim black watch RIGHT wrist, earpiece LEFT ear. Equal independent investigator.'),
        'd': ('dracula_master_01.png', 'ONLY exact SCP7589_DRACULA actor face, pale long angular face, swept-back black hair, dark red eyes, BLACK long coat, BLACK ring with SILVER engraving on HIS RIGHT hand. Not the EP05 handler and not O5-2. Retain exact identity even in historical clothes.'),
        'v': ('varga_master_01.png', 'ONLY exact HUMAN ADRIAN VARGA face, short silver-gray hair, thick dark-gray beard, amber eyes, long scar on HIS LEFT face, massive build, BLACK leather work jacket and dark work clothes. No collar. Do not make him speak when transformed.'),
        'w': ('white_wolf_master_01.png', 'ONLY exact fully transformed ADRIAN VARGA, 3.2m tall giant BIPEDAL muscular WHITE/SILVER werewolf, golden eyes, long scar on HIS LEFT face, long black claws, torn black leather work clothes. No collar, no green jacket, no human speech.'),
        'c': ('caleb_master_01.png', 'ONLY exact HUMAN CALEB REED from EP05, short black hair, brown eyes, short dark beard, DARK GREEN ranger jacket and BROWN work trousers. Ordinary human form unless explicit intermediate change.'),
        'b': ('black_wolf_master_01.png', 'ONLY exact fully transformed CALEB from EP05: 2.7m BIPEDAL BLACK/DARK-BROWN muscular werewolf, golden eyes, torn DARK GREEN ranger jacket and BROWN work trousers, NO collar. Smaller than white Varga.'),
        'r': ('crown_master_01.png', 'ONLY exact BLOOD CROWN prop: blackened metal circlet with short angular points, irregular engravings, ONE central oval faceted DARK CRIMSON jewel. Same structure and jewel position. Red glow only when requested.'),
        't': ('village_master_01.png', 'ONLY continuity of same real Transylvanian cobblestone village, red-tiled stone houses, square-tower church LEFT and modern hospital wing RIGHT. Use requested new viewpoint, not the master composition.'),
        'k': ('castle_master_01.png', 'ONLY same realistic Gothic CASTLE with three square towers and one round western tower on cliff. Warm candles and dark stone, practical interiors consistent. Do not copy establishing camera.'),
        'm': ('mine_master_01.png', 'ONLY same abandoned snowy MINE, timber-stone tunnel mouth, narrow gauge tracks, two rusted mining wagons, small timber hut RIGHT. New camera viewpoint as requested.'),
        'l': ('basin_master_01.png', 'ONLY same BASIN geography: castle WEST/LEFT rim, mine EAST/RIGHT forest rim, village LOWER SOUTH valley, southern rocky overlook. No map labels.'),
        'p': ('patient_master_01.png', 'ONLY same first returned adult male PATIENT, short dark-blond hair, light stubble, light-gray hospital pyjamas. Human face, pale skin and dark red irises when transformed. No zombie decay, no nudity.'),
        'q': ('vampire_woman_master_01.png', 'ONLY same watchful adult vampire woman with BLACK BOB, pale triangular face, dark red eyes, plain black long coat. Completely different actress from Nora.'),
    }
    beats = {
        1: [
            (1, 't', 'village_response', 'Police lights flash across rain-soaked village cobblestones while adult paramedics hurry an entirely sheet-covered stretcher to ambulance. Real active emergency, no exposed victim.'),
            (2, 't', 'police_clear_lane', 'Local police guide worried adult residents behind a temporary cordon while ambulance doors close on wet street.'),
            (3, 'p', 'emergency_corridor', 'Same patient lies still fully clothed under opaque white sheet on gurney pushed by anonymous adult medical staff along modern hospital emergency corridor.'),
            (4, 'p', 'mortuary_hand', 'Same gray-pyjama patient on clinical mortuary bed; his visible hand begins to curl over edge of white sheet, cold fluorescent light, body still otherwise.'),
            (5, 'p', 'patient_red_eyes', 'Patient on bed has just opened dark red eyes; human expression changes from stillness to alert confusion, no corpse decay.'),
            (6, '', 'empty_mortuary', 'Hospital worker pauses at open mortuary doorway. Bed is visibly EMPTY and white sheet lies on floor; worker and physical room share frame, no monitor or document.'),
            (7, 'pt', 'barefoot_departure', 'Same patient in light gray pyjamas walks barefoot along wet village street away from hospital; small ordinary adult silhouettes wait at far alley end.'),
            (8, 'qtk', 'waiting_alley', 'Black-bob vampire woman and two differently faced adult pale humans in black coats wait for the gray-pyjama man in a village alley; remote castle light visible beyond forest, no attack.')],
        2: [
            (1, 'ent', 'joint_arrival', 'Ethan and Nora step from parked BLACK SUV beside village police cordon, each holding practical field kit, rain-dark clothing, coordinated professional action.'),
            (2, 'et', 'high_wall_evidence', 'Ethan examines unusually high hand-pressure marks on wet stone facade beside a broken upstairs window, flashlight directed upward, his face visible naturally.'),
            (3, 'nt', 'nora_collects_trace', 'Nora kneels on wet cobbles to collect a sealed non-graphic trace sample using gloved hands; equal investigator working independently, field bag at her side.'),
            (4, 'en', 'vacant_beds', 'Both investigators enter real hospital mortuary with a medical worker. Multiple empty metal beds and dropped opaque medical sheets remain in room.'),
            (5, 'enp', 'movement_comparison', 'Nora and Ethan at hospital surveillance desk, Nora face in foreground and physical screen showing actual gray-pyjama patient getting up from bed in background. No interface text, no full-screen display.'),
            (7, 'en', 'living_dead_distinction', 'Nora looks from silent medical machine to empty bed while Ethan studies same room, cold blue clinical lighting, alert investigative expressions.'),
            (8, 'e', 'ethan_window_turn', 'Ethan at hospital window sharply looks upward across village street, rain on window edge, no figure reflections confusing his face.'),
            (9, 'qt', 'roof_watcher', 'Black-bob vampire woman watches hospital from wet red-tile rooftop across street, practical restrained human posture, dark red irises visible.'),
            (9.7, 'et', 'roof_empty', 'Ethan from behind at hospital window looks at the now EMPTY wet roof across street. Woman is gone, only rain and roof tiles remain, active discovery.')],
        3: [
            (1, 'p', 'secured_patient', 'Same pale gray-pyjama adult patient lies awake inside ordinary modern temporary observation room with reinforced glass and real medical equipment.'),
            (2, 'np', 'pulse_check', 'Nora checks the same patients wrist safely during controlled clinical examination, flat ECG waveform visible as small practical device inside wider room, no legible text.'),
            (3, 'p', 'patient_remembers', 'Same patient sits upright fully clothed, looking with confused recognition at a researcher outside glass. Human emotional expression, no attack.'),
            (5, 'p', 'glass_pressure', 'Same patient stands inside glass room and presses fingers against reinforced window; small localized stress cracks at fingertips, restrained strength, dark red eyes and subtle canines.'),
            (6, 'np', 'mirror_test', 'Nora outside window observes patient standing beside a tall room MIRROR at oblique camera angle. Actual patient is visible, mirror shows EMPTY bed and opposite wall but NO patient reflection. Real coherent optical room composition.'),
            (8, 'enp', 'direct_and_camera', 'Ethan and Nora beside physical mirrorless surveillance camera monitor observing same patient in room; actual patient and physical camera equipment visible in scene, no standalone screen or readable words.'),
            (10, 'p', 'vampire_realization', 'Same patient turns human face into blue light, dark crimson eyes and two subtle elongated canines visible. Fully human skin and anatomy, no zombie expression.'),
            (11, 'p', 'shared_direction', 'Same patient suddenly turns his head toward solid side wall; through distant adjacent observation window a DIFFERENT adult pale woman also turns toward same offscreen point.')],
        4: [
            (1, 't', 'ordinary_market', 'Earlier daytime reconstruction of adult villagers running ordinary produce market on same cobbled street, natural individual faces, no anomalies yet.'),
            (3, 't', 'separate_victims', 'Anonymous fully clothed adult patient lies under opaque sheet on hospital gurney while another empty bed remains nearby; ordinary worried adult staff in room.'),
            (5, 't', 'shadow_transfer', 'Night in village alley, unidentified black-coated male vampire leans toward adult resident. Event conveyed ONLY by two long shadows against wet wall; no bite contact, no wound, no blood, no visible Dracula face yet.'),
            (6, '', 'new_red_irises', 'Different adult Romanian woman in hospital clothes sits on bed with pale human face and newly crimson irises, hands clenched in confused tension, subtle canines.'),
            (8, 'tq', 'secondary_recruitment', 'Black-bob vampire woman meets two DIFFERENT newly pale adult residents near closed village building at night, restrained organized grouping, no physical violence.'),
            (10, '', 'family_photo_pause', 'Newly transformed married adult woman with LONG brown hair, distinct from Nora, pauses beside framed family photo in lived-in home. Real face and family prop in same scene, faint red irises, conflicted expression.'),
            (11, 'en', 'photo_comparison', 'Ethan and Nora at real investigation desk with scattered PHOTOGRAPHS and sealed sample vials. They compare peoples faces on photos while remaining primary subjects; no readable reports.'),
            (13, 'd', 'hidden_origin', 'Dracula actor seen ONLY from rear and shoulder, face concealed, black coat and ringed RIGHT hand visible as he observes newly pale adults in stone underground hall. Do not fully reveal face yet.')],
        5: [
            (1, 'en', 'archive_faces', 'Ethan and Nora in physical archive room compare framed old portrait and modern photo of SAME Dracula face on desk. Their actual faces remain primary subjects, no readable text or screens.'),
            (3, 'dk', 'count_portrait', 'Historical reconstruction: exact Dracula face in tasteful black medieval aristocratic clothes standing in candlelit stone castle banqueting hall. Same black RIGHT-hand ring; no crown, no modern jacket, no modern devices.'),
            (4, 'dk', 'old_castle_rule', 'Historical Dracula on castle parapet watches distant adult rural villagers and horse carriage below, practical old stone settlement, same exact face and right-hand ring.'),
            (4.6, 'd', 'older_photo', 'Historical late nineteenth-century reconstruction with same exact Dracula face in black period formal coat on real old Romanian street, muted naturally desaturated cinematography, not a photograph filling screen.'),
            (5, 'd', 'voluntary_contact', '2020 reconstruction: Dracula in modern black clothes calmly sits across anonymous Foundation researchers in gray clinical meeting room, no Ethan or Nora, no readable dates or text.'),
            (6, 'd', 'suppression_research', 'Dracula inside modern research room wearing small practical anomalous suppression device at wrist, anonymous clinicians operate equipment, intact fully clothed subject, no invasive procedure.'),
            (8, 'd', 'restrained_hunger', 'Same Dracula in modern lab sits calmly beside sealed dark red liquid container treated as a prop, hands still and controlled human expression, no feeding or blood contact.'),
            (9, '', 'abandoned_chamber', 'Current containment room is EMPTY. Unused clinical bed and discarded suppression cuff lie in real room with partly open door, no report or display.'),
            (12, 'dk', 'returned_to_throne', 'Current Dracula in black long coat sits on real castle throne, same exact face fully revealed, steady dark red gaze and black ring RIGHT hand, no crown worn yet.')],
        6: [
            (1, 'ent', 'church_entry', 'Ethan and Nora approach same old stone church exterior at dusk, wet steps and broken stained glass, flashlights low, immediate investigative movement.'),
            (2, 'en', 'recent_footsteps', 'Inside old church Ethan examines moved wooden pew while Nora finds recent tracks in dust leading toward descending stone stair, no labels.'),
            (3, 'en', 'crypt_equipment', 'Both investigators at edge of underground crypt discover modern blood-storage refrigerators and medical carts beside old stone sarcophagi; researchers and architecture stay visible, no body remains.'),
            (4, 'en', 'legion_overlook', 'Ethan and Nora crouch behind upper stone balustrade looking down into huge real crypt hall containing DOZENS of differently faced fully clothed adult male and female vampires.'),
            (5, 'p', 'missing_patient_found', 'Same gray-pyjama returned man now stands among differently faced pale adults in crypt, receiving plain BLACK coat from older vampire steward, identity clearly same.'),
            (7, 'q', 'hierarchy_in_crypt', 'Black-bob senior vampire woman calmly organizes newly pale adult men and women into separate passages under crypt arches, adults wear different dark clothes, no identical cloned faces.'),
            (9, 'en', 'nora_counts_arrivals', 'Nora alert at upper stone hiding place and Ethan observing second lower doorway as more differently faced adult vampires enter crypt, no screen or graphics.'),
            (11, 'enq', 'all_heads_lift', 'Below hidden investigators a group of pale adults including black-bob woman all lift heads toward upper stone level simultaneously, investigators remain crouched behind balustrade.'),
            (11.7, 'en', 'crypt_escape', 'Ethan and Nora quietly move through narrow stone side exit away from crypt gathering, crouched urgent professional movement, no direct battle.')],
        7: [
            (1, '', 'facility_alarm', 'Remote European mountain Foundation management facility, high practical concrete perimeter and wire fence, light snowfall, warning lights at open service gate.'),
            (2, '', 'discarded_collars', 'Inside empty secure corridor under red emergency lamps, open containment doors, broken non-graphic medical equipment and discarded black identification collars scattered along floor.'),
            (3, 'c', 'caleb_arrival_archive', 'Recent past reconstruction: exact HUMAN Caleb in green ranger jacket arrives inside modern European management facility beside anonymous fully clothed adult carriers and security staff, no Ethan or Nora.'),
            (4, 'v', 'varga_breakout_lead', 'Exact HUMAN Varga in black leather work jacket leads varied adult men and women through opened mountain-facility exit, falling snow, determined organized movement, no massacre.'),
            (5, 'v', 'human_leader', 'Human Varga checks forest route outside fence, left facial scar clear, other adult escapees follow, normal amber eyes, no transformation yet.'),
            (7, 'c', 'caleb_with_escapees', 'Human Caleb moves reluctantly among other adult escapees away from mountain facility, green jacket and brown trousers, concerned human expression, no collar.'),
            (8, '', 'forest_breaches', 'Different anonymous BIPEDAL brown and dark-gray 2.7m werewolves move between conifers beyond damaged security vehicle, no white Varga, no ordinary wolves, no casualties.'),
            (9, 'enc', 'caleb_recognized', 'Ethan and Nora in real Romanian field office view PHYSICAL monitor showing actual human Caleb walking with escapees, both investigators faces primary, no readable words, no standalone screen.'),
            (10, 'vm', 'escapees_gather', 'Human Varga leads adult human-form carriers along snowy approach toward the SAME abandoned mine entrance, his left face scar visible and black leather work jacket consistent.')],
        8: [
            (1, 'n', 'historical_inquiry', 'Nora in practical field office studies old photographs of vampire handlers and humanoid werewolves on a physical table, investigator face dominant, no readable historical documents.'),
            (2, '', 'past_transformation', 'Historical reconstruction in medieval Transylvanian forest: anonymous adult man in modest dark period clothing partly transformed, larger muscular shoulders and emerging dark fur, humanlike upright anatomy, no gore.'),
            (3, '', 'past_dominance', 'Historical anonymous pale adult vampire noble with red irises stands before enormous BIPEDAL brown werewolf bowing head, torchlit forest, no Dracula face implied, no ordinary wolf.'),
            (4, '', 'old_kennels', 'Historical stone castle underground holding chamber with several massive BIPEDAL black and brown humanoid werewolves behind practical iron structures, anonymous pale human-shaped handler nearby, torchlight, no gore.'),
            (5, '', 'old_battlefield', 'Brief historical battlefield reconstruction: giant BIPEDAL humanoid werewolf silhouettes follow anonymous vampire nobles through smoky empty battlefield terrain, no visible victims, no modern legion clash.'),
            (6, '', 'modern_control', 'Modern Foundation facility with an anonymous pale human-looking handler facing several 2.7m BIPEDAL collared werewolves behind observation railing, practical containment, NOT Dracula, no O5 identity shown.'),
            (7, 'v', 'varga_collar_memory', 'Past exact HUMAN Varga at modern Foundation facility looks down at black management collar he holds in hands, left face scar and gray beard clear, controlled angry expression.'),
            (8, 'dk', 'separate_dracula', 'Present Dracula alone in his castle corridor, not in Foundation uniform, studies old wall mural depicting a generic humanoid werewolf under noble rule. Actual actor and wall visible, no readable words.'),
            (11, 'vm', 'varga_discards_device', 'Present HUMAN Varga inside same abandoned mine throws broken black identification device onto rocky floor, tense physical action, different camera composition from master, adults waiting behind.')],
        9: [
            (1, 'k', 'castle_traffic', 'New viewpoint of same castle gate as several ordinary unmarked black vehicles enter beneath stone arch, cold fog localized outside, no dialogue or combat.'),
            (2, 'enk', 'outer_surveillance', 'Ethan and Nora hidden behind stone boundary observe pale adult arrivals leaving vehicles near castle service gate, faces alert and investigator identities exact.'),
            (3, 'enk', 'castle_corridor', 'Both investigators quietly move through narrow castle service corridor, antique armor and dark red carpet along walls, hand lamps shaded, no tourists or crowds.'),
            (4, 'dk', 'throne_court', 'Dracula on throne at far end of great underground stone hall, dozens of DIFFERENT pale adult vampires face him, senior figures closest, cinematic depth and practical scale.'),
            (5, 'drk', 'ring_and_crown', 'Medium three-quarter Dracula at throne with black ring on RIGHT hand and EXACT blood crown resting on burgundy cushion beside him. Face, hand and prop all in coherent physical scene.'),
            (6, 'drk', 'crown_pulse', 'Dracula watches exact crown beside throne as central CRIMSON jewel emits modest red practical light; surrounding different adult vampires begin to lower postures, no magic rays.'),
            (7, 'q', 'remote_response', 'Black-bob vampire woman and other differently faced adults in distant old crypt corridor simultaneously lower heads as faint red practical glow crosses stone wall, coherent human anatomy.'),
            (8, 'enr', 'connection_observed', 'Nora and Ethan behind high carved railing watch exact glowing crown far below beside throne, Nora studies event with focused green eyes; crown remains secondary prop, no text.'),
            (11, 'dk', 'dracula_detects_them', 'Dracula rises slightly from throne and lifts gaze toward upper concealed corridor, exact face and right-hand ring, calm predatory attention, crown still beside him.'),
            (11.6, 'enk', 'balcony_hide', 'Ethan quickly draws Nora inward behind wide stone pillar above throne hall, both keep low and alert, no romance pose, camera follows action naturally.')],
        10: [
            (1, 'm', 'mine_gathering', 'Same abandoned mine seen from side with dozens of DIFFERENT adult humans gathering around practical fires and temporary camp beds, snowy exterior, no werewolves yet.'),
            (2, 'vm', 'human_varga_assembly', 'Human Varga stands in large rough mine chamber before varied adult carrier group, black leather jacket, silver-gray hair and left facial scar, no military speeches text.'),
            (5, 'vm', 'portrait_burned', 'Human Varga pushes an old fictional vampire-noble portrait into contained camp fire inside safe mine hearth while surrounding adults watch, no flames on people.'),
            (6, 'vm', 'varga_eyes_change', 'Human Varga outside snowy mine entrance begins voluntary transformation: exact face with left scar, AMBER eyes shifting to GOLD, hands tense, still mostly human, black leather jacket intact.'),
            (6.3, 'vm', 'varga_claws_shoulders', 'Intermediate Varga transformation outside mine: much broader shoulders stretching black leather jacket, enlarged fingers with emerging black claws, early white fur at forearms, LEFT face scar retained, no gore.'),
            (6.7, 'vwm', 'varga_muzzle_fur', 'Later intermediate Varga: human face transitioning into elongated lupine muzzle while white/silver fur spreads over massive shoulders; same LEFT facial scar, torn black leather clothes, upright on two legs, no finished duplicate human nearby.'),
            (7, 'wm', 'white_wolf_revealed', 'Exact fully transformed 3.2m WHITE/SILVER humanoid Varga roars outside same mine entrance, LEFT scar visible, black claws and torn black leather remnants, no collar.'),
            (8, 'wm', 'others_retreat', 'Exact giant white Varga faces TWO smaller DIFFERENT BIPEDAL dark-brown and dark-gray 2.7m werewolves that take a cautious step backward among snowy pines, natural clear scale.'),
            (10, 'cm', 'caleb_doubts', 'Human Caleb in green ranger jacket stands apart from mine gathering and watches warm village lights far below, tired worried face, humane conflict without dialogue.'),
            (12, 'cm', 'caleb_leaves_group', 'Human Caleb walks away alone along side path from mine camp with a small communication handset held low, toward ordinary forest hut, no other transformed Caleb nearby.')],
        11: [
            (1, '', 'station_infiltration', 'Ordinary nighttime Romanian railway platform with adult passengers; among them three DIFFERENT human-shaped pale adults in black coats and faint crimson irises, practical train lights, no readable signage.'),
            (2, '', 'hotel_return', 'Different newly transformed adult Romanian man wakes fully clothed on old hotel bed, pale HUMAN skin, red irises and subtle canines, no decay, no wounds.'),
            (3, 'qt', 'alley_joining', 'Black-bob vampire woman meets a different newly transformed adult man in narrow village alley, both wear black coats, growing organized network, no attack.'),
            (4, '', 'human_memory', 'Newly pale adult married woman inside castle medical chamber looks at wedding ring on LEFT hand with visible conflicted HUMAN emotion, other different adults remain on beds behind.'),
            (6, 'drk', 'crown_submission', 'Dracula enters underground clinical stone hall holding exact blood crown in both hands; several DIFFERENT pale adult humans stop moving and direct eyes toward him, no mass hypnosis beams.'),
            (7, 'k', 'coats_distributed', 'Senior pale human-shaped vampires give dark coats to recently transformed adult men and women in real stone passage, no clone faces, no uniforms with readable insignia.'),
            (9, 'en', 'multiple_locations', 'Nora and Ethan in field office compare different missing adult peoples physical photographs and sealed evidence samples, active faces in frame, no numbers or readable reports.'),
            (10, 'et', 'empty_homes', 'Ethan checks open doorway of recently abandoned village home with ordinary food still on table, concerned face and wet street outside, no corpses or text.'),
            (11, 'dk', 'three_hundred_court', 'High wide view of immense practical castle hall filled with approximately THREE HUNDRED DIFFERENT adult pale vampires in dark coats, distinct varied faces and physiques across depth, Dracula on raised far dais, no combat.'),
            (12, 'dk', 'dracula_above_legion', 'Dracula on high castle parapet watches his huge black-coated gathering in courtyard below, exact face and ring, preparations only, no battle.')],
        12: [
            (1, 'enk', 'archive_slab', 'Nora inside castle archive room discovers physical stone slab bearing abstract motif matching blood crown while Ethan watches doorway, faces and artifact in scene, no readable report.'),
            (1.4, 'enkq', 'doorway_vampire', 'Black-bob senior vampire woman stands in archive doorway as Ethan turns toward her and Nora lowers stone fragment into field bag, coherent action positions.'),
            (2, 'enk', 'flank_blocked', 'Two DIFFERENT pale adult vampires, one tall bald man and one stocky short-haired man, appear at side castle corridor and block investigators retreat, subtle canines, no zombie faces.'),
            (2.6, 'enkq', 'first_lunge', 'Senior black-bob vampire woman is poised at instant BEFORE fast lunge toward Ethan and Nora; Ethan pivots to move Nora aside, clear frozen practical stunt photography, no gore or motion smear.'),
            (3, 'enk', 'ethan_shields_nora', 'Ethan urgently pulls Nora away as wooden antique cabinet breaks behind them under offscreen impact, both ordinary humans with realistic defensive postures, no body contact injury shown.'),
            (3.5, 'enk', 'ethan_wall_impact', 'Ethan has fallen seated against stone wall after impact, conscious but pained, right sleeve scuffed, Nora turns and rushes toward him, no blood or graphic wounds.'),
            (4, 'enk', 'nora_returns', 'Nora crouches beside injured Ethan at stone wall and supports his right arm, another pale adult attacker approaches in depth, brave focused human expression.'),
            (5, 'enk', 'blue_defense', 'Nora activates small practical Foundation defense device held in RIGHT gloved hand, localized modest BLUE light briefly illuminates corridor as adult vampire steps backward, Ethan still beside her; no weapon schematics or electrical gore.'),
            (5.7, 'enk', 'joint_retreat', 'Nora lifts Ethan with his arm supported across her shoulder, he regains footing and protects her as they move toward arched exit, ordinary human anatomy, minor scuffed clothing only.'),
            (6, 'enkd', 'dracula_blocks_exit', 'Dracula in black long coat appears at far end of same candlelit corridor facing Ethan and Nora, all at realistic depth, other adult vampires stop behind, no crown worn.'),
            (7, 'dkq', 'attackers_stop', 'Dracula calmly raises his RIGHT ringed hand beside black-bob vampire woman; she and other different adult attackers stand motionless on each side of corridor, controlled human faces.'),
            (8, 'enkd', 'face_to_face', 'Dracula faces Ethan and Nora from three meters in castle corridor, clean eyeline matching, intimidating restrained encounter, Ethan protecting injured right forearm, Nora alert and upright.'),
            (9, 'dk', 'dracula_speaks', 'Exact Dracula face medium close in candlelight, subtly parted lips as he speaks ONE short sentence, dark red eyes and right-hand black ring visible naturally. No text, no exaggerated fangs.'),
            (11, 'enkd', 'passage_opens', 'Dracula lowers ringed RIGHT hand as adult vampires step aside, Ethan and Nora look toward now-open exit while keeping track of each other, no attack.'),
            (14, 'enkd', 'permitted_departure', 'Ethan and Nora leave corridor together, seen in three-quarter rear while distant Dracula watches without pursuing, his black silhouette amid warm candles, tense unresolved release.')],
        13: [
            (1, 'en', 'mutual_treatment', 'At temporary field observation hut Nora carefully wraps Ethans RIGHT forearm in clean bandage, gray medical kit on table, small superficial mark on Noras RIGHT hand, no blood.'),
            (1.5, 'en', 'ethan_treats_hand', 'Ethan uses clean small dressing on Noras RIGHT hand while both remain seated at field table, restrained brief eye contact then attention to kit, no romantic embrace.'),
            (2, 'ct', 'caleb_reunion', 'Human Caleb in green ranger jacket opens door of small timber forest observation hut at windy mountain edge, tired anxious face, no helmet, no transformation.'),
            (3, 'enc', 'three_investigators', 'Ethan and Nora meet human Caleb inside timber hut, three DISTINCT exact actor faces, Ethan RIGHT forearm bandage and Nora small RIGHT-hand dressing, calm urgent discussion without text.'),
            (4, 'encl', 'basin_table', 'Caleb points to a rough terrain map on a REAL physical hut table while Ethan and Nora study him and the terrain; all three faces in frame, map small secondary prop and NO readable words or standalone graphic.'),
            (6, 'l', 'villages_at_risk', 'New realistic landscape viewpoint shows same mountain basin between castle left and mine right with several warm inhabited village clusters down lower valley, snowy tracks connect them, no map graphics.'),
            (8, 't', 'unaware_residents', 'Ordinary adult residents prepare dinner and close small village shop at dusk, warm lights against cold rainy street, no anomalies or threatening contact.'),
            (10, 'c', 'caleb_plea', 'Human Caleb inside timber hut looks with grave humane concern toward investigators, hands resting near physical map, green jacket, brown trousers, no transformation yet.'),
            (12, 'en', 'time_running_out', 'Nora looks toward waxing near-full moon through hut window while Ethan picks up radio and field bag, urgent parallel actions, bandages consistent, no text.')],
        14: [
            (1, 'en', 'urgent_support_call', 'Ethan uses real secure radio in field command office while Nora tracks movements through window and physical local photographs, both actively working, no readable screen messages.'),
            (2, 'en', 'orders_received', 'Ethan lowers radio with a hardened worried expression and turns toward Nora, silent serious exchange, exact actors, right forearm bandaged and Nora right hand dressed.'),
            (4, '', 'observers', 'Unknown Foundation adult researchers and a black-suited person stand inside modern underground observation gallery, physical screens in background show actual castle and mine imagery ONLY, observers remain primary, no readable words or full-screen graphics.'),
            (5, '', 'control_research', 'Brief research reconstruction: anonymous Foundation staff observe an anonymous vampire handler and a BIPEDAL brown werewolf through reinforced glass, practical monitoring equipment, no Dracula or O5 identity revealed.'),
            (7, 'et', 'decision_for_civilians', 'Ethan at edge of same village watches ordinary adult residents and waiting transport vehicles, determined humane expression, no hero weapon pose.'),
            (8, 'ent', 'evacuation', 'Ethan and Nora cooperate with trusted anonymous local Foundation personnel to help adult residents with small bags board practical vans, same village street, calm urgent orderly evacuation.'),
            (9, 'n', 'countermeasure_preparation', 'Nora independently prepares compact mysterious Foundation countermeasure device on real laboratory bench, blue-white status lamp, gloved hands, no readable labels, no technical schematic or firearm.'),
            (10, 'en', 'gear_check', 'Ethan puts black protective vest over CHARCOAL jacket while Nora fastens compact device to field bag over NAVY jacket, exact actors, real professional preparation.'),
            (13, 'en', 'partners_ready', 'Nora checks Ethans RIGHT forearm bandage while he confirms her harness sits correctly, both dressed in black protective equipment over their original jackets, brief mutual trust before moving toward same exit.')],
        15: [
            (1, 'k', 'castle_gate_opens', 'Massive same castle iron gate begins to swing open at full-moon night, differently faced pale adult vampires in black coats wait behind, preparation only.'),
            (2, 'k', 'courtyard_legion', 'High wide view of about THREE HUNDRED varied adult pale black-coated vampires filling castle courtyard and stone stairs, no identical cloned faces, no combat.'),
            (3, 'qk', 'senior_vampire', 'Black-bob senior vampire woman at front of castle gathering, dark crimson eyes and subtle canines visible, another differently faced senior adult beside her, alert anticipation.'),
            (4, 'drk', 'crowned_dracula', 'Dracula on high castle battlement now WEARS exact blackened blood crown with single oval crimson jewel, black coat and RIGHT-hand ring, controlled commanding posture.'),
            (4.5, 'drk', 'crown_signal', 'Crowned Dracula on battlement as central crown jewel shines RED, black-coated human-shaped adult legion below simultaneously raises heads toward him, no beams or attack.'),
            (5, 'k', 'vampires_depart', 'Front ranks of varied adult vampires step from castle gate toward mountain route in black coats, procession only, NO opposing faction contact.'),
            (6, 'm', 'human_carriers_wait', 'Dozens of varied ADULT human-form carriers stand outside SAME snowy mine at night and look toward dark forest, awaiting full moon, no transformed bodies yet.'),
            (6.3, 'm', 'moon_revealed', 'Cloud edge moves away from enormous natural full moon over mine entrance while waiting adult carriers remain small in foreground, active transformation trigger context, not empty scenic filler.'),
            (6.6, 'vm', 'varga_final_eyes', 'Exact HUMAN Varga outside mine, LEFT scar and beard clear as eyes shift from AMBER to GOLD under full moon, black leather jacket, close tense face.'),
            (6.9, 'vm', 'varga_final_hands', 'Varga during early change braces one hand on mine timber; fingers enlarge and black claws extend, white fur begins at knuckles, black leather sleeve stretched, no gore.'),
            (7, 'vwm', 'varga_final_shoulders', 'Varga in intermediate change outside mine, enormous expanding humanoid shoulders tear BLACK leather jacket, white/silver fur spreads, LEFT facial scar fixed, no duplicate separate human body.'),
            (7.15, 'wm', 'varga_final_complete', 'Exact fully transformed 3.2m WHITE/SILVER humanoid Varga rises at snowy mine, LEFT face scar and golden eyes, torn black leather remnants, no collar.'),
            (7.3, 'm', 'other_transformations', 'Around mine multiple different ADULT carriers midway through transformation into BIPEDAL muscular black, brown and dark-gray humanoid werewolves, opaque torn work clothes remain, no nudity, no blood.'),
            (7.6, 'm', 'forest_gold_eyes', 'Many distinct 2.7m BIPEDAL black, brown and gray humanoid werewolves now stand upright between snowy conifers with golden eyes, no ordinary wolves, no white Varga duplicate.'),
            (8, 'wm', 'white_leader_roars', 'Exact white Varga throws head upward in enormous animal roar at mine-side treeline, snow drops from nearby pine branches and small distant birds rise, he cannot speak.'),
            (8.4, 'cm', 'caleb_resists', 'HUMAN Caleb in green ranger jacket braces against mine service hut wall, eyes becoming gold, distressed effort to resist full-moon transformation, no blood.'),
            (8.7, 'cbm', 'caleb_transforming', 'Intermediate Caleb change outside hut: exact human features shifting to black-furred lupine muzzle, enlarged shoulders tearing GREEN ranger jacket, BROWN trousers, no collar, no gore, no fully white fur.'),
            (9, 'bm', 'caleb_black_wolf', 'Exact fully transformed 2.7m BLACK/DARK-BROWN humanoid Caleb stands apart from gathering, torn GREEN jacket and BROWN trousers, golden eyes, no human speech, no collar.'),
            (10, 'en', 'ethan_armor', 'Inside field garage Ethan pulls black protective vest over his original CHARCOAL jacket, clean RIGHT forearm bandage, exact face and left-watch placement.'),
            (10.3, 'en', 'nora_armor', 'Nora in same garage fastens black protection over original NAVY jacket and carries compact countermeasure device, exact green eyes and RIGHT-eye mole, right-hand dressing subtle.'),
            (10.6, 'en', 'last_bandage_check', 'Nora briefly checks Ethans RIGHT forearm wrap while he secures her equipment strap, practical equal partnership, no kiss, urgent readiness.'),
            (11, 'en', 'suv_departure', 'Both investigators enter BLACK SUV in snowy field-garage yard, Ethan driving and Nora front passenger with countermeasure kit, protective vests over correct jackets.'),
            (11.2, 'enl', 'mountain_drive', 'BLACK SUV follows snowy mountain road toward SAME basin, glimpse of Ethan driving through windshield and Nora beside him, no long scenic montage.'),
            (11.5, 'en', 'inside_vehicle', 'Interior practical SUV shot, Ethan focused on road and Nora watches approaching basin through side window while holding device case, faces exact, no dialogue.'),
            (11.8, 'enl', 'overlook_arrival', 'Ethan and Nora step out of stopped SUV onto SOUTHERN rocky overlook above same basin, castle LEFT far side and forest/mine RIGHT, snow and wind, no armies clash.'),
            (12, 'enl', 'brief_handclasp', 'On southern overlook Ethan briefly holds Noras gloved hand; equal partners exchange restrained short eye contact, immediately ready to turn toward basin, no romance pose or kiss.'),
            (13, 'l', 'two_legions_wide', 'Enormous SAME basin under full moon: roughly THREE HUNDRED human-shaped adult vampires in black coats on LEFT WEST side beneath castle; roughly ONE HUNDRED giant BIPEDAL varied dark werewolves on RIGHT EAST treeline. Wide EMPTY gap remains between forces. They DO NOT charge, collide or fight.'),
            (13.5, 'drl', 'dracula_frontline', 'Crowned exact Dracula steps just ahead of left-side black-coated vampire ranks in basin, RIGHT-hand ring and same crown jewel visible, no attack or opposition contact.'),
            (14, 'wl', 'varga_frontline', 'Exact giant WHITE Varga stands before RIGHT-side darker BIPEDAL werewolf ranks at forest edge and roars across EMPTY basin. Left facial scar, golden eyes, black claws, no speech or combat.'),
            (14.5, 'ql', 'vampire_readiness', 'Black-bob adult vampire woman and other varied pale human-shaped adults in LEFT ranks reveal subtle canines and intensely crimson irises, tense stillness, NO lunge or contact.'),
            (15, 'wl', 'wolves_crouch', 'RIGHT ranks of varied dark BIPEDAL muscular humanoid werewolves crouch in readiness behind larger WHITE scarred Varga; broad EMPTY no-man land still separates left vampires.'),
            (16, 'enl', 'human_overlook_back', 'Exact Ethan and Nora in protective vests seen from rear on SOUTHERN overlook above whole basin, ordinary human scale and huge opposing legions far below; castle left, wolves right, no fighting.'),
            (17, 'el', 'ethan_resolve', 'Ethan on southern overlook face close enough to retain exact eyebrow scar and blue-gray eyes, wind moves jacket edge, human tension as he studies stationary distant legions, RIGHT forearm bandage.'),
            (17.4, 'nl', 'nora_resolve', 'Nora on same overlook with exact emerald green eyes, LOW chestnut ponytail and RIGHT-eye mole, focused determined expression, compact device ready in gloved hand, no dialogue.'),
            (18, 'enlwdr', 'final_before_collision', 'FINAL monumental full-bleed ultra-wide live-action composition: Ethan and Nora rear foreground on southern rocky overlook, Dracula with exact crimson crown leading about 300 adult humanlike vampires on LEFT, one exact WHITE scarred Varga leading about 100 dark BIPEDAL humanoid werewolves on RIGHT. Vast empty snowy space separates armies, full moon above, windblown fine snow. Both sides remain poised WITHOUT charging, striking, colliding or fighting. STOP before war begins. No text, no sequel announcement.')],
    }
    angles = ['Wide three-quarter action view, clear full physical staging and a NEW camera position.', 'Medium side angle at the next instant of the same action; focus on the active person and change posture naturally. Not a crop of another image.', 'Tight over-shoulder detail or reaction angle at the next instant; maintain exact actors and physical direction, one coherent view. Not a duplicate pose.', 'Low three-quarter continuation angle, physically grounded scale and a new practical camera position, no repeated framing.']
    images = []
    for scene in p['scenes']:
        sid = scene['id']
        start = 0 if sid == 1 else scene['start']
        end = p['scenes'][sid]['start'] if sid < 15 else p['body_end']
        local = []
        for anchor, keys, name, description in beats[sid]:
            if sid == 10 and name == 'caleb_leaves_group':
                anchor = 11.7
            c = cmap[(sid, int(anchor))]
            cue = c['start'] + (anchor % 1) * (c['end'] - c['start'])
            local.append({'name': name, 'roles': keys, 'description': description, 'cue': cue})
        local.sort(key=lambda x: x['cue'])
        boundaries = [start] + [x['cue'] for x in local[1:]] + [end]
        minimum = 2.0 if sid in [12, 15] else 3.0
        for i in range(1, len(boundaries) - 1):
            boundaries[i] = max(boundaries[i], boundaries[i - 1] + minimum)
        for i in range(len(boundaries) - 2, 0, -1):
            boundaries[i] = min(boundaries[i], boundaries[i + 1] - minimum)
        maximum = 3.0 if sid in [12, 15] else 5.0
        preferred = 2.95 if sid in [12, 15] else 4.95
        target_count = max(len(local), math.ceil((end - start) / preferred))
        counts = [1] * len(local)
        while sum(counts) < target_count:
            choice = max(range(len(local)), key=lambda i: (boundaries[i + 1] - boundaries[i]) / counts[i])
            counts[choice] += 1
        upcoming = []
        for index, beat in enumerate(local):
            count = counts[index]
            for variant in range(count):
                cue = boundaries[index] + (boundaries[index + 1] - boundaries[index]) * variant / count
                upcoming.append((index, variant, cue))
        cursor = round(start * 30)
        order = 0
        for index, beat in enumerate(local):
            count = counts[index]
            for variant in range(count):
                first = cursor
                remaining = len(upcoming) - order - 1
                if remaining:
                    lo = max(first + round(minimum * 30), round(end * 30) - remaining * round(maximum * 30))
                    hi = min(first + round(maximum * 30), round(end * 30) - remaining * round(minimum * 30))
                    last = max(lo, min(hi, round(upcoming[order + 1][2] * 30)))
                else:
                    last = round(end * 30)
                cursor = last
                order += 1
                references, instructions = [], []
                for key in dict.fromkeys(beat['roles']):
                    filename, instruction = roles[key]
                    references.append('references/' + filename)
                    instructions.append(f'Input image {len(references)} is reference for {instruction}')
                continuity = ''
                if sid >= 13 and 'e' in beat['roles']:
                    continuity += 'Ethan has clean wrap on RIGHT forearm from castle encounter. '
                if sid >= 13 and 'n' in beat['roles']:
                    continuity += 'Nora has small clean dressing on RIGHT hand, no open wound. '
                name = f's{sid:02d}_{index + 1:02d}_{beat["name"]}_v{variant + 1:02d}'
                prompt = common + ' '.join(instructions) + ' ' + continuity + beat['description'] + ' ' + angles[variant % len(angles)]
                if 'e' not in beat['roles'] and 'n' not in beat['roles']:
                    prompt += ' Ethan and Nora DO NOT appear in this shot. Every unnamed adult must have a clearly DIFFERENT face from the two investigators: varied adult ages, builds, hair and facial structure. Never add a protagonist or action figure to an empty location. Include ONLY the people specifically described. '
                else:
                    prompt += ' Each requested investigator appears ONCE only. Background adults must have clearly different faces from Ethan and Nora. No duplicate protagonist faces in crowds. '
                if sid == 15:
                    prompt += ' Absolute story rule: this is preparation or final STANDOFF only. No vampire-versus-werewolf contact, charges or battle damage. '
                images.append({'id': len(images), 'scene': sid, 'name': name, 'source_name': beat['name'], 'type': 'photo', 'references': references, 'roles': beat['roles'], 'description': beat['description'], 'prompt': prompt, 'image': 'images/' + name + '_01.png', 'start': first / 30, 'end': last / 30, 'frames': last - first})
    p['shots'] = images + [{'id': len(images), 'scene': 16, 'name': 'ending', 'type': 'card', 'image': 'references/ending_card_01.png', 'start': p['body_end'], 'end': p['duration_seconds'], 'frames': 450}]
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    thumbnail_refs = ['references/character_master_01.png', 'references/nora_master_01.png', 'references/dracula_master_01.png', 'references/white_wolf_master_01.png', 'references/castle_master_01.png', 'references/basin_master_01.png']
    thumbnail_prompt = common + 'Create ONE NEW wide 16:9 live-action movie-poster background for FIELD FILES EP06, no text because native typesetting follows. Input 1 exact Ethan actor, input 2 exact Nora actress, input 3 exact Dracula actor, input 4 exact WHITE scarred Varga humanoid werewolf, input 5 exact castle, input 6 same basin geography. Ethan and Nora equally prominent waist-up at LOWER CENTER in black protection over CHARCOAL and NAVY jackets respectively, faces fully visible above bottom 30 percent. Dracula larger on LEFT with pale human face, black coat, red eyes, ring RIGHT hand, behind him about 300 varied pale adult vampires and castle under restrained RED light. ONE huge WHITE/SILVER Varga on RIGHT, LEFT facial scar, golden eyes, black claws, behind him dark BIPEDAL werewolf ranks under BLUE/SILVER moonlight. Snowy Carpathian basin, full moon and pines. Armies are preparing, NOT fighting. Epic impending conflict, photographic skin and fur, no game or illustrated look. Bottom 27 percent dark natural environment left quiet for title, do not obscure actor faces. No lettering, watermark, border or black letterbox.'
    images_with_thumbnail = images + [{'name': 'thumbnail_background', 'image': 'references/thumbnail_background_01.png', 'references': thumbnail_refs, 'prompt': thumbnail_prompt, 'type': 'thumbnail_background'}]
    (root / 'prompts/photo_plan_01.json').write_text(json.dumps({'tool': 'built-in image_gen', 'common_prompt': common, 'images': images_with_thumbnail}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 장면별 신규 실사 컷 설계하는 단계 :: ', len(images), {sid: sum(x['scene'] == sid for x in images) for sid in range(1, 16)}, flush=True)
