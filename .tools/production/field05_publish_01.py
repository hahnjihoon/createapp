import hashlib
import html
import json
import re
import sys
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6824'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]

if stage == 'record':
    source_path = Path('C:/Users/ais_j/.codex/attachments/54e91878-7b13-4a88-93f0-ef3a14b92395/Pasted text.txt')
    source = source_path.read_text(encoding='utf-8')
    chunks = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
    originals = []
    for i in range(1, len(chunks), 3):
        if int(chunks[i]) == 14:
            continue
        body = chunks[i + 2]
        for block in re.findall('“(.*?)”', body[body.index('나레이션'):], re.S):
            originals.extend(' '.join(x.split()) for x in re.split(r'\n\s*\n', block.strip()) if x.strip())
    c = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    if originals != [x['text'] for x in c if x['line'] < 200]:
        raise RuntimeError('원문 나레이션 누락 또는 변경')
    gaps = [b['start'] - a['end'] for a, b in zip(c, c[1:])]
    if max(gaps) >= 2:
        raise RuntimeError('일반 나레이션 사이 긴 공백')
    if abs(p['duration_seconds'] - 900) > .001 or sum(s['frames'] for s in p['shots']) != 27000:
        raise RuntimeError('영상 길이 또는 프레임 수 확인 필요')
    for a, b in zip(p['shots'], p['shots'][1:]):
        if abs(a['end'] - b['start']) > .001:
            raise RuntimeError('장면 사이 공백 또는 중복: ' + a['name'])
    for sid in range(1, 14):
        durations = [s['end'] - s['start'] for s in p['shots'] if s['scene'] == sid and s['name'] != 'black_transition']
        lo, hi = (2, 4) if sid in [7, 8, 9] else (4, 7)
        if min(durations) < lo - .04 or max(durations) > hi + .04:
            raise RuntimeError('장면 전환 길이 확인 필요: ' + str((sid, min(durations), max(durations))))
    record = {'series': p['series'], 'episode': '05', 'scp': '6824', 'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(), 'source_preserved_exactly': source_path.read_bytes() == (root / 'source_script_01.txt').read_bytes(), 'original_narration_units': len(originals), 'originals_preserved_in_order': True, 'supplemental_analysis_units': p['selected_supplemental_units'], 'duration_seconds': p['duration_seconds'], 'width': 3840, 'height': 2160, 'fps': 30, 'shots': len(p['shots']), 'unique_shot_images': len({s['image'] for s in p['shots']}), 'voice': p['voice'], 'maximum_normal_narration_spacing_seconds': max(gaps), 'black_transition_seconds': p['body_end'] - next(s['start'] for s in p['special_segments'] if s['type'] == 'black_transition'), 'fixed_ending_seconds': 15, 'image_tool': 'built-in image_gen', 'photo_plan': p.get('final_photo_plan', 'prompts/photo_plan_01.json'), 'original_vs_creative_adaptation': p['adaptation'], 'codec': 'H.264/AAC', 'encoder': 'h264_nvenc / ffmpeg 7.1 / CQ19 / p6', 'thumbnail': p['deliverables']['thumbnail'], 'transformation_stages': 10, 'still_image_scene_transitions': True, 'recurring_characters': ['ETHAN_COLE_FA027', 'NORA_ELLIS_FR026']}
    if not record['source_preserved_exactly'] or record['shots'] != record['unique_shot_images']:
        raise RuntimeError('원문 파일 또는 이미지 중복 확인 필요')
    (root / '.production/production_record_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 5화 원문과 장면 길이 확인하는 단계 :: ', len(originals), max(gaps), len(p['shots']), flush=True)

if stage == 'publish':
    record = json.loads((root / '.production/production_record_01.json').read_text(encoding='utf-8'))
    if record.get('final_verification', {}).get('full_decode_exit_code') != 0:
        raise RuntimeError('완성 영상 전체 디코딩 확인 필요')
    video = root / p['deliverables']['final']
    thumb = root / p['deliverables']['thumbnail']
    if not video.exists() or not thumb.exists() or Image.open(thumb).size != (3840, 2160):
        raise RuntimeError('영상 또는 필수 썸네일 확인 필요')
    size = f'{video.stat().st_size / 1000000:.2f} MB'
    title = p['title'] + ' — ' + p['subtitle']
    style = "body{margin:0;background:#0d161b;color:#ecf0ef;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1240px;margin:auto;padding:28px}a{color:#c9b5e2}video,.cover{width:100%;height:auto}.box{background:#18232f;padding:20px;margin:24px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:15px}figure{margin:0}figure img{width:100%}figcaption{font-size:14px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(title) + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + html.escape(title) + '</h1><p>' + html.escape(p['tagline']) + '</p><p>15분 00초 · 3840×2160 · 16:9 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" poster="' + thumb.name + '" src="' + video.name + '"></video><p><a href="' + video.name + '" download>완성 영상 MP4</a> · <a href="' + thumb.name + '" download>4K 썸네일 PNG</a> · <a href="subtitles_01.srt" download>한국어 자막 SRT</a> · <a href="upload_text_01.txt">유튜브 업로드 정보</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a> · <a href="narration_01.mp3">나레이션</a></p><a href="' + thumb.name + '"><img class="cover" src="' + thumb.name + '"></a>'
    body += '<div class="box">제공 대본의 나레이션 ' + str(record['original_narration_units']) + '개 구절을 모두 유지하고 기존 단서를 분석하는 해설 ' + str(p['selected_supplemental_units']) + '개를 보완했습니다. 기존 남성 음색·+13%·-16Hz를 유지했습니다. 실사풍 정지 이미지와 자료 화면을 장면 전환으로 연결하며 변신·구조·추격 장면은 2~4초 간격으로 편집했습니다. 원본 생성 이미지는 4K 영상에 맞게 확대했습니다.</div>'
    body += '<div class="box">늑대인간의 10단계 변신, 에단과 노라의 상호 구조, 재단 관리 시설과 장기 복선을 담았습니다. 두 주인공의 기준 얼굴·프로필을 별도 보관했으며 EP.02의 다른 에단 기록은 감시 모니터 안에서만 연결했습니다. 화면 전체 일렁임·메쉬 왜곡·카메라 떨림을 넣지 않았습니다. 기존 15초 고정 엔딩을 유지하고 THAUMIEL은 보라색으로 표시했습니다.</div>'
    body += '<p><a href="../images/gallery_01.html">모든 장면</a> · <a href="../' + p.get('final_photo_plan', 'prompts/photo_plan_01.json') + '">내장 image_gen 장면 프롬프트</a> · <a href="../prompts/thumbnail_prompt_01.json">썸네일 프롬프트</a> · <a href="../prompts/generation_manifest_01.json">이미지 제작 기록</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">최종 나레이션</a> · <a href="../credits_01.txt">출처 및 라이선스</a></p></main></body></html>'
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots']:
        path = '../' + shot['image']
        cards.append('<figure><a href="' + path + '"><img src="' + path + '" loading="lazy"></a><figcaption>' + str(shot['scene']).zfill(2) + ' · ' + html.escape(shot['name']) + ' · ' + f'{shot["start"]:.2f}–{shot["end"]:.2f}s' + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>FIELD FILES EP.05 장면</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    credits = 'SCP: FIELD FILES EP.05 — SCP-6824\n늑대인간 / MUSIC OF THE NIGHT\n괴물을 지배하는 자들\n\n대본·신규 창작: 주인님 제공 원문\n원작: SCP-6824 — Music of the Night\n원작 저작자: stormbreath\nhttps://scp-wiki.wikidot.com/scp-6824\nSCP 로고: Aelanna / far2\n장면 이미지 및 썸네일 배경: 내장 image_gen\n자료 그래픽·정확한 문구·자막·음향·편집: 자체 제작\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +13% / -16Hz\n기존 고정 엔딩: common_01 / ending_sound_01.wav\nEP.02 감시 기록: 본 시리즈의 기존 다른 에단 장면\n에단 콜과 노라 엘리스의 공동 조사, 사건 전개와 재단 내부의 장기 복선은 주인님 제공 창작 내용입니다. 원작의 재단 직원 소생 설정은 이번 각색에 적용하지 않았습니다.\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n본 영상 역시 SCP 세계관과 원작의 파생 저작물로서 동일 라이선스로 제공합니다.\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
    upload = source.split('7. 유튜브 업로드 정보', 1)[1].split('8. 최종 영상 시간 구성', 1)[0]
    upload_title = upload.split('영상 제목', 1)[1].split('영상 설명란', 1)[0].strip()
    description = upload.split('영상 설명란', 1)[1].strip()
    chapters = []
    for s in p['scenes']:
        seconds = 0 if s['id'] == 1 else round(s['start'])
        chapters.append(f'{seconds // 60:02d}:{seconds % 60:02d} ' + s['title'])
    chapters.append('14:45 기밀 기록 종료')
    (root / 'exports/upload_text_01.txt').write_text(upload_title + '\n\n' + description + '\n\n챕터\n' + '\n'.join(chapters) + '\n\n추가 제작 출처\n' + credits, encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n15분 00초 · ' + size + '\n영상: ' + video.name + '\n썸네일: ' + thumb.name + '\n안내: 00_LATEST.html\n', encoding='utf-8')
    print('FIELD FILES 5화 완성 결과물 안내 저장하는 단계 :: ', size, flush=True)
