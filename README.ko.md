# PDCA Learning

[English](README.md) · [측정 방법](docs/measurement.md) · [테스트 결과](https://github.com/xordlxordl/pdca-learning/actions/workflows/test.yml)

Codex와 Claude Code가 작업 전 관련 교훈을 찾고, 결과를 검증한 뒤 다음 작업에 활용하도록 설정합니다. 실패 후 고친 작업도 첫 시도의 실패를 기록합니다.

## 한 줄 설치

Python 3.10 이상이 필요합니다. 일반 사용자 계정으로 실행하세요. 기존 지침은 백업하며, Git이나 별도 Python 패키지는 필요 없습니다.

**Windows PowerShell**

```powershell
python -I -c "import hashlib,sys,urllib.request as u;b=u.urlopen('https://raw.githubusercontent.com/xordlxordl/pdca-learning/v1.0.0/get.py',timeout=30).read();hashlib.sha256(b).hexdigest()=='4944566508285d776ebcebeb3a65cd07c3f92b31e09c6bf8973021052f3f5824' or sys.exit('Checksum mismatch');exec(b)"
```

**macOS · Linux · WSL**

```sh
python3 -I -c "import hashlib,sys,urllib.request as u;b=u.urlopen('https://raw.githubusercontent.com/xordlxordl/pdca-learning/v1.0.0/get.py',timeout=30).read();hashlib.sha256(b).hexdigest()=='4944566508285d776ebcebeb3a65cd07c3f92b31e09c6bf8973021052f3f5824' or sys.exit('Checksum mismatch');exec(b)"
```

기본값은 두 도구 모두입니다. 하나만 설치하려면 마지막 큰따옴표 뒤에 공백을 두고 `install codex` 또는 `install claude`를 붙이세요. Windows에서 `python` 대신 `py -3`도 가능합니다.

이 명령은 v1.0.0의 [설치 스크립트](get.py)의 SHA-256을 확인한 뒤 실행합니다. 스크립트가 나머지 파일 3개의 SHA-256을 대조합니다. 실행 전 검토하려면 [ZIP](https://github.com/xordlxordl/pdca-learning/archive/refs/tags/v1.0.0.zip)을 내려받고 압축을 푼 폴더에서 실행하세요.

| 작업 | Windows 명령어 |
| --- | --- |
| 변경 미리보기 | `python -I -B install.py install both --dry-run` |
| 설치 또는 업데이트 | `python -I -B install.py install both` |
| 상태 확인 | `python -I -B install.py status both` |
| 제거 | `python -I -B install.py uninstall both` |

macOS와 Linux에서는 `python3`를 사용하세요. 원격 명령 끝에 `status both`를 붙여도 됩니다. 선택한 도구마다 `ready`가 표시되면 새 세션을 열어 적용된 PDCA 지침을 확인하세요.

## 기록과 검증

- Codex는 `~/.codex/AGENTS.md`, Claude Code는 `~/.claude/CLAUDE.md`에 지침을 추가합니다. Codex는 내용이 있는 `AGENTS.override.md`를 우선합니다.
- 각 설정 폴더의 `learning/`에 기록합니다. PC와 도구 간 자동 동기화는 없습니다. 제거해도 학습 기록과 백업은 유지됩니다.
- 기록은 평문입니다. 비밀 정보와 개인정보를 저장하지 마세요. 에이전트가 조회한 내용은 서비스의 대화 문맥에 포함될 수 있습니다.
- 기존 수동 PDCA 설정은 건너뜁니다. 파일 쓰기에는 승인이 필요할 수 있습니다. 실제 지침 준수는 모델과 실행 환경에 따라 달라집니다.

### 실사용 성과 확인

```powershell
python -I -B -S -X utf8 "$HOME/.codex/learning/learn.py" report --days 28
```

Claude Code는 `.codex`를 `.claude`로 바꾸세요. 같은 프로젝트와 작업 유형에서 교훈을 사용한 경우와 사용하지 않은 경우의 최초 통과율을 비교합니다. 비교 표본이 없으면 `n/a`입니다. 관찰 결과만으로 인과관계를 입증할 수 없습니다.

매일 GitHub Actions에서 운영체제 3종의 회귀 테스트와 고정 검색 사례 10개를 실행합니다. 개인 작업 기록은 읽지 않습니다. 다른 PC에 설치할 때 로컬 일정이 자동 등록되지는 않습니다.
