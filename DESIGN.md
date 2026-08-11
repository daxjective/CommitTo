# CommiTomato (커밋토) — 설계 문서

> git 커밋 이력을 모아 **근무일지 자동 초안**을 만들고, 토마토 키캡 감성의 GUI로 관리하는 독립 도구.
> 작성일: 2026-08-11 · 상태: 검토 대기

---

## 0. 핵심 결정 (먼저 읽기)

| 결정 | 내용 | 왜 |
|---|---|---|
| **이름** | CommiTomato / 커밋토 (commit + tomato) | 사용자 지정 |
| **GUI 방식** | ~~tkinter~~ → **웹 UI(HTML) + 파이썬 로컬 서버** | 목업(토마토 키캡·타건음·픽셀폰트 로그)을 tkinter로는 렌더 불가. 웹은 가능 + 설치 0(표준 라이브러리) + 이식성↑ |
| **커밋 소스** | 로컬 git 저장소 N개 (원격 URL clone 없음) | 사용자 선택 · YAGNI |
| **배포** | 새 독립 repo `daxjective/CommiTomato` | 사용자 선택 · clone→설정→끝 |
| **설정** | GUI 설정 화면 → `config.json` (git 제외) | 사용자 선택 · 다른 사용자도 자기 정보만 넣으면 동작 |
| **위치** | `C:\Users\cloocus\Documents\CommiTomato\` (볼트 옆) | Windows 디스크라 GUI 빠름 |
| **볼트** | 기존 도구 파일 제거, 얇은 샥 bat 1개만 | 중복 제거, 관리 1곳 |

---

## 1. 목표 / 비목표

**목표**
- 여러 로컬 git 저장소의 (내 이메일) 커밋을 모아 `근무일지_YYYY-MM.md`의 "자동 초안" 구역을 갱신.
- 예쁜 GUI: 갱신 버튼 / 노트 열기 / 설정(이름·이메일·저장소·노트 폴더).
- 다른 PC·다른 사용자 이식성: clone → 설정 입력 → 동작. 하드코딩 경로 없음.
- 설치 최소화: 파이썬 표준 라이브러리 + (Windows는 WSL 브리지) 만으로 동작.

**비목표 (YAGNI)**
- 원격 URL 자동 clone/pull (로컬 저장소만).
- 자동 초안 → 정리본 다듬기 자동화 (그건 기존 `worklog` Claude 스킬/사람 몫, 이 도구는 초안 생성까지).
- 로그인·멀티유저 서버·DB. (config.json 로컬 파일 하나로 충분.)
- 실시간 스트리밍 로그(SSE)는 v1 선택사항.

---

## 2. 아키텍처

```
[더블클릭 CommiTomato.bat]
        │
        ▼
[Windows python] launcher.py
   ├─ 로컬 HTTP 서버 기동 (127.0.0.1:PORT, 표준 http.server)
   └─ 브라우저 앱모드 열기 (Edge/Chrome --app, 실패 시 기본 브라우저)
        │
        ▼
[브라우저]  ui/index.html  ← 목업 그대로 (토마토 키캡)
   │  fetch()
   ▼
[서버 핸들러]  /api/update, /api/config, /api/open, /api/quit
   │  갱신 요청 시
   ▼
[runner 판별]  Windows+WSL → `wsl python3 engine.py …`  /  네이티브 → `python3 engine.py …`
   │
   ▼
[engine.py]  git log 수집 → 노트의 <!-- AUTO --> 구역 갱신 → "갱신 완료: <경로>" 출력
```

**"Windows 앞 + WSL 뒤" 브리지 유지 이유:** 대상 저장소(`~/ais/*`)가 WSL 안에 있음. GUI/서버는 Windows 파이썬으로 돌지만, git 수집은 `wsl python3`로 넘김. 네이티브 Linux/Mac 사용자는 이 브리지 없이 바로 실행(runner=native).

---

## 3. 컴포넌트 (각자 단일 책임)

| 파일 | 책임 | 의존 |
|---|---|---|
| `commitomato/engine.py` | 커밋로그→자동초안 (기존 엔진 이식, 인터페이스 동일: `--note/--repo/--scan-repo/--title`) | git |
| `commitomato/config.py` | `config.json` 로드/저장, 기본값, runner 판별, 경로 변환(win↔wsl) | 표준 라이브러리 |
| `commitomato/server.py` | 로컬 HTTP 서버 + `/api/*` 핸들러, 정적 파일 서빙 | engine, config |
| `commitomato/launcher.py` | 서버 기동 + 브라우저 앱모드 열기 + 종료 처리 | server |
| `ui/index.html` | GUI (메인 + 설정 뷰). 목업 스타일 유지 | (CDN 폰트 + 폴백) |
| `CommiTomato.bat` | Windows 진입점 (self-locating, pythonw) | launcher |
| `commitomato.sh` | Linux/Mac 진입점 | launcher |
| `config.example.json` | 설정 템플릿 (커밋됨) | — |
| `README.md` | 사용법 (독립 실행 상세) | — |

---

## 4. 설정 스키마 `config.json` (GUI가 읽고 씀 · `.gitignore`)

```json
{
  "name": "다빈",
  "email": "daxjective@gmail.com",
  "note_dir": "C:\\Users\\cloocus\\Documents\\Obsidian Vault\\40.일지\\01.ais",
  "note_prefix": "근무일지",
  "runner": "auto",
  "repos": [
    { "path": "~/ais/qa" },
    { "path": "~/ais/cloosphere-docs", "email": "daxjective@gmail.com" }
  ]
}
```

| 필드 | 의미 |
|---|---|
| `name` | 표기용(선택) |
| `email` | 내 신원. repo가 자체 `email`을 안 적으면 이 값으로 "내 커밋만" 필터. 빈 값이면 전체 커밋 |
| `note_dir` | 노트 저장 폴더 (Windows/WSL 경로 아무거나 — 서버가 runner에 맞게 변환) |
| `note_prefix` | 파일명 접두어 (기본 `근무일지`) → `근무일지_2026-08.md` |
| `runner` | `auto`(기본) / `native` / `wsl` |
| `repos[].path` | 로컬 git 경로 (`~` 확장) |
| `repos[].email` | 그 repo 전용 필터(선택, 전역 `email` 덮어씀; `""`이면 전체 커밋) |

- `repos[0]`가 scan-repo(커밋 없는 날 파일수정 감지)로도 쓰임.
- `config.json` 없으면 GUI 설정 화면이 첫 실행 안내를 띄움.

---

## 5. GUI 화면 (목업 스타일 유지)

**메인 뷰** (제공된 목업 그대로):
- 🍅 헤더 + 부제(대상 달·설정 요약)
- 키캡 버튼: `↻ 자동 초안 갱신`(토마토), `📄 노트 열기`(크림), `⚙`(설정 진입), `ESC`(닫기)
- 미니 모니터 로그 뷰어(픽셀폰트 Galmuri, 타건음 AudioContext)

**설정 뷰** (같은 키캡 스타일로 신규):
- 이름 / 이메일 입력
- 노트 폴더 (표시 + 변경 입력)
- 저장소 리스트: 행마다 `경로` + `이메일(선택)` + `[제거]`, 하단 `[+ 추가]`
- `[저장]`(토마토 키캡) / `[취소]`
- 저장 시 `POST /api/config`

> 폰트: **로컬 번들** — `ui/fonts/`에 Pretendard(400·500·700·800) + Galmuri11(Regular) woff2 직접 포함. 인터넷 없이도 동일 룩, 외부 요청 0 (둘 다 OFL 오픈소스). 만일의 로드 실패 대비로 시스템/monospace 폴백만 남겨둠. CDN `@import` 제거.
> 타건음·애니메이션·색상 팔레트: 목업 CSS/JS 그대로 이식.

---

## 6. 백엔드 API (localhost 동일 출처)

| 메서드·경로 | 동작 | 응답 |
|---|---|---|
| `GET /` | `ui/index.html` | HTML |
| `GET /api/config` | 현재 config(없으면 기본값) | JSON |
| `POST /api/config` | config.json 저장(검증 후) | `{ok:true}` |
| `POST /api/update` | 엔진 실행(runner 판별) | `{ok, log, note_path}` |
| `POST /api/open` | 노트를 기본 앱으로 열기(win 경로 변환 후 `startfile`/`open`/`xdg-open`) | `{ok}` |
| `POST /api/quit` | 서버 종료 (창 unload 시 `sendBeacon`) | — |

- 서버는 `127.0.0.1`만 바인딩(외부 노출 없음). 포트: 고정 후보 몇 개 순회(예: 8770→8771…).
- `/api/update`는 엔진 완료 후 전체 로그+노트경로 반환(v1). 실시간 스트리밍은 선택 개선.

---

## 7. runner 자동 판별 (이식성 핵심)

```python
def resolve_runner(cfg):
    r = cfg.get("runner", "auto")
    if r != "auto":
        return r
    if os.name == "nt" and shutil.which("wsl"):
        return "wsl"      # Windows + WSL 있으면 브리지
    return "native"        # Linux/Mac, 또는 WSL 없는 Windows
```

- **wsl**: engine 경로/노트 경로를 `wslpath`로 `/mnt/c/…` 변환, `wsl python3 engine …` 실행. repo `~`는 WSL에서 확장.
- **native**: `sys.executable engine …` 바로 실행.

---

## 8. Repo 구조

```
CommiTomato/
├─ commitomato/
│   ├─ engine.py
│   ├─ config.py
│   ├─ server.py
│   └─ launcher.py
├─ ui/
│   ├─ index.html          # 메인 + 설정 (단일 페이지)
│   └─ fonts/              # Pretendard 400·500·700·800 + Galmuri11 (woff2, 로컬 번들)
├─ CommiTomato.bat         # Windows 더블클릭
├─ commitomato.sh          # Linux/Mac
├─ config.example.json
├─ .gitignore              # config.json, __pycache__/, *.pyc
├─ DESIGN.md               # 이 문서
└─ README.md
```

---

## 9. 볼트 마이그레이션 (전/후)

| 대상 | 지금 | 이후 |
|---|---|---|
| `.claude/scripts/gen_worklog.py` | wrapper | **삭제** (→ engine.py로 이식) |
| `.claude/scripts/worklog_gui.py` | tkinter GUI | **삭제** |
| `.claude/scripts/worklog.local.txt` | 설정 | **삭제** (→ config.json) |
| `.gitignore` worklog.local.txt 줄 | 있음 | 제거(pycache 줄은 유지) |
| `근무일지 갱신.bat` | 실동작 | **샥 1줄**: `%~dp0..\CommiTomato\CommiTomato.bat` 호출 |
| `_명령어 사용법.md` 3번 | 볼트 스크립트 설명 | CommiTomato + 샥 방식으로 갱신 |

- 제거 전 확인: 어떤 hook/settings가 `gen_worklog`를 자동 호출하지 않는지 grep.

---

## 10. 배포

- `.gitignore`: `config.json`, `__pycache__/`, `*.pyc`
- `gh repo create daxjective/CommiTomato --private --source=. --push` (**Private 확정** — 나중에 public 전환 가능)
- 다른 사용자: clone → `config.example.json` 복사 → `config.json` 자기 정보 입력(또는 GUI 설정) → 실행.

---

## 11. 에러 처리 / 엣지케이스

- WSL 없음/꺼짐 → runner=native 폴백 또는 명확한 에러 로그.
- engine은 항상 exit 0(기존 정책) — git 저장소 없어도 죽지 않고 "커밋 0"으로.
- 존재하지 않는 repo 경로 → 그 repo만 건너뜀 + 로그 경고.
- 포트 사용 중 → 다음 후보 포트.
- 폰트: 로컬 번들이라 오프라인에서도 정상 렌더. 만일 로드 실패 시 시스템 폰트 폴백.
- 브라우저 앱모드 실패 → 기본 브라우저 탭.

---

## 12. 테스트

- `engine.py`: 기존 엔진과 동일 동작(회귀) — 임시 git repo에 커밋 심고 초안 구역 생성 확인.
- `config.py`: 로드/저장 왕복, runner 판별(Win/WSL·Linux 케이스), 경로 변환.
- `server.py`: 각 `/api/*` 정상/에러 응답(로컬 요청).
- 수동 E2E: 더블클릭 → 갱신 → 노트 열기 → 설정 저장.

---

## 13. 리스크 / 열린 질문

1. ~~repo 공개 범위~~ — **Private 확정.**
2. ~~폰트 오프라인~~ — **로컬 번들 확정** (Pretendard 400·500·700·800 + Galmuri11 Regular → `ui/fonts/`, woff2).
3. **브라우저 앱모드 종료 UX** — 창 닫아도 서버 남을 수 있음 → `sendBeacon('/api/quit')` + 유휴 타임아웃으로 처리.
4. **엔진 중복** — claude-workspace의 worklog 스킬 엔진과 CommiTomato 엔진 2벌 공존(각기 다른 진입점). 당분간 허용, 드리프트 시 정리.
