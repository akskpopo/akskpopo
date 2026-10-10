#!/usr/bin/env python3
"""에피소드 JSON -> 세로형 쇼츠 MP4 렌더링.

사용법:
    python3 make_video.py episodes/ep01.json            # 음성 포함 (edge-tts, 인터넷 필요)
    python3 make_video.py episodes/ep01.json --no-tts   # 무음 + 자막만

출력: out/<id>.mp4, out/<id>_thumb.png
"""
import argparse, asyncio, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT = ROOT / "assets" / "NotoSansKR-Bold.otf"
W, H = 1080, 1920


def render_scene(scene, idx, total, path):
    img = Image.new("RGB", (W, H), scene.get("bg", "#111111"))
    d = ImageDraw.Draw(img)
    accent = scene.get("accent", "#FFD400")
    lines = scene["text"].split("\n")
    size = 110
    font = ImageFont.truetype(str(FONT), size)
    while max(d.textlength(l, font=font) for l in lines) > W - 160 and size > 50:
        size -= 6
        font = ImageFont.truetype(str(FONT), size)
    line_h = int(size * 1.35)
    y = (H - line_h * len(lines)) // 2
    for i, line in enumerate(lines):
        w = d.textlength(line, font=font)
        color = accent if i == len(lines) - 1 else "#FFFFFF"
        d.text(((W - w) / 2, y + i * line_h), line, font=font, fill=color)
    # 상단 시리즈 라벨, 하단 진행 바
    small = ImageFont.truetype(str(FONT), 44)
    label = "그돈이면 계산기"
    d.text(((W - d.textlength(label, font=small)) / 2, 180), label, font=small, fill="#888888")
    d.rectangle([80, H - 160, W - 80, H - 150], fill="#333333")
    d.rectangle([80, H - 160, 80 + int((W - 160) * (idx + 1) / total), H - 150], fill=accent)
    img.save(path)


async def tts(text, voice, out):
    import edge_tts
    kw = {}
    if os.environ.get("HTTPS_PROXY"):
        kw["proxy"] = os.environ["HTTPS_PROXY"]
    await edge_tts.Communicate(text, voice, **kw).save(out)


def audio_len(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--no-tts", action="store_true")
    a = ap.parse_args()
    ep = json.loads(Path(a.episode).read_text(encoding="utf-8"))
    out_dir = ROOT / "out"; out_dir.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    segs = []
    scenes = ep["scenes"]
    for i, sc in enumerate(scenes):
        png = tmp / f"s{i:02d}.png"; seg = tmp / f"s{i:02d}.mp4"
        render_scene(sc, i, len(scenes), png)
        dur = sc.get("duration", 3.0)
        audio = None
        if not a.no_tts:
            mp3 = tmp / f"s{i:02d}.mp3"
            try:
                asyncio.run(tts(sc.get("narration", sc["text"]), ep.get("voice", "ko-KR-InJoonNeural"), str(mp3)))
                if mp3.stat().st_size > 0:
                    audio = mp3; dur = max(dur, audio_len(str(mp3)) + 0.4)
            except Exception as e:
                print(f"[warn] TTS 실패(장면 {i}): {e} -> 무음 처리", file=sys.stderr)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(png)]
        if audio:
            cmd += ["-i", str(audio)]
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        cmd += ["-t", f"{dur:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-shortest", str(seg)]
        subprocess.run(cmd, check=True)
        segs.append(seg)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    final = out_dir / f"{ep['id']}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(final)], check=True)
    # 썸네일 = 첫 장면
    shutil.copy(tmp / "s00.png", out_dir / f"{ep['id']}_thumb.png")
    shutil.rmtree(tmp)
    print(f"완료: {final} ({audio_len(str(final)):.1f}s)")


if __name__ == "__main__":
    main()
