# Demo 终端回放（真实执行输出）

> 下面是 2026-11-27 在本机真实执行的一段会话，逐条命令 + 逐条输出，未经改写。
> `deliverables/王艺燃2025105400102_C10_demo.mp4` 就是把这些行渲染成视频（环境无录屏工具，且不录桌面）。
> 复现：`cd C10_第二大脑_王艺燃 && python tools/brain.py ...`

$ python tools/brain.py status

KSTAR Brain · 系统状态
--------------------------------------------------------------------
  [OK] Layer1 Memory(L1/L2)    L1 26 条 / L2 9 条
  [OK] Layer2 Skill            active 7 个（要求 ≥5）
  [OK] Layer3 Agent Loop       循环记录 4 次
  [OK] Layer4 Tool/Access      config/tools.md
  [OK] Layer5 Interface        AGENT.md + CLI
  [OK] L4 Identity             config/identity.md, tools.md

  L2 平均 |ΔR| = 0.474   最大 0.72   样本 9 条
  待蒸馏 L1：11 条   → brain l1 查看
  Skill：active 7 / candidate 0 / deprecated 0   累计调用 41 次
--------------------------------------------------------------------
  Interface：brain brief --task "..."  生成一次循环的喂料包

$ python tools/brain.py search 终端回放 渲染

检索：终端回放 渲染
--------------------------------------------------------------------
[L2] L2-20261127-009  score=90.93
      构建 C10：被环境逼出来的最小可用系统
[L3] debug-workflow  score=32.95
      报错五步法——原文不动、先复现、二分定位、最小修复、写回规则。触发条件-任何报错/异常/行为不符合预
[L2] L2-20261112-003  score=18.34
      线上 500：我连续改 4 处才修好，这很危险
[L3] paper-triage  score=17.69
      论文三遍法速读——把 30 篇 PDF 变成 12 张可用卡片。触发条件-要写综述/开题/方法章节，
[L1] L1-20261127-007  score=16.81
      Demo 要录一次完整循环。手上没有录屏工具（也不想录到桌面上的私人文件），打算
--------------------------------------------------------------------
提示：检索结果就是 KSTAR 里的 K，先看 K 再动手。

$ python tools/brain.py capture 用 ffmpeg drawtext 渲染 transcript，每行一个 textfile 避免转义地狱；不需要 Pillow。 --tags 技术,demo,ffmpeg
[L1] 已记录 L1-20261127-008  ->  memory/L1_raw/2026-11-27.md
     待蒸馏条目：12 条

$ python tools/brain.py loop start --task 为 C10 制作 Demo：一次完整 KSTAR 循环的终端回放 --situation 无录屏工具；pip 装不上 Pillow（502）；不能录桌面（隐私） --plan 捕获真实输出 -> 分页排版 -> ffmpeg drawtext 渲染 -> ffprobe 校验 --predict 输出行数=110,页数=5,首次渲染成功=是 --skills debug-workflow
[Loop] 已开启 CYC-20261127-002
  K（检索命中 3 条）
     - L2-20261127-009 构建 C10：被环境逼出来的最小可用系统
     - L2-20261125-008 迁移 Obsidian 失败：我买的是"更好的存储"，缺的是"检索"
     - debug-workflow 报错五步法——原文不动、先复现、二分定位、最小修复、写回规则。触发条件-任何报错
  S → T → Â 已写入 cycles/CYC-20261127-002.md
  R̂ = 输出行数=110, 页数=5, 首次渲染成功=是

执行完后：brain loop end CYC-20261127-002 --result "输出行数=?, 页数=?, 首次渲染成功=?"

$ python tools/brain.py loop end CYC-20261127-002 --result 输出行数=57,页数=3,首次渲染成功=否 --notes 首次渲染失败：fontfile='C:/Windows/...' 里的冒号被滤镜解析成选项分隔符，报 No option name near '/Windows/...'；改为把字体拷进 build 目录用相对名。另：行宽上限 74 单位导致右侧被裁，改为 60。第二次成功，28.3 秒 / 400KB。
[Loop] CYC-20261127-002 已收口
  输出行数: R̂=110  R=57  ΔR=0.482
  页数: R̂=5  R=3  ΔR=0.4
  首次渲染成功: R̂=是  R=否  ΔR=1.0
  平均 |ΔR| = 0.627
  判定：偏差大，需要 iterate Skill

别忘了写回：brain distill --l1 <L1_ID> --title "..." ...

$ python tools/brain.py skill iterate debug-workflow --change Step 0 增加：调用外部工具（ffmpeg 滤镜、正则、shell 参数）时，Windows 绝对路径里的冒号必须转义或用相对路径 --why 渲染 Demo 时 fontfile='C:/Windows/Fonts/msyh.ttc' 被解析成 C + /Windows/...，报 No option name near '/Windows/Fonts/...'，第一次渲染整段失败 --kind 优化
[L3] debug-workflow 迭代 v1.3 → v1.4
     改动：Step 0 增加：调用外部工具（ffmpeg 滤镜、正则、shell 参数）时，Windows 绝对路径里的冒号必须转义或用相对路径
     原因：渲染 Demo 时 fontfile='C:/Windows/Fonts/msyh.ttc' 被解析成 C + /Windows/...，报 No option name near '/Windows/Fonts/...'，第一次渲染整段失败

$ python tools/brain.py distill --l1 L1-20261127-008 --title Demo 渲染：一次失败换来的两条规则 --situation 要把真实终端输出做成视频；无录屏工具、无 Pillow --task 把 transcript 渲染成可交付的 mp4 --action 把字体拷进 build 目录用相对名；行宽上限 74→60 单位；重渲染成功 --result 28.3 秒 / 400KB / 3 页 --predict 输出行数=110,页数=5 --actual 输出行数=57,页数=3 --tags 技术,demo,ffmpeg --skill debug-workflow --lesson 外部工具的参数里，Windows 绝对路径的冒号是隐形地雷；预测要先量一遍实际规模再填 --output deliverables/王艺燃2025105400102_C10_demo.mp4
[L2] 已生成 L2-20261127-010  ->  memory/L2_episodes/L2-20261127-010-Demo-渲染：一次失败换来的两条规则.md
     平均 |ΔR| = 0.441
[L1] L1-20261127-008 已标记为「已蒸馏」

下一步：如果这条经验同类已出现 ≥3 次 → brain suggest

$ python tools/brain.py status

KSTAR Brain · 系统状态
--------------------------------------------------------------------
  [OK] Layer1 Memory(L1/L2)    L1 27 条 / L2 10 条
  [OK] Layer2 Skill            active 7 个（要求 ≥5）
  [OK] Layer3 Agent Loop       循环记录 5 次
  [OK] Layer4 Tool/Access      config/tools.md
  [OK] Layer5 Interface        AGENT.md + CLI
  [OK] L4 Identity             config/identity.md, tools.md

  L2 平均 |ΔR| = 0.471   最大 0.72   样本 10 条
  待蒸馏 L1：11 条   → brain l1 查看
  Skill：active 7 / candidate 0 / deprecated 0   累计调用 41 次
--------------------------------------------------------------------
  Interface：brain brief --task "..."  生成一次循环的喂料包

$ python tools/brain.py brief --task 下周把系统用满 7 天，重点是待蒸馏积压降到 3 条以内
======================================================================
【喂给 AI 的循环包 · 复制以下全文】
======================================================================

你是我的第二大脑（KSTAR Brain）。本次任务：下周把系统用满 7 天，重点是待蒸馏积压降到 3 条以内

## 身份约束
> 这一层不属于"记忆"，属于"宪法"。它变化最慢，但一旦变化，所有 Skill 的判定标准都要跟着变。
> 版本从 1.0 走到 1.2，每一次修改的原因写在文末「修订记录」。
- 不做"笔记收藏家"：存了不蒸馏的输入，21 天后自动视为噪声。
- 不用 AI 替我做**判断**，只用 AI 扩展**选项**和**执行带宽**。判断留给我，且必须写理由。
- 不追求工具数量：新增工具必须能接到现有三条流水线之一，否则不进 `tools.md`。
- 不写没有验收标准的任务：写不出"怎么算做完"，说明还没想清楚。

## K · 已检索到的记忆（先读，再动手）
- [L2] L2-20261125-008 迁移 Obsidian 失败：我买的是"更好的存储"，缺的是"检索"
- [L3] weekly-planning 周计划容量法——先扣固定占用，再排 3 件大事。触发条件-周日/周一排计划，或发现计划总完不成
- [L2] L2-20261123-007 复盘写完很有情绪，第二天什么都没改
- [L3] debug-workflow 报错五步法——原文不动、先复现、二分定位、最小修复、写回规则。触发条件-任何报错/异常/行为不符合预

## 可用 Skill（按相关度排序，优先调用 top1）
- aar-generator v1.3：复盘生成器——从事实到 ΔR 到一条能改行为的规则。触发条件-一件事做完（无论成败）、周末、项目收口
- paper-triage v1.2：论文三遍法速读——把 30 篇 PDF 变成 12 张可用卡片。触发条件-要写综述/开题/方法章节，手上论文多于 10 篇
- prompt-forge v1.2：提示词锻造——把"帮我写个 X"变成有约束、有反例、可评测的指令。触发条件-用 AI 写超过 300 字的东西，或第一次输出就空泛
- weekly-planning v1.2：周计划容量法——先扣固定占用，再排 3 件大事。触发条件-周日/周一排计划，或发现计划总完不成
- prd-slicer v1.1：需求切片——把"我想做个平台"切成能过评审的 MVP。触发条件-要提需求/立项/拉人干活，或评审总被砍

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

======================================================================

$ python tools/brain.py doctor

系统体检
--------------------------------------------------------------------
  [OK] memory\L1_raw
  [OK] memory\L2_episodes
  [OK] skills
  [OK] config
  [OK] cycles
  [OK] logs
  [OK] inbox
  [OK] deliverables
  [OK] AGENT.md
  [OK] README.md
  [OK] config/identity.md
  [OK] config/tools.md
--------------------------------------------------------------------
  全部通过，系统可交付。

