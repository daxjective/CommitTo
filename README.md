# 🍅 CommiTomato (커밋토)

git 커밋만 긁어서 근무일지 자동 초안을 써주는 로컬 도구. 더블클릭 하나로 뜨는 GUI, 설치는 없음(파이썬 표준 라이브러리만 사용).

매일 "오늘 뭐했더라" 하며 손으로 채워 넣는 게 귀찮아서 만들었다. 로컬 git 저장소들의 커밋(+오늘 만진 파일)만 긁어다 노트의 **자동 초안 구역**에 채워주고, 사람이 직접 다듬는 "정리본"은 절대 안 건드린다.

## 지금 써보기

```bash
git clone https://github.com/daxjective/CommiTomato.git
cd CommiTomato
cp config.example.json config.json   # Windows면 copy config.example.json config.json
```

`config.json`에 `email`(내 커밋 필터), `note_dir`(노트 저장 위치), `repos`(내 로컬 git 저장소들)만 채우면 끝. 이 파일은 안 만들어도 상관없음 — 그냥 실행해서 GUI의 `⚙ 설정`에서 입력·저장하면 그때 자동으로 생긴다.

실행:
- **Windows** → `CommiTomato.bat` 더블클릭
- **Mac/Linux** → `./commitomato.sh`

브라우저가 뜨면 `↻ 자동 초안 갱신` 누르면 끝. 바탕화면에 🍅 아이콘 두고 싶으면 `바로가기 만들기.bat` 한 번만 실행.

<img src="assets/screenshots/idle-log-tab.png" width="420" alt="첫 실행 화면 — 로그 탭에 준비 완료 메시지">

이렇게 뜨면 성공. `↻ 자동 초안 갱신`을 누르면 로그 탭에 진행 상황이 실시간으로 찍힌다.

`config.json`은 `.gitignore`에 있어서 커밋 안 됨 — 각자 자기 정보 넣어도 안전함.

---

## 뭘 하는 도구인가

- 로컬 git 저장소 여러 개의 커밋(+오늘 수정한 파일)을 모아 `근무일지_YYYY-MM.md`의 **자동 초안 구역만** 갱신
- 정리본(사람이 직접 쓰는 부분)은 손 안 댐
- 로그인 없음, DB 없음, 원격 clone 없음 — 이미 로컬에 있는 저장소만 봄
- 헤더 월 피커로 지난 달도 백필 가능. 단 "커밋 없는 날"을 파일 수정시각으로 잡는 건 **오늘만** 유효해서, 지난 달은 커밋 기록만 채워짐
- 로그/미리보기 탭에서 생성된 노트를 앱 안에서 바로 읽을 수 있음. 외부 편집은 `📄 노트 열기`

<img src="assets/screenshots/preview-tab.png" width="420" alt="미리보기 탭 — 생성된 근무일지를 앱 안에서 바로 읽기">

`미리보기` 탭 누르면 방금 갱신된 노트를 이렇게 바로 읽어볼 수 있다(외부 앱 안 켜도 됨).

## 설정 필드

<img src="assets/screenshots/settings-panel.png" width="480" alt="⚙ 설정 화면 — 이름·이메일·노트 폴더·저장소 목록 입력">

`⚙ 설정` 누르면 이 화면. 아래 표는 여기서 입력한 값들이 `config.json`에 어떻게 저장되는지의 상세.

| 필드 | 의미 |
|---|---|
| `name` | 표기용 이름 (선택) |
| `email` | 내 신원. repo 항목에 자체 `email`이 없으면 이걸로 "내 커밋만" 필터. 빈 값(`""`)이면 그 repo 전체 커밋을 가져옴 |
| `note_dir` | 근무일지 저장 폴더. Windows 경로든 WSL 경로든 그대로 적으면 실행 시 runner에 맞게 변환됨 |
| `note_prefix` | 파일명 접두어. 기본 `근무일지` → `근무일지_2026-08.md`처럼 생성 |
| `runner` | 커밋 수집 엔진 실행 방식: `auto`(기본) / `native` / `wsl` — 아래 "동작 원리" 참고 |
| `repos` | 대상 로컬 git 저장소 목록. `{ "path": "...", "email": "..." }` (`email`은 선택, 전역 값을 덮어씀) |
| `repos[].path` | 로컬 git 저장소 경로. `~` 자동 확장. **원격 URL 아님** — 자동 clone 기능 없음 |
| `repos[].email` | 이 repo에서만 쓸 필터 이메일(선택). `""`로 명시하면 이 repo만 전체 커밋 포함 |

`repos`의 **첫 번째 항목**은 "커밋 없는 날에도 오늘 수정한 파일" 감지용 스캔 대상으로도 같이 쓰임.

## 동작 원리

```
더블클릭 CommiTomato.bat (또는 ./commitomato.sh)
        │
        ▼
python -m commitomato.launcher
   ├─ 로컬 HTTP 서버 기동 (127.0.0.1, 8770부터 빈 포트 찾음)
   └─ 브라우저 앱모드로 열기 (Edge/Chrome --app=..., 둘 다 없으면 기본 브라우저)
        │
        ▼
GUI(ui/index.html) → fetch()로 /api/* 호출
        │
        ▼
서버가 runner 판별해 엔진 실행 → git log 수집
        │
        ▼
노트의 <!-- WORKLOG:AUTO:START --> ~ END 구역만 갱신
```

| runner | 동작 |
|---|---|
| `auto`(기본) | Windows + WSL 설치돼 있으면 `wsl python3`로 엔진 실행(WSL 안 저장소도 읽음). 그 외엔 로컬 `python3` |
| `native` | 항상 로컬 `python3` |
| `wsl` | 항상 `wsl python3` (Windows+WSL 전용) |

즉 Windows에서 실제 저장소가 WSL 안에 있으면, GUI/서버는 Windows 파이썬으로 뜨고 커밋 수집만 WSL로 위임하는 구조. Linux/Mac은 이 브리지 없이 바로 `native`.

폰트(Pretendard, Galmuri11)는 `ui/fonts/`에 로컬 번들 — 오프라인에서도 그대로 뜸, 외부 CDN 요청 없음.

## 안 될 때

| 증상 | 해결 |
|---|---|
| 포트 충돌 | 8770이 쓰이는 중이면 8771, 8772... 자동으로 다음 빈 포트 찾음. 조치 불필요 |
| 브라우저가 안 뜸 | Edge/Chrome 앱모드 실패 시 기본 브라우저로 자동 폴백. `commitomato.sh`/`python`으로 터미널 실행했다면 콘솔에 `http://127.0.0.1:<포트>/` 주소가 찍힘. `CommiTomato.bat`(`pythonw`, 콘솔 없음)로 떴는데 안 열리면 `http://127.0.0.1:8770/`부터 직접 입력해보고 8771, 8772...로 넘어가보기 |
| Windows인데 WSL 없음 | `runner: "auto"`가 자동으로 `native`로 폴백하니 보통 손댈 필요 없음. 안 되면 `config.json`의 `runner`를 `"native"`로 명시 (단 대상 저장소가 WSL 안에만 있으면 native로는 못 봄 — WSL을 설치하거나 저장소를 Windows 경로로) |
| 폰트가 깨짐 | `ui/fonts/`(Pretendard·Galmuri11 woff2)가 clone에 같이 왔는지 확인. 로컬 파일이라 인터넷과 무관 |
| 내 커밋이 안 보임 | `config.json`의 `email`(또는 `repos[].email`)이 git commit author 이메일과 일치하는지 확인. 비워두면(`""`) 그 repo 전체 커밋 포함 |
| 저장소를 못 찾음 | `repos[].path`는 **이미 로컬에 clone된** 경로여야 함(자동 clone 없음). 없으면 그 repo만 건너뛰고 로그에 경고 남음 |

## 제한사항

- `runner: wsl`일 때 `repos[].path`는 WSL 쪽 경로(`~/...`, `/home/...`, `/mnt/c/...`)여야 함. Windows 드라이브 경로(`C:\...`)는 wsl 러너에서 저장소로 인식 안 됨(노트 경로만 자동 변환됨)
- `runner: native`(WSL 없는 Windows)에서는 `C:\...` 드라이브 경로 저장소 + 이메일 필터 조합이 안 됨(경로의 `:`와 이메일의 `:`가 충돌). 이메일 필터를 비우거나, `runner: wsl`로 두고 `/mnt/c/...` 경로(드라이브 콜론 없음)를 쓸 것. `C:/...`처럼 슬래시만 바꿔도 드라이브 콜론은 남아서 해결 안 됨

## 다른 OS (Linux / Mac)

WSL 브리지 없이 파이썬이 바로 엔진을 실행한다.

```bash
git clone https://github.com/daxjective/CommiTomato.git
cd CommiTomato
cp config.example.json config.json
$EDITOR config.json          # email / note_dir / repos 채우기

./commitomato.sh
```

`runner`는 `"auto"`(기본값) 그대로 두면 Linux/Mac에선 알아서 `native`로 동작한다. 브라우저가 안 뜨면 콘솔에 찍히는 `http://127.0.0.1:<포트>/`를 직접 열면 됨.
