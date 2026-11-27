---
name: KSTAR Brain
owner: 王艺燃
student_id: "2025105400102"
version: "1.1"
updated: 2026-11-27
---

# AGENT.md —— 王艺燃的第二大脑 · 主配置

> 这是整个系统的**唯一入口**。任何 AI 要替我干活，先读这个文件；
> 我任何一次"让 AI 帮我做点事"，都从 `brain brief --task "..."` 生成的循环包开始。

---

## 0. 三十秒开始

```bash
cd "C:/Users/lenovo/Desktop/C10_第二大脑_王艺燃"

python tools/brain.py status                 # 1. 看系统现在什么状态
python tools/brain.py search "要做的事"      # 2. 先检索（K）
python tools/brain.py brief --task "要做的任务"   # 3. 生成喂给 AI 的循环包，复制粘贴
# —— 干完活 ——
python tools/brain.py loop start ... / loop end ...   # 4. 循环留痕
python tools/brain.py distill --l1 <ID> ...  # 5. 蒸馏成 L2 经验
```

没有安装步骤，没有依赖：能跑 Python 3.9+ 就行。**没有 Python 也能用**——所有数据都是 Markdown，手写一样成立（见 §9 降级方案）。

---

## 1. 五层架构与文件映射

```
┌──────────────────────────────────────────────────────────────┐
│ L5 Interface   AGENT.md（本文件）· brain CLI · brain brief   │  ← 你在这
├──────────────────────────────────────────────────────────────┤
│ L4 Tool/Access config/tools.md · Python · GitHub · LLM       │
├──────────────────────────────────────────────────────────────┤
│ L3 Agent Loop  cycles/CYC-*.md（K→S→T→Â→A→R→ΔR 的运行记录）  │
├──────────────────────────────────────────────────────────────┤
│ L2 Skill       skills/*.md（可调用行动计划 + 生命周期）       │
├──────────────────────────────────────────────────────────────┤
│ L1 Memory      memory/L1_raw → L2_episodes → L3 抽象 → L4 身份 │
└──────────────────────────────────────────────────────────────┘
```

| 层 | 物理位置 | 内容 | 谁写 |
|---|---|---|---|
| **L1 原始输入** | `memory/L1_raw/YYYY-MM-DD.md` | 当天的脏笔记、报错原文、对话碎片 | `brain capture` |
| **L2 KSTAR 经验** | `memory/L2_episodes/L2-*.md` | S→T→Â→R̂→A→R→ΔR 的结构化经验 | `brain distill` |
| **L3 Skill** | `skills/*.md` | 从 ≥3 条同类经验抽象的可复用步骤 | `brain skill new/iterate` |
| **L4 身份/工具/仪式** | `config/identity.md`、`tools.md`、`rituals.md` | 原则、能力边界、固定动作 | 手写（变化最慢） |
| **L3' Agent Loop** | `cycles/CYC-*.md` | 每次执行的完整认知轨迹 | `brain loop start/end` |
| **L5 交互** | `AGENT.md`、`brain brief` | 人和系统的接口 | 手写 + 生成 |
| 辅助 | `logs/`、`inbox/`、`deliverables/`、`docs/` | 运行日志、待处理、提交物、说明 | 自动 |

**为什么是这三个文件夹而不是数据库**：Markdown 是唯一一种"十年后还能打开"的格式。检索能力由 `brain.py` 提供，不牺牲可读性换性能。

---

## 2. KSTAR 循环协议（Layer 3 的核心，必须逐段执行）

每次有任务，走完这七步，一步都不许跳：

| 步 | 名称 | 输入 | 必须产出 | 常见偷懒 |
|---|---|---|---|---|
| **K** | Knowledge 检索 | 任务关键词 | 命中的 L2 经验 + L3 Skill（top 3-5） | 跳过检索直接干 → 重复踩坑 |
| **S** | Situation 情境 | 时间/资源/约束/利益相关方 | 5 行以内的情境陈述 | 把 S 写成任务复述 |
| **T** | Task 任务 | S + 目标 | 3-6 步可验收的子任务 | 任务过大，无法判断是否完成 |
| **Â** | Action Plan | T + Skill + 工具 | 计划 + 调用哪个 Skill + 预计耗时 | 只写"做"，不写"用什么做" |
| **R̂** | 预期（预测） | Â | **可核对的指标**，格式 `指标=值` | 写"应该不错"这种不可验证的话 |
| **A** | Action 执行 | Â | 真实动作序列（含失败的尝试） | 只写成功路径，掩盖弯路 |
| **R** | Result 结果 | 执行 | 真实数值/事实，不做美化 | "基本达成" |
| **ΔR** | 偏差 | R̂ 与 R | 逐项偏差 + 平均 + 判定 | 不写 |

### ΔR 的定义与判定阈值

```
单项：ΔR_i = |R_i − R̂_i| / max(|R̂_i|, ε)      （分类值：相同=0，不同=1）
整体：ΔR = (1/n) Σ ΔR_i
```

| 平均 ΔR | 判定 | 强制动作 |
|---|---|---|
| ≤ 0.15 | 预测准，Skill 有效 | 继续用，不动 |
| 0.15 – 0.35 | 可接受偏差 | 在 L2 里写清偏差来源，Skill 不动 |
| **> 0.35** | **模型错了** | **触发 `brain skill iterate`，只改一个步骤** |
| 连续 2 次 > 0.35 | 结构性错误 | 停止使用该 Skill，回到 L1 重看原始材料（通常是 K 阶段漏了信息） |

> ΔR 是整个系统唯一的"学习信号"。没有 ΔR 的执行，等于没学习——只会积累"感觉"。

---

## 3. 检索协议（存了要能找得到）

1. **先名词后动词**：检索词用"名词短语"（`导出 卡顿 两万行`），不要用整句。
2. **命中就必读**：top3 必须打开；不读等于没检索（这条最容易违反）。
3. **零命中是信息**：说明这是新领域 → 本次执行必须写 L2，且 tags 要写全，方便下次被检索到。
4. **检索不看标签看文本**：`skills` 的标签只用于聚类，不作为检索主键（标签体系的维护成本极高，且容易漏）。

实现：`tools/brain.py` 的 `search()` —— 中文按字 + 双字切分，英文按词，BM25 式打分（`(1+ln tf) × ln(1+N/df)`），L2/L3 权重 ×3。**可解释**：能一眼看出为什么命中，比向量检索更适合这个量级。

---

## 4. Skill 协议（Layer 2）

### 4.1 调用
```
1. brain skill show <name>       # 读全文，尤其是"验收标准"
2. 按 Steps 逐步执行，不许改顺序（顺序本身就是经验）
3. 执行完立即：brain skill use <name> --outcome ok|partial|fail --note "场景" --gain "收益"
```

### 4.2 抽象（自进化入口）
触发条件（任何一个满足即可）：
- 同类经验（同 tag）**≥ 3 条**且没有对应 Skill → `brain suggest` 会报出来 → `brain skill new`
- 同一套动作**一周内手工重复 ≥ 2 次**
- 某次执行的步骤被我临时改动且效果更好 → 反向写回 Skill

### 4.3 生命周期
```
L2 经验 →（聚类）→ candidate →（手动验证 1 次）→ active
                                   ↓ 使用中
                            ΔR>0.35 连续 2 次 → iterate（v+0.1，只改一处）
                                   30 天未被调用 → deprecated（文件保留，不删）
                            两个 Skill 总是一起用 → 合并成 macro-skill
```
状态只允许 `candidate / active / deprecated` 三种，不允许"差不多能用"。

---

## 5. 写盘纪律（决定系统会不会退化成日记本）

| 时机 | 写什么 | 命令 |
|---|---|---|
| 随时 | 想法、报错原文、对话碎片 | `brain capture` |
| 任务开始 | S/T/Â/R̂ | `brain loop start` |
| 任务结束 | R、ΔR、判定 | `brain loop end` |
| 当天收工前 | 把当天 L1 里最重要的一条蒸馏成 L2 | `brain distill` |
| 经验第 3 次重复 | 抽象成 Skill | `brain skill new` |
| Skill 效果变差 | 迭代 | `brain skill iterate` |

**红线**：不允许"先在脑子里记着"。脑子里的经验会在 72 小时内降解成"好像有那么回事"。

---

## 6. 命令速查

```bash
python tools/brain.py status                          # 系统体检（五层是否都活着）
python tools/brain.py doctor                          # 结构/规范检查
python tools/brain.py capture "..." --tags a,b        # L1
python tools/brain.py l1 --days 7                     # 看最近 7 天输入
python tools/brain.py distill --l1 <ID> --title ... \
       --situation ... --task ... --action ... --result ... \
       --predict "耗时分钟=30" --actual "耗时分钟=45"   # L1 → L2
python tools/brain.py episodes [--tag dev]            # 看 L2
python tools/brain.py skill list|show|use|iterate|deprecate
python tools/brain.py suggest                         # 自进化扫描
python tools/brain.py loop start --task "..." --situation "..." --predict "k=v"
python tools/brain.py loop end CYC-20261127-001 --result "k=v" --notes "..."
python tools/brain.py search "导出 卡顿"              # 跨层检索
python tools/brain.py brief --task "..."              # 生成喂给 AI 的循环包
python tools/brain.py export --name 王艺燃2025105400102   # 导出提交物
```

别名（可选，写进 `~/.bashrc`）：`alias b='python "C:/Users/lenovo/Desktop/C10_第二大脑_王艺燃/tools/brain.py"'`

---

## 7. 反模式（这些我都真实犯过）

| 反模式 | 表现 | 后果 | 拦截 |
|---|---|---|---|
| 架构先行 | 花两天设计"完美结构"，一行经验没记 | 系统 0 数据，等于不存在 | 先跑通 L1→L2 一条管道 |
| 记录即整理 | 边记边排版、加标签、套模板 | 记录成本 > 收益 → 停止记录 | L1 允许脏；整理留给蒸馏 |
| 无预测执行 | 干完只写"做完了" | 无法判断能力是否提升 | 强制 R̂，写不出数字就写"用时/数量/通过率" |
| 美化 R | 把 60% 写成"基本完成" | ΔR 失真，系统学会自欺 | 复盘时先看原始数据再看结论 |
| Skill 大而全 | 一个 Skill 20 步，覆盖所有情况 | 谁都不会用，包括我 | 单个 Skill 步骤 ≤ 8 步 |
| 换工具逃避 | 遇到瓶颈就换 App/换框架 | 数据分裂，检索失效 | 新工具必须能接进现有流水线 |

---

## 8. 系统怎么用 AI（Layer 5 的实际交互方式）

**Markdown 驱动 + CLI 双接口**，两条路都能走：

- **路径 1（推荐，日常）**：`brain brief --task "..."` → 复制生成的循环包 → 粘给任意 AI → 按循环包要求它逐段输出 → 结果回填 `brain loop end`。
- **路径 2（最省事）**：直接把 `AGENT.md` + `config/identity.md` + 相关 `skills/*.md` 拖给 AI，说"按 AGENT.md 的循环协议执行"。
- **路径 3（不用 AI）**：`cycles/` 里有一个纯手写的 KSTAR 模板，照填即可。**系统在没有 AI 的情况下也能工作**，这是刻意的设计。

---

## 9. 降级方案（长期性的保险）

| 故障 | 降级动作 |
|---|---|
| Python 环境坏了 | 所有数据是 Markdown，直接手写 `memory/` 与 `skills/`，格式照现有文件抄 |
| 换电脑 | 整个文件夹拷走即可，`config/` 里没有任何绝对路径依赖（脚本用相对定位） |
| 没网 | 检索退化为全文搜索（VS Code `Ctrl+Shift+F`），系统照常运行 |
| 忘了怎么用 | 只记一条：`python tools/brain.py status` |

---

## 10. 术语

| 词 | 含义 |
|---|---|
| L1 / L2 / L3 / L4 | 原始输入 / KSTAR 经验 / 技能 / 身份 |
| R̂（R-hat） | 动手前的预期，必须可核对 |
| ΔR | 预期与实际的偏差，学习信号 |
| candidate | 刚抽象、未验证的 Skill |
| macro-skill | 两个以上常一起用的 Skill 合并后的复合技能 |
| 喂料包 | `brain brief` 生成的一段可粘贴的循环上下文 |

---

## 11. 变更日志

| 版本 | 日期 | 改了什么 | 为什么 |
|---|---|---|---|
| v0.1 | 2026-11-08 | 只有目录 + KSTAR 模板 | 先让记录发生 |
| v0.5 | 2026-11-14 | 加 `brain.py` 的 capture/distill | 手工写 frontmatter 太慢，一天就放弃 |
| v0.8 | 2026-11-20 | 加 loop start/end 与 ΔR 自动计算 | 发现"没算 ΔR 的经验"全是自我感觉 |
| v1.0 | 2026-11-24 | 加 search + brief | 存了找不到 = 没存；喂料靠手拼太累 |
| v1.1 | 2026-11-27 | 加 doctor/suggest/export，确定阈值表 | 系统开始有"自检"和"自进化触发"，可交付 |
