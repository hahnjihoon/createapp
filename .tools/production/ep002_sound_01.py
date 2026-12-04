import json
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / "scp_document/scp_002"
project = json.loads((root / "project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = project["duration_seconds"]
count = round(duration * rate)
rng = np.random.default_rng(200201)
timeline = np.arange(count, dtype=np.float32) / rate
bed = (0.014 * np.sin(2 * np.pi * 43 * timeline + 0.17 * np.sin(timeline * 0.23)) + 0.006 * np.sin(2 * np.pi * 57.7 * timeline) + 0.003 * np.sin(2 * np.pi * 94 * timeline + np.sin(timeline * 0.09)))
bed *= 0.68 + 0.2 * np.sin(timeline * 0.19) + 0.1 * np.sin(timeline * 0.41)
noise_length = rate * 3
frequencies = np.fft.rfftfreq(noise_length, 1 / rate)
noise_spectrum = np.fft.rfft(rng.standard_normal(noise_length))
noise_spectrum *= ((frequencies > 380) & (frequencies < 4200)) / np.sqrt(np.maximum(380, frequencies))
radio_noise = np.fft.irfft(noise_spectrum).astype(np.float32)
radio_noise /= max(0.001, np.std(radio_noise))
noise = np.tile(radio_noise, math.ceil(count / noise_length))[:count]
noise_envelope = np.full(count, 0.0011, dtype=np.float32)
for shot in project["shots"]:
    if shot["id"] in [1, 26]:
        first = round(shot["start"] * rate)
        last = round(shot["end"] * rate)
        noise_envelope[first:last] += 0.002 * (0.8 + 0.2 * np.sin(timeline[first:last] * 13))
radio_start = project["radio"]["start"]
radio_end = project["radio"]["end"]
first = max(0, round((radio_start - 0.35) * rate))
last = min(count, round((radio_end + 0.45) * rate))
noise_envelope[first:last] += 0.007 * np.minimum(1, np.arange(last - first) / (rate * 0.12)) * np.minimum(1, np.arange(last - first)[::-1] / (rate * 0.25))
bed += noise * noise_envelope

heart = np.zeros(count, dtype=np.float32)
heart_events = []
position = 0.6
final_scene = project["scenes"][-1]["start"]
while position < duration - 0.65:
    tension = np.clip((position - final_scene) / max(1, duration - final_scene - 2), 0, 1)
    beat_time = np.arange(round(0.55 * rate), dtype=np.float32) / rate
    first_pulse = np.exp(-beat_time * 27) * np.sin(2 * np.pi * (61 * beat_time - 18 * beat_time ** 2))
    second_time = np.maximum(0, beat_time - 0.165)
    second_pulse = (beat_time >= 0.165) * np.exp(-second_time * 32) * np.sin(2 * np.pi * 47 * second_time)
    pulse = first_pulse + 0.62 * second_pulse
    pulse *= np.minimum(1, beat_time / 0.006)
    amplitude = 0.055 + 0.065 * tension
    if radio_start - 0.1 < position < radio_end + 0.2:
        amplitude *= 0.55
    index = round(position * rate)
    available = min(len(pulse), count - index)
    heart[index:index + available] += pulse[:available] * amplitude
    heart_events.append(round(position, 4))
    interval = 1.15 - 0.31 * tension + rng.uniform(-0.12, 0.15)
    if rng.random() < 0.085:
        interval += 0.2
    position += max(0.6, interval)
bed += heart

events = []
impact = next(s for s in project["shots"] if s["id"] == 6)["start"] - 0.3
event_time = np.arange(round(1.4 * rate), dtype=np.float32) / rate
rumble = np.sin(2 * np.pi * (38 * event_time - 5 * event_time ** 2)) * np.exp(-event_time * 4) * np.minimum(1, event_time / 0.06)
index = max(0, round(impact * rate))
bed[index:index + len(rumble)] += rumble * 0.09
events.append({"type": "distant_impact", "start": round(impact, 3)})
for shot in project["shots"]:
    if shot["id"] in [9, 28]:
        start = shot["start"] + (shot.get("open_at", 0.4) if shot["id"] == 28 else 0.35)
        local = np.arange(round(1.7 * rate), dtype=np.float32) / rate
        creak = (np.sin(2 * np.pi * (185 * local + 21 * np.sin(local * 2.4))) + 0.42 * np.sin(2 * np.pi * (412 * local + 8 * np.sin(local * 3))))
        creak *= np.sin(np.pi * np.clip(local / 1.7, 0, 1)) ** 2 * 0.012
        index = round(start * rate)
        available = min(len(creak), count - index)
        bed[index:index + available] += creak[:available]
        events.append({"type": "hatch_creak", "start": round(start, 3)})
    if shot["id"] in [13, 15, 24]:
        start = shot["start"] + shot.get("vanish_at", max(0, shot["end"] - shot["start"] - 0.18))
        local = np.arange(round(0.13 * rate), dtype=np.float32) / rate
        glitch = rng.standard_normal(len(local)).astype(np.float32) * np.exp(-local * 38) * 0.025
        index = round(start * rate)
        available = min(len(glitch), count - index)
        bed[index:index + available] += glitch[:available]
        events.append({"type": "recording_break", "start": round(start, 3)})

fade_in = np.minimum(1, timeline / 1.4)
fade_out = np.minimum(1, (duration - timeline) / 1.25)
bed *= fade_in * fade_out
left = bed + noise * noise_envelope * 0.12
right = bed + np.roll(noise, 347) * noise_envelope * 0.12
stereo = np.column_stack([left, right])
source_path = root / "audio/sound_design_source_01.wav"
with wave.open(str(source_path), "wb") as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(rate)
    output.writeframes((np.clip(stereo, -0.9, 0.9) * 32767).astype(np.int16).tobytes())
sound_path = root / "audio/sound_design_01.wav"
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(source_path), "-af", "highpass=f=28,lowpass=f=5500,loudnorm=I=-29:TP=-6:LRA=10", "-ar", str(rate), "-ac", "2", str(sound_path)], check=True)
mix_path = root / "audio/mix_01.wav"
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(root / "audio/narration_01.wav"), "-i", str(sound_path), "-filter_complex", "[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.015:ratio=4:attack=8:release=240[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]", "-map", "[a]", "-t", str(duration), "-ar", str(rate), "-ac", "2", str(mix_path)], check=True)
subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(mix_path), "-c:a", "libmp3lame", "-b:a", "192k", str(root / "audio/mix_01.mp3")], check=True)
(root / ".production/sound_events_01.json").write_text(json.dumps({"heartbeats": heart_events, "radio_start": radio_start, "radio_end": radio_end, "effects": events}, ensure_ascii=False, indent=2), encoding="utf-8")
print("심장 박동과 라디오 음향 합치는 단계 :: ", str(mix_path), flush=True)
