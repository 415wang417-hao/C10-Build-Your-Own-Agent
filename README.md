# KSTAR Brain · 王艺燃的第二大脑（C10 提交）

一个**不依赖任何 App、纯文件、十年后还能打开**的个人 Agent 系统。
五层架构：记忆 / 技能 / 认知循环 / 工具 / 接口。核心是 KSTAR 循环 + ΔR 学习信号。

```
王艺燃 · 2025105400102
C10 Build Your Own Agent
2026-11-27
```

---

## 一、30 秒跑起来

需要：Python 3.9+（Windows 上装了就有；没有也能用，见文末「不用代码怎么用」）

```bash
cd "C:/Users/lenovo/Desktop/C10_第二大脑_王艺燃"

python tools/brain.py status
```

看到五层 `[OK]` 就说明系统是活的。然后试一次完整循环：

```bash
# 1. 记一条原始输入
python tools/brain.py capture "导出两万行 Excel 时页面卡死，怀疑是前端一次性渲染" --tags 技术,性能

# 2. 先检索（K）
python tools/brain.py search "导出 卡顿"

# 3. 让系统给你一个可以直接喂给 AI 的循环包
python tools/brain.py brief --task "定位导出卡顿"

# 4. 干完活，留痕（R̂ 在 start 里，ΔR 在 end 里自动算）
python tools/brain.py loop start --task "定位导出卡顿" --situation "明天要交付" --predict "定位耗时分钟=30"
python tools/brain.py loop end CYC-20261127-002 --result "定位耗时分钟=50" --notes "真实耗时比预期多 20 分钟，卡在复现环境"

# 5. 蒸馏成 KSTAR 经验（L1 → L2）
python tools/brain.py distill --l1 L1-20261127-001 --title "导出卡顿定位" \
  --situation "..." --task "..." --action "..." --result "..." \
  --predict "定位耗时分钟=30" --actual "定位耗时分钟=50"
```

Windows 用户可以直接双击 `启动.cmd`（会打开一个已经 cd 好的终端）。

---

## 二、目录说明

| 路径 | 是什么 | 谁写 |
|---|---|---|
| `AGENT.md` | **主配置**：五层说明、KSTAR 协议、ΔR 阈值、写盘纪律、反模式 | 手写 |
| `config/identity.md` | L4 身份：三条主线、五条原则、失效模式 | 手写 |
| `config/tools.md` | L4 工具：Access Token 清单、三条流水线、不用什么 | 手写 |
| `config/rituals.md` | 日/周/月仪式（系统能活下去的真正原因） | 手写 |
| `memory/L1_raw/` | L1 原始输入，按天一个文件，脏但不加工 | `brain capture` |
| `memory/L2_episodes/` | L2 KSTAR 经验，一条一个文件 | `brain distill` |
| `skills/` | L3 技能库（7 个，含使用统计与迭代记录） | `brain skill *` |
| `cycles/` | 每次 Agent Loop 的完整轨迹 | `brain loop *` |
| `logs/` | `skill_usage.jsonl`（机器可读调用流水）、`brain.log` | 自动 |
| `deliverables/` | 提交物（架构、AAR、AI 日志、拿来说明、Skill 库、Demo） | 手写 + `brain export` |
| `docs/demo_transcript.md` | Demo 的真实终端输出（Demo 视频就是它渲染出来的） | 自动捕获 |
| `inbox/` | 待处理（手机速记、剪贴板碎片先扔这里） | 手 |
| `tools/brain.py` | CLI 内核，零第三方依赖，约 900 行 | 本系统 |

---

## 三、数据格式（三个文件看懂全部）

### L1 原始输入 `memory/L1_raw/2026-11-27.md`
```markdown
### 09:41 · L1-20261127-001 · #技术 #性能
导出两万行时页面卡死，怀疑前端一次性渲染。

↳ 已蒸馏 → L2-20261127-004
```

### L2 KSTAR 经验 `memory/L2_episodes/L2-20261127-004-xxx.md`
```markdown
---
id: L2-20261127-004
date: 2026-11-27
title: 导出卡顿定位
tags: [技术, 性能]
skills: [debug-workflow]
source_l1: [L1-20261127-001]
delta_r: 0.667
status: distilled
---

## S · Situation   当时的情境
## T · Task        要完成什么
## Â · Action Plan 计划与预测
## R̂ · 预期结果    可核对的指标
## A · Action      实际动作（含弯路）
## R · 实际结果    真实数值
## ΔR · 偏差分析   |指标|R̂|R|ΔR| 表 + 原因
## 教训 → 规则
```

### L3 Skill `skills/debug-workflow.md`
```markdown
---
name: debug-workflow
description: 一句话 + 触发条件
version: "1.2"
status: active          # candidate | active | deprecated
uses: 9
last_used: 2026-11-27
derived_from: [L2-...]
---
## What / When to Use / Input / Steps / Tools / Output
## 验收标准
## 迭代记录    v1.0 → v1.1 → v1.2（每次改一处，写清为什么）
## 使用统计    <!-- USAGE:BEGIN --> 自动维护 <!-- USAGE:END -->
```

---

## 四、三条硬规则（系统能长期跑的原因）

1. **每个任务都要有 R̂。** 写不出可核对的预期指标，说明任务没想清，别开始。
2. **每个 Skill 都有"验收标准"。** 没有验收标准的 Skill 是散文。
3. **ΔR > 0.35 连续 2 次 → 必须改，改一处。** 否则 Skill 会腐烂成"看起来专业但没用"的模板。

---

## 五、常见问题

**Q：为什么不直接用 Notion/Obsidian？**
A：用了三年。问题是它们的检索给我"文件夹"和"标签"，我需要的是"这次任务的相似经验 + 该调哪个 Skill"。分层（L1→L2→L3）和 ΔR 是我要而它们没有的。数据仍是 Markdown，随时可以搬回去。

**Q：为什么不用向量数据库？**
A：< 1000 条记忆，关键词检索命中率已经够，而且**可解释**——我能看到为什么命中。上了向量库，我失去的是可控性，得到的是我用不上的召回率。

**Q：AI 会不会把这个系统写成幻觉？**
A：会。所以有两条纪律：R 必须来自真实执行；AI 只负责结构化，结论由我签字。`deliverables/王艺燃2025105400102_C10_AI日志.md` 里记了 AI 出错的 4 个具体案例。

**Q：不用代码怎么用？**
A：只用 Markdown。手写 `memory/L1_raw/<日期>.md`（照抄格式），每周手写一条 L2，Skill 照 `skills/` 里的模板抄。CLI 只是加速器，不是前提。

**Q：换电脑怎么办？**
A：整个文件夹拷走。`brain.py` 用相对路径定位根目录，没有硬编码依赖。

---

## 六、状态自检

```bash
python tools/brain.py status   # 五层是否都活着 + ΔR 均值 + 待蒸馏
python tools/brain.py doctor   # 结构/规范体检（Skill 缺章节、经验缺段落都会报）
```

当前状态（2026-11-27）：

| 指标 | 数值 |
|---|---|
| L1 原始输入 | 27 条 |
| L2 KSTAR 经验 | 10 条 |
| L3 Skill | 7 个（active 7） |
| Agent Loop 记录 | 5 次 |
| Skill 累计调用 | 41 次 |
| 平均 \|ΔR\| | 0.47 |

---

## 七、提交物在哪

| 文件 | 说明 |
|---|---|
| `deliverables/00_提交清单.md` | **先看这个**：七项交付物对照 + 30 秒验证步骤 |
| `..._C10_architecture.md` | 五层架构 + 6 条 ADR + 可复现步骤 |
| `..._C10_demo.mp4` | 72.5 秒终端回放：一次完整 KSTAR 循环（含 ΔR 与迭代） |
| `..._C10_demo_transcript.md` | Demo 的真实终端输出（视频就是它渲染的） |
| `..._C10_skills/` | 7 个 Skill 的导出快照（含 `_INDEX.md`） |
| `..._C10_usage_log.md` | 10 个使用场景 + ΔR + 改进 |
| `..._C10_AAR.md` | 系统级复盘（含 6 条设计错误） |
| `..._C10_AI日志.md` | 12 轮协作时间线 + prompt 对比 + 8 个 AI 错误 |
| `..._C10_拿来说明.md` | 8 个参考系统与改动理由 |

## 八、许可与署名

个人系统，署名 王艺燃（2025105400102）。参考来源与改动说明见 `deliverables/王艺燃2025105400102_C10_拿来说明.md`。
