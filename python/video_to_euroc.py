#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
video_to_euroc.py — 把手机拍的视频转成 ORB-SLAM3 能读的图像序列

用法（在虚拟机里）:
  python3 python/video_to_euroc.py --video ~/我的视频.mp4 --out ~/Datasets/MyRoom

输出结构:
  ~/Datasets/MyRoom/mav0/cam0/data/000000.png ...
  ~/Datasets/MyRoom/times.txt            （时间戳，纳秒，每帧一行）

参数:
  --step   每隔几帧取一张（默认 3，即 30fps 视频抽成 10fps）
  --width  输出图像宽度（默认 640；高度按比例）
"""
import argparse
from pathlib import Path

import cv2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="输入视频路径")
    ap.add_argument("--out", required=True, help="输出数据集目录")
    ap.add_argument("--step", type=int, default=3, help="每隔几帧取一张")
    ap.add_argument("--width", type=int, default=640, help="输出图像宽度")
    args = ap.parse_args()

    video = Path(args.video)
    out = Path(args.out)
    data_dir = out / "mav0" / "cam0" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        print(f"[错误] 打不开视频: {video}")
        return 1

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"视频: {fps:.1f} fps, 共 {total} 帧")

    step_ns = int(1e9 / fps * args.step)   # 抽帧后的时间间隔（纳秒）
    idx = 0
    saved = 0
    times = []

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % args.step == 0:
            h, w = frame.shape[:2]
            nw = args.width
            nh = int(h * nw / w)
            small = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_AREA)
            name = f"{saved:06d}.png"
            cv2.imwrite(str(data_dir / name), small)
            times.append(saved * step_ns)
            saved += 1
            if saved % 100 == 0:
                print(f"  已抽取 {saved} 帧...")
        idx += 1

    cap.release()

    with open(out / "times.txt", "w") as f:
        for t in times:
            f.write(f"{t}\n")

    print("=" * 56)
    print(f"完成: 抽取 {saved} 帧 -> {data_dir}")
    print(f"时间戳文件: {out / times.txt if False else out / 'times.txt'}")
    print(f"抽帧后等效帧率: {fps / args.step:.1f} fps")
    print("")
    print("下一步: 用下面的命令跑单目建图（在 ~/ORB_SLAM3 目录下）:")
    print(f"  ./Examples/Monocular/mono_euroc ./Vocabulary/ORBvoc.txt \\")
    print(f"    ./Examples/Monocular/Phone.yaml {out} {out}/times.txt phone")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
