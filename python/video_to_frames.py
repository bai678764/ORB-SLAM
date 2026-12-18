#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
video_to_frames.py — 把视频抽成图片序列，供 Meshroom / COLMAP 做 3D 重建。

Meshroom 不直接读视频，需要一组不同角度的照片。本脚本：
  1. 按间隔抽帧（避免相邻帧太相似）
  2. 统一尺寸、保存为 jpg
  3. 输出到一个文件夹，直接拖进 Meshroom

用法:
  python3 python/video_to_frames.py --video xxx.mp4 --out frames --step 10
"""
import argparse
from pathlib import Path
import cv2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', required=True)
    ap.add_argument('--out', default='meshroom_frames')
    ap.add_argument('--step', type=int, default=10, help='每 N 帧抽 1 张')
    ap.add_argument('--scale', type=float, default=1.0, help='缩放比例')
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(args.video)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    print(f"视频: {total} 帧, {fps:.1f} fps")

    idx, saved = 0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % args.step == 0:
            if args.scale != 1.0:
                frame = cv2.resize(frame, None, fx=args.scale, fy=args.scale)
            path = out / f"frame_{saved:04d}.jpg"
            cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
            saved += 1
        idx += 1
    cap.release()
    print(f"已抽取 {saved} 张图片到: {out.resolve()}")
    print("下一步: 打开 Meshroom → 把这些图片拖进 Inputs 节点 → Start")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
