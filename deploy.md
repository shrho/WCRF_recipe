# WCRF Recipe Book — 외부 호스팅 배포 가이드 (Render.com 권장)

이 앱은 Flask + SQLite 기반이며, 레시피 이미지는 앱 내 `static/vault-images/`에 복사되어 포함되므로 외부 서버에서도 이미지가 정상적으로 표시됩니다.

## 1. 저장소 준비

앱 폴더를 Git 저장소로 만들고 GitHub에 푸시합니다.

```bash
cd /Users/shrho/wcrf-recipe-app
git init
git add .
git commit -m "Initial recipe book with auth, boards, and social features"
# GitHub 저장소 생성 후 remote 추가 및 푸시
git remote add origin <당신-GitHub-저장소-URL>
git branch -M main
git push -u origin main
```

## 2. Render에 배포

1. [Render](https://render.com)에 가입/로그인합니다.
2. "New +" → "Web Service" 선택 → GitHub 저장소 연결.
3. 아래 설정 확인:
   - Runtime: Python
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
4. 환경 변수 `SECRET_KEY`를 임의의 임의 문자열로 설정합니다(또는 render.yaml이 자동 생성).
5. "Create Web Service" 클릭.

배포가 완료되면 Render가 부여한 URL(예: `https://wcrf-recipe-book.onrender.com`)로 외부에서 접속할 수 있습니다.

## 3. 최초 관리자 계정

앱 시작 시 기본 관리자 계정이 자동 생성됩니다.

- 아이디: `admin`
- 비밀번호: `admin123`

로그인 후 비밀번호를 변경하고, `/admin`에서 회원 관리를 하세요.

## 4. Android에 앱처럼 설치 (PWA)

이 앱은 **Progressive Web App(PWA)** 입니다. 앱스토어 업로드 없이 Android 홈 화면에
아이콘을 만들고, 전 화면으로, 오프라인에서도 실행할 수 있습니다.

> PWA는 **HTTPS**에서 동작합니다. Render는 HTTPS를 자동으로 제공하므로 그대로 됩니다.
> 로컬에서 `http://127.0.0.1`으로 테스트할 때도 Chrome은 localhost를 안전한 origin으로
> 취급하므로 설치가 됩니다.

### 설치 방법 (Android Chrome)
1. 배포 URL(예: `https://wcrf-recipe-book.onrender.com`)을 Android Chrome에서 열기.
2. 화면 하단에 뜨는 **"설치" 배너**를 누르거나, 우측 상단 `⋮` 메뉴 → **"홈 화면에 추가 / 앱 설치"**.
3. 홈 화면에 **WCRF 레시피북** 아이콘이 생기고, 전 화면으로 실행됩니다.

### 동작 원리
- `GET /manifest.json` — 앱 명세(이름, 아이콘, `display: standalone`, 테마 색상 `#7a1f2b`).
- `GET /sw.js` — 서비스 워커(앱 셸 프리캐시 + 오프라인 폴백). `Cache-Control: no-cache`로 배포 시 자동 갱신됩니다.
- `templates/base.html`은 `<link rel="manifest">`와 `theme-color` meta를 모든 페이지에 포함하고,
  `static/app.js`가 서비스 워커를 등록하고 `beforeinstallprompt`를 잡아 설치 배너를 표시합니다.
- 아이콘은 `static/icons/`(192/512/maskable). 필요하면 `pip install Pillow` 후
  `python scripts/make_icons.py`로 재생성합니다.

### 오프라인 한계
- 서비스 워커는 방문한 페이지/이미지를 캐시하지만, **서버 측 SQLite(`memos.db`)에는 오프라인으로 쓸 수 없습니다.**
  메모·즐겨찾기·게시글 쓰기 등은 네트워크 연결이 필요합니다.
- `memos.db`는 Render 무료 플랜에서 재배포 시 초기화될 수 있습니다(중요 데이터는 외부 DB 연동을 권장).

## 대안 호스팅

- **Railway**: `railway up`으로 배포, 시작 명령은 `gunicorn app:app`
- **Fly.io**: `fly launch` 후 `fly deploy`
- **PythonAnywhere**: Flask 웹 앱으로 수동 구성, WSGI 파일에서 `app` 객체 참조

## 참고

- 이미지 경로: `/image/<파일명>`은 우선 `static/vault-images/`에서 제공하며, 없으면 개발용 로컬 볼트를 fallback으로 탐색합니다.
- 데이터베이스 `memos.db`는 Render의 디스크에 저장됩니다(무료 플랜은 재배포 시 데이터 초기화될 수 있음. 중요한 데이터는 외부 DB 연동을 고려하세요).
