# CommiTomato (커밋토) 🍅

git 커밋 이력을 모아 **근무일지 자동 초안**을 만들어주는 독립 도구입니다.
설치 과정 없이(파이썬 표준 라이브러리만 사용) 더블클릭 한 번으로 로컬 웹 서버 + 토마토 키캡 감성의 GUI가 뜹니다.

- 여러 로컬 git 저장소의 커밋(+ 오늘 수정한 파일)을 모아 `근무일지_YYYY-MM.md` 안의 **자동 초안 구역만** 갱신합니다.
- 사람이 직접 쓴 "정리본" 부분은 절대 건드리지 않습니다.
- 로그인 없음, DB 없음, 원격 저장소 clone 없음 — 로컬 git repo만 대상으로 합니다.

---

## 빠른 시작 (Windows + WSL)

```bash
# 1) clone
git clone https://github.com/daxjective/CommiTomato.git CommiTomato
cd CommiTomato

# 2) config.json 만들기 (예시 복사 후 편집)
copy config.example.json config.json
notepad config.json
```

`config.json`을 열어 `email`(내 커밋 필터), `note_dir`(노트 저장 폴더), `repos`(내 로컬 저장소 경로들)를 자신의 값으로 채워 넣습니다.

```
# 3) 실행 — 탐색기에서 CommiTomato.bat 더블클릭
#    (또는 커맨드라인에서)
CommiTomato.bat
```

브라우저(Edge/Chrome 앱모드, 없으면 기본 브라우저)가 자동으로 열리고 GUI가 뜹니다. `↻ 자동 초안 갱신` 버튼을 누르면 끝입니다.

**기록할 달 선택 / 벼락치기(백필)**: 헤더의 `기록할 달` 월 피커로 대상 월을 고를 수 있습니다(기본=이번 달). 과거 달을 고르면 그 달 커밋만 모아 `근무일지_YYYY-MM.md`를 채웁니다 — 매일 못 돌렸어도 한꺼번에 백필됩니다. 단 "커밋 없는 날"을 파일 수정시각으로 잡는 기능은 **오늘만** 유효하므로, 과거 달은 git 커밋 기록만 채워집니다.

**인앱 미리보기**: 로그 박스 위 `로그 / 미리보기` 탭으로 전환하면, 생성된 노트를 앱 안에서 읽기 형식으로 바로 볼 수 있습니다(갱신하면 자동 전환). 외부 편집이 필요하면 `📄 노트 열기`로 Obsidian 등에서 엽니다(외부 앱이 뜨는 동안 버튼에 `여는 중…` 표시). `⚙ 설정`은 토글(다시 누르면 닫힘), 우상단 `✕`는 앱 종료(창을 닫으면 서버도 자동 종료), 키보드 `Esc`는 설정 열려 있을 때 닫기입니다.

> config.json이 아예 없어도 됩니다 — 앱을 실행하면 GUI의 `⚙ 설정` 화면에서 이름/이메일/노트 폴더/저장소를 입력하고 저장하면 `config.json`이 자동으로 만들어집니다. 위 2단계(config.example.json 복사)는 편집기로 미리 채워 넣고 싶을 때 쓰는 방법입니다.

---

## 설정 필드

`config.json`은 저장소 루트에 두는 개인 설정 파일이며 **git에 커밋되지 않습니다** (`.gitignore`에 등록됨 — 각자 자신의 정보를 넣어도 안전합니다).

| 필드 | 의미 |
|---|---|
| `name` | 표기용 이름(선택, 생략 가능) |
| `email` | 내 신원. 각 repo 항목이 자체 `email`을 지정하지 않으면 이 값으로 "내 커밋만" 필터링. 빈 값("")이면 해당 repo의 전체 커밋을 가져옴 |
| `note_dir` | 근무일지를 저장할 폴더 경로. Windows 경로(`C:\Users\...`)든 WSL 경로(`/home/...`, `~/...`)든 그대로 적으면 됨 — 실행 시 runner에 맞게 변환됨 |
| `note_prefix` | 파일명 접두어. 기본값 `근무일지` → 실제 파일명은 `근무일지_2026-08.md`처럼 `_YYYY-MM.md`가 붙어서 생성됨 |
| `runner` | 커밋 수집 엔진을 어떻게 실행할지: `auto`(기본, 아래 "동작 원리" 참고) / `native` / `wsl` |
| `repos` | 대상 로컬 git 저장소 목록. 각 항목은 `{ "path": "...", "email": "..." }` (`email`은 선택, 전역 `email`을 덮어씀) |
| `repos[].path` | 로컬 git 저장소 경로. `~`는 자동으로 확장됨. **원격 URL이 아니라 로컬 경로**여야 함 (자동 clone 기능 없음) |
| `repos[].email` | 이 repo에서만 쓸 커밋 필터 이메일(선택). 생략하면 전역 `email` 사용, `""`로 명시하면 이 repo만 전체 커밋 포함 |

- `repos` 목록의 **첫 번째 항목**은 "커밋이 없는 날에도 오늘 수정한 파일"을 감지하는 스캔 대상으로도 함께 쓰입니다.
- 예시 파일은 `config.example.json`을 참고하세요.

---

## 다른 OS (Linux / Mac)

WSL 브리지 없이 파이썬이 직접 엔진을 실행합니다.

```bash
git clone https://github.com/daxjective/CommiTomato.git CommiTomato
cd CommiTomato
cp config.example.json config.json
$EDITOR config.json          # email / note_dir / repos 채우기

./commitomato.sh
```

`runner`는 `"auto"`(기본값) 그대로 두면 Linux/Mac에서는 자동으로 `native`로 동작합니다. 브라우저가 자동으로 열리지 않으면 콘솔에 뜨는 `http://127.0.0.1:<포트>/` 주소를 직접 열면 됩니다.

---

## 동작 원리

```
더블클릭 CommiTomato.bat (또는 ./commitomato.sh)
        │
        ▼
python -m commitomato.launcher
   ├─ 로컬 HTTP 서버 기동 (127.0.0.1, 포트 8770부터 순서대로 빈 포트 탐색)
   └─ 브라우저 앱모드로 열기 (Edge/Chrome --app=..., 둘 다 없으면 기본 브라우저 탭)
        │
        ▼
브라우저의 GUI (ui/index.html) → fetch()로 /api/* 호출
        │
        ▼
서버가 runner를 판별해 엔진 실행
        │
        ▼
git log 수집 → 노트의 <!-- WORKLOG:AUTO:START --> ~ <!-- WORKLOG:AUTO:END --> 구역만 갱신
```

**runner 판별 규칙** (`config.json`의 `runner` 값에 따라):

| runner 값 | 동작 |
|---|---|
| `auto` (기본) | Windows이면서 WSL이 설치돼 있으면 → `wsl python3`로 엔진 실행(WSL 안의 저장소도 읽을 수 있음). 그 외(Linux/Mac, 또는 WSL 없는 Windows)에는 → 로컬 `python3`로 직접 실행 |
| `native` | 항상 로컬 `python3`로 직접 실행 (WSL 사용 안 함) |
| `wsl` | 항상 `wsl python3`로 실행 (Windows + WSL 환경 전용) |

즉 Windows에서 실제 git 저장소들이 WSL 안에 있는 경우, GUI/서버는 Windows 파이썬으로 돌지만 커밋 수집만 WSL로 위임하는 브리지 구조입니다. Linux/Mac 사용자는 이 브리지 없이 바로 `native`로 동작합니다.

폰트(Pretendard, Galmuri11)는 `ui/fonts/`에 로컬로 번들되어 있어 오프라인에서도 동일한 화면을 볼 수 있습니다 — 외부 CDN 요청이 없습니다.

---

## 트러블슈팅

| 증상 | 원인 / 해결 |
|---|---|
| 포트 충돌 | 8770번이 사용 중이면 자동으로 8771, 8772... 순서로 다음 빈 포트를 찾습니다. 별도 조치 불필요 |
| 브라우저가 안 열림 | Edge/Chrome 앱모드 실행이 실패하면 기본 브라우저 탭으로 자동 폴백됩니다. 터미널(`commitomato.sh`, `python`)로 실행했다면 콘솔에 `CommiTomato → http://127.0.0.1:<포트>/` 주소가 출력됩니다. `CommiTomato.bat`처럼 `pythonw`로 떠서 콘솔 창이 없는 경우엔 그 출력을 볼 수 없으니, 이때는 `http://127.0.0.1:8770/`을 아무 브라우저에나 직접 입력해보고 안 되면 8771, 8772... 순서로 다음 포트를 시도해보세요 (8770이 이미 사용 중이었다면 실제로는 그다음 포트에서 떠 있는 것입니다) |
| Windows인데 WSL이 없음 | `runner: "auto"`는 WSL이 없으면 자동으로 `native`로 폴백되므로 보통 별도 설정이 필요 없습니다. 문제가 있으면 `config.json`의 `"runner"`를 `"native"`로 명시적으로 바꾸세요 (단, 대상 저장소가 WSL 안에만 있다면 native로는 접근할 수 없으니 WSL을 설치하거나 저장소를 Windows 경로로 옮겨야 합니다) |
| 폰트가 깨져 보임 | `ui/fonts/` 폴더(Pretendard·Galmuri11 woff2)가 함께 클론됐는지 확인하세요. 로컬 파일이라 인터넷 연결과는 무관합니다 |
| 근무일지에 내 커밋이 안 보임 | `config.json`의 `email`(또는 해당 repo의 `repos[].email`)이 git commit author 이메일과 일치하는지 확인하세요. 비워두면(`""`) 그 repo의 전체 커밋이 포함됩니다 |
| 저장소를 못 찾음 | `repos[].path`는 반드시 **로컬에 이미 clone된** git 저장소 경로여야 합니다(원격 URL 자동 clone 기능 없음). 경로가 없으면 해당 repo만 건너뛰고 로그에 경고가 남습니다 |

---

## 제한사항

- `runner: wsl`일 때 `repos[].path`는 WSL에서 보이는 경로(`~/...`, `/home/...`, `/mnt/c/...`)여야 합니다. Windows 드라이브 경로(`C:\...`)는 wsl 러너에서 저장소로 인식되지 않습니다(노트 경로만 자동 변환됨).
- `runner: native`(WSL 없는 Windows)에서는 `C:\...` 드라이브 경로 저장소에 **이메일 필터를 함께** 쓰는 조합이 지원되지 않습니다(경로의 `:`와 이메일의 `:`가 충돌). 이 경우 **이메일 필터를 비우거나**(드라이브 경로 자체는 필터 없이 정상 동작), `runner: wsl`로 두고 `/mnt/c/...` 경로(드라이브 콜론이 없음)를 쓰세요. 슬래시만 바꾼 `C:/...`는 여전히 드라이브 콜론이 남아 해결되지 않습니다.
