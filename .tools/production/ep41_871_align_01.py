import difflib
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_871_ep41'
work = root / '.production/voice_trial_01'
source = root / 'narration_script_01.txt'
wave = root / 'audio/EP41_SCP871_narration_trial_01.wav'
ff = base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
text = source.read_text(encoding='utf-8').strip()
substitutions = [('SCP-871', '에스씨피팔칠일'), ('SCP871', '에스씨피팔칠일'), ('scp871', '에스씨피팔칠일'), ('SCP', '에스씨피'), ('scp', '에스씨피'), ('871', '팔칠일'), ('D계급', '디계급'), ('d계급', '디계급'), ('24시간', '스물네시간'), ('24', '스물네'), ('80일', '팔십일'), ('80', '팔십'), ('10%', '십퍼센트'), ('10퍼센트', '십퍼센트'), ('10', '십'), ('3명', '세명'), ('1시간', '한시간')]
expected = text
for before, after in substitutions:
    expected = expected.replace(before, after)
expected = re.sub('[^가-힣A-Za-z0-9]', '', expected).lower()
print('EP41 Qwen3 원음의 전체 발화를 자동 대조하는 단계 :: ', wave, flush=True)
model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=6, local_files_only=True)
segments, info = model.transcribe(str(wave), language='ko', word_timestamps=True, beam_size=5, vad_filter=False, condition_on_previous_text=False)
recognized = []
observed = ''
starts = []
ends = []
for segment in segments:
    words = []
    for word in segment.words:
        words.append({'start': word.start, 'end': word.end, 'word': word.word})
        value = word.word.strip()
        for before, after in substitutions:
            value = value.replace(before, after)
        value = re.sub('[^가-힣A-Za-z0-9]', '', value).lower()
        for offset, character in enumerate(value):
            observed += character
            starts.append(word.start + (word.end - word.start) * offset / len(value))
            ends.append(word.start + (word.end - word.start) * (offset + 1) / len(value))
    recognized.append({'start': segment.start, 'end': segment.end, 'text': segment.text, 'words': words})
matcher = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
differences = [{'operation': tag, 'expected': expected[i:j], 'recognized': observed[a:b]} for tag, i, j, a, b in matcher.get_opcodes() if tag != 'equal']
indexes = []
observed_indexes = []
for block in matcher.get_matching_blocks():
    for offset in range(block.size):
        indexes.append(block.a + offset)
        observed_indexes.append(block.b + offset)
if not indexes:
    raise RuntimeError('음성 인식 결과와 원고가 일치하지 않습니다.')
mapped_starts = np.interp(np.arange(len(expected)), indexes, np.asarray(starts)[observed_indexes])
mapped_ends = np.interp(np.arange(len(expected)), indexes, np.asarray(ends)[observed_indexes])
audio = np.frombuffer(subprocess.check_output([str(ff), '-nostdin', '-v', 'error', '-i', str(wave), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-']), dtype=np.float32)
duration = len(audio) / 16000
sentences = []
commas = []
cursor = 0
for scene, paragraph in enumerate(text.split('\n\n'), 1):
    for sentence in re.findall(r'[^.!?]+[.!?]?', paragraph.replace('\n', ' ')):
        sentence = sentence.strip()
        value = sentence
        for before, after in substitutions:
            value = value.replace(before, after)
        part = re.sub('[^가-힣A-Za-z0-9]', '', value).lower()
        if not part:
            continue
        sentences.append({'scene': scene, 'text': sentence, 'start': float(mapped_starts[cursor]), 'end': float(mapped_ends[cursor + len(part) - 1]), 'character_start': cursor, 'character_end': cursor + len(part)})
        for punctuation in re.finditer(',', sentence):
            preceding = sentence[:punctuation.start()]
            for before, after in substitutions:
                preceding = preceding.replace(before, after)
            count = len(re.sub('[^가-힣A-Za-z0-9]', '', preceding))
            boundary = cursor + count
            if 0 < boundary < len(expected):
                left = float(mapped_ends[boundary - 1])
                right = float(mapped_starts[boundary])
                region_start = max(0, left - .10)
                region_end = min(duration, right + .10)
                region = audio[round(region_start * 16000):round(region_end * 16000)]
                if len(region) >= 160:
                    count = len(region) // 160
                    rms = np.sqrt(np.mean(region[:count * 160].reshape(count, 160) ** 2, axis=1))
                    longest = 0
                    current = 0
                    for quiet in rms < .0035:
                        current = current + 1 if quiet else 0
                        longest = max(longest, current)
                else:
                    longest = 0
                commas.append({'scene': scene, 'before': preceding, 'word_gap_seconds': max(0, right - left), 'quiet_run_seconds_near_boundary': longest * .01, 'direct_audio_listening': False})
        cursor += len(part)
assert cursor == len(expected)
report = {'engine': 'faster-whisper small CPU int8', 'source_sha256': hashlib.sha256(wave.read_bytes()).hexdigest(), 'duration_seconds': duration, 'peak': float(np.max(np.abs(audio))), 'expected': expected, 'recognized': observed, 'similarity': matcher.ratio(), 'differences': differences, 'end_of_script_recognized': observed.endswith(expected[-8:]), 'segments': recognized, 'sentences': sentences, 'commas': commas, 'character_starts': mapped_starts.tolist(), 'character_ends': mapped_ends.tolist(), 'direct_audio_listening': False, 'post_synthesis_speed_change': False}
(work / 'alignment_01.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
subprocess.run([str(ff), '-nostdin', '-v', 'error', '-i', str(root / 'exports/EP41_SCP871_narration_trial_01.mp3'), '-f', 'null', '-'], check=True)
print('EP41 자동 원고 대조 결과를 저장하는 단계 :: ', round(report['similarity'], 5), report['end_of_script_recognized'], differences, flush=True)
