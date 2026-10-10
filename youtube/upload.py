#!/usr/bin/env python3
"""YouTube Data API로 업로드. 최초 1회 브라우저 OAuth 로그인 필요.

준비:
  1. https://console.cloud.google.com 에서 프로젝트 생성 -> YouTube Data API v3 사용 설정
  2. OAuth 클라이언트 ID(데스크톱 앱) 생성 -> client_secret.json 을 이 폴더에 저장
  3. OAuth 동의 화면 > 테스트 사용자에 본인 구글 계정 추가
  4. pip install -r requirements.txt

사용법:
  python3 upload.py episodes/ep01.json                 # 비공개(private)로 업로드
  python3 upload.py episodes/ep01.json --privacy public

주의: 구글 심사(앱 검증)를 안 받은 프로젝트는 API 업로드가 강제로 '비공개'가 됩니다.
      업로드 후 YouTube Studio에서 공개로 바꾸면 됩니다 (클릭 2번).
"""
import argparse, json
from pathlib import Path
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def creds():
    tok = ROOT / "token.json"
    if tok.exists():
        c = Credentials.from_authorized_user_file(tok, SCOPES)
        if c.valid:
            return c
    flow = InstalledAppFlow.from_client_secrets_file(ROOT / "client_secret.json", SCOPES)
    c = flow.run_local_server(port=0)
    tok.write_text(c.to_json())
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    a = ap.parse_args()
    ep = json.loads(Path(a.episode).read_text(encoding="utf-8"))
    video = ROOT / "out" / f"{ep['id']}.mp4"
    if not video.exists():
        raise SystemExit(f"{video} 없음. 먼저 make_video.py 실행")
    yt = build("youtube", "v3", credentials=creds())
    body = {
        "snippet": {"title": ep["title"][:100], "description": ep["description"],
                    "tags": ep.get("tags", []), "categoryId": "22", "defaultLanguage": "ko"},
        "status": {"privacyStatus": a.privacy, "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"업로드 {int(status.progress() * 100)}%")
    print(f"완료: https://youtube.com/shorts/{resp['id']}  (상태: {a.privacy})")


if __name__ == "__main__":
    main()
