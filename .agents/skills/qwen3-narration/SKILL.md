---
name: qwen3-narration
description: "이 저장소의 로컬 Qwen3-TTS로 한국어 SCP 나레이션과 인물 대사를 합성하고, 기준 음성으로 화자의 음색을 유지합니다. Qwen3 음성 생성과 실행 환경 복구 요청에 사용합니다."
---

# Qwen3 한국어 음성 합성

저장소 루트에서 실행하며 `AGENTS.md`의 최신 음성 제작 기준을 적용합니다. 모델을 직접 호출하는 로컬 CLI 방식이므로 MCP 서버나 상시 웹 서버가 필요하지 않습니다.

## 실행 환경

- Python: `.tools/qwen3/Scripts/python.exe` (Python 3.11)
- 실행 파일: `.tools/production/qwen3_narrate_01.py`
- 모델 캐시: `.tools/qwen3_models`
- 생성 기록과 원본 WAV: `.tools/qwen3_runs/<출력 MP3 이름>/`
- 재설치 의존성: `.tools/production/qwen3_requirements_01.txt`
- 모델: `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` (새 기준 음색 설계), `Qwen/Qwen3-TTS-12Hz-1.7B-Base` (기준 음색으로 합성)

2026-12-12에 확인한 이 PC는 Intel Iris Xe 내장 그래픽과 메모리 16GB를 사용하며 NVIDIA CUDA GPU가 없습니다. `--device auto`는 CUDA가 있으면 GPU와 bfloat16을, 없으면 CPU와 float32를 선택합니다. CPU 합성은 느리므로 실제 소요 시간을 기록하며 GPU 성능을 약속하지 않습니다. 기존 에피소드 전용 스크립트에는 CUDA 전용 코드가 있으므로 CPU에서는 아래 공통 실행 파일을 사용합니다.

## 합성

원문은 보존하고 검수한 화자별 발화 원고를 UTF-8 텍스트 파일로 준비합니다. 쉼표를 보존하며 화자별 전체 원고를 한 번에 연속 합성합니다. 여러 씬이나 문장을 개별 합성하여 같은 화자의 음성이 바뀌게 하지 않습니다. `--project --scene`은 이전 씬 샘플용 기능이므로 신규 전체 녹음에는 `--text-file`을 사용합니다.

```powershell
.\.tools\qwen3\Scripts\python.exe .tools/production/qwen3_narrate_01.py --text-file "scp_document/해당회차/narration.txt" --output "scp_document/해당회차/audio/narration.mp3" --reference-audio "scp_document/해당회차/references/voice_narrator.wav" --reference-text "scp_document/해당회차/references/voice_narrator.txt" --local-only --device auto --max-new-tokens 8192
```

기준 음성과 그 정확한 발화 원고를 함께 지정합니다. 이전 PC의 승인된 기준 WAV와 원고가 없으면 기존 음색을 복구했다고 주장하지 않습니다. 새 음색 요청 시에만 두 reference 인수를 생략하여 VoiceDesign으로 샘플을 만듭니다. 승인 전에는 그 샘플을 기존 음색으로 등록하거나 완성 영상에 교체하지 않습니다. 기본 설계 지시는 약 60세의 중후한 한국인 남성 중저음과 담담한 설명 말투입니다.

`max_new_tokens`는 출력 길이 상한이며 낭독 속도 설정이 아닙니다. 출력이 상한에 도달하거나 원고 끝이 누락되면 상한을 늘려 해당 화자의 전체 원고를 다시 합성합니다. 생성 후 `atempo` 등으로 속도를 변경하지 않습니다. 모델 메모리가 부족하면 무조건 작은 모델로 교체하거나 원고를 문장별로 쪼개지 말고, 확인된 한계를 알립니다.

출력은 44.1kHz·스테레오·192kbps MP3이며 원본 WAV와 `generation.json`을 함께 보존합니다. 기존 FFmpeg가 없으면 이 전용 환경의 `imageio-ffmpeg` 실행 파일을 사용합니다. 전체 녹음을 실제로 청취해 음색 일관성·지정 쉼표·끝음절·문장 사이 호흡을 확인합니다. 파형이나 자동 검수만 한 경우 직접 청취했다고 보고하지 않습니다. 각 인물도 별도 기준 음색으로 전체 대사를 연속 합성합니다.

## 환경 복구

이 작업을 요청받았을 때만 실행합니다. 기존 프로젝트의 다른 가상환경과 서버는 변경하지 않습니다.

```powershell
uv venv --python 3.11 .tools/qwen3
uv pip install --python .tools/qwen3/Scripts/python.exe torch==2.15.0 torchaudio==2.11.1 --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .tools/qwen3/Scripts/python.exe -r .tools/production/qwen3_requirements_01.txt
```

위 명령은 현재 CPU PC 기준입니다. NVIDIA PC에서는 먼저 드라이버와 PyTorch 공식 설치 지침을 확인해 호환되는 CUDA용 torch와 torchaudio를 설치합니다. `huggingface_hub.snapshot_download`에 `cache_dir='.tools/qwen3_models', max_workers=1`을 지정해 위 두 모델을 내려받습니다. 이 Windows 환경에서는 동시 다운로드 시 심볼릭 링크 권한 검사 경합이 발생했으므로 순차 다운로드합니다. 모델 가중치·가상환경·기준 음성·완성물은 Git에 넣지 않습니다. 다른 PC에서도 같은 음색을 유지하려면 승인된 기준 음성과 정확한 원고를 별도로 옮겨야 합니다.
