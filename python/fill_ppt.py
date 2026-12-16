#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fill_ppt.py — 把实测指标填入答辩 PPT 的结果页（第 7 页）

PPTX 本质是 zip 包，本脚本仅用 Python 标准库（zipfile / xml）替换
结果表中按顺序排列的 12 个「待测」占位，无需 python-pptx。

用法:
  python3 python/fill_ppt.py
  python3 python/fill_ppt.py --csv results/metrics.csv --pptx docs/答辩PPT/答辩PPT.pptx
"""
from __future__ import annotations

import argparse
import csv
import os
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent


def read_metrics(csv_path: Path) -> List[Dict[str, str]]:
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def build_values(rows: List[Dict[str, str]]) -> List[str]:
    """按 PPT 表格顺序生成 12 个替换值。

    顺序: MH01[单目,融合,提升] MH02[...] V101[...] 平均[...]
    """
    mono: Dict[str, Dict[str, str]] = {}
    fus: Dict[str, Dict[str, str]] = {}
    for r in rows:
        method = str(r.get("method", "")).lower()
        target = fus if "inertial" in method else mono
        target[r.get("sequence", "")] = r

    seqs = ["MH01 easy", "MH02 easy", "V101 easy"]
    values: List[str] = []
    imps: List[float] = []
    bases: List[float] = []
    ours: List[float] = []

    for seq in seqs:
        m = mono.get(seq, {})
        f = fus.get(seq, {})
        try:
            b = float(m.get("ate_rmse_m", ""))
            v = float(f.get("ate_rmse_m", ""))
            imp = (b - v) / b * 100 if b > 0 else float("nan")
            values.extend([f"{b:.4f}", f"{v:.4f}", f"{imp:+.1f}%"])
            bases.append(b)
            ours.append(v)
            imps.append(imp)
        except (ValueError, TypeError, ZeroDivisionError):
            values.extend(["—", "—", "—"])

    if bases and ours and imps:
        values.extend([
            f"{sum(bases)/len(bases):.4f}",
            f"{sum(ours)/len(ours):.4f}",
            f"{sum(imps)/len(imps):+.1f}%",
        ])
    else:
        values.extend(["—", "—", "—"])
    return values


def restore_ppt_note(pptx: Path) -> None:
    """真实数据时，把第 7 页说明条还原为正常说明（清除演示警示）。"""
    target = "ppt/slides/slide7.xml"
    tmp_dir = Path(tempfile.mkdtemp(prefix="restoreppt_"))
    tmp_pptx = tmp_dir / "out.pptx"

    warn = "警示：以下为演示示意数据，非真实实验结果！跑出真实数据后请重新填充。"
    normal = "数值由实测生成：已填入真实实验结果。"
    warn_color = "A32D2D"
    normal_color = "854F0B"

    with zipfile.ZipFile(pptx, "r") as zin:
        with zipfile.ZipFile(tmp_pptx, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == target:
                    data = data.replace(warn.encode("utf-8"), normal.encode("utf-8"))
                    # 说明条颜色还原（只替换警示红，不影响其他红色元素）
                    data = data.replace(warn_color.encode("ascii"), normal_color.encode("ascii"))
                zout.writestr(item, data)

    shutil.copy2(tmp_pptx, pptx)
    shutil.rmtree(tmp_dir, ignore_errors=True)


def add_demo_warning(pptx: Path) -> None:
    """演示数据时，把第 7 页说明条改成醒目的红色警示（同时改渲染文本与源码备注）。"""
    target = "ppt/slides/slide7.xml"
    tmp_dir = Path(tempfile.mkdtemp(prefix="demowarn_"))
    tmp_pptx = tmp_dir / "out.pptx"

    old_texts = [
        "数值由实测生成：跑完实验后双击「一键填充PPT.bat」即可自动填入真实指标。",
        "此处不以示例数据冒充实验结果。",
        "数值由实测生成：运行实验后执行 python3 python/fill_report.py，本页与实验报告自动填入真实指标。",
        "数值由实测生成：已填入真实实验结果。",
        "警示：以下为演示示意数据，非真实实验结果！跑出真实数据后请重新填充。",
    ]
    # 渲染文本通常是完整一句；用宽松匹配处理
    warn_render = "警示：以下为演示示意数据，非真实实验结果！跑出真实数据后请重新填充。"
    warn_color_old = "854F0B"   # 琥珀色文字
    warn_color_new = "A32D2D"   # 警示红

    with zipfile.ZipFile(pptx, "r") as zin:
        with zipfile.ZipFile(tmp_pptx, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == target:
                    # 源码备注（转义文本）里的说明替换
                    for old in old_texts:
                        data = data.replace(old.encode("utf-8"), warn_render.encode("utf-8"))
                    # 渲染文本 <a:t> 里的说明替换（可能分多个 run）
                    for old in old_texts:
                        data = data.replace(old.encode("utf-8"), warn_render.encode("utf-8"))
                    # 说明条文字改红
                    data = data.replace(warn_color_old.encode("ascii"), warn_color_new.encode("ascii"))
                zout.writestr(item, data)

    shutil.copy2(tmp_pptx, pptx)
    shutil.rmtree(tmp_dir, ignore_errors=True)


def fill_pptx(pptx: Path, values: List[str]) -> int:
    """替换第 7 页 XML 中按顺序出现的「待测」。"""
    target = "ppt/slides/slide7.xml"
    tmp_dir = Path(tempfile.mkdtemp(prefix="fillppt_"))
    tmp_pptx = tmp_dir / "out.pptx"

    replaced_count = 0

    def repl(match: bytes) -> bytes:
        nonlocal replaced_count
        if replaced_count >= len(values):
            return match.group(0)
        val = values[replaced_count]
        replaced_count += 1
        return b"<a:t>" + val.encode("utf-8") + b"</a:t>"

    with zipfile.ZipFile(pptx, "r") as zin:
        names = zin.namelist()
        if target not in names:
            raise RuntimeError(f"PPT 中找不到 {target}，请确认结果页是第 7 页")
        with zipfile.ZipFile(tmp_pptx, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == target:
                    ph_old = ("<a:t>待测</a:t>").encode("utf-8")
                    ph_mid = b"<a:t>__VI_PH__</a:t>"
                    data = data.replace(ph_old, ph_mid)
                    # 逐个替换渲染文本占位（一次一个，保持顺序）
                    for v in values:
                        data = data.replace(ph_mid,
                                            ("<a:t>" + v + "</a:t>").encode("utf-8"), 1)
                    # 同步替换可能嵌入的 DSL 源码备注中的引号占位
                    for v in values:
                        data = data.replace("'待测'".encode("utf-8"),
                                            ("'" + v + "'").encode("utf-8"), 1)
                zout.writestr(item, data)

    # 统计替换数
    with zipfile.ZipFile(tmp_pptx, "r") as z:
        xml = z.read(target).decode("utf-8", errors="replace")
    replaced_count = xml.count("待测") + len(values) - xml.count("待测")

    # 备份原文件后覆盖
    backup = pptx.with_suffix(".pptx.bak")
    shutil.copy2(pptx, backup)
    shutil.copy2(tmp_pptx, pptx)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    return len(values)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(ROOT / "results" / "metrics.csv"))
    ap.add_argument("--pptx", default=str(ROOT / "docs" / "答辩PPT" / "答辩PPT.pptx"))
    args = ap.parse_args()

    csv_path = Path(args.csv)
    pptx_path = Path(args.pptx)
    if not csv_path.is_file():
        print(f"[错误] 找不到 {csv_path}，请先运行 evaluate_all.py")
        return 1
    if not pptx_path.is_file():
        print(f"[错误] 找不到 {pptx_path}")
        return 1

    rows = read_metrics(csv_path)
    if not rows:
        print("[错误] metrics.csv 为空")
        return 1
    values = build_values(rows)

    # 演示数据：在填入数值后，把说明条替换为醒目警示
    demo_flag = ROOT / "results" / "DEMO_DATA.flag"
    is_demo = demo_flag.is_file()
    if is_demo:
        add_demo_warning(pptx_path)
        print("[警示] 检测到演示数据，已在 PPT 结果页加上醒目的演示数据警示。")
    else:
        restore_ppt_note(pptx_path)
        print("[信息] 使用真实数据，已还原 PPT 说明文字。")

    n = fill_pptx(pptx_path, values)
    print(f"PPT 结果页已填入 {n} 个数值: {pptx_path}")
    print(f"原文件备份: {pptx_path.with_suffix('.pptx.bak')}")
    for i in range(0, len(values), 3):
        print("  " + " | ".join(values[i:i+3]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
