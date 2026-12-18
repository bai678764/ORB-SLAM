#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
capture_model_video.py — 用 Chrome 无头模式逐帧截取 Three.js 3D 模型，
                          合成配套漫游视频。视频与 3D 模型 100% 同源。

原理：录制版 HTML 支持 ?angle= 参数控制房间旋转角度，
      Chrome --headless --screenshot 逐帧截图，cv2 合成 mp4。

用法:
  python3 python/capture_model_video.py --out synthetic_dataset/model_video
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path
import urllib.parse

import cv2

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
ROOT = Path(__file__).resolve().parent.parent
REC_HTML = ROOT / "docs" / "室内三维模型_录制.html"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='synthetic_dataset/model_video')
    ap.add_argument('--frames', type=int, default=120)
    ap.add_argument('--fps', type=int, default=30)
    args = ap.parse_args()
    out = (ROOT/args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    if not CHROME or not Path(CHROME).exists():
        print("[错误] 未找到 Chrome:", CHROME)
        return 1

    # file URL（URL 编码中文路径）
    url = "file:///" + str(REC_HTML).replace("\\", "/")
    # 只编码非 ASCII 字符，保留 / : ? = & 等
    from urllib.parse import quote
    url = quote(url, safe="/:?=&%")

    tmp = Path(tempfile.mkdtemp(prefix="cap3d_"))
    print(f"逐帧截图 {args.frames} 帧...")
    frames = []
    for i in range(args.frames):
        angle = 2 * 3.14159265 * i / args.frames
        frame_url = f"{url}?angle={angle:.4f}"
        shot = tmp / f"f_{i:04d}.png"
        profile = tmp / f"prof_{i}"
        cmd = [CHROME, "--headless=new", "--disable-gpu",
               "--enable-unsafe-swiftshader", "--use-gl=angle",
               "--use-angle=swiftshader", "--no-sandbox", "--hide-scrollbars",
               f"--user-data-dir={profile}",
               "--window-size=960,540", "--virtual-time-budget=1200",
               "--disable-extensions", "--no-first-run",
               f"--screenshot={shot}", frame_url]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=25)
        except subprocess.TimeoutExpired:
            pass  # 超时也检查是否已有截图
        if shot.exists():
            frames.append(shot)
        if (i+1) % 20 == 0:
            print(f"  {i+1}/{args.frames}")

    if not frames:
        print("[错误] 没有截到任何帧")
        shutil.rmtree(tmp, ignore_errors=True)
        return 1

    print(f"成功截图 {len(frames)} 帧，合成视频...")
    first = cv2.imread(str(frames[0]))
    h, w = first.shape[:2]
    video = out / "model_walkthrough.mp4"
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*'mp4v'), args.fps, (w, h))
    for f in frames:
        img = cv2.imread(str(f))
        if img is not None and img.shape[:2] == (h, w):
            writer.write(img)
    writer.release()

    # 抽几帧作样例
    for idx in [0, len(frames)//4, len(frames)//2, len(frames)*3//4]:
        shutil.copy2(frames[idx], out / f"frame_{idx:03d}.png")

    shutil.rmtree(tmp, ignore_errors=True)
    print("=" * 56)
    print(f"配套视频: {video}  ({len(frames)}帧/{args.fps}fps = {len(frames)/args.fps:.0f}秒)")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
