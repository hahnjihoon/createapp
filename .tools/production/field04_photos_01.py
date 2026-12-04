import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6717'
common = 'Use case: photorealistic-natural. Create ONE NEW full-bleed 16:9 live-action cinematic documentary still, realistic photography and human skin, ordinary physical detail, no collage or inset panels, no black borders, no text, logos or watermarks. Bottom 15 percent remains visually quiet for Korean subtitles. No person mouths narration. No ruins, no steampunk, no futuristic towers, no supernatural monsters. '
roles = {'e': ('character_master', 'ONLY exact permanent protagonist ETHAN_COLE_FA027 actor identity. Same 27-year-old face, dark brown short hair, blue-gray eyes, faint left eyebrow scar, clean-shaven. Charcoal field jacket over black shirt, black cargo pants/boots, black analog watch LEFT wrist, earpiece RIGHT ear, black protective gloves in field. Do not copy reference office.'), 't': ('town_master', 'ONLY consistent intact SCP-6717 town architecture: single-story pastel houses with centered door/two front windows and gable roofs, artificial green lawns and trees, Arizona desert surroundings, plain 15m gray flat-roofed central building with gray-painted windows, small white church. BRIGHT clear sunshine except explicitly requested nighttime. Do not copy aerial framing.'), 'm': ('male_resident_master', 'ONLY original male resident identity and outfit: every original male is an exact clone of this light-brown-haired clean-shaven 35-year-old actor, white shirt, brown trousers, black shoes. No blue studio backdrop.'), 'f': ('female_resident_master', 'ONLY original female resident identity and outfit: every original female is an exact clone of this blonde 32-year-old actress, pastel mint 1950s dress with white collar and cream pumps. No blue studio backdrop.'), 'q': ('egg_master', 'ONLY same enormous CLOSED opaque black mineral ovoid, 12m tall and 8m wide in enclosed black-metal hall, no visible being, no shell cracks, no hatching. Do not copy whole composition.')}
plans = {
1: [
('desert_square', 't', 1, 'High oblique aerial approach over red Arizona desert, the perfect square town appears isolated amid empty mesas. Hard clear morning sunlight and blue sky, all structures intact.'),
('perfect_bungalows', 't', 2, 'Street-level medium wide view of perfectly identical pastel single-story bungalows and unnaturally immaculate artificial lawns. Pleasant American suburb in bright sun, no menace in architecture.'),
('plastic_pigeons', 't', 3, 'Macro of three life-size PLASTIC pigeon models fixed to clean sidewalk outside pastel houses, visible molded seams and hard painted surfaces. No live birds, blue sky and bright sun.'),
('identical_window_men', 'tm', 4, 'Three adjacent pastel house windows each contain the EXACT same white-shirt brown-trouser male resident standing still, identical faces and fixed mild smiles, daylight, no monster traits.'),
('doors_open', 'tmf', 5, 'Long street perspective: many house front doors stand open at the same angle, identical male and female residents emerge at precisely matching positions. Bright calm 8am light, controlled uncanny symmetry.'),
('synchronous_walk', 'tmf', 6, 'High angle over street, dozens of identical white-shirt men and mint-dress women walk at identical spacing and pace toward town square, no casual gestures, sunny spotless suburb.'),
('central_gray_intro', 't', 7, 'Low imposing view of plain 15-meter rectangular gray central building, flat roof and all windows painted OPAQUE GRAY, pristine pastel suburb and small white church around it. No egg visible.')],
2: [
('outpost_power', 't', 1, 'Modern secure observation post in desert OUTSIDE town boundary, low concrete building, fenced electrical substation and heavy power lines leading toward distant pastel town. Clean functional modern infrastructure.'),
('ethan_arrival', 'e', 6, 'Exact Ethan steps out of black modern SUV at clean fenced desert observation post security entrance, equipment bag in hand, red Arizona mesas behind. Present-day documentary photography.'),
('monitor_wall', 'e', 4, 'Ethan in a modern WINDOWLESS clean observation control room, wall of black flat monitors showing bright pastel streets and identical residents, ordinary equipment and gray walls. No ruined-city view or vintage props.'),
('old_aerial_archive', 't', 2, '1997 aerial reconnaissance photograph of pristine square pastel suburb in Arizona desert, subdued 1990s photographic grain and restrained colors, NOT decayed buildings. No digital lettering.'),
('faces_unchanged', 'tmf', 5, 'Long lens remote surveillance of identical white-shirt man and mint-dress woman standing at matching bungalow entrances, exact cloned original faces, clean 1950s neighborhood unchanged by time.'),
('empty_house_light', 't', 8, 'Remote nighttime observation: one formerly empty clean pastel bungalow has just ONE warm interior light on, neighboring homes dark. Intact pristine architecture, calm desert night, no ghosts.'),
('ethan_approval', 'e', 9, 'Ethan reviews mission approval on a modern flat monitor in sealed bright clean control room, recorder and black equipment bag on desk, same exact face, no legible screen text.')],
3: [
('epsilon_entry', 't', 1, '1997 archival reconstruction: exactly FOUR anonymous adult expedition agents in olive 1990s tactical gear and helmets, faces obscured, walk from desert onto bright pastel town street. NOT Ethan.'),
('sand_lawn_boundary', 't', 1.5, 'Tight low view of abrupt perfectly straight boundary where red desert sand meets manufactured bright green grass. Anonymous olive tactical boots step across, believable artificial turf texture.'),
('styrofoam_hydrant', 't', 2, 'A gloved anonymous 1997 explorer lifts a chipped red fake hydrant revealing WHITE STYROFOAM beneath thin paint, clean bright sidewalk and pastel house behind, physical practical prop.'),
('plastic_leaves', 't', 2.5, 'Extreme close-up of rigid PLASTIC green leaves with injection molding seams and a small plastic pigeon behind, sunny pristine garden, evidence photograph.'),
('empty_living_room', 'tm', 3, 'Inside clean ordinary pastel bungalow, COMPLETELY EMPTY living room with no furniture, male resident clone in white shirt/brown trousers standing upright motionless at center. Daylight through two front windows.'),
('name_smith', 'tm', 5, 'Close medium photograph of exact original male resident with fixed polite smile in empty sunny living room, anonymous olive helmeted explorer visible only as shoulder at edge. No speech bubbles or talking.'),
('cloned_neighbors', 'tm', 7, 'Oblique outside view along three adjacent bungalow doorways, each has exact same male resident face and white shirt brown pants, same posture, rigid pleasant smile. Bright sunny day.'),
('awaiting_schedule', 'tmf', 9, 'Intact sunlit residential street, original identical male and female residents stand still near doors with identical straight posture, their gazes fixed ahead as if waiting for a timer.'),
('archive_march', 'tmf', 10, '1997 archival look, perfectly spaced original male/female clones begin walking simultaneously down spotless residential road, four anonymous helmeted agents watch from foreground edge, no weapons aimed.')],
4: [
('office_sameness', 'mf', 1, 'Inside simple clean 1950s office, rows of identical male clones in white shirts and identical female clones in mint dresses sit at identical bare desks, straight backs, blank functional-looking button panels. No modern computers.'),
('meaningless_buttons', 'm', 2, 'Close-up original male resident hands pressing unmarked buttons on a simple disconnected office console, no output paper or usable machinery, white sleeve and brown trousers, sterile repetitive action.'),
('office_rows', 'mf', 5, 'Different high-angle 1950s office view: dozens of clone workers maintain identical hand positions at identical empty desks, white shirts and mint dresses, bright ordinary office lighting.'),
('fake_grocery', 'tmf', 3, 'Inside pristine small 1950s grocery store, shelves of identical blank containers, cloned female cashier in mint dress and male customers, no readable packaging or signs.'),
('blank_can', 'f', 4, 'Close view of female clone in mint 1950s dress holding a completely LABELLESS aluminum can over grocery counter, static polite smile, clean hands and natural skin.'),
('paper_money', 'm', 3.5, 'Macro of male clone hand presenting a flat blank GREEN PAPER rectangle as currency over a plain shop counter, no symbols or generated letters. Exact DOLLAR label will be added in editing.'),
('gray_food', '', 4.5, 'Clinical close-up of opened plain aluminum can containing dull GRAY grainy paste, clean spoon nearby, tidy 1950s diner tabletop. Neutral non-gory manufactured food, no readable labels.'),
('empty_floor_sleep', 'tmf', 8, 'Twilight inside completely EMPTY clean living room: fully clothed adult white-shirt man and mint-dress woman lie straight on bare floor with closed eyes, no furniture or blankets, no injury or nudity.'),
('gray_exception', 't', 10, 'Sunny town square foreground ordinary pastel shops and office, behind them plain opaque gray central building stands distinct with painted gray windows, clean white church at right. No other large tower.')],
5: [
('gray_building_1997', 't', 1, '1997 reconstruction, exactly four anonymous olive helmeted explorers approach intact opaque gray central tower across sunny square. Scale 15 meters, no other huge structure, no Ethan.'),
('overpainted_windows', 't', 1.5, 'Macro close-up of window glass completely coated with matte gray paint on central tower, paint texture and sealed metal mullions, no visible interior or reflection.'),
('resident_stops', 'tm', 2, 'Original male resident clone stops mid-step on sunny street and turns his normal human face toward offscreen expedition, no monstrous distortion, white shirt brown pants.'),
('all_heads_turn', 'tmf', 3, 'Dozens of exact male/female clones at shop doors and porches simultaneously turn their heads toward camera, ordinary calm human faces, bright cheerful suburb creates unease.'),
('silent_encirclement', 'tmf', 4, 'Wide square with original male/female clones calmly approaching four anonymous 1990s helmeted expedition agents from all streets, coordinated walking, no screaming or violence.'),
('recognition_male', 'tm', 4.5, 'Very close frontal view of exact male resident normal human face, blank expression and slightly parted lips, sunlit pastel houses behind. Controlled clinical menace, no wounds or monstrous teeth.'),
('recognition_female', 'tf', 4.8, 'Very close frontal view of exact blonde female resident in mint dress, totally flat emotion and direct gaze, bright sunlight, normal human anatomy, no horror makeup.'),
('archive_roof_escape', 't', 5, 'Four anonymous helmeted agents on roof of a LOW pastel commercial building while extraction helicopter approaches overhead, coordinated clone residents gather on street far below, sunny intact town, no firefight.'),
('clone_security_line', 'tmf', 5.5, 'Rows of male and female original clones block a sunny lane with identical empty expressions and straight posture. No weapons or injury; tension from synchronized ordinary humans only.'),
('tissue_observation', '', 6, 'Modern pathology laboratory evidence image: sealed slide carrier, microscope and a monochrome abstract tissue scan on monitor. No surgery, no body parts, no organs, no blood or labels.'),
('same_face_evidence', 'm', 8, 'Exact original male resident in white shirt and brown pants, clinical neutral front/profile evidence framing in a single normal photograph facing slightly sideways, natural human appearance, plain gray laboratory backdrop, no panels.'),
('defended_tower', 'tmf', 10, 'Original clones stand shoulder-to-shoulder around the base of sealed gray tower, each face normal but expressionless, bright pastel town surrounding, distant documentary long lens.')],
6: [
('undercover_clothes', 'm', 1, '1998 archive reconstruction: anonymous undercover male field officer with light-brown hair resembles the male clone but is visibly tired, changing into white 1950s shirt and brown trousers inside clean temporary field cabin. No Ethan.'),
('undercover_house', 't', 2, 'Four undercover adult field officers in 1950s clothes quietly enter a completely empty pastel bungalow, backs to camera and faces discreetly hidden, bright intact town.'),
('undercover_commute', 'tmf', 3, 'One exhausted undercover officer in white shirt and brown pants blends into a rigid procession of exact original male/female clones, natural tiny tension in his gaze, early bright sunlight.'),
('undercover_fatigue', 'm', 4, 'Close-up of an anonymous tired light-brown-haired undercover officer at a bare 1950s office desk, sweat and strained eyes, perfectly straight smiling clone workers blurred behind. NOT Ethan.'),
('undercover_diner', 'tmf', 5, 'Top-down view inside pristine 1950s diner, original clones seated at identical tables simultaneously hold spoons over plain gray food, one undercover officer subtly tense among them, all fully clothed.'),
('lost_identical_houses', 't', 6, 'Anonymous undercover investigator pauses uncertainly at an intersection of visually identical pastel bungalows, no house numbers or signs distinguish them, sunny spotless surreal sameness.'),
('archive_church', 'tmf', 7, 'Sunday morning original male/female clones enter small white suburban church at exact uniform spacing. Architecture identical to town reference, ordinary warm sun, anonymous officer records discreetly.'),
('priest_1998', 'm', 8, 'Inside sparse white church: original male resident face wearing BLACK clerical suit and white collar stands at plain pulpit. Rows of identical fully clothed residents stand motionless facing him, no mystical imagery.')],
7: [
('gray_wall_breach', 't', 1, '1998 reconstruction: a LIMITED breached patch at base of gray central building, dust settling, anonymous helmeted field officers peer through dark opening, all rest of town clean intact under sunlight. No blast or casualties.'),
('flashlight_curve', 'q', 2, 'Inside closed black-metal hall, anonymous field investigator flashlight illuminates only a huge curved portion of opaque BLACK mineral egg shell. Scale conveyed by tiny gloved hand at edge, no cracks or visible body.'),
('egg_full_scale', 'q', 2.5, 'New ultra-wide low view of exact 12m black mineral egg inside dark 15m enclosed metal hall, one tiny fully clothed helmeted adult at base, electrical conduits and overhead work lamps. Egg opaque closed.'),
('old_thermal_console', 'q', 4, 'Anonymous 1998 researcher at a portable thermal instrument beside exact closed black egg, monitor shows only a generic oval heatmap, no visible being in real room, no readable text.'),
('black_power_walls', 'q', 7, 'Detailed view of heavy electrical conduits and temperature sensors attached to BLACK METAL walls around giant closed black mineral egg. No direct wires piercing shell, industrial practical installation.'),
('egg_unknown', 'q', 9, 'Different tight upward side composition of exact closed giant black egg, tiny investigator silhouette at far bottom and high ceiling light, overwhelming scale, no internal form visible.'),
('tower_repaired', 't', 10, 'Central gray tower repaired with fresh matching gray coating and discreet modern monitoring fixture, still all windows opaque gray. Sunny pastel suburban square unchanged, no egg visible outdoors.')],
8: [
('ethan_power_review', 'e', 1, 'Exact Ethan and two adult modern researchers review energy charts on black flat monitors in clean SEALED observation control room. No exterior windows, conventional modern electronics, no retro machinery.'),
('vacant_row_night', 't', 2, 'Night remote camera along a straight row of identical intact pastel bungalows, several formerly empty windows have warm interior lights, most neighbors dark, calm desert night, no people outside.'),
('new_person_window', 't', 4, 'Through a lit bungalow window an unfamiliar adult with short black hair in a modern dark-blue shirt stands inside, distinct face from old cloned residents, no ghost or monstrous traits.'),
('modern_resident', 'tm', 6, 'Sunny town sidewalk: a DIFFERENT-faced ordinary adult man in modern casual shirt, jeans and sneakers walks past an old white-shirt male clone, obvious contrast in eras, both normal human appearance.'),
('ethan_entry_team', 'et', 9, 'Exact Ethan with chest camera and black gloves enters pristine sunny town with exactly TWO support agents wearing charcoal protective gear and helmets with opaque full visors hiding faces, NOT extra Ethan actors.'),
('old_new_same_street', 'tmf', 7, 'Bright pastel street with original identical white-shirt men and mint-dress women alongside a few NEW adult residents with distinct faces in modern jeans and sneakers, neat exact spacing, no children.'),
('ethan_records_new', 'et', 10, 'Exact Ethan stands beside clean pastel bungalow, records a modern-clothed different-faced resident with compact field camera, two opaque-visor support agents farther back, realistic daylight.'),
('new_house_door', 'et', 10.5, 'Ethan examines a freshly active bungalow doorway with measuring instrument, warm interior light despite bright outdoors, same one-story layout, gloved hand on recorder, no forced entry.')],
9: [
('modern_fake_interior', 'et', 1, 'Ethan enters a clean newly active bungalow containing a fake sofa, TV and dining table, all pristine molded plastic, ordinary sunlit residential interior. Exact actor, two visor agents remain outside.'),
('tv_hollow_back', 'e', 3, 'Close evidence photograph: Ethan lifts the back panel of a television SHELL, interior is completely hollow plastic, no electronics, no connectors or power cable, black gloved hands, clean house.'),
('plastic_sofa', 'et', 2, 'Ethan presses gloved fingertip against rigid molded-plastic faux upholstered sofa and a fake dining table, material seam catches daylight, no injury, ordinary suburban room.'),
('blank_phone', 't', 5, 'Close-up unfamiliar adult modern resident holding black smartphone-shaped PLASTIC rectangle with no functioning display and no logo, repeatedly poised finger over flat unlit surface, bright sunny backdrop.'),
('diner_phones', 't', 4, 'In bright pristine 1950s diner a small group of different-faced adult modern residents in casual clothes all stare at nonfunctional black plastic phone models instead of eating, old decor contrasts modern gestures.'),
('crosswalk_no_signal', 'tmf', 5.5, 'High angle of town crosswalk with NO traffic-light hardware anywhere, old male/female clones and distinct modern adult residents step into road at exactly same moment, sunny clean bungalows.'),
('ethan_observation', 'et', 6, 'Ethan discreetly records coordinated residents at sunny street corner, exact actor guarded expression, black gloves and camera, pristine artificial lawn in foreground.'),
('resident_sees_camera', 'et', 9, 'An unfamiliar adult modern resident turns normal neutral face toward Ethans field camera while all other adults in background turn simultaneously, exact Ethan foreground profile, no monster changes.'),
('ethan_gray_direction', 'et', 12, 'Ethan looks from field-camera display toward the sealed gray central tower at end of immaculate sunny street, two masked support agents behind, tense decision, no gloomy ruins.')],
10: [
('sunday_church_current', 'etmf', 1, 'Ethan and two opaque-visor support agents observe from outside square as original clone residents and distinct modern residents walk into small white church, intact bright Sunday morning town.'),
('church_motionless', 'mf', 2, 'Interior sparse white 1950s church: identical original male/female clones stand still in rigid rows, a few distinct modern adults among them, no ornate symbols or supernatural manifestations.'),
('priest_current', 'm', 3, 'Exact original male face in black clerical suit and white collar at simple white church pulpit, calm expression, rows of residents blurred behind, no speaking text or glowing eyes.'),
('bow_simultaneously', 'mf', 3.5, 'Wide view from church side aisle, every original cloned resident bows head at exactly the same angle, synchronized orderly body language, ordinary bright church lighting.'),
('church_wall_clock', '', 4, 'Close photograph of plain 1950s analog church wall clock, clean white plaster around it, exact time graphics will be handled in editing, no fancy ornaments or signs.'),
('no_one_leaves', 'mf', 5, 'Church exit doors open into bright sunshine but every original cloned resident remains absolutely still in place facing same direction, uncanny complete stillness, normal human faces.'),
('priest_turns_tower', 'tm', 6, 'Profile of exact priest in black clerical suit turning gaze through open church doors toward opaque gray tower across sunny town square, white church walls remain consistent.'),
('square_looks_tower', 'tmf', 7, 'High wide view of central sunny square, all original and modern adult residents have turned together toward the same sealed gray tower, pastel buildings and artificial green lawns intact.'),
('control_alert', 'e', 8, 'Modern WINDOWLESS observation control room, exact Ethan appears only as small live field feed on monitor while two different adult technicians react to amber alarm lamps and graphs, no legible text.')],
11: [
('ethan_observation_access', 'et', 1, 'Ethan and two fully opaque-visor support agents enter an approved reinforced observation doorway at base of central gray tower, architecture consistent, daylight outside and dark metallic interior beyond.'),
('ethan_egg_scale', 'eq', 2, 'Ethan tiny beside exact 12m closed opaque black mineral egg inside enclosed black-metal hall. Exact actor remains normal 1.85m height, charcoal jacket and black gloves. Vast egg nearly reaches 15m ceiling.'),
('thermal_equipment_current', 'eq', 3, 'Ethan checks modern thermal instrument and scientific stability sensor on tripod beside exact black egg, screen only generic oval heatmap, no internal body seen directly, clean black-metal hall.'),
('ethan_shell_inspect', 'eq', 4, 'Close profile of exact Ethan looking up at black mineral shell while a portable sensor rests close without piercing it, slight anxiety conveyed by eyes, practical amber work light, shell completely closed.'),
('hand_scan_monitor', 'e', 5, 'Ethan watches instrument monitor showing a schematic abstract orange shape rather than any visible anatomy, dark enclosed observation booth and black metal wall, no direct image of inner being.'),
('ethan_watch', 'e', 7, 'Extreme detail of Ethans LEFT black analog wristwatch beside a modern handheld sensor with abstract time display, black shirt cuff and glove, dark metallic interior. Keep realistic hands and ordinary watch geometry.'),
('town_moves_tower', 'tmf', 8, 'Overhead remote view of sunny town square: hundreds of normal-faced original clones and distinct modern adults move calmly along all streets toward gray tower, synchronized spacing, no running or screaming.'),
('support_alarm_reaction', 'eq', 11, 'Ethan turns away from exact closed giant black egg toward exit, two charcoal agents with opaque helmet visors prepare to withdraw, emergency amber light inside enclosed black-metal hall, no body or cracks.')],
12: [
('exit_observation', 'et', 1, 'Ethan and exactly two opaque-visor support agents emerge from approved gray tower observation door into sunlit square, all three moving urgently, same actor identity and outfits.'),
('roads_full_residents', 'tmf', 2, 'Wide sunny central square, every approach road fills with ordinary-faced clones and distinct modern adults walking at identical pace toward foreground. No monsters, no violence, architecture intact.'),
('old_new_uniform_pace', 'tmf', 3, 'Low lateral shot of matching black shoes and modern sneakers advancing together at same stride length, old white-shirt brown-trouser clones and modern adults, bright clean pavement.'),
('ethan_looks_back', 'etmf', 5, 'Ethan glances back while withdrawing with two opaque-visor agents, a wall of normal-faced old clones and modern residents approaches behind, sunlight and clean pastel facades.'),
('resident_chorus', 'tmf', 5.5, 'Close row of exact original male and female cloned faces with neutral expressions and subtly parted lips, other modern adults behind, coordinated unnerving recognition, no distortion or scream.'),
('surveillance_emergency', '', 6, 'Modern sealed observation control room with overhead monitoring mosaic of bright pastel suburban streets and amber warning lamps, technician hands on controls, abstract displays only.'),
('ethan_helps_agent', 'et', 6.5, 'Ethan grips the forearm of a stumbling opaque-visor support agent and pulls him upright while second opaque-visor agent covers withdrawal, clean sunny suburban lane, no injuries or gunfire.'),
('escape_aerial', 'etmf', 7, 'High oblique view: Ethan and two charcoal agents move toward black modern support SUV near desert edge while large coordinated resident crowd fills pastel town streets behind, no other agents or victims.'),
('suv_pickup', 'et', 7.5, 'Black modern SUV door open on sunny town outer road, Ethan helps opaque-visor support agents aboard, actor determined, safe orderly extraction, no collisions or attacks.'),
('boundary_stop', 'tmf', 8, 'Exactly straight town boundary: hundreds of normal-faced old clones and modern adults stand motionless at the edge of green artificial grass where red desert begins, every person stopped at same line.'),
('residents_watch_vehicle', 'tmf', 9, 'View from rear of departing black SUV toward a silent straight line of original male/female clones and modern adults staring after it at town boundary, bright Arizona desert sky, no pursuit.'),
('ethan_safe_suv', 'e', 11, 'Inside moving black modern SUV in ordinary Arizona desert, Ethan sits safely beside two masked support agents, looks at recovered camera data, face fatigued and focused, no direct speech.')],
13: [
('ethan_final_report', 'e', 1, 'Ethan writes final field report at desk in clean modern WINDOWLESS observation post, black flat monitor and evidence recorder, same exact face, no external town through office windows.'),
('behavior_analysts', '', 2, 'Two adult researchers in modern sealed analysis room compare ordinary city pedestrian footage and bright pastel suburban resident footage on separate black flat monitors, abstract timestamp bars no readable digits.'),
('town_modern_commuter', 't', 3, 'NEW different-faced adult town resident in pale-blue modern shirt, dark jeans and sneakers looks at blank plastic phone while waiting at immaculate pastel-suburb crosswalk, normal face and posture.'),
('city_commuter_later', '', 5, 'Realistic PRESENT-DAY ordinary American city street with asphalt crosswalk, office storefronts and diverse adult commuters. One adult in pale-blue shirt and dark jeans stands in same phone-viewing pose, no 1950s town architecture, no desert.'),
('ethan_timestamps', 'e', 4, 'Ethan closely studies two modern surveillance timelines on flat monitor, ordinary clean control room, exact actor expression becoming tense, no legible generated numbers.'),
('city_waiting_signal', '', 6, 'Present-day ordinary American urban pedestrian crossing, diverse adult commuters stand at curb; walk signal is green yet a SMALL SUBGROUP remains still while ordinary pedestrians cross around them. Real city, not pastel suburb.'),
('city_heads_turn', '', 7, 'Different angle of same ordinary modern city crossing: a small subgroup of fully clothed ordinary adults simultaneously turns heads toward overhead surveillance camera while other citizens continue walking normally, no monsters or overt reveal.'),
('city_identical_smiles', '', 8, 'CCTV viewpoint of ordinary modern urban intersection: a small subgroup of otherwise ordinary adult commuters looks up toward camera with synchronized subtle smiles, other citizens ignore them. Daylight, no identity explanation or supernatural effects.'),
('egg_final_unresolved', 'q', 8.5, 'Final detail of same CLOSED opaque black mineral egg in dark black-metal chamber, slight tension suggested through sensor lamp and fine falling dust, NO cracks, NO birth, NO visible identity or anatomy inside.'),
('city_final_watch', '', 10, 'Final cold surveillance-like angle above ordinary contemporary American crosswalk. A few normal fully clothed adults remain looking directly toward camera while everyday city life flows around them; subtle identical smiles, no definitive identity or monster reveal.')]
}
photos = []
for scene, items in plans.items():
    for order, (name, role_keys, line, description) in enumerate(items, 1):
        refs, instructions = [], []
        for key in dict.fromkeys(role_keys):
            stem, instruction = roles[key]
            refs.append('references/' + stem + '_01.png')
            instructions.append(f'Input image {len(refs)} provides {instruction}')
        archive = 'Archive reconstruction: 1997/1998, different field officers, NEVER Ethan. ' if 3 <= scene <= 7 else ''
        prompt = common + ' '.join(instructions) + ' ' + archive + description
        photos.append({'scene': scene, 'order': order, 'line': line, 'name': name, 'roles': role_keys, 'references': refs, 'type': 'photo', 'description': description, 'prompt': prompt, 'image': f'images/s{scene:02d}_{order:02d}_{name}_01.png'})
(root / 'prompts/photo_plan_01.json').write_text(json.dumps({'tool': 'built-in image_gen', 'common_prompt': common, 'photos': photos}, ensure_ascii=False, indent=2), encoding='utf-8')
print('FIELD FILES 4화 실사 장면 설계하는 단계 :: ', len(photos), flush=True)
