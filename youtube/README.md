# youtube/ — 그돈이면 계산기 제작 파이프라인

```bash
cd youtube
pip install -r requirements.txt
python3 make_video.py episodes/ep01.json        # out/ep01.mp4 (음성 포함)
python3 upload.py episodes/ep01.json            # 비공개 업로드 (최초 1회 브라우저 로그인)
```

- 기획서: `PLAN.md`
- 대본: `episodes/*.json` (장면별 화면 텍스트 / 나레이션 / 길이 / 색)
- 폰트: `assets/NotoSansKR-Bold.otf` (Noto Sans CJK, SIL OFL)
- `client_secret.json`, `token.json`, `out/` 는 커밋 금지 (.gitignore 처리됨)
