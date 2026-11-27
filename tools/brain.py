#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KSTAR Brain v1.0  ——  第二大脑命令行内核

作用：把日常的 L1 原始输入，蒸馏成 L2 KSTAR 经验，再抽象成 L3 可调用 Skill，
并用 KSTAR 认知循环（K→S→T→Â→A→R→ΔR）驱动每一次真实执行。

设计原则：
  1. 纯标准库，零依赖，Python 3.9+ 可跑；数据全部是可读的 Markdown，不锁定任何 App。
  2. 单一真相：记忆/技能只有一份文件，索引在检索时即时构建，不做会失效的缓存。
  3. 强制写盘：每次循环都必须留下 ΔR，没有 ΔR 的执行不算学习。

用法：python tools/brain.py --help
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(os.environ.get("BRAIN_HOME") or Path(__file__).resolve().parents[1]).resolve()

D_L1 = ROOT / "memory" / "L1_raw"
D_L2 = ROOT / "memory" / "L2_episodes"
D_SKILL = ROOT / "skills"
D_CFG = ROOT / "config"
D_CYC = ROOT / "cycles"
D_LOG = ROOT / "logs"
D_INBOX = ROOT / "inbox"
D_OUT = ROOT / "deliverables"
F_USAGE = D_LOG / "skill_usage.jsonl"
F_RUNLOG = D_LOG / "brain.log"

CJK = re.compile(r"[\u4e00-\u9fff]+")
LATIN = re.compile(r"[a-zA-Z0-9_\-]{2,}")
FM_BOUND = "---"


# --------------------------------------------------------------------------
# 基础工具
# --------------------------------------------------------------------------
def now() -> datetime:
    return datetime.now()


def ts(fmt: str = "%Y-%m-%d %H:%M") -> str:
    return now().strftime(fmt)


def rd(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def wr(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def slugify(s: str, maxlen: int = 40) -> str:
    s = re.sub(r"[\\/:*?\"<>|\s]+", "-", s.strip())
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return s[:maxlen] or "untitled"


def split_fm(text: str) -> tuple[dict, str]:
    """解析极简 YAML frontmatter（只支持 key: value 与 key: [a, b]）。"""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.split("\n")
    if not lines or lines[0].strip() != FM_BOUND:
        return {}, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == FM_BOUND:
            end = i
            break
    if end is None:
        return {}, text
    meta: dict = {}
    for ln in lines[1:end]:
        if not ln.strip() or ln.lstrip().startswith("#") or ":" not in ln:
            continue
        k, _, v = ln.partition(":")
        k, v = k.strip(), v.strip()
        if v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            meta[k] = [x.strip().strip("'\"") for x in inner.split(",") if x.strip()]
        elif len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            meta[k] = v[1:-1]
        else:
            meta[k] = numify(v)
    return meta, "\n".join(lines[end + 1:]).lstrip("\n")


def dump_fm(meta: dict) -> str:
    out = [FM_BOUND]
    for k, v in meta.items():
        if v is None:
            continue
        if isinstance(v, (list, tuple)):
            items = [str(x) for x in v]
            out.append(f"{k}: [{', '.join(items)}]" if items else f"{k}: []")
        else:
            s = str(v)
            if any(c in s for c in ":#[]") or s.strip() != s or s == "":
                s = '"' + s.replace('"', "'") + '"'
            out.append(f"{k}: {s}")
    out.append(FM_BOUND)
    return "\n".join(out) + "\n"


def numify(v: str):
    v = str(v).strip()
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        return v


def parse_pairs(items) -> dict:
    d = {}
    for it in items or []:
        for chunk in str(it).split(","):
            if not chunk.strip():
                continue
            k, _, v = chunk.partition("=")
            if k.strip():
                d[k.strip()] = numify(v)
    return d


def fmt_pairs(d: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in d.items()) if d else "-"


def delta_of(rhat, r) -> float:
    if isinstance(rhat, (int, float)) and isinstance(r, (int, float)):
        return round(abs(r - rhat) / max(abs(rhat), 1e-9), 3)
    return 0.0 if str(rhat).strip() == str(r).strip() else 1.0


def log(kind: str, msg: str) -> None:
    D_LOG.mkdir(parents=True, exist_ok=True)
    with F_RUNLOG.open("a", encoding="utf-8") as f:
        f.write(f"{ts('%Y-%m-%d %H:%M:%S')}\t{kind}\t{msg}\n")


def rule(title: str = "", width: int = 68) -> str:
    return f"\n{title}\n" + "-" * width if title else "-" * width


# --------------------------------------------------------------------------
# Layer 1：原始输入
# --------------------------------------------------------------------------
L1_HEAD = re.compile(r"^(\d{2}:\d{2}) · (L1-\d{8}-\d{3}) · ?(.*)$")


def l1_files():
    return sorted(D_L1.glob("*.md"))


def l1_entries() -> list[dict]:
    out = []
    for p in l1_files():
        date = p.stem
        for block in re.split(r"(?m)^### ", rd(p))[1:]:
            head, _, body = block.partition("\n")
            m = L1_HEAD.match(head.strip())
            if not m:
                continue
            out.append({
                "time": m.group(1),
                "id": m.group(2),
                "date": date,
                "tags": re.findall(r"#([^\s#]+)", m.group(3)),
                "text": body.strip(),
                "distilled": "已蒸馏" in body,
                "file": p,
            })
    return sorted(out, key=lambda e: (e["date"], e["time"]))


def next_l1_id(date: str) -> str:
    n = 0
    for e in l1_entries():
        if e["date"] == date:
            n = max(n, int(e["id"].split("-")[-1]))
    return f"L1-{date.replace('-', '')}-{n + 1:03d}"


def cmd_capture(a) -> None:
    text = a.text
    if not text or text == "-":
        text = sys.stdin.read()
    text = text.strip()
    if not text:
        die("没有内容可记录。用法：brain capture \"今天…\" --tags dev,ai")
    d = now()
    date = d.strftime("%Y-%m-%d")
    eid = next_l1_id(date)
    tags = " ".join("#" + t.strip().lstrip("#") for t in (a.tags or "").split(",") if t.strip())
    p = D_L1 / f"{date}.md"
    if not p.exists():
        wr(p, f"# L1 原始输入 · {date}\n\n> 由 `brain capture` 追加。原始输入不做加工，只求快。\n")
    src = f" _(来源：{a.src})_" if a.src else ""
    with p.open("a", encoding="utf-8") as f:
        f.write(f"\n### {d.strftime('%H:%M')} · {eid} · {tags}\n{text}{src}\n")
    log("capture", f"{eid} tags={tags}")
    print(f"[L1] 已记录 {eid}  ->  memory/L1_raw/{date}.md")
    print(f"     待蒸馏条目：{sum(1 for e in l1_entries() if not e['distilled'])} 条")


def cmd_l1(a) -> None:
    es = l1_entries()
    if a.days:
        cut = (now() - timedelta(days=a.days)).strftime("%Y-%m-%d")
        es = [e for e in es if e["date"] >= cut]
    if not es:
        print("（还没有 L1 输入。先 `brain capture \"...\"`）")
        return
    print(rule(f"L1 原始输入 · {len(es)} 条"))
    for e in es:
        flag = "[已蒸馏]" if e["distilled"] else "[待蒸馏]"
        head = e["text"].split("\n")[0][:52]
        print(f"{flag} {e['id']}  {e['date']} {e['time']}  {'#' + ' #'.join(e['tags']) if e['tags'] else ''}")
        print(f"         {head}")
    und = sum(1 for e in es if not e["distilled"])
    print(rule())
    print(f"待蒸馏 {und} 条  →  brain distill --l1 <ID> ...")


# --------------------------------------------------------------------------
# Layer 2：KSTAR 经验
# --------------------------------------------------------------------------
def episodes() -> list[dict]:
    out = []
    for p in sorted(D_L2.glob("*.md")):
        meta, body = split_fm(rd(p))
        if not meta.get("id"):
            continue
        meta["file"] = p
        meta["body"] = body
        out.append(meta)
    return out


def next_l2_id(date: str) -> str:
    """取当天已有序号的最大值 +1（不能用条数，否则与手工编号冲突）。"""
    n = 0
    for e in episodes():
        if str(e.get("date", "")).startswith(date):
            try:
                n = max(n, int(str(e["id"]).split("-")[-1]))
            except Exception:
                n += 1
    return f"L2-{date.replace('-', '')}-{n + 1:03d}"


def cmd_distill(a) -> None:
    l1 = next((e for e in l1_entries() if e["id"] == a.l1), None)
    if not l1:
        die(f"找不到 L1 条目 {a.l1}（brain l1 查看编号）")
    d = now()
    date = d.strftime("%Y-%m-%d")
    eid = next_l2_id(date)
    title = a.title or l1["text"].split("\n")[0][:36]
    tags = sorted(set([t for t in (a.tags or "").split(",") if t.strip()] + l1["tags"]))
    pred = parse_pairs(a.predict)
    real = parse_pairs(a.actual)
    deltas = {k: delta_of(pred[k], real[k]) for k in pred if k in real}
    mean_dr = round(sum(deltas.values()) / len(deltas), 3) if deltas else numify(a.delta or "")

    meta = {
        "id": eid,
        "date": date,
        "title": title,
        "tags": tags,
        "skills": [s.strip() for s in (a.skill or "").split(",") if s.strip()],
        "source_l1": [l1["id"]],
        "delta_r": mean_dr if isinstance(mean_dr, (int, float)) else "-",
        "status": "distilled",
        "created": ts(),
    }
    body = f"""# {title}

## S · Situation（当时的情境）
{a.situation or '（待补：时间、人物、约束、已有资源）'}

## T · Task（要完成的任务）
{a.task or '（待补：一句话说清交付物与验收标准）'}

## Â · Action Plan（计划与预测）
{a.plan or '（待补：分几步、用哪个 Skill、预计多久）'}

## R̂ · 预期结果
{fmt_pairs(pred) if pred else '（待补：把预期写成可核对的数字/事实）'}

## A · Action（实际做了什么）
{a.action or '（待补：真实动作序列，含失败的尝试）'}

## R · 实际结果
{fmt_pairs(real) if real else (a.result or '（待补：真实结果，不要美化）')}

## ΔR · 偏差分析
| 指标 | 预期 R̂ | 实际 R | ΔR |
|---|---|---|---|
"""
    for k in pred:
        if k in real:
            body += f"| {k} | {pred[k]} | {real[k]} | {deltas[k]} |\n"
    body += f"\n平均 |ΔR| = **{mean_dr if deltas else '（未量化）'}**\n\n"
    body += (a.delta or "（偏差从哪来？哪个假设错了？）") + "\n"
    body += f"""
## 教训 → 规则（写进 Skill 或 identity）
{a.lesson or '（待补：如果重来一次，改哪一步？）'}

## 关联
- 来源 L1：{l1['id']}
- 使用 Skill：{', '.join(meta['skills']) or '无（本次是手工执行，可能是候选 Skill 的素材）'}
- 产出：{a.output or '—'}
"""
    p = D_L2 / f"{eid}-{slugify(title)}.md"
    wr(p, dump_fm(meta) + "\n" + body)

    # 回写 L1，标记已蒸馏，形成双向链（插在该条目的末尾，不动标题行）
    txt = rd(l1["file"])
    head = f"### {l1['time']} · {l1['id']}"
    if head in txt and f"↳ 已蒸馏 → {eid}" not in txt:
        idx = txt.index(head)
        nxt = txt.find("\n### ", idx + len(head))
        cut = nxt if nxt != -1 else len(txt)
        block = txt[idx:cut].rstrip()
        txt = txt[:idx] + block + f"\n\n↳ 已蒸馏 → {eid}\n" + txt[cut:]
        wr(l1["file"], txt if txt.endswith("\n") else txt + "\n")
    log("distill", f"{eid} <- {l1['id']} dR={meta['delta_r']}")
    print(f"[L2] 已生成 {eid}  ->  memory/L2_episodes/{p.name}")
    print(f"     平均 |ΔR| = {meta['delta_r']}")
    print(f"[L1] {l1['id']} 已标记为「已蒸馏」")
    print("\n下一步：如果这条经验同类已出现 ≥3 次 → brain suggest")


def cmd_episodes(a) -> None:
    es = episodes()
    if a.tag:
        es = [e for e in es if a.tag in (e.get("tags") or [])]
    print(rule(f"L2 KSTAR 经验 · {len(es)} 条"))
    for e in es:
        dr = e.get("delta_r", "-")
        print(f"{e['id']}  {e['date']}  |ΔR|={dr}  {e.get('title','')}")
        if e.get("skills"):
            print(f"      skills: {', '.join(e['skills'])}")
    if not es:
        print("（还没有经验。用 brain distill 把 L1 蒸馏成 KSTAR）")


# --------------------------------------------------------------------------
# Layer 3：Skill
# --------------------------------------------------------------------------
def skills() -> list[dict]:
    out = []
    for p in sorted(D_SKILL.glob("*.md")):
        meta, body = split_fm(rd(p))
        if not meta.get("name"):
            continue
        meta["file"] = p
        meta["body"] = body
        out.append(meta)
    return out


def find_skill(name: str) -> dict | None:
    for s in skills():
        if s["name"] == name or s["file"].stem == name:
            return s
    return None


def skill_usage_rows(name: str) -> list[dict]:
    if not F_USAGE.exists():
        return []
    rows = []
    for line in rd(F_USAGE).splitlines():
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("skill") == name:
            rows.append(r)
    return rows


def rewrite_usage_block(s: dict) -> None:
    rows = skill_usage_rows(s["name"])[-8:]
    table = "| 日期 | 结果 | 场景 / 备注 | ΔR 或收益 |\n|---|---|---|---|\n"
    for r in rows:
        table += f"| {r.get('date','')} | {r.get('outcome','')} | {r.get('note','')} | {r.get('gain','-')} |\n"
    if not rows:
        table += "| — | — | 尚无调用记录 | — |\n"
    body = s["body"]
    if "<!-- USAGE:BEGIN -->" in body:
        pre, rest = body.split("<!-- USAGE:BEGIN -->", 1)
        _, post = rest.split("<!-- USAGE:END -->", 1)
        body = pre + "<!-- USAGE:BEGIN -->\n" + table + "<!-- USAGE:END -->" + post
    else:
        body += "\n## 使用统计\n<!-- USAGE:BEGIN -->\n" + table + "<!-- USAGE:END -->\n"
    wr(s["file"], dump_fm({k: v for k, v in s.items() if k not in ("file", "body")}) + "\n" + body)


def cmd_skill_new(a) -> None:
    name = a.name
    if find_skill(name):
        die(f"Skill「{name}」已存在：brain skill show {name}")
    src = [x for x in (a.src or "").split(",") if x.strip()]
    body = f"""# {a.title or name}

## What（做什么）
{a.desc or '（一句话：输入什么 → 输出什么）'}

## When to Use（什么时候用）
（触发条件：出现什么信号时该调用它？不适用的情况是什么？）

## Input（输入）
- 必需：
- 可选：

## Steps（步骤）
1. 
2. 
3. 

## Tools（需要什么工具）
- 

## Output（输出）
- 

## 验收标准（做完了怎么算成功）
- 

## 迭代记录
### v1.0 · {now().strftime('%Y-%m-%d')} · 候选
- 由经验 {', '.join(src) or '（未标注来源经验）'} 抽象而来
- 状态：候选（candidate），需手动验证 1 次后转 active

## 验证记录
（第一次手动执行的输入/输出/是否可用）
"""
    meta = {
        "name": name,
        "description": (a.desc or "").strip() or "（一句话说明 + 触发条件）",
        "version": "1.0",
        "status": "candidate",
        "uses": 0,
        "last_used": "-",
        "created": now().strftime("%Y-%m-%d"),
        "updated": now().strftime("%Y-%m-%d"),
        "tags": [t.strip() for t in (a.tags or "").split(",") if t.strip()],
        "derived_from": src,
    }
    p = D_SKILL / f"{name}.md"
    wr(p, dump_fm(meta) + "\n" + body)
    log("skill_new", f"{name} from={src}")
    print(f"[L3] 已创建 Skill「{name}」-> skills/{name}.md  (status=candidate)")
    print("     下一步：手动跑一次 → brain skill use " + name + " --outcome ok --note \"首次验证\"")


def cmd_skill_list(a) -> None:
    ss = skills()
    act = [s for s in ss if s.get("status") == "active"]
    print(rule(f"L3 Skill 库 · {len(ss)} 个（active {len(act)}）"))
    print(f"{'名称':<22}{'版本':<7}{'状态':<11}{'调用':<6}{'最近使用':<12}")
    for s in ss:
        print(f"{s['name']:<22}{'v'+str(s.get('version','1.0')):<7}{s.get('status','?'):<11}{str(s.get('uses','0')):<6}{s.get('last_used','-')[:10]:<12}")
    total = sum(int(s.get("uses", 0) or 0) for s in ss)
    print(rule())
    print(f"累计调用 {total} 次  ·  deprecated {sum(1 for s in ss if s.get('status')=='deprecated')} 个")


def cmd_skill_show(a) -> None:
    s = find_skill(a.name)
    if not s:
        die(f"没有这个 Skill：{a.name}")
    print(rd(s["file"]))


def cmd_skill_use(a) -> None:
    s = find_skill(a.name)
    if not s:
        die(f"没有这个 Skill：{a.name}")
    d = now()
    rec = {
        "skill": s["name"],
        "date": d.strftime("%Y-%m-%d"),
        "time": d.strftime("%H:%M"),
        "outcome": a.outcome,
        "note": a.note or "",
        "gain": a.gain or "-",
    }
    D_LOG.mkdir(parents=True, exist_ok=True)
    with F_USAGE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    meta = {k: v for k, v in s.items() if k not in ("file", "body")}
    meta["uses"] = int(meta.get("uses", 0) or 0) + 1
    meta["last_used"] = d.strftime("%Y-%m-%d")
    meta["updated"] = d.strftime("%Y-%m-%d")
    if meta.get("status") == "candidate" and a.outcome in ("ok", "good"):
        meta["status"] = "active"
        print("[L3] 状态 candidate → active（首次验证通过）")
    wr(s["file"], dump_fm(meta) + "\n" + s["body"])
    s2 = find_skill(a.name)
    rewrite_usage_block(s2)
    log("skill_use", f"{s['name']} {a.outcome} {a.note}")
    print(f"[L3] {s['name']} 调用记录 +1（累计 {meta['uses']} 次，结果 {a.outcome}）")


def cmd_skill_iterate(a) -> None:
    s = find_skill(a.name)
    if not s:
        die(f"没有这个 Skill：{a.name}")
    ver = str(s.get("version", "1.0"))
    major, _, minor = ver.partition(".")
    newver = f"{major}.{int(minor or 0) + 1}"
    note = a.change or "（说明改了什么）"
    why = a.why or "（为什么改：由哪次 ΔR 或失败触发）"
    block = f"""
### v{newver} · {now().strftime('%Y-%m-%d')} · {a.kind or '优化'}
- 改动：{note}
- 原因：{why}
- 预期效果：{a.expect or '（下次使用时用 ΔR 验证）'}
"""
    body = s["body"].rstrip() + "\n" + block
    meta = {k: v for k, v in s.items() if k not in ("file", "body")}
    meta["version"] = newver
    meta["updated"] = now().strftime("%Y-%m-%d")
    if a.kind == "重构":
        meta["status"] = "active"
    wr(s["file"], dump_fm(meta) + "\n" + body)
    log("skill_iterate", f"{s['name']} v{ver}->v{newver} {note}")
    print(f"[L3] {s['name']} 迭代 v{ver} → v{newver}")
    print(f"     改动：{note}")
    print(f"     原因：{why}")


def cmd_skill_deprecate(a) -> None:
    s = find_skill(a.name)
    if not s:
        die(f"没有这个 Skill：{a.name}")
    meta = {k: v for k, v in s.items() if k not in ("file", "body")}
    meta["status"] = "deprecated"
    meta["updated"] = now().strftime("%Y-%m-%d")
    body = s["body"].rstrip() + f"\n\n### 淘汰 · {now().strftime('%Y-%m-%d')}\n- 原因：{a.reason or '（长期未调用/效果差）'}\n- 处理：保留文件作为历史，不再主动调用；如有需要走 skill new 重新抽象。\n"
    wr(s["file"], dump_fm(meta) + "\n" + body)
    log("skill_deprecate", f"{s['name']} {a.reason}")
    print(f"[L3] {s['name']} 已标记 deprecated（文件保留，可追溯）")


def cmd_suggest(a) -> None:
    """自进化触发点：同类经验 ≥3 条且没有对应 Skill → 提议抽象。"""
    eps = episodes()
    by_tag: dict[str, list] = {}
    for e in eps:
        for t in e.get("tags") or []:
            by_tag.setdefault(t, []).append(e)
    covered = set()
    for s in skills():
        covered.update(s.get("tags") or [])
    print(rule("自进化扫描：经验聚类 → 候选 Skill"))
    hit = 0
    for t, group in sorted(by_tag.items(), key=lambda kv: -len(kv[1])):
        if len(group) < 3:
            continue
        status = "已有 Skill 覆盖" if t in covered else ">>> 建议抽象成 Skill"
        if t not in covered:
            hit += 1
        print(f"#{t}  {len(group)} 条经验  [{status}]")
        for e in group:
            print(f"    - {e['id']} {e.get('title','')}")
    stale = [s for s in skills() if s.get("status") == "active" and _days_since(s.get("last_used")) > 30]
    if stale:
        print("\n长期未调用（>30 天），考虑 deprecated：")
        for s in stale:
            print(f"    - {s['name']}  最近 {s.get('last_used')}")
    if not hit and not stale:
        print("\n暂无新候选；当前 Skill 覆盖良好。")
    print(rule())


def _days_since(d: str) -> int:
    try:
        return (now() - datetime.strptime(str(d)[:10], "%Y-%m-%d")).days
    except Exception:
        return 0


# --------------------------------------------------------------------------
# Layer 3+：KSTAR 循环
# --------------------------------------------------------------------------
def cycles() -> list[dict]:
    out = []
    for p in sorted(D_CYC.glob("*.md")):
        meta, body = split_fm(rd(p))
        if not meta.get("id"):
            continue
        meta["file"] = p
        meta["body"] = body
        out.append(meta)
    return out


def cmd_loop_start(a) -> None:
    date = now().strftime("%Y%m%d")
    n = sum(1 for c in cycles() if str(c["id"]).startswith(f"CYC-{date}"))
    cid = f"CYC-{date}-{n + 1:03d}"
    pred = parse_pairs(a.predict)
    sk = [s.strip() for s in (a.skills or "").split(",") if s.strip()]
    # K：先检索
    hits = search(f"{a.task} {a.situation}", k=3)
    meta = {
        "id": cid,
        "status": "open",
        "started": ts(),
        "situation": a.situation or "",
        "task": a.task or "",
        "skills": sk,
        "predictions": [f"{k}={v}" for k, v in pred.items()],
        "delta_r": "-",
    }
    body = f"""# {cid} · {a.task[:40]}

## K · 检索到的相关知识
"""
    for h in hits:
        body += f"- `{h['id']}` {h['title']}（score {h['score']}）\n"
    if not hits:
        body += "- （无命中：说明这是新领域，执行后要重点写 L2）\n"
    body += f"""
## S · 情境
{a.situation or '（待补：约束、资源、时间）'}

## T · 任务
{a.task or '（待补）'}

## Â · 行动计划
{a.plan or '（待补：步骤 + 调用的 Skill + 工具）'}

## R̂ · 预期
{fmt_pairs(pred) if pred else '（待补：写成可核对指标）'}

## A · 执行记录
"""
    p = D_CYC / f"{cid}.md"
    wr(p, dump_fm(meta) + "\n" + body)
    log("loop_start", f"{cid} {a.task[:40]}")
    print(f"[Loop] 已开启 {cid}")
    print(f"  K（检索命中 {len(hits)} 条）")
    for h in hits:
        print(f"     - {h['id']} {h['title'][:40]}")
    print(f"  S → T → Â 已写入 cycles/{cid}.md")
    print(f"  R̂ = {fmt_pairs(pred) if pred else '未填写'}")
    print(f"\n执行完后：brain loop end {cid} --result \"{', '.join(f'{k}=?' for k in pred) or 'K=V'}\"")


def cmd_loop_end(a) -> None:
    c = next((x for x in cycles() if x["id"] == a.cid), None)
    if not c:
        die(f"找不到循环 {a.cid}")
    pred = {}
    for item in c.get("predictions") or []:
        k, _, v = str(item).partition("=")
        pred[k] = numify(v)
    real = parse_pairs(a.result)
    deltas = {k: delta_of(pred[k], real[k]) for k in pred if k in real}
    mean_dr = round(sum(deltas.values()) / len(deltas), 3) if deltas else None

    add = f"""
### 执行时间线（{ts()} 收口）
{a.notes or '（执行过程：调用了什么、哪里卡住、改了什么）'}

## R · 实际结果
{fmt_pairs(real) if real else '（待补）'}

## ΔR · 偏差
"""
    if deltas:
        add += "| 指标 | R̂ | R | ΔR |\n|---|---|---|---|\n"
        for k, v in deltas.items():
            add += f"| {k} | {pred[k]} | {real[k]} | {v} |\n"
        add += f"\n平均 |ΔR| = **{mean_dr}**\n\n"
        if mean_dr <= 0.15:
            add += "判定：预测准确，Skill 有效，继续用。\n"
        elif mean_dr <= 0.35:
            add += "判定：可接受偏差，记录原因，暂不改 Skill。\n"
        else:
            add += "判定：偏差大 → 触发 Skill 校准（brain skill iterate）。\n"
    else:
        add += "（本轮未量化：下次务必给出可核对指标）\n"
    add += f"""
## 写回（学习闭环）
- [ ] 已蒸馏为 L2：brain distill --l1 <ID>
- [ ] 若同类第 3 次：brain suggest → brain skill new
- [ ] 若 ΔR 大：brain skill iterate
"""
    meta = {k: v for k, v in c.items() if k not in ("file", "body")}
    meta["status"] = "closed"
    meta["ended"] = ts()
    meta["delta_r"] = mean_dr if mean_dr is not None else "-"
    wr(c["file"], dump_fm(meta) + "\n" + c["body"].rstrip() + "\n" + add)
    log("loop_end", f"{c['id']} dR={mean_dr}")
    print(f"[Loop] {c['id']} 已收口")
    for k, v in deltas.items():
        print(f"  {k}: R̂={pred[k]}  R={real[k]}  ΔR={v}")
    print(f"  平均 |ΔR| = {mean_dr if mean_dr is not None else '未量化'}")
    print("  判定：" + ("准确，Skill 继续用" if (mean_dr or 1) <= 0.15 else
                        ("可接受" if (mean_dr or 1) <= 0.35 else "偏差大，需要 iterate Skill")))
    print(f"\n别忘了写回：brain distill --l1 <L1_ID> --title \"...\" ...")


# --------------------------------------------------------------------------
# 检索（Layer 1 的核心能力：存了要能找得到）
# --------------------------------------------------------------------------
def tokens(s: str) -> list[str]:
    s = s.lower()
    out = []
    for m in CJK.finditer(s):
        run = m.group()
        out.extend(list(run))
        out.extend(run[i:i + 2] for i in range(len(run) - 1))
    out.extend(LATIN.findall(s))
    return out


def corpus() -> list[dict]:
    docs = []
    for e in l1_entries():
        docs.append({"id": e["id"], "kind": "L1", "title": e["text"].split("\n")[0][:40],
                     "weight": 1, "text": " ".join(e["tags"]) + " " + e["text"]})
    for e in episodes():
        docs.append({"id": e["id"], "kind": "L2", "title": e.get("title", ""),
                     "weight": 3, "text": " ".join(e.get("tags") or []) + " " + e.get("title", "") + " " + e["body"]})
    for s in skills():
        docs.append({"id": s["name"], "kind": "L3", "title": s.get("description", "")[:50],
                     "weight": 3, "text": " ".join(s.get("tags") or []) + " " + s["name"] + " " + s.get("description", "") + " " + s["body"]})
    for c in cycles():
        docs.append({"id": c["id"], "kind": "CYC", "title": str(c.get("task", ""))[:40],
                     "weight": 1, "text": c["body"]})
    return docs


def search(query: str, k: int = 5) -> list[dict]:
    qt = set(tokens(query))
    if not qt:
        return []
    docs = corpus()
    if not docs:
        return []
    df = {t: 0 for t in qt}
    for d in docs:
        dt = set(tokens(d["text"]))
        for t in qt & dt:
            df[t] += 1
    N = len(docs)
    scored = []
    for d in docs:
        dt = tokens(d["text"])
        if not dt:
            continue
        tf = {}
        for t in dt:
            if t in qt:
                tf[t] = tf.get(t, 0) + 1
        if not tf:
            continue
        s = sum((1 + math.log(c)) * math.log(1 + N / max(df[t], 1)) for t, c in tf.items())
        s *= d["weight"]
        scored.append({"id": d["id"], "kind": d["kind"], "title": d["title"], "score": round(s, 2), "text": d["text"]})
    scored.sort(key=lambda x: -x["score"])
    return scored[:k]


def cmd_search(a) -> None:
    hits = search(a.query, k=a.top)
    print(rule(f"检索：{a.query}"))
    if not hits:
        print("无命中。命中率低通常说明：① 这确实是新领域 ② 记录里没有用你会搜的词。")
        return
    for h in hits:
        print(f"[{h['kind']}] {h['id']}  score={h['score']}")
        print(f"      {h['title'][:60]}")
    print(rule())
    print("提示：检索结果就是 KSTAR 里的 K，先看 K 再动手。")


# --------------------------------------------------------------------------
# 体检 / 状态
# --------------------------------------------------------------------------
def layers_check() -> list[tuple[str, bool, str]]:
    l1n = len(l1_entries())
    l2n = len(episodes())
    l3n = len([s for s in skills() if s.get("status") == "active"])
    l4 = all((D_CFG / f).exists() for f in ("identity.md", "tools.md"))
    l5 = (ROOT / "AGENT.md").exists() and (D_CFG / "AGENT.md").exists() is not None
    return [
        ("Layer1 Memory(L1/L2)", l1n > 0 and l2n > 0, f"L1 {l1n} 条 / L2 {l2n} 条"),
        ("Layer2 Skill", l3n >= 5, f"active {l3n} 个（要求 ≥5）"),
        ("Layer3 Agent Loop", len(cycles()) > 0, f"循环记录 {len(cycles())} 次"),
        ("Layer4 Tool/Access", (D_CFG / "tools.md").exists(), "config/tools.md"),
        ("Layer5 Interface", (ROOT / "AGENT.md").exists(), "AGENT.md + CLI"),
        ("L4 Identity", l4, "config/identity.md, tools.md"),
    ]


def cmd_status(a) -> None:
    print(rule("KSTAR Brain · 系统状态"))
    for name, ok, detail in layers_check():
        print(f"  {'[OK]' if ok else '[!!]'} {name:<24}{detail}")
    print()
    es = episodes()
    drs = [float(e["delta_r"]) for e in es if isinstance(e.get("delta_r"), (int, float))]
    if drs:
        print(f"  L2 平均 |ΔR| = {sum(drs) / len(drs):.3f}   最大 {max(drs):.2f}   样本 {len(drs)} 条")
    und = sum(1 for e in l1_entries() if not e["distilled"])
    print(f"  待蒸馏 L1：{und} 条" + ("   → brain l1 查看" if und else "   （管道通畅）"))
    ss = skills()
    print(f"  Skill：active {sum(1 for s in ss if s.get('status')=='active')} / "
          f"candidate {sum(1 for s in ss if s.get('status')=='candidate')} / "
          f"deprecated {sum(1 for s in ss if s.get('status')=='deprecated')}"
          f"   累计调用 {sum(int(s.get('uses',0) or 0) for s in ss)} 次")
    stale = [s["name"] for s in ss if s.get("status") == "active" and _days_since(s.get("last_used")) > 30]
    if stale:
        print(f"  长期未调用：{', '.join(stale)}  → 考虑 deprecated 或重构")
    print(rule())
    print("  Interface：brain brief --task \"...\"  生成一次循环的喂料包")


def cmd_doctor(a) -> None:
    print(rule("系统体检"))
    bad = 0
    need_dirs = [D_L1, D_L2, D_SKILL, D_CFG, D_CYC, D_LOG, D_INBOX, D_OUT]
    for d in need_dirs:
        ok = d.exists()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} {d.relative_to(ROOT)}")
    need_files = ["AGENT.md", "README.md", "config/identity.md", "config/tools.md"]
    for f in need_files:
        ok = (ROOT / f).exists()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} {f}")
    # 技能规范检查
    for s in skills():
        issues = []
        for k in ("name", "description", "version", "status", "uses"):
            if k not in s:
                issues.append(f"缺 {k}")
        for sec in ("## What", "## When to Use", "## Input", "## Steps", "## Tools", "## Output"):
            if sec not in s["body"]:
                issues.append(f"缺 {sec}")
        if int(s.get("uses", 0) or 0) == 0:
            issues.append("未使用过")
        if issues:
            bad += 1
            print(f"  [!!] skill {s['name']}：{', '.join(issues)}")
    # 经验完整性
    for e in episodes():
        miss = [x for x in ("## S ", "## T ", "## Â ", "## A ", "## R ") if x not in e["body"]]
        if miss:
            bad += 1
            print(f"  [!!] {e['id']} 结构不全：{', '.join(m.strip() for m in miss)}")
    print(rule())
    print(f"  {'全部通过，系统可交付。' if bad == 0 else f'发现 {bad} 处问题（不致命，但要修）'}")


def cmd_brief(a) -> None:
    """Layer 5 的核心：把一次 Agent Loop 需要的上下文打包成可直接喂给 AI 的文本。"""
    task = a.task or ""
    hits = search(task, k=4)
    sk = [s for s in skills() if s.get("status") == "active"]
    sk_scored = []
    qt = set(tokens(task))
    for s in sk:
        st = set(tokens(s["name"] + " " + s.get("description", "") + " " + " ".join(s.get("tags") or [])))
        sk_scored.append((len(qt & st), s))
    sk_scored.sort(key=lambda x: -x[0])
    print("=" * 70)
    print("【喂给 AI 的循环包 · 复制以下全文】")
    print("=" * 70)
    print(f"\n你是我的第二大脑（KSTAR Brain）。本次任务：{task or '（未指定）'}")
    print("\n## 身份约束")
    ident = D_CFG / "identity.md"
    if ident.exists():
        body = split_fm(rd(ident))[1]
        core = [l for l in body.split("\n") if l.strip().startswith(("- ", "> "))][:6]
        print("\n".join(core) if core else "（见 config/identity.md）")
    print("\n## K · 已检索到的记忆（先读，再动手）")
    for h in hits:
        print(f"- [{h['kind']}] {h['id']} {h['title'][:50]}")
    print("\n## 可用 Skill（按相关度排序，优先调用 top1）")
    for score, s in sk_scored[:5]:
        print(f"- {s['name']} v{s.get('version')}：{s.get('description','')[:70]}")
    print("""
## 循环要求（必须逐段输出，不许跳步）
1. S：复述情境与约束（不超过 5 行）
2. T：把任务拆成 3-6 步，每步有可验收的产物
3. Â：给出计划 + 调用的 Skill + 预计耗时
4. R̂：给出可核对的预期指标（数字优先），格式 `指标=值`
5. 执行
6. R：实际结果，如实写，不许美化
7. ΔR：预期 vs 实际，逐项算偏差，给出「Skill 要不要改」的判断

## 写盘要求
- 执行前：brain loop start --situation "..." --task "..." --predict "k=v"
- 执行后：brain loop end <CYC-ID> --result "k=v" --notes "..."
- 结束时：brain distill --l1 <L1-ID> --title "..." --situation ... --task ... --action ... --result ...
""")
    print("=" * 70)


# --------------------------------------------------------------------------
# 导出（提交物）
# --------------------------------------------------------------------------
def cmd_export(a) -> None:
    ss = skills()
    outdir = D_OUT / f"{a.name}_C10_skills"
    outdir.mkdir(parents=True, exist_ok=True)
    for s in ss:
        wr(outdir / s["file"].name, rd(s["file"]))
    rows = "| Skill | 版本 | 状态 | 调用次数 | 最近使用 | 一句话 |\n|---|---|---|---|---|---|\n"
    for s in ss:
        rows += (f"| `{s['name']}` | v{s.get('version')} | {s.get('status')} | {s.get('uses')} | "
                 f"{s.get('last_used')} | {s.get('description','')[:40]} |\n")
    wr(outdir / "_INDEX.md", f"""# Skill 库总览

> 由 `brain export` 自动生成于 {ts()}。本目录是 `skills/` 的导出快照，便于提交与外部复用。

{rows}
## 怎么用别人的 Skill
1. 打开任意 `.md`，看 `## When to Use` 是否命中你的场景；
2. 复制 `## Steps` 到你的 AI 对话里，把 `## Input` 填上；
3. 用 `## 验收标准` 自查，把你的结果写成一条 KSTAR 经验（L2）。

## 状态说明
- `active`：验证过、正在用
- `candidate`：刚抽象出来，还没验证
- `deprecated`：淘汰，保留作为历史证据
""")
    log("export", f"{len(ss)} skills -> {outdir.name}")
    print(f"[Export] {len(ss)} 个 Skill 已导出 -> deliverables/{outdir.name}/")
    print(f"         含 _INDEX.md 总览")


def die(msg: str) -> None:
    print(f"[错误] {msg}", file=sys.stderr)
    sys.exit(1)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(
        prog="brain",
        description="KSTAR Brain —— 第二大脑命令行内核（L1 输入 → L2 经验 → L3 技能 → KSTAR 循环）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
典型一天：
  brain capture "客户说导出太慢，Excel 一次 2 万行就卡" --tags 客户,产品
  brain distill --l1 L1-20261127-001 --title "导出卡顿定位" --situation "..." --task "..." \\
        --action "..." --result "..." --predict "定位耗时分钟=20" --actual "定位耗时分钟=35"
  brain loop start --task "写竞品调研" --situation "3 天出 8 家" --predict "竞品数=8,用时小时=6"
  brain loop end CYC-20261127-001 --result "竞品数=8,用时小时=9"
  brain suggest
  brain brief --task "下一周的周计划"
""")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("capture", help="记录一条 L1 原始输入")
    p.add_argument("text", nargs="?")
    p.add_argument("--tags", default="")
    p.add_argument("--src", default="")
    p.set_defaults(func=cmd_capture)

    p = sub.add_parser("l1", help="查看 L1 原始输入")
    p.add_argument("--days", type=int, default=0)
    p.set_defaults(func=cmd_l1)

    p = sub.add_parser("distill", help="L1 → L2 KSTAR 经验")
    p.add_argument("--l1", required=True)
    p.add_argument("--title", default="")
    p.add_argument("--situation", default="")
    p.add_argument("--task", default="")
    p.add_argument("--plan", default="")
    p.add_argument("--action", default="")
    p.add_argument("--result", default="")
    p.add_argument("--predict", action="append", default=[])
    p.add_argument("--actual", action="append", default=[])
    p.add_argument("--delta", default="")
    p.add_argument("--lesson", default="")
    p.add_argument("--skill", default="")
    p.add_argument("--tags", default="")
    p.add_argument("--output", default="")
    p.set_defaults(func=cmd_distill)

    p = sub.add_parser("episodes", help="查看 L2 经验")
    p.add_argument("--tag", default="")
    p.set_defaults(func=cmd_episodes)

    p = sub.add_parser("skill", help="Skill 管理")
    ssub = p.add_subparsers(dest="skill_cmd")

    q = ssub.add_parser("new", help="新建候选 Skill")
    q.add_argument("--name", required=True)
    q.add_argument("--title", default="")
    q.add_argument("--desc", default="")
    q.add_argument("--src", default="")
    q.add_argument("--tags", default="")
    q.set_defaults(func=cmd_skill_new)

    q = ssub.add_parser("list", help="列出 Skill")
    q.set_defaults(func=cmd_skill_list)

    q = ssub.add_parser("show", help="查看某个 Skill")
    q.add_argument("name")
    q.set_defaults(func=cmd_skill_show)

    q = ssub.add_parser("use", help="记录一次调用")
    q.add_argument("name")
    q.add_argument("--outcome", choices=["ok", "fail", "partial"], default="ok")
    q.add_argument("--note", default="")
    q.add_argument("--gain", default="")
    q.set_defaults(func=cmd_skill_use)

    q = ssub.add_parser("iterate", help="迭代一个 Skill（版本 +0.1）")
    q.add_argument("name")
    q.add_argument("--change", default="")
    q.add_argument("--why", default="")
    q.add_argument("--expect", default="")
    q.add_argument("--kind", choices=["优化", "重构", "扩充"], default="优化")
    q.set_defaults(func=cmd_skill_iterate)

    q = ssub.add_parser("deprecate", help="淘汰 Skill")
    q.add_argument("name")
    q.add_argument("--reason", default="")
    q.set_defaults(func=cmd_skill_deprecate)

    p = sub.add_parser("suggest", help="自进化扫描：经验聚类 → 候选 Skill")
    p.set_defaults(func=cmd_suggest)

    p = sub.add_parser("loop", help="KSTAR 循环")
    lsub = p.add_subparsers(dest="loop_cmd")
    q = lsub.add_parser("start", help="开启一次循环（自动做 K 检索）")
    q.add_argument("--task", required=True)
    q.add_argument("--situation", default="")
    q.add_argument("--plan", default="")
    q.add_argument("--predict", action="append", default=[])
    q.add_argument("--skills", default="")
    q.set_defaults(func=cmd_loop_start)
    q = lsub.add_parser("end", help="收口并计算 ΔR")
    q.add_argument("cid")
    q.add_argument("--result", action="append", default=[])
    q.add_argument("--notes", default="")
    q.set_defaults(func=cmd_loop_end)

    p = sub.add_parser("search", help="跨层检索（L1/L2/L3）")
    p.add_argument("query")
    p.add_argument("--top", type=int, default=5)
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("status", help="系统状态")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("doctor", help="结构体检")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("brief", help="生成一次循环的喂料包（Layer5 Interface）")
    p.add_argument("--task", default="")
    p.set_defaults(func=cmd_brief)

    p = sub.add_parser("export", help="导出提交物（Skill 库快照）")
    p.add_argument("--name", default="王艺燃2025105400102")
    p.set_defaults(func=cmd_export)

    a = ap.parse_args()
    if not getattr(a, "func", None):
        ap.print_help()
        print("\n提示：brain status 看系统状态；brain brief --task \"...\" 生成循环包。")
        return
    a.func(a)


if __name__ == "__main__":
    main()
