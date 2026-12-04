import json
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6824'
common = 'Use case: photorealistic-natural. ONE NEW full-bleed 16:9 live-action cinematic documentary still, photorealistic skin, hair, fur and practical sets. No collage, panels, black bars, captions, readable lettering or watermarks. Only story-required insignia may appear when explicitly requested. No gore, open wounds, exposed tissue or nudity. Bottom 15 percent quiet for subtitles. Nobody speaks or mouths narration. Do not copy reference composition; create the stated new angle and action. '
roles = {
    'e': ('character_master_01.png', 'ONLY exact ETHAN_COLE_FA027 actor identity: 27-year-old clean-shaven white man, dark brown short hair, blue-gray eyes, left eyebrow scar. Charcoal field jacket, black shirt/cargo pants/boots, black watch LEFT wrist, earpiece RIGHT ear. Black gloves in field. Never swap his face with another man.'),
    'n': ('nora_master_01.png', 'ONLY exact NORA_ELLIS_FR026 actress identity: 26-year-old white British woman, emerald GREEN eyes, dark chestnut LOW ponytail, small mole below HER RIGHT eye. NAVY jacket, gray technical shirt, black cargo pants/boots/gloves, silver-rim black watch RIGHT wrist, earpiece LEFT ear. An equal investigator, not an assistant. Preserve her exact face.'),
    'c': ('caleb_master_01.png', 'ONLY exact CALEB REED human identity: 33, short black hair, brown eyes, short dark beard, DARK GREEN ranger jacket and BROWN canvas work trousers. Distinct from Ethan. No human-form collar.'),
    'b': ('black_wolf_master_01.png', 'ONLY exact fully transformed CALEB, 2.7m bipedal black/dark-brown werewolf with golden eyes, elongated wolf muzzle, broad chest, long arms/black claws/digitigrade legs. Torn dark-green ranger jacket and brown-trouser remnants. NO neck collar. Keep scale merely 1.45 times adult human, not building-sized.'),
    'g': ('silver_wolf_master_01.png', 'ONLY exact SECOND 2.7m SILVER-GRAY werewolf, golden eyes, old notch on LEFT ear, BLACK identification collar with white SCP emblem. No green ranger clothing. Clearly different from black Caleb.'),
    'h': ('handler_master_01.png', 'ONLY exact unnamed pale 45-year-old handler, slicked black hair, subtle dark red irises, black long coat. Human-looking calm expression. No fangs, no blood, no cape; identity is not visually explained.'),
    'f': ('facility_master_01.png', 'ONLY same forest maintenance-station architecture: green-roofed timber/concrete two-story workshop, steel vehicle door, right-side 3-window observation annex, heavy sliding emergency shutter, dark green ranger pickup, conifer forest and Montana mountains. Intact before breach; damage only when explicitly requested.'),
    'a': ('ep02_ethan_window_archive_01.png', 'ONLY archival EP02 evidence: another Ethan with torn right jacket sleeve standing behind upstairs window in a weathered pale-gray wooden house. Display on a physical monitor as OLD recorded footage, never as the actual present-day location.'),
    's': ('scp_logo_01.png', 'ONLY exact original white three-arrow SCP circle mark for the small collar identification plate when requested. No extra lettering.')
}
plans = {
1: [
('moon_montana', '', 1, 'Wide cold moonlit Montana conifer valley and small distant mountain settlement. Huge natural full moon above forested ridge, realistic wilderness, no futuristic or desert scenery.'),
('ranger_vehicle', 'f', 2, 'One month earlier crime-scene reconstruction: abandoned dark-green ranger pickup on a pine forest road with a shattered side window, parked near maintenance station. No body or attacker visible.'),
('claw_roof_evidence', 'f', 3, 'Macro evidence photo of deep four-claw scrape tracks through ranger vehicle roof paint, bent metal and broken glass at edge, flashlight illumination, no blood or body parts.'),
('police_search', 'f', 4, 'Anonymous Montana police officers with flashlights search between tall pine trees beside ranger truck at night, all faces discreetly obscured, no Ethan or Nora, no visible violence.'),
('unidentified_forest_shape', 'f', 4.5, 'Distant unidentified 2.7m upright wolf-human silhouette passes behind pine trunks, backlit by moonlight; no face, no recognizable clothing, cannot identify as Caleb. Police flashlights far away.'),
('covered_body_tracks', '', 5, 'Dawn forensic woodland scene: a HUMAN-SIZED body is completely covered by an opaque white sheet in far middle distance. Huge unusual footprints in damp earth dominate foreground. No exposed anatomy, injury or blood.'),
('black_hair_evidence', '', 5.5, 'Close forensic gloved hands seal several coarse black hairs into a clear evidence vial on portable case, subdued morning light and blurred pine forest, no labels or human remains.')],
2: [
('ethan_mountain_road', 'e', 1, 'Ethan drives black modern SUV along winding Montana forest mountain road, interior three-quarter view showing exact actor face, ordinary realistic driving, cold overcast morning.'),
('temporary_clinic', '', 2, 'Exterior of ordinary regional Montana clinic temporarily secured for field investigation, low modern concrete-and-timber building amid conifers and distant mountains, no readable signage.'),
('ethan_next_case', 'e', 3, 'Ethan at modern clinic workstation closes a file showing a small pastel suburban surveillance thumbnail and opens new blank case folder. Ordinary sealed modern office, exact actor, no generated text.'),
('nora_first_back', 'n', 4, 'Nora seen from behind at clean temporary biology lab microscope, dark chestnut low ponytail and navy jacket over gray shirt, silver-rim black watch RIGHT wrist. Cool natural window light, one woman only.'),
('nora_turns', 'n', 5, 'First close three-quarter introduction of exact Nora turning from microscope toward doorway, clear emerald eyes and mole below HER RIGHT eye, alert independent expression, modern field lab.'),
('first_handshake', 'en', 6, 'Ethan and Nora meet for FIRST time inside temporary modern lab and shake hands formally, professional neutral expressions, keep exact separate actor faces and distinct charcoal/navy jackets. No romantic pose.'),
('nora_green_eyes', 'n', 6.5, 'Natural close portrait of Nora listening thoughtfully, emerald green eyes and right-under-eye beauty mark clearly visible, chestnut low ponytail, understated makeup, navy field jacket. Modern laboratory background.'),
('personnel_ids', 'en', 7, 'Close tabletop evidence view: Ethan and Nora place two plain Foundation ID cards beside recorder and microscope, portraits match separate actors, all card text blank/unreadable for later typesetting. Distinct left/right wrist watches.'),
('nora_hair_analysis', 'n', 8, 'Nora actively examines coarse black hair under microscope and records findings on modern tablet, gray shirt and navy jacket, exact actress, grounded contemporary temporary lab.'),
('joint_first_findings', 'en', 9, 'Nora leads Ethan through two forensic images on flat monitor, coarse hair structure and abstract human genetic diagram, two equal investigators concentrating, correct identities, no text or actual DNA sequence.')],
3: [
('covered_exam_room', '', 1, 'Modern examination room with a completely SHEET-COVERED adult-sized form on gurney, microscope and forensic equipment, no visible anatomy or violence, cool clinical lighting.'),
('nora_thomas_records', 'n', 3, 'Nora compares an anonymous 39-year-old dark-haired mans evidence portrait with coarse black hair microscope image on monitor. Keep the portrait clearly different from Ethan and Caleb, no readable lettering.'),
('genetic_match_review', 'en', 4, 'Ethan and Nora study side-by-side abstract genetic similarity charts at a modern flat monitor, serious professional expressions, Nora indicates matching pattern without actual gene sequence.'),
('night_camera_wolf', '', 6, 'Monochrome night surveillance reconstruction of distant upright wolf-human creature collapsing between forest trees, identity and clothing unreadable, non-graphic fall, no injury shown.'),
('night_camera_return', '', 7, 'A DIFFERENT later surveillance still from same woodland event, smaller ambiguous fur-covered figure curled on forest floor, deep shadows hide body details, no gore or nudity. It is neither identifiable Caleb nor Ethan.'),
('human_shadow_return', '', 8, 'Final monochrome surveillance reconstruction: distant adult HUMAN-sized silhouette lies motionless beneath heavy shadow and opaque torn outdoor fabric. No exposed body parts, no identifiable face or nudity.'),
('site_position_comparison', '', 9, 'Dawn evidence view of an empty woodland patch with forensic markers and clear large footprints beside a normal boot impression, no body, match location of night event.'),
('nora_reversion_hypothesis', 'n', 11, 'Nora writes a careful observation note while studying the night camera frame on modern monitor, exact emerald-eyed face, navy jacket, no legible writing.'),
('joint_unanswered_cause', 'en', 12, 'Ethan and Nora silently face monitor with anonymous human portrait and an indistinct werewolf silhouette, restrained concern, independent equal investigators, ordinary clinical setting.')],
4: [
('mountain_town_records', 'e', 1, 'Ethan compares missing-person folders at small Montana forest-service office, wood walls and pine valley outside window, exact actor, no clear personal data or readable lettering.'),
('nora_family_files', 'n', 2, 'Nora reviews old family relationship records and archived medical papers in field office, precise professional concentration, exact actress, pages unreadable.'),
('cabin_approach', 'enc', 3, 'Ethan and Nora approach Calebs same weathered Montana log cabin; Caleb stands guarded just inside doorway, exact three distinct actors, green ranger jacket contrasts charcoal and navy.'),
('caleb_window', 'c', 4, 'Caleb peers warily through log-cabin window toward investigators outside, same black hair, brown eyes and beard, dark-green ranger jacket, ordinary human appearance.'),
('caleb_family_evidence', 'enc', 5, 'Caleb lays old family photographs and medical notebooks across cabin table as Ethan and Nora examine them, nobody speaking, three distinct identities and correct jackets.'),
('old_moon_journal', '', 6, 'Macro of decades-old handwritten family notebook open beside lunar phase sketches, many red circles marking full moons, all actual writing indistinct, rough cabin tabletop and warm lamp.'),
('caleb_consent_sample', 'nc', 11, 'Nora prepares a sealed cheek-swab collection kit with Calebs calm consent at cabin table. No invasive procedure, needles or blood; actors exact, clinical care and natural guarded trust.'),
('inherited_case_shift', 'en', 12, 'Ethan and Nora examine family evidence in SUV with pine-covered Montana slope beyond, professional serious looks, no overt romance and no extra actors.')],
5: [
('nora_transmits_sample', 'n', 1, 'Nora sends encrypted lab results from clean modern field laboratory workstation, sealed sample tray and microscope, no actual scientific sequence or legible data.'),
('joint_chromosome_display', 'en', 3, 'Nora and Ethan look at a flat monitor with schematic 23 chromosome pairs, one pair highlighted in purple, no actual gene sequence, clear professional diagnostic context.'),
('nora_internal_database', 'n', 6, 'Nora searches restricted Foundation genetics database on tablet at modern lab bench, serious exact face, screen abstract clinical records without letters.'),
('ethan_access_blocked', 'e', 7, 'Ethan sees a restricted-access panel on modern laptop, screen a plain dark rectangle and subtle red indicator for later accurate graphic labels, no generated readable text.'),
('nora_level3_access', 'en', 8, 'Nora uses her own identification credential at monitor while Ethan observes, clear equal authority and initiative, exact faces and correct gray/navy vs black/charcoal clothing.'),
('known_anomaly_realization', 'en', 12, 'Close side view of Ethan and Nora realizing Foundation already has a classified file, monitor cool light on their faces, no exposed contents or readable text.')],
6: [
('montana_sunset', 'f', 1, 'Different wide dusk view over closed forest maintenance station and Montana conifers, low orange horizon and full moon beginning to rise, ordinary intact buildings and damp concrete yard.'),
('caleb_family_photo', 'c', 2, 'Caleb alone in log cabin holds old family photograph with worried expression, exact beard/black hair/green ranger jacket, warm lamp against cold twilight window.'),
('caleb_written_warning', 'c', 3, 'Close Caleb hand leaves a folded warning note on cabin table beside moon diary, blank paper area for exact words to be added later, green sleeve, no readable generated writing.'),
('caleb_self_isolation', 'cf', 4, 'Human Caleb enters intact forest-maintenance workshop through steel door of his own accord, green ranger jacket and brown trousers unchanged, lone cautious figure at twilight.'),
('joint_observation_setup', 'enf', 5, 'Ethan and Nora set portable monitoring equipment in RIGHT-side three-window observation annex, intact layout, moonlit maintenance workshop visible through glass, no injuries yet.'),
('ethan_support_request', 'e', 6, 'Ethan requests field support using earpiece while viewing status panel on tablet inside observation annex, composed exact face, no spoken dialogue or legible text.'),
('nora_canceled_dispatch', 'n', 7, 'Nora studies a suddenly changed dispatch screen on modern tablet, calm but suspicious expression, amber indicator and no named sender, portable biology kit on table.'),
('full_moon_over_station', 'f', 8, 'Ground-level night view of intact workshop and observation annex under full moon, cold blue light and practical warm lamps, closed heavy steel door, tension without ruins or shaking.'),
('caleb_heart_monitor', 'cf', 9, 'Caleb in human form inside workshop with a noninvasive wearable heart sensor, breathing strained, green jacket and brown trousers intact, ordinary workshop lights, anonymous screen graph for later overlay.')],
7: [
('transform_01_human', 'cf', 1, 'TRANSFORMATION STAGE 01 of 10. Caleb entirely HUMAN, exact original face, brown eyes, black hair and beard, intact dark-green ranger jacket and brown trousers, standing inside maintenance workshop. No wolf features yet.'),
('transform_02_distress', 'cf', 1.35, 'TRANSFORMATION STAGE 02. Same HUMAN Caleb and intact clothes in same workshop. Braced gloved-free hands on workbench, strained expression and irregular breath, no blood, no bodily tearing, no wolf muzzle or fur yet.'),
('transform_03_golden_eyes', 'c', 2, 'TRANSFORMATION STAGE 03. Extreme close-up of exact HUMAN Caleb eyes and upper face: brown irises have turned GOLDEN, black hair and short beard still human, no wolf muzzle or fur, no glow beams. Cold workshop light.'),
('transform_04_fingers', 'cf', 3, 'TRANSFORMATION STAGE 04. Close-up Caleb hands emerging from dark-green jacket cuffs: fingers visibly longer and nails become BLACK CLAWS, still intact skin and ordinary five-finger anatomy, no injury or gore. Same workbench and light.'),
('transform_05_chest', 'cf', 3.6, 'TRANSFORMATION STAGE 05. Calebs shoulders and rib cage enlarge beneath still mostly intact green jacket, taut seams, human face still recognizable with golden eyes and clenched expression. No full wolf yet, no exposed tissue, clothing fully covers body.'),
('transform_06_muzzle', 'cf', 5, 'TRANSFORMATION STAGE 06. Non-graphic prosthetic-style intermediate Caleb face: still recognizable black hair and short beard but jaw/nose have elongated into a SHORT PARTIAL wolf muzzle, golden eyes, facial skin intact and some dark fur. Not fully transformed yet, green jacket stays on.'),
('transform_07_fur', 'cbf', 6, 'TRANSFORMATION STAGE 07. Caleb midway to black werewolf: coarse BLACK/DARK BROWN fur grows over neck, forearms and back, partly lupine face, enlarged long arms. Green ranger jacket strained but present. Covered body, no exposed flesh or open injury. One creature only.'),
('transform_08_clothing', 'cbf', 6.5, 'TRANSFORMATION STAGE 08. Enlarged Caleb nearly black werewolf tears clothing at seams through size increase, DARK GREEN fabric remnants hang on shoulders/upper arms and BROWN trouser remnants at hips. Entire body covered in fur, no nudity or exposed intimate anatomy, no wounds.'),
('joint_transform_witness', 'enf', 7, 'Ethan and Nora stand in observation annex staring through reinforced glass at offscreen transformation, both exact faces tense and still, no injuries yet, instruments reflected in glass.'),
('transform_09_rising', 'bf', 8, 'TRANSFORMATION STAGE 09. Full black/dark-brown werewolf Caleb crouches then begins rising to 2.7m inside ordinary workshop. Same green jacket and brown trouser remnants, golden eyes and long black claws, fully fur covered, no collar.'),
('transform_10_complete', 'bf', 8.5, 'TRANSFORMATION STAGE 10. Caleb fully transformed stands upright and faces surveillance camera, exact black werewolf reference, golden eyes, massive humanlike chest, wolf muzzle, long clawed arms, 2.7m beside 2.3m door, green/brown torn clothes, no collar.'),
('nora_mass_measurement', 'nf', 9, 'Nora independently records changing mass/size readings at portable measuring console in observation annex, exact emerald eyes and right-eye mole, navy/gray outfit, professional focus, no actual readable measurements.'),
('wolf_ceiling_scale', 'bf', 10, 'Different low side view of fully transformed black Caleb rising toward workshop ceiling crossbeam, standard-size equipment demonstrates 2.7m body scale, realistic dark fur and claws, remnants unchanged, no injury.'),
('remote_and_window', 'enbf', 11, 'Single natural photograph: Ethan and Nora beside a portable live monitor showing black werewolf, while actual same black creature is visible beyond observation glass in background. No collage or artificial split screen, identities and scale consistent.'),
('complete_wolf_side', 'bf', 12, 'New profile documentary still of fully transformed black Caleb in workshop, digitigrade legs and elongated arms clear, green remnants and brown cloth persist, lost human reasoning conveyed by feral posture, no gore.'),
('wolf_turns_camera', 'bf', 13, 'Black Caleb abruptly turns wolf muzzle toward a small wall surveillance camera, golden eyes and rough fur sharply defined, action frozen without camera blur, same workroom and clothing remnants.')],
8: [
('wolf_strikes_frame', 'bf', 1, 'Black Caleb drives long clawed arm against steel enclosure support inside workshop, metal bending, no humans struck, no blood. Full body and original green/brown remnants remain consistent.'),
('bending_steel', 'bf', 2, 'Close detail of huge black-furred claw hand bending steel frame, cracked concrete beside it, practical sparks faint and no flames, realistic force, no victims or injury.'),
('nora_capacity_readings', 'nf', 3, 'Nora checks rapid changes in field instrument graphs inside observation annex, exact face composed but tense, observation glass still intact for this moment, no injury yet.'),
('annex_warning_lights', 'enf', 4, 'Ethan and Nora prepare withdrawal as amber warning lamps illuminate observation annex, same interior equipment and three-window layout, both alert, no injury yet.'),
('wolf_breaches_workshop', 'bf', 5, 'Black Caleb forces steel workshop door outward into concrete yard, damaged metal and dust, 2.7m body clear against doorway, green remnants, no humans in direct contact.'),
('annex_glass_falls', 'enf', 5.5, 'Observation annex windows fracture from an offscreen impact, dust and glass falling away from Ethan and Nora as they duck. No wounds shown, frozen practical debris, camera stable.'),
('nora_blocked', 'nf', 6, 'Nora trapped behind a fallen light steel beam and equipment case at annex exit, her LEFT jacket shoulder scuffed, no blood or open wound. She remains conscious and tries to free herself, not helplessly posing.'),
('ethan_reaches_nora', 'enf', 7, 'Ethan reaches across fallen annex debris and grips Noras RIGHT forearm to pull her away from danger, Nora actively braces and moves. Correct separate faces, all clothing on, no romantic embrace.'),
('ethan_pulls_clear', 'enf', 7.5, 'Different wider angle of Ethan pulling conscious Nora behind intact concrete divider, she cooperates using own footing, LEFT navy shoulder torn/scuffed, Ethan still uninjured. Dust and damaged annex behind.'),
('claws_destroy_wall', 'bf', 8, 'Black werewolf hand rips into the EMPTY observation wall where investigators had stood, broken plaster and metal only, no people struck and no gore, green sleeve scraps remain.'),
('joint_safe_alcove', 'enf', 8.5, 'Ethan shields Nora behind concrete service alcove, both crouched but capable, her LEFT shoulder scuffed and sore, he has no right-arm injury yet. Tension through eye contact, no overt romance.'),
('nora_injury_check', 'enf', 9, 'Nora checks her LEFT shoulder through scuffed navy jacket fabric while Ethan watches access route, minor injury implied without blood, she is conscious and professionally calm.'),
('nora_saves_data', 'nf', 10, 'Nora retrieves damaged recorder and saves measurements to sealed portable drive despite sore LEFT shoulder, exact right-under-eye mole and navy outfit, scientific initiative amid damaged annex.'),
('ethan_locates_wolf', 'ef', 11, 'Ethan cautiously peers around maintenance-station concrete corner toward creature offscreen, uninjured right arm and black glove, alert blue-gray eyes, rain beads and cold light.'),
('joint_stance_after_rescue', 'enf', 12, 'Ethan and Nora stand back from damaged station assessing escape options, both exact identities, Nora left shoulder scuff, he remains uninjured, restrained trust conveyed by brief glance.'),
('wolf_in_yard', 'bf', 12.5, 'Black Caleb prowls concrete yard beside damaged workshop, ordinary dark-green pickup for 2.7m scale, green/brown clothing remnants and no collar, no humans nearby.'),
('nora_hears_howl', 'nf', 13, 'Nora turns toward pine forest with alert emerald eyes as a second distant howl is implied, LEFT shoulder scuffed, portable recorder held securely, no creature yet visible.'),
('forest_second_eyes', 'f', 13.5, 'Two distant golden eye reflections appear between pine trunks beyond maintenance station, silver fur barely hinted in deep shadow. No revealed face or attack, eerie cool moonlit forest.')],
9: [
('silver_emerges', 'gf', 1, 'Second SILVER-GRAY werewolf steps from pine forest toward damaged maintenance yard, exact torn LEFT ear and black ID collar, gold eyes, distinguishable from black Caleb, full body 2.7m.'),
('silver_ear_collar', 'gsf', 2, 'Close documentary detail of silver-gray werewolf head and collar: healed notch on HERALDIC SUBJECT LEFT ear, black center ID plate with exact WHITE three-arrow SCP mark, natural coarse gray fur and gold eyes, no blood.'),
('wolves_face_off', 'bgf', 3, 'Black Caleb with torn green/brown ranger fabric faces a separate silver-gray collared werewolf across concrete yard, both 2.7m, opposite fur colors unmistakable. No people between them.'),
('wolves_collision', 'bgf', 3.5, 'Two distinct werewolves collide shoulder-to-shoulder in maintenance yard, black green-clothed Caleb versus silver-gray collared left-ear-notched opponent. Powerful motion frozen sharply, no bite penetration, blood or gore.'),
('pine_tree_falls', 'bgf', 4, 'Wide scene of small pine trunk knocked down beside workshop during two-werewolf struggle, damaged empty ranger pickup nearby, no people crushed or injured, creature colors and collars distinct.'),
('nora_regeneration_observes', 'nbf', 5, 'Nora observes black Caleb through portable field camera from concrete cover, LEFT shoulder scuff present, scientific focus. Minor fur scuffs on creature only, no open wounds or anatomy.'),
('caleb_fur_scuffs', 'bf', 5.5, 'Close clinical evidence-style view of black werewolf forearm fur with shallow scuffs and torn green sleeve, skin not exposed and no blood. Suggest different repair rates through markings, no magical glow.'),
('nora_records_limit', 'nf', 6, 'Nora marks two separate injury observations on a field tablet, calm analytical exact face, LEFT shoulder sore/scuffed, abstract screen only, damaged workshop behind.'),
('ethan_cut_off', 'ef', 7, 'Ethan is isolated behind a fallen steel frame at workshop service passage, visible RIGHT forearm sleeve torn and minor injury implied without blood, conscious and trying to move debris, black watch remains LEFT wrist.'),
('nora_spots_ethan', 'enf', 8, 'Nora notices Ethan trapped across damaged service corridor and moves decisively toward emergency shutter control, his RIGHT sleeve torn, her LEFT shoulder scuffed. Neither unconscious, no gore.'),
('nora_hits_emergency', 'nf', 8.5, 'Nora firmly operates large emergency shutter lever with RIGHT hand, navy sleeve and silver-rim watch RIGHT wrist visible, LEFT shoulder sore, intense exact face. No legible control lettering.'),
('shutter_between_wolf', 'ebf', 9, 'Heavy steel emergency shutter drops BETWEEN injured-right-arm Ethan and black werewolf, preventing contact. Ethan on safe side, black fur/claws beyond opening, no limbs severed or crushed.'),
('nora_guides_ethan', 'enf', 9.5, 'Nora actively supports Ethans injured RIGHT forearm and guides him to safe alcove, he walks under own strength, both normal adults, left-shoulder/right-arm continuity clear, no romance pose.'),
('ethan_right_arm', 'ef', 10, 'Close detail of Ethans RIGHT forearm with torn charcoal sleeve and clean temporary pressure cloth, no visible wound or blood, left black analog watch seen on OTHER wrist, appropriate realistic minor injury.'),
('nora_left_shoulder', 'nf', 11, 'Nora checks LEFT shoulder under scuffed navy jacket while remaining alert, injury implied by fabric and guarded movement, no exposed tissue. Her right-side beauty mark and right wrist watch stay correct.'),
('mutual_status_check', 'enf', 12, 'Ethan and Nora quickly check each others condition behind closed steel shutter, exact independent faces, his RIGHT arm injured and her LEFT shoulder scuffed, restrained trust without kiss or embrace.'),
('ethan_notices_device', 'egf', 13, 'Injured-right-arm Ethan sees the silver-gray creature collar through a narrow protected window, alert recognition in eyes; silver fur and black collar distinct, no one directly attacked.'),
('collar_scp_reveal', 'gs', 14, 'Extreme clear close-up of BLACK collar plate against SILVER-GRAY neck fur, EXACT white SCP circular three-arrow mark from input reference, no lettering or other badge. Old left ear notch partly at upper edge.'),
('joint_logo_recognition', 'enf', 15, 'Ethan and Nora share a tense realization while looking at silver-creature collar footage on recorder, right-arm and left-shoulder injuries remain, no disclosure of handler identity yet.')],
10: [
('three_black_vehicles', 'f', 1, 'Exactly THREE unmarked modern BLACK tactical SUVs arrive outside damaged Montana forest maintenance station at night, cool headlamps through ground mist, no creature in front of vehicles.'),
('omega_team_arrives', 'f', 2, 'Anonymous Foundation tactical personnel in black gear and opaque helmet visors exit three SUVs, small blank unit patches on shoulders for accurate later labels, weapons lowered, no shooting.'),
('handler_steps_out', 'hf', 3, 'Exact pale black-coated handler steps from SUV without helmet or protective equipment, slick black hair and subtle dark-red irises, composed ordinary human-looking face, no fangs.'),
('handler_approaches_wolves', 'hbgf', 4, 'Handler calmly walks between separate black Caleb and silver-gray collared werewolf in damaged yard, realistic human-to-2.7m scale, creatures hesitate, no assault or blood.'),
('handler_red_eyes', 'h', 5, 'Restrained close-up of exact handlers pale human face and DARK RED irises, slicked-back black hair, black coat collar, expression unreadable, no fangs, no glowing beams or overt vampire reveal.'),
('silver_obeys', 'ghf', 5.5, 'Silver-gray collared left-ear-notched werewolf stops and lowers head before calm black-coated handler, plain tactical team remains back, no restraints or violent coercion shown.'),
('caleb_bows', 'bhf', 6, 'Black Caleb in torn dark-green ranger remnants lowers massive wolf head and crouches obediently before handler, same gold eyes and brown trouser scraps, no collar, no injuries shown.'),
('joint_witness_control', 'enf', 7, 'Injured Ethan and Nora watch two creatures obey from safe workshop doorway, exact actor faces shocked but controlled, RIGHT forearm wrap and LEFT shoulder scuff maintained.'),
('nora_control_hypothesis', 'n', 8, 'Nora critically reviews the handlers noncontact control on field camera, exact emerald eyes and mole, left shoulder scuff and navy jacket, no dialogue, no explicit biological claim on display.'),
('two_wolves_transfer', 'bgf', 9, 'Black Caleb and separate silver-gray collared werewolf enter two reinforced transport compartments with lowered heads, black tactical crew in visored helmets observe, no shooting or gore.'),
('omega_shoulder_detail', '', 10, 'Close-up black tactical operative shoulder patch and sleeve under vehicle light, simple small rectangular patch left blank for accurate MTF OMEGA-4 caption. Face fully hidden by helmet, no random emblems.'),
('handler_final_look', 'henf', 13, 'Exact black-coated handler briefly looks toward injured Ethan and Nora near damaged workshop before leaving, cold ordinary human expression and dark red eyes, no fangs or disclosed supernatural identity.')],
11: [
('special_facility', '', 1, 'Large modern secure Foundation mountain biological-management facility at dawn, concrete terraces embedded in pine-covered Montana mountains, conventional modern architecture, no futuristic castle.'),
('joint_transfer_arrival', 'en', 2, 'Ethan and Nora arrive at clean modern restricted facility lobby for handover, his RIGHT forearm pressure wrap visible, her LEFT shoulder scuffed beneath navy jacket, both independent professionals.'),
('werewolf_enclosures', 'bg', 3, 'View through reinforced observation glass inside clean modern facility: several individual separated werewolf enclosures, nearest distinct black green-remnant Caleb and silver-gray collared creature, all safe and non-graphic, human-sized infrastructure proves scale.'),
('human_carriers_medical', 'c', 4, 'Fully HUMAN Caleb in green ranger jacket and brown trousers receives noninvasive medical measurements beside other fully clothed adult carriers in modern clinical room, no wolf traits, no nudity or needles.'),
('handler_training_record', 'hg', 4.5, 'Recorded training-like observation in modern reinforced facility: exact handler directs silver-gray collared werewolf from safe distance, creature follows posture, no combat victims or overt vampire anatomy.'),
('nora_classified_management', 'n', 5, 'Nora uses her own Level3 credential at modern secure terminal, left shoulder scuff, serious independent exact face, screen unreadable dark documents before later correct Thaumiel graphics.'),
('joint_thaumiel_realization', 'en', 7, 'Ethan and Nora examine newly disclosed object-management file on monitor, their facial reactions restrained and serious, injuries consistent, no readable screen text.'),
('old_handler_photo', 'h', 9, 'Evidence photograph on desk showing exact black-coated pale handler in much older monochrome archive setting, unchanged human face and slicked black hair, no fangs, no unrelated identifiable historical events or symbols.'),
('facility_control_gallery', 'hbg', 10, 'Wide controlled modern observation hall: several black-coated human-looking supervisors watch separated black and gray werewolves follow commands behind reinforced glass, no feeding, no gore, clinical hierarchy.'),
('joint_o5_access_denial', 'en', 13, 'Ethan and Nora meet a restricted access panel on modern monitor, two exact faces lit by dark screen, uneasy reconsideration of Foundation, plain clinical room and injury continuity.')],
12: [
('caleb_human_recovery', 'c', 1, 'Caleb fully HUMAN again, same short black hair, beard and brown eyes, lying on modern medical bed in fully covering dark-green patient-approved ranger shirt and brown trousers, awake calm, no wolf features or visible injuries.'),
('caleb_new_wrist_id', 'c', 2, 'Close-up of human Caleb wrist receiving a plain new Foundation management wristband from gloved clinician, no legible number, body fully clothed, no invasive procedure.'),
('ethan_nora_medical', 'en', 3, 'Ethan and Nora in modern clinic after examinations. Ethan BLACK SHIRT with WHITE bandage on RIGHT FOREARM; charcoal jacket on chair. Nora GRAY shirt, small clean medical PATCH over LEFT SHOULDER edge, navy jacket nearby. Ordinary equal adult coworkers, no nudity or romance pose.'),
('nora_adjusts_bandage', 'en', 4, 'Nora carefully adjusts loose clean bandage on Ethans RIGHT FOREARM using gloved hands; both fully clothed in gray and black shirts, her LEFT shoulder medical patch discreet, mutual calm eye contact, no kiss or embrace.'),
('brief_trust_smile', 'en', 6, 'Short natural quiet moment after treatment: Nora gives a restrained small smile as Ethan looks back with gratitude, professional trust, fully clothed, right forearm bandage and left shoulder patch remain, no overt romance.'),
('joint_report_write', 'en', 7, 'Both investigators actively write joint report at modern office table, separate notebooks and laptop, Ethan black shirt/right forearm bandage, Nora gray shirt/left shoulder patch, equal participation.'),
('records_redacted', 'en', 4.5, 'On a modern terminal evidence documents become black redaction bars after submission; Ethan and Nora watch, fully clothed and injuries consistent, no generated readable words.'),
('own_field_notebooks', 'en', 5, 'Ethan and Nora each quietly retrieve their own physical field notebook from table after access denial, measured serious expressions, no secret gesture or added conspiracy object.'),
('trust_institution_changed', 'en', 8, 'Ethan and Nora look through modern clinic corridor toward restricted door, calm mutual trust but institutional uncertainty, back in charcoal/navy jackets over treated injuries, right bandage visible at cuff.')],
13: [
('joint_vehicle_departure', 'en', 1, 'Ethan and Nora leave modern facility and enter same black SUV, charcoal and navy jackets restored, his clean RIGHT forearm bandage visible below cuff, her LEFT shoulder guarded. Quiet professional partnership, no romance pose.'),
('pairing_assignment_monitor', '', 1.5, 'Clean modern administrative monitor and two blank personnel folders beside it, separate adult male/female ID silhouettes, abstract approval timeline only, no readable labels for exact later graphic.'),
('secret_observer_back', '', 2, 'Dark underground office. One unidentified black-coated seated figure seen strictly from behind watches modern monitors with two investigators in forest-facility footage. NO face visible, no identity disclosed, no supernatural anatomy.'),
('ethan_past_case_records', 'e', 3, 'Secret office close angle on monitor displaying archived Ethan portrait and four small abstract case-file thumbnails, investigator reflected only on screen, no actual living Ethan in secret room and no readable words.'),
('ep02_window_monitor', 'a', 3.5, 'A physical modern monitor in dark underground office displays the EXACT archived pale wooden-house window with the other Ethan from reference image. This is OLD surveillance footage within screen. Seated observer only a silhouette, face hidden.'),
('nora_observation_file', 'n', 4, 'Different secret-office monitor shows Noras exact personnel portrait and separate research records as abstract dark panels, no real Nora in office, no legible letters, secrecy without revealing observer face.'),
('joint_pairing_files', 'en', 5, 'Physical monitor shows two separate exact personnel portraits of Ethan and Nora placed side by side with a timeline graphic below, no duplicate faces or romance montage, no readable lettering, dark confidential office.'),
('approval_before_incident', '', 5.5, 'Close shot of secret administrative screen with two distinct date-position markers and authorization stamp-like shape, no specific dates or readable text; native editing will show approval preceding incident.'),
('observer_red_eyes', '', 6, 'Unidentified seated observer barely raises head in deep near-black shadow. ONLY two faint dark-red eye reflections visible; entire face, hair and identity remain completely hidden. No visible fangs, no glowing rays, no extra reveal.'),
('next_phase_terminal', '', 8, 'Final unresolved secret-office terminal with two discreet human personnel thumbnails and a plain final evaluation panel, mostly black screen with dim violet accent, no readable words, no face or purpose revealed.')]
}
photos = []
for sid, items in plans.items():
    for order, (name, keys, line, description) in enumerate(items, 1):
        refs, instructions = [], []
        for key in dict.fromkeys(keys):
            filename, instruction = roles[key]
            refs.append('references/' + filename)
            instructions.append(f'Input image {len(refs)} provides {instruction}')
        continuity = ''
        if ('n' in keys) and (sid >= 9 or sid == 8 and line >= 6):
            continuity += 'Nora has a minor LEFT shoulder injury, visible only as scuffed/torn navy fabric and guarded posture; no blood. '
        if ('e' in keys) and (sid >= 10 or sid == 9 and line >= 7):
            continuity += 'Ethan has a minor RIGHT forearm injury; keep right sleeve scuffed and a clean temporary wrap. His watch remains on LEFT wrist. '
        prompt = common + ' '.join(instructions) + ' ' + continuity + description
        photos.append({'scene': sid, 'order': order, 'line': line, 'name': name, 'roles': keys, 'references': refs, 'type': 'photo', 'prompt': prompt, 'description': description, 'image': f'images/s{sid:02d}_{order:02d}_{name}_01.png'})
(root / 'prompts/photo_plan_01.json').write_text(json.dumps({'tool': 'built-in image_gen', 'common_prompt': common, 'photos': photos}, ensure_ascii=False, indent=2), encoding='utf-8')
print('FIELD FILES 5화 인물·변신·상호 구조 장면 설계하는 단계 :: ', len(photos), flush=True)
