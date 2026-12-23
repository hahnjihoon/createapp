import hashlib
import html
import json
import shutil
import subprocess
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
EXPORTS = EPISODE / 'exports'
WORK = EPISODE / 'work/long03'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
timeline = json.loads((EPISODE / 'timeline/timeline_03.json').read_text(encoding='utf-8'))
credits = json.loads((EPISODE / 'music/credits.json').read_text(encoding='utf-8'))
motions = json.loads((EPISODE / 'motion/accepted.json').read_text(encoding='utf-8'))
manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
assert len(manifest) == 70 and all(row['status'] == 'reviewed' for row in manifest)
assert len(list(EXPORTS.glob('SCP5031_EP14_thumbnail_*.png'))) == 3
assert not list(EXPORTS.glob('SCP5031_EP14_thumbnail_*.jpg'))
assert shutil.disk_usage(BASE).free > 25 * 1024 ** 3
subtitle_hash = hashlib.sha256((EXPORTS / 'SCP5031_EP14_subtitles_03.ass').read_bytes()).hexdigest()
for shot in timeline['shots']:
    checkpoint = json.loads((WORK / 'segments' / (shot['id'] + '.complete.json')).read_text(encoding='utf-8'))
    assert checkpoint['shot'] == shot
    assert checkpoint['caption_sha256'] == subtitle_hash
    assert checkpoint['shot']['image_sha256'] == hashlib.sha256(Path(shot['image']).read_bytes()).hexdigest()
    assert checkpoint['shot']['source_motion'] == shot['source_motion']
    with av.open(str(WORK / 'segments' / (shot['id'] + '.mp4'))) as container:
        stream = container.streams.video[0]
        assert stream.frames == shot['last'] - shot['first'], shot['id']
        assert abs(float(stream.duration * stream.time_base) - (shot['last'] - shot['first']) / 30) < .001, shot['id']
title = '살인 대신 꽃을 든 괴물 | SCP-5031'
text = (title + '\n\n'
        '살인괴물이라 불리던 존재에게 식사와 배움의 시간이 주어졌습니다.\n'
        '무언가를 부수던 손이 요리와 꽃, 작은 인사를 배우는 과정을 따라갑니다.\n\n'
        '#SCP #SCP5031 #인간이만든괴물 #미스터리 #FIELD_FILES\n\n'
        '원작: SCP-5031 — PeppersGhost\nhttps://scp-wiki.wikidot.com/scp-5031\n'
        '원작을 바탕으로 각색한 영상입니다. 원작 및 본 각색: CC BY-SA 3.0\n'
        'https://creativecommons.org/licenses/by-sa/3.0/\n'
        '연구진과 온실·생일 식사 장면, 개체의 가시적 모습은 각색·시각 재구성입니다.\n\n'
        '음악: Kevin MacLeod (incompetech.com)\n')
for track in credits:
    text += track['title'] + '\n' + track['license_page'] + '\n'
text += ('음악 라이선스: CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/\n'
         '음원 일부 발췌, 음량 조정 및 페이드 편집을 적용했습니다.\n'
         '피아노 단음: Versilian Studios VCSL, CC0 1.0 — https://github.com/sgossner/VCSL\n')
audio_info=json.loads((EPISODE/'audio/long03/mix.json').read_text(encoding='utf-8'))
text+='현장 효과음은 Freesound의 CC0 1.0 공개 녹음을 발췌하고 편집했습니다.\nhttps://creativecommons.org/publicdomain/zero/1.0/\n'
for key,src in audio_info['field_recordings'].items():
    if audio_info['field_event_counts'][key]:
        text+=src['author']+' — '+src['url']+'\n'
assert len(text)<5000
(WORK / 'upload_text_01.txt').write_text(text, encoding='utf-8')
voice = Path(json.loads((EPISODE / 'audio/latest_complete.json').read_text(encoding='utf-8'))['directory'])
subprocess.run([str(FFMPEG), '-nostdin', '-y', '-v', 'error', '-i', timeline['voice'], '-t', str(timeline['body_frames'] / 30), '-c:a', 'libmp3lame', '-q:a', '2', str(EXPORTS / 'SCP5031_narration_03.mp3')], check=True)
page = ('<!doctype html>\n<html lang="ko"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>' + title + '</title><style>body{margin:0;background:#111;color:#eee;font:18px/1.6 system-ui,sans-serif}'
        'main{max-width:1200px;margin:auto;padding:24px}video,img{width:100%;height:auto}'
        'a{color:#b9d9ff;display:inline-block;margin:8px 20px 8px 0}h1{font-size:28px}'
        'pre{white-space:pre-wrap;font:inherit}small{color:#aaa}</style></head><body><main><h1>' + title + '</h1>'
        '<video controls preload="metadata" poster="SCP5031_EP14_thumbnail_01.png">'
        '<source src="SCP5031_EP14_documentary_03.mp4" type="video/mp4"></video><p>')
links = [('SCP5031_EP14_documentary_03.mp4', '영상 다운로드'), ('SCP5031_EP14_subtitles_03.srt', '자막 SRT'),
         ('SCP5031_narration_03.mp3', '연속 나레이션 MP3'), ('upload_text_01.txt', '업로드 문구')]
links += [(f'SCP5031_EP14_thumbnail_{index:02}.png', f'썸네일 {index} PNG') for index in range(1, 4)]
for filename, label in links:
    page += f'<a href="{filename}" download>{label}</a>'
page += '</p><details><summary>썸네일 PNG 3안</summary>'
for index in range(1, 4):
    page += f'<img src="SCP5031_EP14_thumbnail_{index:02}.png" alt="썸네일 {index}안" loading="lazy">'
page += ('</details><p><small>3840×2160 · 30FPS · 원래 발화 속도 · 20분</small></p>'
         '<details><summary>원작 및 음향 크레딧</summary><pre>' + html.escape(text) + '</pre></details></main></body></html>')

ending = Image.new('RGB', (3840, 2160), 'black')
draw = ImageDraw.Draw(ending)
for label, size, top in [('SCP: FIELD FILES', 180, 700), ('기록 종료.', 130, 1030)]:
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)
    left = (3840 - draw.textlength(label, font=font)) / 2
    draw.text((left, top), label, font=font, fill='white')
ending_png = WORK / 'ending_card.png'
ending.save(ending_png)
ending_clip = WORK / 'segments/ending.mp4'
command = [str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-threads', '2', '-filter_threads', '2',
           '-i', str(ending_png), '-vf', 'loop=loop=449:size=1:start=0,settb=expr=1/30,setpts=N,fps=30,fade=t=in:st=0:d=1,fade=t=out:st=13:d=2,format=yuv420p',
           '-frames:v', '450', '-an', '-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '20',
           '-b:v', '12M', '-maxrate', '20M', '-bufsize', '24M', '-spatial-aq', '1', '-aq-strength', '8',
           '-g', '60', '-r', '30', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-colorspace', 'bt709', '-video_track_timescale', '15360', '-movflags', '+faststart', str(ending_clip)]
with (WORK / 'ending_encode.log').open('w', encoding='utf-8') as log:
    subprocess.run(command, stdout=log, stderr=log, check=True)
print('지정된 두 문구의 고정 엔딩을 저장하는 단계 :: ', 15, flush=True)
concat = WORK / 'concat_final.txt'
paths = [WORK / 'segments' / (shot['id'] + '.mp4') for shot in timeline['shots']] + [ending_clip]
assert all("'" not in path.as_posix() for path in paths)
concat.write_text(''.join("file '" + path.as_posix() + "'\n" for path in paths), encoding='utf-8')
mix = json.loads((EPISODE / 'audio/long03/mix.json').read_text(encoding='utf-8'))
assert mix['narration_tempo'] == 1.0 and not mix['narration_fade_or_overlap'] and not mix['narration_gain_changed']
assert mix['sample_peak_dbfs'] < 0
final = EXPORTS / 'SCP5031_EP14_documentary_03.mp4'
temporary = WORK / 'final_mux.part.mp4'
command = [str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-threads', '2', '-f', 'concat', '-safe', '0', '-i', str(concat),
           '-i', str(WORK / 'final_mix.wav'), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac',
           '-b:a', '192k', '-ar', '48000', '-ac', '2', '-t', str(timeline['duration']), '-metadata', 'title=' + title,
           '-movflags', '+faststart', str(temporary)]
with (WORK / 'final_mux.log').open('w', encoding='utf-8') as log:
    subprocess.run(command, stdout=log, stderr=log, check=True)
with av.open(str(temporary)) as container:
    stream = container.streams.video[0]
    assert stream.frames == timeline['total_frames'], stream.frames
    assert abs(float(stream.duration * stream.time_base) - timeline['duration']) < .001
    audio_stream = container.streams.audio[0]
    assert abs(float(audio_stream.duration * audio_stream.time_base) - timeline['duration']) < .001
temporary.replace(final)
with final.open('rb') as file:
    checksum = hashlib.file_digest(file, 'sha256').hexdigest()
(WORK / 'final_mux_complete.json').write_text(json.dumps({'file': str(final), 'bytes': final.stat().st_size,
    'sha256': checksum, 'frames': timeline['total_frames'], 'duration': timeline['duration'], 'audio_mix': 'final_mix.wav'}, indent=2), encoding='utf-8')
print('완성 영상과 PNG 세 안을 저장하는 단계 :: ', final, final.stat().st_size, flush=True)

(WORK / '00_LATEST.html').write_text(page, encoding='utf-8')
