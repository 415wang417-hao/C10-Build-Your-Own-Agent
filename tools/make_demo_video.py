#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 docs/demo_transcript.md 渲染成 mp4（终端回放风格）。

为什么不用录屏：本机没有录屏工具，而且不想把桌面上的私人文件录进去。
为什么不用 Pillow：pip 装不上（网络 502）。
所以走第三条路：把**真实终端输出**写成文本，用 ffmpeg 的 drawtext 逐行渲染。
视频里每一行都是命令的真实输出，不是手写的台词。

用法：python tools/make_demo_video.py
"""

import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "demo_transcript.md"
OUT = ROOT / "deliverables" / "王艺燃2025105400102_C10_demo.mp4"
BUILD = ROOT / "build" / "demo"

W, H = 1280, 800
FPS = 24
FONT_SRC = Path("C:/Windows/Fonts/msyh.ttc")
FONT_B_SRC = Path("C:/Windows/Fonts/msyhbd.ttc")
FONT = "msyh.ttc"      # 复制到 build 目录后用相对名，避免滤镜里的 C: 冒号被解析成选项分隔符
FONT_B = "msyhbd.ttc"

MAX_UNITS = 60          # 每行最大宽度（中文算 1，ASCII 算 0.55）
BODY_TOP = 128
LINE_H = 27
LINES_PER_PAGE = 23
SEC_PER_LINE = 0.30
PAGE_HOLD = 2.0
INTRO = 3.2


def units(s: str) -> float:
    return sum(1.0 if ord(c) > 0x2E80 else 0.55 for c in s)


def wrap(line: str) -> list[str]:
    if not line:
        return [""]
    out, cur, cu = [], "", 0.0
    for ch in line:
        w = 1.0 if ord(ch) > 0x2E80 else 0.55
        if cu + w > MAX_UNITS and cur:
            out.append(cur)
            cur, cu = "  " + ch, 1.1 + w
        else:
            cur += ch
            cu += w
    out.append(cur)
    return out


def load_lines() -> list[str]:
    raw = SRC.read_text(encoding="utf-8").split("\n")
    lines = []
    for ln in raw:
        if ln.startswith("```"):
            continue
        ln = ln.rstrip()
        lines.extend(wrap(ln))
    # 去掉尾部连续空行
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def main() -> None:
    if not SRC.exists():
        print(f"缺 transcript：{SRC}")
        sys.exit(1)
    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir(parents=True)

    shutil.copyfile(FONT_SRC, BUILD / "msyh.ttc")
    shutil.copyfile(FONT_B_SRC, BUILD / "msyhbd.ttc")

    shutil.copyfile(FONT_SRC, BUILD / "msyh.ttc")
    shutil.copyfile(FONT_B_SRC, BUILD / "msyhbd.ttc")

    lines = load_lines()
    pages = [lines[i:i + LINES_PER_PAGE] for i in range(0, len(lines), LINES_PER_PAGE)]

    # 每页起止时间
    t = INTRO
    timeline = []   # (page_idx, start, end, lines)
    for p in pages:
        dur = len(p) * SEC_PER_LINE + PAGE_HOLD
        timeline.append((len(timeline), t, t + dur, p))
        t += dur
    total = t + 2.0

    # 每条可见行 -> drawtext
    filters = []
    # 背景
    filters.append(f"color=c=0x0E1116:s={W}x{H}:r={FPS}:d={total:.2f}[bg]")
    # 标题栏
    filters.append(f"[bg]drawbox=x=0:y=0:w={W}:h=78:color=0x161B22:t=fill[bar]")
    filters.append(f"[bar]drawbox=x=0:y=77:w={W}:h=1:color=0x30363D:t=fill[b2]")
    dot_colors = ["0xFF5F57", "0xFEBC2E", "0x28C840"]
    prev = "b2"
    for i, c in enumerate(dot_colors):
        nxt = f"dot{i}"
        filters.append(f"[{prev}]drawbox=x={28 + i * 24}:y=30:w=13:h=13:color={c}:t=fill[{nxt}]")
        prev = nxt

    # 标题文字
    title_txt = BUILD / "title.txt"
    title_txt.write_text("KSTAR Brain · 王艺燃的第二大脑 · C10 Demo", encoding="utf-8")
    filters.append(
        f"[{prev}]drawtext=fontfile='{FONT_B}':textfile='{title_txt.name}':"
        f"fontcolor=0xE6EDF3:fontsize=19:x=118:y=28[n1]"
    )
    prev = "n1"

    # 首帧说明（诚实标注：这是回放，不是实时录屏）
    intro_txt = BUILD / "intro.txt"
    intro_txt.write_text("终端回放：以下每一行都是真实命令的真实输出（docs/demo_transcript.md）",
                         encoding="utf-8")
    filters.append(
        f"[{prev}]drawtext=fontfile='{FONT}':textfile='{intro_txt.name}':"
        f"fontcolor=0x7D8590:fontsize=16:x=48:y=94:enable='between(t,0,{INTRO + 2:.2f})'[n2]"
    )
    prev = "n2"

    # 页码 / 时间轴
    for idx, start, end, plines in timeline:
        page_txt = BUILD / f"pg{idx:02d}.txt"
        page_txt.write_text(f"{idx + 1}/{len(pages)}", encoding="utf-8")
        nxt = f"pg{idx}"
        filters.append(
            f"[{prev}]drawtext=fontfile='{FONT}':textfile='{page_txt.name}':"
            f"fontcolor=0x6E7681:fontsize=15:x={W - 70}:y=30:enable='between(t,{start:.2f},{end:.2f})'[{nxt}]"
        )
        prev = nxt

        for j, ln in enumerate(plines):
            if not ln.strip():
                continue
            fn = BUILD / f"t{idx:02d}_{j:02d}.txt"
            fn.write_text(ln, encoding="utf-8")
            appear = start + j * SEC_PER_LINE
            y = BODY_TOP + j * LINE_H
            color = "0xC9D1D9"
            if ln.lstrip().startswith(("$", ">")) or "python tools/brain.py" in ln:
                color = "0x7EE787"
            elif re.match(r"^\s*(\[OK\]|\[\+\]|\[Loop\]|\[L1\]|\[L2\]|\[L3\])", ln):
                color = "0x79C0FF"
            elif ln.lstrip().startswith(("--", "==")):
                color = "0x484F58"
            nxt = f"l{idx:02d}_{j:02d}"
            filters.append(
                f"[{prev}]drawtext=fontfile='{FONT}':textfile='{fn.name}':"
                f"fontcolor={color}:fontsize=19:x=48:y={y}:"
                f"enable='between(t,{appear:.2f},{end:.2f})'[{nxt}]"
            )
            prev = nxt

    filters.append(f"[{prev}]null[out]")
    script = BUILD / "filter.txt"
    script.write_text(";\n".join(filters), encoding="utf-8")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-filter_complex_script", script.name,
        "-map", "[out]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        str(OUT),
    ]
    print(f"渲染 {len(lines)} 行 / {len(pages)} 页 / 预计 {total:.1f} 秒 ...")
    r = subprocess.run(cmd, cwd=BUILD, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("ffmpeg 失败：")
        print(r.stderr[-3000:])
        sys.exit(1)

    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
         "-of", "default=nw=1", str(OUT)],
        capture_output=True, text=True,
    )
    print(f"完成 -> {OUT}")
    print(p.stdout.strip())


if __name__ == "__main__":
    main()
