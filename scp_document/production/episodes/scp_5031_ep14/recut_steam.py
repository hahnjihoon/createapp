import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
WORK = EPISODE / 'work/recut02'
rng = np.random.default_rng(503102)
width, height, frames = 960, 540, 240
wisps = [(rng.uniform(290, 450), rng.uniform(0, 8), rng.uniform(22, 35), rng.uniform(100, 180)) for _ in range(24)]
bubbles = [(rng.uniform(210, 535), rng.uniform(177, 275), rng.uniform(.3, .9), rng.uniform(0, 2)) for _ in range(16)]
path = WORK / 'steam.mov'
command = [str(BASE / '.tools/bin/ffmpeg.exe'), '-nostdin', '-y', '-v', 'error', '-f', 'rawvideo',
           '-pix_fmt', 'rgba', '-s', '960x540', '-r', '30', '-i', 'pipe:0', '-an', '-c:v', 'qtrle', '-pix_fmt', 'argb', str(path)]
with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
    for number in range(frames):
        now = number / 30
        alpha = Image.new('L', (width, height))
        draw = ImageDraw.Draw(alpha)
        for x, phase, speed, rise in wisps:
            age = (now + phase) % (rise / speed)
            progress = age * speed / rise
            y = 211 - age * speed
            drift = 5 * math.sin(progress * 5 + phase) + progress * 12
            radius = 5 + progress * 8
            opacity = round(7 * math.sin(math.pi * progress) ** 1.4)
            draw.ellipse((x + drift - radius, y - radius * 2, x + drift + radius, y + radius * 2), fill=opacity)
        alpha = alpha.filter(ImageFilter.GaussianBlur(5))
        draw = ImageDraw.Draw(alpha)
        for x, y, period, phase in bubbles:
            progress = (now + phase) % period / period
            radius = 1 + progress * 3
            draw.ellipse((x - radius * 1.5, y - radius * .5, x + radius * 1.5, y + radius * .5), outline=round(17 * math.sin(progress * math.pi)))
        rgba = Image.new('RGBA', (width, height), (230, 231, 226, 0))
        rgba.putalpha(alpha)
        process.stdin.write(np.asarray(rgba).tobytes())
    process.stdin.close()
    assert process.wait() == 0
(WORK / 'steam.json').write_text(json.dumps({'file': str(path), 'seed': 503102, 'frames': frames,
    'method': 'Independent translucent steam particles and water-surface bubble rings; the original image is not displaced or warped.',
    'full_picture_deformation': False}, ensure_ascii=False, indent=2), encoding='utf-8')
print('냄비 안의 기포와 수증기 동작을 만드는 단계 :: ', frames, flush=True)
