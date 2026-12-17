#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
synthetic_room_video.py — 生成"SLAM 友好"的虚拟室内视频

渲染带连续棋盘格纹理的虚拟房间（地板、四面墙、天花板、家具），
虚拟相机沿平滑闭合轨迹飞行，输出 mp4 + 时间戳文件。

对单目 SLAM 理想：
  - 连续棋盘格 -> ORB 角点充足稳定
  - 运动平稳缓慢 -> 帧间匹配容易
  - 闭合轨迹 -> 有回环，消除漂移

用法:
  python3 synthetic_room_video.py --out synthetic_room.mp4 --frames 900
"""
import argparse
import math
from pathlib import Path

import cv2
import numpy as np

ROOM_X, ROOM_Y, ROOM_Z = 6.0, 5.0, 2.8
FX = FY = 500.0
CX, CY = 320.0, 240.0
W, H = 640, 480


def quad_color(kind, i, j):
    c = (i + j) % 2
    palettes = {
        "floor":   [(222, 222, 214), (58, 78, 108)],
        "back":    [(232, 232, 226), (86, 126, 168)],
        "left":    [(198, 212, 228), (116, 148, 182)],
        "right":   [(214, 204, 194), (146, 116, 96)],
        "ceil":    [(238, 238, 238), (202, 202, 202)],
    }
    return palettes[kind][c]


def make_quads():
    quads = []
    step = 0.45

    def grid_quads(kind, fn, nx, ny):
        for i in range(nx):
            for j in range(ny):
                p = [fn(i*step, j*step), fn((i+1)*step, j*step),
                     fn((i+1)*step, (j+1)*step), fn(i*step, (j+1)*step)]
                quads.append((p, quad_color(kind, i, j)))

    grid_quads("floor", lambda x, y: (x, y, 0.0), int(ROOM_X/step), int(ROOM_Y/step))
    grid_quads("back", lambda x, z: (x, ROOM_Y, z), int(ROOM_X/step), int(ROOM_Z/step))
    grid_quads("left", lambda y, z: (0.0, y, z), int(ROOM_Y/step), int(ROOM_Z/step))
    grid_quads("right", lambda y, z: (ROOM_X, y, z), int(ROOM_Y/step), int(ROOM_Z/step))
    grid_quads("ceil", lambda x, y: (x, y, ROOM_Z), int(ROOM_X/step), int(ROOM_Y/step))

    def add_box(x0, x1, y0, y1, z0, z1, color):
        base = np.array(color, dtype=float)
        faces = [
            ([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], base),
            ([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], base*0.75),
            ([(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)], base*0.85),
            ([(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)], base*0.9),
            ([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], base*0.8),
        ]
        for p, c in faces:
            quads.append((p, tuple(int(x) for x in c)))

    add_box(1.0, 2.3, 1.0, 2.1, 0.0, 0.75, (205, 120, 80))
    add_box(4.1, 5.3, 3.2, 4.3, 0.0, 1.5, (95, 135, 200))
    add_box(2.5, 4.0, 3.7, 4.5, 0.0, 0.85, (115, 175, 115))
    return quads


def camera_pose(t):
    """相机沿椭圆轨迹飞行，主要朝房间中心、略带切线偏移，兼顾视差与视野填充。"""
    ang = 2 * math.pi * t
    a, b = 1.4, 1.0
    C = np.array([ROOM_X/2 + a*math.cos(ang),
                  ROOM_Y/2 + b*math.sin(ang),
                  1.5])
    target = np.array([ROOM_X/2, ROOM_Y/2 + 0.4, 1.3])
    inward = target - C
    tangent = np.array([-a*math.sin(ang), b*math.cos(ang), 0.0])
    fwd = inward/np.linalg.norm(inward)*0.8 + tangent/np.linalg.norm(tangent)*0.2
    fwd = fwd/np.linalg.norm(fwd)
    up = np.array([0, 0, 1])
    right = np.cross(fwd, up); right = right/np.linalg.norm(right)
    up2 = np.cross(right, fwd)
    R = np.stack([right, up2, fwd], axis=1)
    return C, R


def render_frame(quads, C, R):
    img = np.full((H, W, 3), 248, dtype=np.uint8)
    items = []
    for pts, color in quads:
        arr = np.array(pts, dtype=np.float64)
        pc = (arr - C) @ R
        if np.any(pc[:, 2] <= 0.1):
            continue
        u = FX*pc[:, 0]/pc[:, 2] + CX
        v = FY*pc[:, 1]/pc[:, 2] + CY
        depth = pc[:, 2].mean()
        items.append((depth, np.stack([u, v], axis=1).astype(np.int32), color))
    items.sort(key=lambda x: -x[0])
    for depth, uv, color in items:
        cv2.fillConvexPoly(img, uv, color, lineType=cv2.LINE_AA)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path.home() / "synthetic_room.mp4"))
    ap.add_argument("--frames", type=int, default=900)
    ap.add_argument("--fps", type=float, default=30.0)
    args = ap.parse_args()

    quads = make_quads()
    print(f"房间面片: {len(quads)} 个")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), args.fps, (W, H))
    if not writer.isOpened():
        print("[错误] 无法创建视频")
        return 1

    times = []
    for i in range(args.frames):
        t = i / args.frames
        C, R = camera_pose(t)
        writer.write(render_frame(quads, C, R))
        times.append(int(i / args.fps * 1e9))
        if (i+1) % 150 == 0:
            print(f"  渲染 {i+1}/{args.frames}")

    writer.release()
    timefile = out.with_suffix(".txt")
    with open(timefile, "w") as f:
        for t in times:
            f.write(f"{t}\n")

    print(f"完成: {out}")
    print(f"      {timefile}")
    print(f"{args.frames} 帧 @ {args.fps}fps = {args.frames/args.fps:.0f} 秒")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
