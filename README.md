# PDCA Learning

[![Cross-platform tests](https://github.com/xordlxordl/pdca-learning/actions/workflows/test.yml/badge.svg)](https://github.com/xordlxordl/pdca-learning/actions/workflows/test.yml)

Codex와 Claude Code가 작업 전 관련 교훈을 찾고, 작업 후 검증된 내용을 로컬에 남기도록 설정합니다. Windows, macOS, Linux용 설치 프로그램 하나로 두 도구를 함께 또는 따로 관리합니다.

**English** · A local Plan–Do–Check–Act workflow for Codex and Claude Code. Requires Python 3.10+ and no third-party packages. Clone the repo or extract the ZIP. Run the commands below from the checkout, then start a new assistant session. Each assistant keeps its own notes on each computer. No cloud sync. Run `install.py uninstall both` with the same Python interpreter to remove managed instructions and helpers while keeping notes.

## 설치

Python 3.10 이상이 필요합니다. 관리자 권한 없이 해당 도구를 사용하는 계정에서 실행하세요. Claude Code가 대상입니다. Claude 웹 채팅에는 적용되지 않습니다.

[ZIP 다운로드](https://github.com/xordlxordl/pdca-learning/archive/refs/heads/main.zip) 후 압축을 풀고 `install.py`가 있는 폴더에서 터미널을 여세요. Git을 사용한다면 다음 두 명령으로 준비할 수 있습니다.

```sh
git clone https://github.com/xordlxordl/pdca-learning.git
cd pdca-learning
```

**Windows · PowerShell**

```powershell
python -I -B install.py install both
python -I -B install.py status both
```

**macOS · Linux · WSL**

```bash
python3 -I -B install.py install both
python3 -I -B install.py status both
```

Windows에서 `python` 대신 `py -3`도 사용할 수 있습니다. 한 도구만 쓴다면 `both`를 `codex` 또는 `claude`로 바꾸세요. 미리 보려면 설치 명령 끝에 `--dry-run`을 붙이세요.

`ready`는 설치 파일 확인을 통과했다는 뜻입니다. **새 세션을 열고** “현재 적용된 PDCA 지침과 학습 도구 경로를 알려줘”로 실제 로딩 여부를 확인하세요. 지침 준수는 모델, 상위 정책, 샌드박스 권한에 따라 달라집니다. 쓰기 승인이 필요할 수 있습니다.

## 무엇이 바뀌나요?

| 도구 | 사용자 지침 | 로컬 학습 폴더 | 사용자 지정 경로 |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/guides/agents-md/) | `~/.codex/AGENTS.md` | `~/.codex/learning/` | `CODEX_HOME` |
| [Claude Code](https://code.claude.com/docs/en/memory) | `~/.claude/CLAUDE.md` | `~/.claude/learning/` | `CLAUDE_CONFIG_DIR` |

- Codex에 내용이 있는 전역 `AGENTS.override.md`가 있으면 해당 파일을 사용합니다. 사용자 지정 경로는 도구 실행 환경과 같은 절대 경로로 설정하세요. 두 도구는 서로 다른 설정 폴더를 사용하세요.
- 설치기는 기존 지침을 시간 표시가 붙은 `.bak`으로 백업하고 관리 구간만 추가합니다. 기존 기록, 인증 정보, 내장 메모리, 권한 설정을 변경하지 않습니다.
- 수동 설치한 `PDCA_START` 또는 `PDCA_LEARNING_START` 구간은 중복 설치를 피하기 위해 건너뜁니다. 이 경우 `status`가 수동 설치를 표시하며 검증 완료로 처리하지 않습니다.
- 설치 시 사용한 Python 실행 파일의 절대 경로를 지침에 기록합니다. 유지할 Python 환경을 선택하고 경로가 바뀌면 다시 설치하세요. WSL은 별도 Linux 환경으로 취급합니다.

## 학습 과정

1. **Plan** — 관련 교훈과 선호도를 최대 8개 조회하고 작업 목표와 검증 기준을 정합니다.
2. **Do** — 현재 요구사항과 권한을 확인하고 작업합니다.
3. **Check** — 실제 결과를 검증하고, 재사용한 교훈의 효과를 근거와 함께 기록합니다.
4. **Act** — 실패 원인을 수정하고 재검증합니다. 재사용할 가치가 있는 내용만 남깁니다.

`LESSONS.md`, `ERRORS.md`, `PATTERNS.md`, `PREFERENCES.md`에 교훈, 오류 원인, 성공 패턴, 사용자 선호도를 저장합니다. `METRICS.md`는 키별 최신 검증 결과를 보관합니다. 실패 기록은 일반 검색에서 제외합니다. 동일 범위에서 대소문자·공백 등을 정규화한 중복 문구를 차단합니다. 의미가 비슷한 교훈은 검색 후 같은 키로 정리합니다.

프로젝트 기록은 절대 경로에서 계산한 식별자로 구분합니다. 폴더를 옮기면 다른 프로젝트로 인식합니다. 도구 간, PC 간에 기록을 자동 전송하지 않습니다. 모델 가중치는 변경되지 않습니다.

### 직접 조회하기

기본 경로를 사용하는 경우 아래 예시에서 도구와 셸에 맞는 줄을 선택하세요. 프로젝트 루트에서 실행합니다.

```powershell
python -I -B -S -X utf8 "$HOME/.codex/learning/learn.py" find build --project .
python -I -B -S -X utf8 "$HOME/.claude/learning/learn.py" find build --project .
```

```bash
python3 -I -B -S -X utf8 "$HOME/.codex/learning/learn.py" find build --project .
python3 -I -B -S -X utf8 "$HOME/.claude/learning/learn.py" find build --project .
```

예를 들어 빌드 문제를 실제로 해결했다면 위 명령에서 `find build --project .` 자리에 아래 인자를 사용할 수 있습니다. 마지막 두 줄은 재검증 결과에 맞게 하나만 실행하세요.

```text
put --project . errors build-cache "Clean stale build cache after toolchain upgrades" "Clean rebuild passed"
find build --project . --review
check --project . build-cache pass "Rebuild passed after the next upgrade"
check --project . build-cache fail "Clean rebuild failed with the same error"
```

공통 교훈은 `--project .` 대신 `--global`을 사용하세요. 범위별로 고유한 영문 소문자 키를 쓰세요. 영문자로 시작하고 숫자와 하이픈을 포함해 최대 64자입니다. 기록과 근거는 각각 320자 이하 한 줄로 작성하고 `|`를 제외하세요.

## 업데이트와 제거

Git으로 설치했다면 저장소에서 `git pull --ff-only` 후 설치 명령을 다시 실행하세요. ZIP 사용자는 새 버전을 풀고 같은 설치 명령을 실행하세요. 기존 학습 기록은 유지됩니다.

```powershell
python -I -B install.py uninstall both
```

```bash
python3 -I -B install.py uninstall both
```

제거 시 관리 구간과 해당 도구의 설치된 `learn.py`만 제거합니다. 학습 기록과 백업은 남습니다. 관리 구간이나 도구를 직접 수정한 경우 덮어쓰기를 중단합니다. 백업과 비교해 변경 사항을 관리 구간 밖으로 보존한 뒤 원래 구간을 복구하세요.

## 데이터와 검증

- 학습 파일은 일반 텍스트입니다. 비밀번호, 토큰, 개인 정보, 원문 로그나 코드를 기록하지 마세요. 입력 검사는 일부 패턴만 감지합니다. 명령 인자도 셸 기록에 남을 수 있습니다.
- 설치기와 학습 도구는 네트워크 요청을 하지 않습니다. AI가 조회한 내용은 해당 서비스의 대화 문맥에 포함될 수 있습니다. 학습 폴더와 백업을 공개 저장소에 올리지 마세요.
- `python -I -B test_pdca.py`로 임시 설정 폴더에서 테스트합니다. macOS와 Linux에서는 `python3`를 사용하세요. [GitHub Actions](https://github.com/xordlxordl/pdca-learning/actions)는 세 운영체제의 파일 설치와 학습 명령을 검증합니다. 실제 모델 호출이나 유료 계정은 필요하지 않습니다.
