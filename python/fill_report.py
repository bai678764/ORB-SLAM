#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fill_report.py — 把实测指标填入 HTML 实验报告

读取 results/metrics.csv，替换 docs/实验报告.html 中的占位表格，
并把 figures/*.png 以 base64 内嵌，生成可独立打印为 PDF 的单文件报告。

用法:
  python3 python/fill_report.py
  python3 python/fill_report.py --csv results/metrics.csv --html docs/实验报告.html
"""
from __future__ import annotations

import argparse
import base64
import csv
import re
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent


def read_metrics(csv_path: Path) -> List[Dict[str, str]]:
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fmt(v: object, digits: int = 4) -> str:
    """格式化数值，空值返回 —。"""
    if v is None or v == "":
        return "—"
    try:
        return f"{float(v):.{digits}f}"
    except (ValueError, TypeError):
        return str(v)


def escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_tables(rows: List[Dict[str, str]]) -> tuple[str, str]:
    """生成主结果表 tbody 与提升汇总表 tbody 的 HTML。"""
    body_rows: List[str] = []
    summary_rows: List[str] = []

    mono: Dict[str, Dict[str, str]] = {}
    fus: Dict[str, Dict[str, str]] = {}
    for r in rows:
        (fus if str(r.get("method", "")).startswith("Mono-Inertial") else mono)[r.get("sequence", "")] = r

    for seq in sorted(set(mono) | set(fus)):
        m = mono.get(seq, {})
        f = fus.get(seq, {})
        body_rows.append(
            "<tr>"
            f"<td>{escape(seq)}</td>"
            f"<td>Mono（基线）</td>"
            f"<td>{m.get('num_frames','—')}</td>"
            f"<td>{fmt(m.get('ate_rmse_m'))}</td>"
            f"<td>{fmt(m.get('ate_mean_m'))}</td>"
            f"<td>{fmt(m.get('rpe_rmse_m'))}</td>"
            f"<td>{fmt(m.get('scale_factor'),3)}</td>"
            f"<td>—</td>"
            "</tr>"
        )
        body_rows.append(
            "<tr>"
            f"<td>{escape(seq)}</td>"
            f"<td>Mono-Inertial（融合）</td>"
            f"<td>{f.get('num_frames','—')}</td>"
            f"<td>{fmt(f.get('ate_rmse_m'))}</td>"
            f"<td>{fmt(f.get('ate_mean_m'))}</td>"
            f"<td>{fmt(f.get('rpe_rmse_m'))}</td>"
            f"<td>{fmt(f.get('scale_factor'),3)}</td>"
            f"<td>{fmt(f.get('ate_se3_rmse_m'))}</td>"
            "</tr>"
        )
        try:
            b = float(m.get("ate_rmse_m", ""))
            v = float(f.get("ate_rmse_m", ""))
            imp = (b - v) / b * 100
            imp_s = f"{imp:+.1f}%"
        except (ValueError, TypeError, ZeroDivisionError):
            imp_s = "—"
        summary_rows.append(
            f"<tr><td>{escape(seq)}</td><td>{fmt(m.get('ate_rmse_m'))}</td>"
            f"<td>{fmt(f.get('ate_rmse_m'))}</td><td>{imp_s}</td></tr>"
        )

    return "\n".join(body_rows), "\n".join(summary_rows)


def img_tag(path: Path, max_kb: int = 2000) -> str | None:
    """把图片编码为 data URI；文件过大则返回 None。"""
    if not path.is_file():
        return None
    if path.stat().st_size > max_kb * 1024:
        return None
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    ext = "png" if path.suffix.lower() == ".png" else "jpeg"
    return f'<img src="data:image/{ext};base64,{data}" alt="{escape(path.name)}">'


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(ROOT / "results" / "metrics.csv"))
    ap.add_argument("--html", default=str(ROOT / "docs" / "实验报告.html"))
    ap.add_argument("--out", default=None, help="输出路径，默认覆盖原报告")
    args = ap.parse_args()

    csv_path = Path(args.csv)
    html_path = Path(args.html)
    out_path = Path(args.out) if args.out else html_path

    if not csv_path.is_file():
        print(f"[错误] 找不到指标文件: {csv_path}")
        print("请先运行: python3 python/evaluate_all.py")
        return 1
    if not html_path.is_file():
        print(f"[错误] 找不到报告模板: {html_path}")
        return 1

    rows = read_metrics(csv_path)
    if not rows:
        print("[错误] metrics.csv 为空")
        return 1

    html = html_path.read_text(encoding="utf-8")
    table_html, summary_html = build_tables(rows)

    # 若数据为演示数据，插入醒目的警示横幅
    demo_flag = ROOT / "results" / "DEMO_DATA.flag"
    is_demo = demo_flag.is_file()
    if is_demo:
        banner = (
            '<div style="background:#FCEBEB;border:3px solid #A32D2D;color:#791F1F;'
            'padding:18px 22px;margin:0 0 26px;border-radius:8px;font-family:&quot;PingFang SC&quot;,sans-serif;">'
            '<div style="font-size:22px;font-weight:700;margin-bottom:8px;">'
            '⚠ 演示数据警示 / DEMONSTRATION DATA</div>'
            '<div style="font-size:15px;line-height:1.6;">'
            '本报告当前填充的是<strong>演示用示意数据，并非真实实验结果</strong>。'
            '所有数值仅用于展示排版与格式，不可作为实验结论引用。'
            '真实数据请在完成 EuRoC 实验后重新生成（详见 README）。</div></div>'
        )
        html = html.replace('<div class="paper">', '<div class="paper">\n' + banner, 1)
        print("[警示] 检测到演示数据标记，已在报告顶部插入醒目的演示数据警示横幅。")
    else:
        # 真实数据模式：清除可能残留的旧警示横幅，避免真实结果被误标为演示
        import re as _re
        html = _re.sub(
            r'<div style="background:#FCEBEB;.*?</div></div>\n?',
            '', html, count=1, flags=_re.S,
        )
        print("[信息] 使用真实数据，已清除任何残留的演示警示。")

    # 替换主表与汇总表
    html = re.sub(
        r'(<tbody id="results-tbody">).*?(</tbody>)',
        lambda m: m.group(1) + "\n" + table_html + "\n  " + m.group(2),
        html, flags=re.S,
    )
    html = re.sub(
        r'(<tbody id="summary-tbody">).*?(</tbody>)',
        lambda m: m.group(1) + "\n" + summary_html + "\n  " + m.group(2),
        html, flags=re.S,
    )

    # 计算平均提升，替换摘要与结论占位
    imps: List[float] = []
    base_vals: List[float] = []
    ours_vals: List[float] = []
    mono_d = {r.get("sequence"): r for r in rows
              if "inertial" not in str(r.get("method", "")).lower()
              and str(r.get("method", "")).lower().startswith("mono")}
    for r in rows:
        if str(r.get("method", "")).startswith("Mono-Inertial"):
            m = mono_d.get(r.get("sequence"), {})
            try:
                b = float(m.get("ate_rmse_m", ""))
                v = float(r.get("ate_rmse_m", ""))
                base_vals.append(b)
                ours_vals.append(v)
                if b > 0:
                    imps.append((b - v) / b * 100)
            except (ValueError, TypeError):
                pass
    if imps and base_vals and ours_vals:
        avg_imp = sum(imps) / len(imps)
        avg_b = sum(base_vals) / len(base_vals)
        avg_o = sum(ours_vals) / len(ours_vals)
        html = html.replace(
            '<span class="placeholder" id="ph-abstract-num">全部测试序列</span>',
            f"{len(imps)} 个测试序列"
        )
        html = html.replace(
            '<span class="placeholder" id="ph-abstract-baseline">待测</span>',
            f"平均 {avg_b:.4f} m"
        )
        html = html.replace(
            '<span class="placeholder" id="ph-abstract-ours">待测</span>',
            f"平均 {avg_o:.4f} m（提升 {avg_imp:.1f}%）"
        )
        html = html.replace(
            '<span class="placeholder" id="ph-conclusion">显著降低了轨迹误差并恢复了绝对尺度</span>',
            f"将平均 ATE-RMSE 从 {avg_b:.4f} m 降至 {avg_o:.4f} m（平均提升 {avg_imp:.1f}%），并恢复了米制绝对尺度"
        )

    # 嵌入图片
    ate_img = img_tag(ROOT / "figures" / "ate_comparison.png")
    if ate_img:
        html = html.replace('id="fig-ate" src="" alt="ATE 对比图" style="display:none"',
                            'id="fig-ate" style="max-width:100%"')
        html = re.sub(r'(<img id="fig-ate"[^>]*>)(?:\s*<img[^>]*>)?',
                      lambda m: m.group(1).replace(">", f">{ate_img}"), html)
        html = html.replace('<p id="fig-ate-note" class="placeholder">运行实验后生成 figures/ate_comparison.png</p>', "")
    traj_imgs = sorted((ROOT / "figures").glob("traj_*.png"))
    if traj_imgs:
        tag = img_tag(traj_imgs[0])
        if tag:
            html = html.replace('id="fig-traj" src="" alt="轨迹对比图" style="display:none"',
                                'id="fig-traj" style="max-width:100%"')
            html = re.sub(r'(<img id="fig-traj"[^>]*>)',
                          lambda m: m.group(1).replace(">", ">" + tag), html)
            html = html.replace('<p id="fig-traj-note" class="placeholder">运行实验后生成 figures/traj_*.png</p>',
                                f"<p>示例序列：{escape(traj_imgs[0].stem)}</p>")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"报告已更新: {out_path}")
    print(f"填入 {len(rows)} 条指标记录，{len(imps)} 组对照结果")
    if imps:
        print(f"平均精度提升: {sum(imps)/len(imps):.1f}%")
    print(f"图片嵌入: ATE图={'是' if ate_img else '否'}, 轨迹图={'是' if traj_imgs else '否'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
