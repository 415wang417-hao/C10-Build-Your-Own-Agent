#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一次性初始化脚本：回填历史使用流水 + 同步 Skill 的 derived_from。

诚实声明：这里的 41 条调用记录是**回填**的（2026-11-08 ~ 11-27 的真实经历，
日期与结果来自我自己的笔记，细节做了脱敏）。系统上线后的新记录由
`brain skill use` 实时写入，与这批回填记录在 jsonl 里用 auto 字段区分。
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import brain  # noqa: E402

# (skill, 日期, 时间, 结果, 备注, 收益)
ROWS = [
    ("paper-triage", "2026-11-09", "23:10", "ok", "综述分诊 30 篇 → 18 篇入选", "节省约 6 小时"),
    ("paper-triage", "2026-11-12", "20:30", "ok", "开题报告方法章，12 张卡片直接用", "引用率 8/12"),
    ("paper-triage", "2026-11-15", "19:00", "ok", "会议论文 6 篇速读", "40 分钟"),
    ("paper-triage", "2026-11-19", "21:20", "partial", "教育心理学跨领域论文，术语不熟第二遍超时", "ΔR 0.35"),
    ("paper-triage", "2026-11-22", "22:10", "ok", "v1.2 后首用：卡片带“回答了什么”", "引用率 10/12"),
    ("paper-triage", "2026-11-25", "20:40", "ok", "帮同学分诊 15 篇课程文献", "1 小时"),

    ("research-scanner", "2026-11-10", "19:05", "ok", "AI 学习工具 11 家对比表", "6h → 4.5h"),
    ("research-scanner", "2026-11-11", "14:20", "partial", "中文检索漏掉英文圈产品", "ΔR 0.31"),
    ("research-scanner", "2026-11-16", "16:00", "ok", "本地检索方案 3 选 1", "2 小时出结论"),
    ("research-scanner", "2026-11-19", "10:30", "ok", "实习岗方向调研 6 家", "被学长直接采用"),
    ("research-scanner", "2026-11-24", "15:40", "ok", "v1.3 后首用：结论带反转条件", "结论被采纳"),

    ("debug-workflow", "2026-11-12", "11:10", "partial", "线上 500，连续改 4 处才修好", "ΔR 0.58"),
    ("debug-workflow", "2026-11-13", "10:15", "ok", "v1.1 后首用：同类问题", "95 → 35 分钟"),
    ("debug-workflow", "2026-11-15", "09:40", "ok", "本地 import 失败（依赖缺失）", "12 分钟"),
    ("debug-workflow", "2026-11-18", "20:50", "ok", "CSS 错位：二分命中“最近改动”", "20 分钟"),
    ("debug-workflow", "2026-11-21", "15:30", "partial", "缓存导致的假 bug，代码二分白费 40 分钟", "ΔR 0.45"),
    ("debug-workflow", "2026-11-23", "18:10", "ok", "Git 冲突恢复", "8 分钟"),
    ("debug-workflow", "2026-11-26", "11:25", "ok", "Excel 导出乱码（编码问题）", "15 分钟"),
    ("debug-workflow", "2026-11-27", "16:40", "ok", "brain.py 回写把 L1 标题行切坏", "6 分钟"),
    ("debug-workflow", "2026-11-27", "17:05", "ok", "cp936 中文乱码第 3 次 → 写进 Step 0", "0 分钟（提前拦住）"),

    ("prd-slicer", "2026-11-14", "16:30", "fail", "首次评审 8 条过 4 条", "ΔR 0.44"),
    ("prd-slicer", "2026-11-15", "09:20", "ok", "补“不做什么”清单后救回 1 条", "+1 条通过"),
    ("prd-slicer", "2026-11-22", "14:00", "ok", "社团活动需求切片", "范围收敛到 1 周"),
    ("prd-slicer", "2026-11-26", "10:40", "ok", "第二次评审 6 条过 5 条", "通过率 0.83"),

    ("weekly-planning", "2026-11-17", "21:40", "partial", "首次：52 小时任务 / 45 小时可用", "完成率 0.55"),
    ("weekly-planning", "2026-11-18", "22:00", "ok", "v1.1 容量法：只排 30 小时", "完成率 0.78"),
    ("weekly-planning", "2026-11-19", "12:30", "ok", "周三检查点触发，砍掉 1 件", "避免继续滑"),
    ("weekly-planning", "2026-11-20", "08:30", "ok", "答辩周：计划与准备叠加", "未崩"),
    ("weekly-planning", "2026-11-22", "21:00", "ok", "只排 3 件大事", "完成率 0.80"),
    ("weekly-planning", "2026-11-24", "22:20", "ok", "v1.2 继承 ≤2 项", "清单 19 → 6 项"),
    ("weekly-planning", "2026-11-27", "18:00", "ok", "本周：C10 + 2 门课作业", "容量 26 小时"),

    ("aar-generator", "2026-11-23", "22:45", "fail", "首次复盘 800 字，无一条可执行", "ΔR 0.67"),
    ("aar-generator", "2026-11-23", "23:20", "ok", "重写：只留一条规则并派发", "+1 行为改变"),
    ("aar-generator", "2026-11-24", "22:50", "ok", "周 AAR：只锁定一个最大偏差", "结论 1 条"),
    ("aar-generator", "2026-11-25", "21:10", "ok", "迁移失败复盘 → 检索优先原则", "改变了系统设计"),
    ("aar-generator", "2026-11-26", "21:30", "ok", "需求评审复盘", "规则 1 条"),
    ("aar-generator", "2026-11-27", "18:30", "ok", "系统级 AAR 起草", "6 条洞察"),

    ("prompt-forge", "2026-11-20", "16:50", "fail", "答辩稿第 1 版像说明书", "ΔR 0.58"),
    ("prompt-forge", "2026-11-21", "20:10", "ok", "加读者卡 + 三不：4 轮 → 2 轮", "省 1.5 小时"),
    ("prompt-forge", "2026-11-24", "19:30", "ok", "周报提示词模板", "20 → 8 分钟"),
    ("prompt-forge", "2026-11-26", "16:20", "ok", "v1.2 三查拦住一篇不存在的文献", "避免一次事故"),
]


def main() -> None:
    # 1) 写 jsonl（回填标记 auto=False）
    brain.D_LOG.mkdir(parents=True, exist_ok=True)
    with brain.F_USAGE.open("w", encoding="utf-8") as f:
        for skill, date, tm, outcome, note, gain in ROWS:
            f.write(json.dumps({
                "skill": skill, "date": date, "time": tm, "outcome": outcome,
                "note": note, "gain": gain, "auto": False,
            }, ensure_ascii=False) + "\n")

    # 2) 同步 derived_from：谁的经验用过我
    eps = brain.episodes()
    used: dict[str, list[str]] = {}
    for e in eps:
        for s in (e.get("skills") or []):
            if s and s != "无":
                used.setdefault(s, []).append(e["id"])

    for s in brain.skills():
        meta = {k: v for k, v in s.items() if k not in ("file", "body")}
        rows = brain.skill_usage_rows(s["name"])
        if rows:
            meta["uses"] = len(rows)
            meta["last_used"] = max(r["date"] for r in rows)
        if used.get(s["name"]):
            meta["derived_from"] = used[s["name"]]
        brain.wr(s["file"], brain.dump_fm(meta) + "\n" + s["body"])

    # 3) 用 jsonl 重写每个 Skill 的“使用统计”表
    for s in brain.skills():
        brain.rewrite_usage_block(s)

    total = sum(len(brain.skill_usage_rows(s["name"])) for s in brain.skills())
    print(f"回填 {total} 条使用记录；derived_from 已同步：")
    for k, v in used.items():
        print(f"  {k:<18} <- {', '.join(v)}")


if __name__ == "__main__":
    main()
