# SCP 제작 기준과 실행 방법

새 세션은 이 문서와 `voice/profile.json`, 상위 `production_settings_01.json`을 먼저 읽습니다. 현재 기준은 2026-12-21 주인님이 직접 승인한 SCP-3456 음성입니다. `shorts/`·`video/`의 기존 회차나 예시 영상 원본이 없어도 기준 음성을 사용할 수 있습니다.

## 보관할 파일

- `voice/`: 기준 원본 WAV, 확인용 MP3, 정확한 TXT, 저장된 복제 프롬프트 PT, 고정 설정과 승인 기록.
- `scripts/`: 현재 복제 방식의 합성·말끝 확인·호흡 보존·정규화·발화 시각·화자 검사 실행기.
- `characters/`: 에단 콜과 노라 엘리스의 고정 얼굴과 인물 설정.
- `requirements_voice.txt`, `requirements_media.txt`, `runtime_versions.json`: 실행 환경 기준.

모델·가상환경·FFmpeg·캐시·회차별 긴 음성·이미지·완성 영상은 Git에 넣지 않습니다. `.tools/`, `scp_document/shorts/`, `scp_document/video/`는 폴더째 Git에서 제외합니다. 제작 코드나 보존할 기준 파일을 이 제외 폴더에 새로 두지 않습니다.

## 새 PC 준비 — Windows, Python 3.11, NVIDIA GPU

저장소 루트에서 실행합니다. 모델을 내려받거나 패키지를 설치하기 전에 해당 PC의 GPU와 CUDA 호환성을 확인합니다. 아래 버전은 승인본을 만든 환경 기록이며 최신 버전을 임의로 선택하지 않습니다.

```powershell
py -3.11 -m venv .tools/qwen3
py -3.11 -m venv .tools/media
.\.tools\qwen3\Scripts\python.exe -m pip install torch==2.9.1 torchaudio==2.9.1 --index-url https://download.pytorch.org/whl/cu128
.\.tools\qwen3\Scripts\python.exe -m pip install -r scp_document/production/requirements_voice.txt
.\.tools\media\Scripts\python.exe -m pip install -r scp_document/production/requirements_media.txt
.\.tools\qwen3\Scripts\hf.exe download Qwen/Qwen3-TTS-12Hz-1.7B-Base --revision fd4b254389122332181a7c3db7f27e918eec64e3 --cache-dir .tools/qwen3_models
.\.tools\media\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"
```

FFmpeg 7.1 Windows x64 실행 파일을 `.tools/bin/ffmpeg.exe`에 준비합니다. `libx264`, `ass`, `libmp3lame`를 지원해야 합니다. 이 실행 파일은 Git에 포함하지 않습니다. 글꼴은 맑은 고딕입니다. 서버를 실행하거나 변경하지 않습니다.

## 원고와 합성 실행

해당 회차의 `script/scenes.json`은 JSON 배열로 작성합니다. 각 항목은 `scene` 번호와 검수한 정식 표기의 문장 배열 `sentences`를 가집니다. 문장을 의미와 호흡 경계에서 완성합니다. 필요한 경우 `pause_before`로 장면 앞 쉼을, `sentence_pauses`의 문장 번호 키로 특정 문장 뒤 쉼을 초 단위로 지정합니다. 일반 장면의 기본 참고값은 0.65초이며 분위기에 맞게 정합니다. 원래 호흡을 이 길이로 줄이지 않습니다.

정식 표기와 발음용 철자가 다르면 같은 회차의 `script/spoken_map.json`에 정식 표기를 키, 발화용 표기를 값으로 저장합니다. SCP 번호는 발화용 한국어 철자로 명시하고 자막에는 정식 표기를 유지합니다. 아래 `--spoken-map`은 이 파일을 사용할 때만 지정합니다.

```powershell
.\.tools\qwen3\Scripts\python.exe -X utf8 scp_document/production/scripts/narrate.py --scenes "해당회차/script/scenes.json" --spoken-map "해당회차/script/spoken_map.json" --output-dir "해당회차/audio/새버전" --check-only
.\.tools\qwen3\Scripts\python.exe -X utf8 scp_document/production/scripts/narrate.py --scenes "해당회차/script/scenes.json" --spoken-map "해당회차/script/spoken_map.json" --output-dir "해당회차/audio/새버전"
```

`--check-only`는 기준 파일 해시·입력 원고·필수 경로만 확인하고 음성을 생성하지 않습니다. 설치 위치가 다르면 `--model-path`, `--media-python`, `--ffmpeg`로 실제 경로를 전달합니다. 출력 폴더의 원고나 설정이 바뀌면 새 버전 폴더를 사용합니다.

실행 결과는 모델 전체 원본·본문 추출본·`narration_raw.wav`·정규화한 `narration_prepared.wav`·`narration.mp3`·입력과 설정·구간 검사·`timing.json`·화자 검사입니다. `timing.json`의 `audio_timeline_offset_seconds`를 음성 배치에 적용합니다. 문장 시각은 이미 영상 약 2초의 첫 발화가 반영되어 있습니다.

## 바꾸지 않을 음성과 말끝 기준

- 모델 `Qwen/Qwen3-TTS-12Hz-1.7B-Base`, revision `fd4b254389122332181a7c3db7f27e918eec64e3`, 호출 `generate_voice_clone`, 언어 `Korean`. 매 호출 직전 seed 35와 `voice/profile.json`의 생성 설정을 사용합니다.
- 모든 구간과 회차에 동일한 `voice_clone_prompt.pt`를 재사용합니다. 원본 WAV와 TXT를 보존하고 MP3는 확인용으로만 사용합니다. 기준 파일 해시가 다르거나 없으면 복구가 필요하다고 알립니다. 재추출·복제 프롬프트 재생성·다른 모델이나 목소리로 대체하지 않습니다.
- 장면 안의 완결된 문장을 공백 제외 약 150자로 묶고 보호용 후속 문장 `다음 기록을 확인하겠습니다.`를 함께 합성합니다. 본문 전체·마지막 단어·누락·반복을 ASR로 대조합니다. 실패하면 문장 경계에서 짧게 나눠 같은 프롬프트로 재합성하며 한 문장도 확인할 수 없으면 중단합니다.
- 본문이 완전히 끝난 뒤 보호 문장 전의 확인된 무음에서만 본문을 분리합니다. 보호 문장은 최종 음성에 넣지 않습니다. 추출한 본문 샘플이 전체 합성 원본과 같은지 검사합니다. 잘린 말에 무음을 덧붙여 정상으로 취급하지 않습니다.
- **1.0배 원래 속도**를 유지합니다. atempo·피치 이동·억양 압축·음색 변조를 적용하지 않습니다. 측정값을 사용하는 2회 `loudnorm=I=-17:TP=-2:LRA=9` 정규화 후에도 원래 길이를 보존합니다.
- **말이 끝나기 전에 페이드아웃하거나 다음 문장과 겹치지 않습니다.** 모든 본문 발화 샘플을 보존하고 말이 길면 화면을 늘립니다. 원래 호흡을 남기고 분위기에 맞는 쉼과 여운을 확인된 무음에만 추가합니다. 장면 경계 0.45~0.90초는 참고값이며 매 문장에 고정하지 않습니다.
- 전체 음성을 겹치는 8초 창·6초 간격으로 마지막까지 기준 화자와 대조합니다. 승인본 최소 유사도는 기준 음성 0.98272, 구간 간 0.98117입니다. 자동 수치가 청각적 동일성을 보장하지 않으며 이탈한 구간은 같은 기준으로 다시 만듭니다. 다른 PC·GPU의 결과가 비트 단위로 같다고 보장하지 않습니다.

## 영상·자막·배경음 마무리

- 실제 첫 발화는 영상 약 2초입니다. 첫 프레임부터 강렬한 사건 화면과 조용한 배경음을 사용하며 모든 화면·자막 시각을 완성 음성에 맞춥니다. 말이 끝나지 않았으면 화면을 늘립니다. 장면 전환을 위해 발화나 자연스러운 호흡을 자르지 않습니다.
- 나레이션은 한 명입니다. 위협·탐색·구조·여운에 맞는 잔잔한 음산한 음악을 장면별로 작게 배치합니다. 승인본의 음악 약 -28 LUFS와 발화 중 약 2 dB 완화를 출발점으로 사용하고 발화를 가리지 않게 조절합니다. 페이드·크로스페이드는 음악에만 적용하며 반복 기계음·박동으로 전체를 채우지 않습니다. 사용 권한과 공개 크레딧을 확인합니다.
- 전체 MP4 디코딩, 모든 자막의 실제 프레임, 각 컷 시작·중간·끝을 확인합니다. 자동 검사와 직접 청취를 구분하며 확인하지 않은 항목을 통과로 표시하지 않습니다. 합성 환경과 경로 확인만으로 완성 음성의 청취 검수를 마쳤다고 보고하지 않습니다.
- 완성본·동기화 자막·썸네일·업로드 문구·공개 크레딧·최신 재생 페이지를 회차 폴더에 저장합니다. 창을 자동으로 열지 않고 파일 링크를 전달합니다. Git 커밋·푸시는 주인님이 직접 하시거나 명시적으로 요청하실 때만 수행합니다.

새 세션 요청 문구:

> scp_document/production/README.md와 voice/profile.json의 SCP-3456 승인 기준으로 제작해 주세요. 같은 저장 복제 음성을 사용하고 원래 속도와 말끝·자연스러운 호흡을 보존하며 화면·자막·배경음을 음성에 맞춰 주세요.
