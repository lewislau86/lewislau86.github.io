# 课程写作规范

本站的系列教程（TinyLLM、mini-redis、Burn、Learn Agent by Rust、思考与行动之间）按同一套规范组织。新增章节、调整顺序或补配图时，先对照这一页。

## 1. 网站是唯一来源

所有课程正文都直接在本仓库的 `docs/<课程>/` 里编写和修改，不再从其他仓库导入。配套代码（notebook、Rust 学习包、源码快照）作为下载文件放在 `docs/public/<课程>/`。

这样做的好处是：章节重排、配图、交叉链接都在一处完成，页底的“在 GitHub 上编辑此页”也始终指向真正的源文件。

| 课程 | 正文 | 下载与配图 | 侧栏 | 状态 |
| --- | --- | --- | --- | --- |
| TinyZero | `docs/tinyzero/` | `docs/public/tinyzero/` | `tinyzero-sidebar.json` | 第 0–34 章、Notebook 与个人训练场已完成 |
| TinyLLM | `docs/tinyllm/` | `docs/public/tinyllm/{notebooks,figures}/` | `tinyllm-sidebar.json` | 已按本规范迁移 |
| Burn | `docs/burn/` | `docs/public/burn/` | `burn-sidebar.json` | 已符合 |
| mini-redis | `docs/mini-redis/` | `docs/public/mini-redis/{source,mini-redis-study.zip}` | `mini-redis-sidebar.json`、`mini-redis-source-sidebar.json` | 已按本规范迁移 |
| Learn Agent by Rust | `docs/learn-agent-rust/` | `docs/public/learn-agent-rust/{code,outputs,figures}/`，独立工程与章节 zip | `learn-agent-rust-sidebar.json` | 正文状态以章节清单为准，实验状态见各章 |
| 思考与行动之间 | `docs/thinking-and-acting/` | `docs/public/thinking-and-acting/{code,figures}/`，配图由 `scripts/generate-thinking-acting-figures.py` 生成（`--only transformer` / `--only gpt2` / `--only scaling` / `--only kaplan` / `--only chinchilla` / `--only math` / `flash` / `flash2` / `kv` / `rope` / `sink` / `linear` / `sparse` / `hybrid` / `kvc` / `kvs` / `heads` / `numerics` / `frontier` / `arch` / `act` / `reason`（专题一 1.0、1.2–1.13、专题二、专题三与专题五，实现在 `scripts/thinking-acting-attention-figures.py`） / `--only agent-memory` / `--only mindmem` / `--only hy-memory`；引用他人文章的数据先转录到 `scripts/data/thinking-acting/`） | `thinking-and-acting-sidebar.json` | 论文研读；模型机制链接到 TinyLLM，不在本书重复 |

**按许可转载的书籍是例外。** 《理解深度学习》和《终极 MoE 训练手册》是他人的中文译本，《从 Strata 学推理系统》是他人编写的中文教材，这三本保留原文。《GGUF 量化内幕》在原书基础上补充导读、自测与示例校订。转载书籍的正文由脚本从上游导入，不在本仓库手改（页面顶部有“由脚本生成”的注释）。它们和课程一样是站内原生页面，共用主题、侧栏、搜索和阅读工具；每页末尾由 `theme/components/BookSource.vue` 自动加上来源与许可说明。

| 书 | 正文 | 静态资源 | 侧栏 | 导入 |
| --- | --- | --- | --- | --- |
| 理解深度学习 | `docs/understanding-deep-learning/book/`（书首页 `index.md` 手写） | `docs/public/understanding-deep-learning/book/{figures,LICENSE.txt,NOTICE.txt}` | `understanding-deep-learning-sidebar.json` | `python3 scripts/import-understanding-deep-learning.py <上游仓库目录>` |
| 终极 MoE 训练手册 | `docs/moe-handbook-zh/`（封面 `index.md` 手写） | `docs/public/moe-handbook-zh/{viz,headline-*,figures,fn-data.json}` | `moe-handbook-sidebar.json` | `python3 scripts/import-moe-handbook.py <上游构建出的 index.html>`，同时生成脚注数据和 `theme/moe/{anchors,pages}.json`；交互图、脚注浮窗、复制代码由 `theme/moe/MoeHandbook.vue` 接上 |
| 从 Strata 学推理系统 | `docs/strata-inference/`（全部生成，包括封面） | `docs/public/strata-inference/{widget,files,terms.json}` 与许可文件 | `strata-inference-sidebar.json` | `python3 scripts/import-strata-textbook.py <上游仓库目录>`（需要 Node.js，脚本会先运行上游的零依赖构建）；交互图沿用上游教学代码，在 `widget/widget.html` 里单独挂载，由 `theme/strata/StrataBook.vue` 按需嵌入并提供术语浮窗 |
| GGUF 量化内幕 | `docs/gguf-quant-internals/` | `docs/public/gguf-quant-internals/{examples,code}/` | `gguf-quant-internals-sidebar.json` | `python3 scripts/import-gguf-book.py <上游仓库目录>`，版本见脚本 `REV`。附录 C 校订版以 `code/reference.py` 为唯一源码，导入前后均可直接运行检查。 |
| OpenCode 源码中文详解 | `docs/opencode-source/`（本站校订正文直接维护） | `docs/public/opencode-source/{figures,opencode-source-snapshot.zip,manifest.json}` 与两份 MIT 许可 | `opencode-source-sidebar.json` | `python3 scripts/sync-opencode-source.py --source <官方源码目录>`；固定提交与引用在 `scripts/data/opencode-source-lock.json`，加 `--check` 只读核对。 |
| Hugging Face 深度强化学习 | `docs/deep-rl/` | `docs/public/deep-rl/` | `deep-rl-sidebar.json` | `python3 scripts/import-deep-rl.py <deep-rl-class-zh-CN 仓库目录>` |
| 大语言模型后训练 · Datawhale | `docs/post-training/datawhale/`、`docs/post-training/notebooks/` | `docs/public/post-training/{datawhale,labs,notebooks}/` | `post-training-datawhale-sidebar.json` | 与《RLHF 中文手册》共同导入 |
| RLHF 中文手册 | `docs/post-training/rlhf/` | `docs/public/post-training/rlhf/` | `post-training-rlhf-sidebar.json` | `python3 scripts/import-post-training.py <两份上游仓库的父目录>` |

上游更新后重新运行导入脚本，用 `git diff` 检查改动，再本地构建一次。

《OpenCode 源码中文详解》以 Ubik42 的 MIT 原书为基础，当前正文按官方 `dev` 的 `657986a`（2026-12-28）重新校订，直接在本站维护，不得用原书覆盖。原书 39 个主题均保留地址，新增 Effect、AI 运行时、Code Mode、记忆与上下文五章及版本、索引；学习目标、课程地图、自测等采用本站规范。`scripts/data/opencode-source-lock.json` 登记版本、目录、原书对应与固定源码行号，`sync-opencode-source.py` 从固定 Git 对象核对来源并生成目录、源码索引、十三张 SVG 和 manifest，不改各章正文。换版本必须逐章复核，不能仅替换 SHA。`scripts/import-opencode-book.py` 现在只维护原书完整归档与两份许可；可加 `--check` 比对，不再生成正文。原作者注明其源码为 2026 年 1 月快照且未提供对应官方 SHA；不要把文档日期当源码日期。静态源码与文档检查不代表上游测试或真实 provider 已运行。记忆专题可用 `scripts/verify-opencode-memory.py --source <固定源码目录> --bun <Bun 路径>` 运行官方隔离测试与补充分支 fixture；输出在 `docs/public/opencode-source/outputs/memory/`，实际范围见版本页，不推广到全仓和真实模型。

《Hugging Face 深度强化学习》使用 [huggingface-cn 中文社区版](https://github.com/huggingface-cn/deep-rl-class-zh-CN)，按脚本的 `REV` 检出，使用 Python 3.10 以上运行。脚本校验上游内容摘要，按中文目录生成 101 个阅读页（两份直播译稿合在一页），将原课测验转为折叠答案，生成 9 份英文 Notebook 预览并保留原文件、依赖清单与许可。插图引用原站。手写首页导读保留至 `<!-- toc -->`，单元目标和自测在脚本的 `GUIDES` 中维护。使用 `--check` 比对全部产物，包括目录、配套下载和旧网址跳转页。

**后训练专栏**的总览和各书导言在 `docs/post-training/` 下维护。导入前安装 `bibtexparser==1.4.3`，将 `post-training-of-llms` 和 `RLHF-book-Chinese` 分别检出到脚本中 `REPOS` 指定的提交。两书首页只更新 `<!-- toc -->` 后的目录。加 `--check` 逐文件比对转载页、配图、许可、侧栏、上游 Notebook 与配套下载包。原课代码按原书示例展示，不执行上游训练。

《大模型后训练：对齐、推理与智能体》在 `docs/post-training/alignment/` 直接撰写本站导读，目录顺序见 `post-training-alignment-sidebar.json`。原书由 `PostTrainingReader.vue` 按需加载原站 PDF。更新时先读中文版 PDF 书签，再按正文标题核对文件页码（从 1 起，部分书签偏移，附录 D 各字母书签共用首页），同时更新章节源码与 `BookSource.vue` 的版本链接。

**《大模型的数学底座》是本站中文译编。** 译稿直接维护在 `docs/math-for-llms/`，原书版本、目录顺序和译稿对应关系在 `scripts/sync-math-for-llms.py`。译名与校订规则见[术语、符号与译例](/math-for-llms/glossary)。新增译稿后运行 `python scripts/sync-math-for-llms.py --source <原书解压目录>`，核对原稿指纹、许可、Notebook 路径，生成总览目录和侧栏。未译小节不建页面。上游版本变化时复核译稿，不能用原文覆盖；同步修改首页和 BookSource 的版本链接。

中文实验以 `docs/public/math-for-llms/code/*.py` 为源码，`# %% 标题` 开始一个单元，紧随其后的 `# 导读：` 行作为实验说明。运行 `python scripts/build-math-for-llms.py` 执行实验并生成带输出的 Notebook、站内只读预览、SVG 和 `scripts/data/math-*.json`。讲义和目录链接到 `/math-for-llms/notebooks/<主题名>`，由预览页提供 .ipynb 下载。两个脚本都支持 `--check`，不提供 `--source` 时只核对站内产物。浏览器按需加载学习路线和实验播放器；新增章节分批构建，监测 Node 峰值内存。

数学底座的推导图由 `scripts/math_diagrams.py` 绘制，在 `scripts/math-figure-guides.json` 登记插图小节、文件名与读图说明，由 `build-math-for-llms.py` 统一生成和核对。已有原理图保留，补充图使用 `-intuition.svg` 后缀。交互图 `<MathLens lesson="主题名" figure="静态图名" />` 按需加载 `scripts/data/math-lens-<主题名>.json`；数据由同名章节脚本的 `lens` 导出，参数范围、坐标与读数都在 Python 中计算，Vue 只选择情景和播放帧。公共背景放在 `background`，避免逐帧重复。新增交互后重建 Notebook，并在浏览器检查初始帧、参数切换、播放、浅深色及窄屏。正文图片支持点击放大，保留原图链接。

TinyZero 第 27 章先用 `python scripts/prepare-tinyzero-human-games.py --check` 离线核对 CC0 归档、筛选、缓存建议的合法性与内嵌数据。加 `--download` 重取固定月份，加 `--engine PATH` 用 Rapfi 250615 重新标注。TinyZero 的实验来自 `docs/public/tinyzero/code/*.py` 和同级的 `tinyzero/` 库。用 Python 3.13.5、PyTorch 2.11.0（参考环境 macOS arm64）运行 `python scripts/package-tinyzero.py`，从代码生成独立脚本、Notebook、预览、网页权重、训练记录和实验包。再运行 `python scripts/generate-tinyzero-figures.py` 绘制配图。两者均支持 `--check`。不同硬件的浮点差异可能影响自我对弈棋谱。计时原始数据在 `scripts/data/tinyzero-timings.json`，另用 `python scripts/benchmark-tinyzero.py` 在本机测量。实验包根目录可用 `python -m pip install -e ".[train,test]"` 和 `python -m pytest -q` 复测。网页通过 Pyodide 使用同一份 zip，用户提供的模型仅接受第 12 章格式的数值 JSON。第 13–34 章的新增配图由打包脚本记录 `scripts/data/tinyzero-advanced.json` 后统一绘制，参考耗时另存 `scripts/data/tinyzero-advanced-timings.json`。第 32、33 章和训练场共用 `tinyzero/local.py`，修改后同时复测 Python 断点恢复及浏览器 IndexedDB 持久化。

### 全站 Notebook 实验室

每个 `docs/<课程>/notebooks/<主题>.md` 预览页对应同名的 `docs/public/<课程>/notebooks/<主题>.ipynb`。站点布局自动显示「打开实验室」，保留原有静态预览和下载入口。点击后才读取 Notebook、加载 Jupyter Kit 和 CodeMirror。代码修改在当前页生效，关闭前可下载副本。含 Plotly 输出的实验室沿用预览页的静态快照。

《大模型的数学底座》当前实验和 TinyZero 第 0–4 章实验只依赖标准库，支持用 Pyodide 在浏览器中执行。首次运行才加载本站托管的 Python 资源，单格共享当前环境，运行全部或停止会重置环境。单格超时为 90 秒。其他课程可在线编辑，运行时请按各自环境要求使用 Colab 或本地 Python。增补可运行范围时，同步核对 `theme/notebook/` 中的入口提示和执行条件，在浏览器里逐格重跑并对照保存的结果。

## 2. 文件名与 URL

- **文件名用主题，不用编号。** 例如 `tinyllm/normalization.md`，而不是 `chapter4_normalization.md`。章节号只出现在标题和侧栏里，调整顺序时 URL 不变。
- 全部小写，单词之间用连字符：`tensors-and-autograd.md`。
- 每个课程目录有一个 `index.md` 作为课程总览。

## 3. 侧栏决定顺序

章节顺序由 `docs/.vitepress/<课程>-sidebar.json` 决定，页底的“上一篇 / 下一篇”也按侧栏顺序生成。

- 按“部分”分组，组名写成 `第一部分 · 先跑起来` 的形式。
- 条目文字写成 `第 N 章 · 标题`。
- 尚未成文的章节集中放进最后一个独立分组 `规划中（尚未成文）`，避免读者顺着“下一篇”掉进空页面。Learn Agent by Rust 的全部侧栏分组默认展开（`collapsed: false`），包括规划章节，方便浏览所有章节标题。
- 《思考与行动之间》按专题组织：组名写成 `专题一 · 注意力机制`，条目写成 `1.1 · 标题`，正文标题写成 `第 1.1 章：标题`，正文里引用其他章写“第 7.1 章”。规划章节留在所属专题里、不带 `link`（VitePress 的上一篇 / 下一篇只连接有链接的条目，不会掉进空页面），文字末尾加“（规划中）”；没有已成文章节的专题默认折叠。章节成文后同步更新 `ThinkingActingMap.vue` 的 `written` 列表和总览页。
- 章节成文后，把它从规划分组移到对应部分；TinyLLM 还要同步更新 `TinyLLMMap.vue` 里的 `done` 列表（新增章节还要在 `nodes` 里给它一个框、在 `io` 里写出本章的输入和输出）和总览页的“已成文的章节”表。
- Learn Agent by Rust 的章节顺序、主题路径、前置关系和正文状态维护在 `scripts/learn-agent-rust-lessons.json`，运行 `python3 scripts/sync-learn-agent-rust-course.py` 更新侧栏、总览目录和学习路径的标记区。脚本只为缺失章节建立规划提纲，不覆盖已有章节正文；`--check` 检查是否过期。标为 `written` 前先完成正文与相应验证，实验状态另在章内记录。
- 独立部分可以用 `parts[].guide` 指定已成文导读，显示在该部分的正文侧栏；其规划章节仍集中在末尾。已成文章节的显式前后导航只连接 `written` 节点，规划页设置 `status: planned`、`search: false`、`prev: false` 和 `next: false`。D01–D08 是设计模式的稳定实验标识，已成文后登记独立工程与验证器；真实模型运行不纳入默认验证。
- 设计模式章节按问题、适用范围、业务场景与流程、状态及控制契约、框架实现、正常与故障验收、证据边界组织。已有机制实验只能作为基础，不能代替新模式或模式组合的验证。审查报告分列已成文与规划状态；独立导读不计入实验数量。
- 该课程用 `<LearnAgentRustMap active="章节主题名" />` 展示章节位置，课程地图从同一章节清单读取状态。R00 标准库源码在 `docs/public/learn-agent-rust/code/`，运行 `python3 scripts/verify-learn-agent-rust.py` 更新输出与配图输入，`--check` 重新执行并检查是否过期；该脚本当前只验证 R00，不代表两库集成通过。 R02 两库工程用 `python3 scripts/verify-learn-agent-rust-r02.py` 在临时解压目录运行，生成输出、证据与章节 zip；`--check` 检查产物是否过期，自制图用 `python3 scripts/generate-learn-agent-rust-figures.py --r02` 刷新。

R05 会话内清单基于 ADK-Rust 3.0，使用 `python3 scripts/verify-learn-agent-rust-r05.py` 生成独立下载工程、24 个场景的摘要与轨迹及证据；`--check` 在解压目录重跑 8 项 Rust 测试、Clippy 与两次逐字节一致的场景。运行 `python3 scripts/generate-learn-agent-rust-figures.py --lesson R05` 刷新本章自制图。清单存在内存会话服务的会话状态里，模型是规则模型，文件读取真实执行。

R04 的 Hook 实验基于 ADK-Rust 3.0 的回调与插件，用 `python3 scripts/verify-agent-hooks.py` 更新学习包、输出与实验数据，`--check` 重新运行并检查产物；配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson R04`。它用脚本模型验证回调顺序与失败后果，不代表真实模型集成通过。

R06 子任务实验基于 ADK-Rust 3.0，使用 `python3 scripts/verify-agent-subagents.py` 生成 15 个场景的摘要与轨迹、证据与独立工程包，并把结果表写回正文；`--check` 在解压目录重跑 7 个 Rust 测试、Clippy 与两次逐字节一致的场景。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson R06` 刷新。主线是 AgentTool（新会话、只回传最终回答），对照 transfer_to_agent；父子模型是规则模型，文件读取真实执行。

R09 跨会话记忆基于 ADK-Rust 3.0，使用 `python3 scripts/verify-agent-memory.py` 生成 14 个场景的摘要与轨迹、证据与独立工程包，并把结果表写回正文；`--check` 在解压目录重跑 6 项 Rust 测试、Clippy 与两次逐字节一致的场景，再按 README 手动跑一遍 `chat` 与 `erase`。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson R09`。记忆服务是 adk-memory 的 `SqliteMemoryService`，场景的每一步都是独立子进程；写入来源、版本选择与清除由应用工具负责，模型为规则模型。

R10 系统提示词组装基于 ADK-Rust 3.0，使用 `python3 scripts/verify-agent-prompts.py` 生成 13 个场景的摘要与轨迹、证据与独立工程包，并把结果表写回正文；`--check` 在解压目录重跑 6 项 Rust 测试、Clippy 与两次逐字节一致的场景。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson R10`。规则模型记录每一次收到的完整请求，结论来自这些记录；前缀指纹是本章自己的 SHA-256，没有调用服务商的前缀缓存。

第六、七部分（R11–R18）逐章迁移到 ADK-Rust 3.0，共用 `python3 scripts/verify-agent-longrun-adk.py --lesson Rxx`（做法同 D01–D08：打包、解压、旁置 ADK-Rust 源码，格式、Clippy、Rust 测试，摘要与详细轨迹各连跑两次逐字节一致，结果表写回正文；多进程与杀进程检查登记在 `LESSONS` 的 `extra=`）。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson Rxx`（`learn-agent-rust-longrun-adk-figures.py`）。R11 的故障由工具按场景注入，文件操作真实，时间是暂停的 Tokio 时钟；尚未迁移的章节仍按下文各自的验证器。

R08 上下文压缩基于 ADK-Rust 3.0，使用 `python3 scripts/verify-agent-compaction.py` 生成 10 个场景的摘要与轨迹、证据与独立工程包，并把结果表写回正文；`--check` 在解压目录重跑 5 项 Rust 测试、Clippy 与两次逐字节一致的场景。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson R08`。压缩由框架执行（运行之间、运行之内、只装入最近事件），摘要器由应用自写并核对事实清单；token 为框架估算，模型为规则模型。

R12 持久化任务系统由 `verify-agent-longrun-adk.py --lesson R12` 检查：业务任务板是应用的 JSON 文件，运行由 `SqliteRunStore` 承载，时间用命令行注入的 `ManualClock`；额外的 `disk` 记录由独立进程逐条生成，其中两条故意在半路退出（退出码 9）。

R13 后台任务由 `verify-agent-longrun-adk.py --lesson R13` 检查：adk-server 的 `DurableWorker` 从内存运行队列认领运行、交给 Agent 执行；暂停的 Tokio 时钟加注入的 `ManualClock`，扫描工具写真实文件；崩溃接管用动作账本把没结果的写操作答成 `outcome_unknown`。

R14 定时调度由 `verify-agent-longrun-adk.py --lesson R14` 检查：调度存在 adk-session 的 `SqliteScheduleStore`，adk-server 的 `DurableScheduler` 用注入的 `ManualClock` tick，把运行入队到同一个 SQLite 文件里的 `SqliteRunStore`；场景里每一步都重新打开存储，额外的 `disk` 记录由独立进程逐条生成，其中一条在入队后、推进前故意退出（退出码 9）。只入队，不执行。

R15 Agent 团队由 `verify-agent-longrun-adk.py --lesson R15` 检查：adk-agent 的 `TeamSpec`（`team-tools` 特性）与 `BlackboardSpec`，三个成员都是 `LlmAgent`，模型是规则替身，一个进程。轨迹里 `[成员 sees]` 一行列出队友第一次被调用时请求里的消息；`write-scope` 记录上游问题（转发事件把队友的状态写进 lead 的会话），`write-scope-guarded` 用应用自己的插件绕开。

R16 团队协作协议由 `verify-agent-longrun-adk.py --lesson R16` 检查：委派边的审批、重试与备用、超时、熔断是 adk-agent `TeamSpec` 的真实实现（审批用 `InMemoryApprovalStore`，用一个外壳 Agent 让每一轮从团队的根开始）；计划请求、邮箱、回复与写入点检查是本章应用自己写的协议，身份取自 `ToolContext::agent_name`。模型是规则替身，暂停的 Tokio 时钟，协议时间由程序注入。

R19 MCP 外部工具由 `python3 scripts/verify-agent-capstone-adk.py --lesson R19` 检查（第八至十部分共用这个验证器，做法同 `verify-agent-longrun-adk.py`）：MCP 服务器就是实验程序自己（`--mcp-server 模式`，用 rmcp 写成），客户端是 adk-tool 的 `McpToolset`，每个场景另起真实的 stdio 子进程；超时与重试用真实时钟，轨迹不打印进程号。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson R19`（或 `--lesson capstone`）。

P02 外部操作的可靠性由 `verify-agent-capstone-adk.py --lesson P02` 检查：整章一个 ADK-Rust 工程（D-10），`create_ticket` 是 `Runner` 执行的非幂等工具，会话与动作账本在 agent.sqlite（`SqliteSessionService` / `SqliteActionLedger`），应用的 Outbox 也在那里，工单服务在 provider.sqlite；每一步一个子进程，时间是 `P02_TICK` 逻辑时刻。框架幂等键含随机运行 ID，轨迹里由它算出的操作 ID 和摘要遮成 `x`。旧版第 1–8 节的业务协议实验与 `adk/` 子工程可从 git 标签 `learn-agent-rust-v1` 取得。

P01 PostgreSQL 检查点由 `verify-agent-capstone-adk.py --lesson P01` 检查：程序用 `P01_PG_BIN` 里的 `initdb` / `pg_ctl` 自建临时集群（只监听 127.0.0.1 的空闲端口），每个场景一个新数据库，每一步一个子进程；验证器另用 `with-cluster` 跑 37 项上游一致性测试。不锁 PostgreSQL 主版本，版本只打印在验证日志里，不写进受检的证据文件；CI 用 runner 预装的服务端工具（`/usr/lib/postgresql/*/bin` 里最新的一个）。

R20 完整 Agent 集成由 `verify-agent-capstone-adk.py --lesson R20` 检查：一个工程，主控建 git 仓库与 worktree、入队与认领，每次运行是本程序的子进程；MCP 服务器是本程序的 `--mcp-server` 模式（rmcp 固定 `=3.10.0`），需要 git。

R17 自主任务领取由 `verify-agent-longrun-adk.py --lesson R17` 检查：工作者场景里程序另起几个子进程，各跑一个 `DurableWorker`，共用一个 SQLite 文件里的运行队列、会话与动作账本；用真实时钟和 2 秒租约，杀进程用 SIGKILL，卡进程用同步等待。租约场景用 `SqliteLeaseStore` 加注入的 `ManualClock`，额外的 `disk` 记录每一步一个进程。摘要与轨迹只打印与先后无关的结果，连跑两次逐字节相同。

R18 工作区隔离由 `verify-agent-longrun-adk.py --lesson R18` 检查：worktree 管理器是应用代码，调用真实 git（隔离的空配置、固定提交时间，只在临时目录里建专用仓库）；每项任务的 Agent 用 adk-devtools 的 `DevToolset`（Beta），bash 关闭；租约用 `InMemoryLeaseStore` 加注入的 `ManualClock`，在工具策略里核对。需要本机有 git。

P04 生产准入与演练由 `verify-agent-capstone-adk.py --lesson P04` 检查：程序用 `P04_PG_BIN`（没有设时用 `P01_PG_BIN`）自建两个临时集群（数据面、控制面），每一步一个子进程；签名审计用固定种子的 Ed25519 密钥以便复现。按 D-15 保留 PostgreSQL 演练（启动时的表结构版本检查、应用迁移回滚、备份恢复），需要 `pg_dump` / `pg_restore`。

P03 模型协议与质量评估由 `verify-agent-capstone-adk.py --lesson P03` 检查：模型客户端是 adk-model 的 `DeepSeekClient`（feature `deepseek`，非流式），经真实本机 HTTP 连到同进程的 Rust 夹具（`src/fixture.rs`）；评估用 adk-eval（feature `statistics`）与评估集 `startup-v1.test.json`。超时场景用真实时钟（连接 0.5 秒、空闲 0.4 秒），全部场景约 5 秒。`live` 子命令连真实 DeepSeek 服务，验证器不运行。TinyLLM 第 44 章的 Python 移植按旧版 P03 写成，旧版的 `lab.py` 与 `cases.json` 冻结在 `scripts/data/tinyllm/p03-v1/`，由 `verify-tinyllm-agent-port.py` 使用。

P05 固定工作流与目标控制由 `verify-agent-capstone-adk.py --lesson P05` 检查：外层固定步骤是应用代码，执行循环是 `LoopAgent`（执行者 `LlmAgent` + 验收者 `CustomAgent`），预算用 `RunBudget` 加应用的累计额度；对照场景用 adk-harness（Beta，`default-features = false, features = ["runner"]`）的 `UntilCheckAgent`，`until` 命令经 `HostLauncher` 真的运行（需要 `sh` 与 `grep`）。目标状态的镜像带时间戳，轨迹里不打印。

P06 Agent RSI 由 `verify-agent-capstone-adk.py --lesson P06` 检查：候选策略是 `CustomAgent`，判分用 adk-eval（feature `statistics`）与 `evals/` 下的三个 `.test.json`，逐题回归用 `BaselineStore`；晋升门、修订文件与 `CURRENT` 指针是应用代码。概念图 `p06-improvement-levels.svg` 与数据图都由 `learn-agent-rust-capstone-adk-figures.py` 生成；课程审查的 `review-*.svg` 改由 `generate-learn-agent-rust-figures.py --lesson review` 生成（CI `check-agent-course-review.yml`）。

第十一部分（X01–X06，第 34–39 章）是 ADK-Rust 3.0 新增章节，没有旧版场景，章节里的“与旧版场景的对应”换成“本章验证了什么、没验证什么”；共用验证器 `verify-agent-frontier-adk.py`、配图脚本 `learn-agent-rust-frontier-adk-figures.py`（`generate-learn-agent-rust-figures.py --lesson frontier`）与 CI `check-agent-frontier.yml`。X01 沙盒与代码执行由 `verify-agent-frontier-adk.py --lesson X01` 检查：adk-sandbox 开 `process`、`sandbox-native`、`wasm` 三个 feature；实验目录建在 `/tmp` 下，主控在 127.0.0.1 上开一个小服务；证据只在 Linux（bubblewrap）上生成，macOS Seatbelt 的差异写在正文第 4 节；CI 先放开 Ubuntu 的非特权 user namespace 限制。X02 的浏览器是本章自写的 WebDriver 替身（`src/webdriver.rs`）；X04 的 A2A 服务端是本程序另起的进程（`--a2a-server`），ACP 服务端在 stdio 上（`--acp-server`）；X05 的内核工作者按真实时间轮询，验证器只录 5 条详细轨迹以控制时长；X03、X05、X06 用到的 crate 是 Beta。

全书教学覆盖表用 `python3 scripts/review-learn-agent-rust.py` 更新，`--check` 检查章结构、配图 / 片段入口、折叠格式及逐章迁移题；这些检查不运行历史章节实验。迁移题作者数据在 `scripts/data/learn-agent-rust/review-prompts.json`，修改相应内容时两处同步。技术更新记录一手资料、查阅日期、版本和未验收边界，见课程技术跟踪页。

RAG 主线章（稳定实验标识 K01）基于 ADK-Rust 3.0 的 adk-rag，使用 `python3 scripts/verify-agent-rag.py` 生成独立工程包、16 个场景的轨迹与证据；`--check` 在解压目录重跑 9 项 Rust 测试、Clippy 与两次逐字节一致的场景。切块入库、向量检索、范围隔离、`RagTool` 与 `CitationRequired` 真实执行，embedding 是自写词袋向量，生成器是固定摘录夹具；真实模型、语义 embedding 与 MCP 接线另验。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson K01`。主线章号由清单的 `chapter` 字段连续定义（从 0 开始），R/G/K 是稳定实验标识，不能据此前缀推断章节分类；P 为可靠性 / 演进专题。阅读位置由清单顺序和 part 决定，主题网址和实验命令保持稳定。

联网搜索章（K02）基于 ADK-Rust 3.0 adk-harness（Beta）的受管 `web_search`，使用 `python3 scripts/verify-agent-web-search.py` 生成 10 个场景的摘要与轨迹、证据与独立工程包，并把结果表写回正文；`--check` 在解压目录重跑 6 项 Rust 测试、Clippy 与两次逐字节一致的场景。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson K02`。搜索后端是应用写的离线假后端，模型与审批人是规则替身，实验没有网络请求；`live` 子命令可接 SearXNG 或 DeepSeek 搜索，不在验证范围内。

G01–G03 图编排三章基于 ADK-Rust 3.0 的 adk-graph，用 `python3 scripts/verify-agent-orchestration.py [--lab G01|G02|G03]` 生成独立工程包、12 项 Rust 测试和 15 组场景（G02 为 6 个多进程流程）的输出与证据；`--check` 检查源码与章节包的独立编译、格式、Clippy 和两次运行逐字节一致。运行前先取 ADK-Rust 源码（`python3 scripts/fetch-adk-rust.py .cache/adk-rust`）。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson G01`（同时刷新三章与导读图）。固定业务规则，无模型；G02 用框架的 SQLite 检查点跨 CLI 进程恢复，图版本检查由宿主完成，限定单业务执行者；G03 用 `SubgraphNode` 隔离子图，子图内暂停恢复另验。

D01–D08 设计模式已迁移到 ADK-Rust 3.0，共用 `python3 scripts/verify-agent-patterns-adk.py --lesson Dxx`（不带 `--lesson` 时跑全部八章）：每章打包、在临时目录解压并在旁边放好 ADK-Rust 源码，运行格式、Clippy、Rust 测试，场景摘要与详细轨迹各连跑两次必须逐字节相同，把结果表写回正文 `<!-- dxx-results:start/end -->`；`--check` 复核全部产物。各章的额外检查登记在 `LESSONS` 的 `extra=`：D07 用独立进程逐条运行审批命令，D08 用本地 fixture 跑 `live` 并运行 `model_compare.py self-test`。配图用 `python3 scripts/generate-learn-agent-rust-figures.py --lesson Dxx`（`learn-agent-rust-pattern-adk-figures.py`，读结果证据生成）。模型都是规则替身；D08 的 `live` 与 `model_compare.py live` 由读者配置 OPENAI_BASE_URL、OPENAI_MODEL、OPENAI_API_KEY 后另行运行，默认验证不读模型凭据，不将 fixture 通过当真实模型质量结论。

## 4. 章节模板

### 已成文的章节

```md
---
title: "第 N 章：标题"
description: "一句话说明本章回答什么问题。"
pageClass: tinyllm-course        # Burn 用 burn-course，mini-redis 用 mini-redis-course
---

# 第 N 章：标题

[课程总览](./index.md) · [上一章](./prev.md) · [下一章](./next.md)

::: tip 本章学习目标
读完后能做到的 2～3 件具体的事。

**前置：** 需要先读哪几章，链接到具体章节。

**实践方式：** 配套 notebook 或学习包的下载链接，以及运行环境。
:::

开场：从上一章留下的问题或一个具体现象出发，说明本章要解决什么。

<TinyLLMMap active="本章文件名" />   <!-- 仅 TinyLLM：高亮本章负责的零件 -->

## 1. 用一个具体例子展开……
## 2. ……
## 动手实验

## 在真实模型里

（TinyLLM 专用，由 scripts/tinyllm-real-model-refs.py 生成：本章零件对应的 Hugging Face transformers 源码，固定版本、精确到行）

## 本章结论：TinyLLM 的选择 {#tinyllm-choice}

::: warning 常见误区
:::

## 检查理解

1. 问题

   <details><summary>参考答案</summary>

   答案

   </details>

## 参考资料

下一章预告与链接。
```

要点：

- **先例子，后结论。** “本章结论 / 主线选择”放在章末，等读者理解了概念再给结论，不在开头抛出尚未解释的术语。
- **每章只引入当前需要的概念。** 用到后面章节的内容时，给一句直觉解释并链接过去，不在本章展开。需要后续知识才能理解的方法，挪到那一章去讲。
- **检查理解要带答案**，用 `<details>` 折叠。`<summary>` 之后和 `</details>` 之前各留一个空行，答案里的公式、行内代码和 `<eos>` 这类尖括号文本才会按 Markdown 处理；写在同一行会被当成原始 HTML，尖括号还会让构建报错。

### 规划中的章节

```md
---
title: "第 N 章：标题"
description: "……"
pageClass: tinyllm-course
---

# 第 N 章：标题

[课程总览](./index.md) · [上一章](./prev.md) · [下一章](./next.md)

::: info 本章状态：规划中
正文与 notebook 尚未完成。计划覆盖……
:::

## 本章主线选择（待实验验证）
```

从其他章节移入、已经写好的小节，可以先放在规划章节里，并在提示框中说明。

## 5. 写作风格

- **叙事式推进。** 一章围绕一条主线（一个小例子、一次计算）往前走，而不是把多个方法平行罗列成手册。理想参照：TinyLLM 第 2 章、Burn 第 10 章。
- **先猜后验。** 给出形状或数值时，先让读者预测，再用代码或手算核对。
- **少用否定句堆叠。** 正文说清“它是什么、怎么用”；“不能 / 不等于 / 不是”这类边界说明，保留最关键的一两条，其余集中到章末的 `::: warning 常见误区`。
- **加粗只用于少量关键句。** 用 `**…**`；当加粗内容以标点结尾、后面紧跟文字时（如 `**结论。**后文`），Markdown 无法识别，改用 `<strong>…</strong>`。
- 中文与数字、英文之间留空格：`第 4 章`、`RMSNorm 的输出`。
- 引用论文或文档时直接链接到原始来源；论文在特定实验中的结论，写明适用范围。

## 6. 配图

每个关键概念至少配一张图。配图分两类：

| 类型 | 做法 | 例子 |
| --- | --- | --- |
| 示意图（数据流、计算图、张量形状） | 在生成脚本中手写 SVG，文字保留为可选中文本 | `compute-graph.svg`、`pre-post-norm.svg` |
| 数据图（曲线、柱状图） | matplotlib 生成 SVG，文字转为路径，避免字体缺失 | `norm-motivation.svg`、`first-run-loss.svg` |

- 图由脚本生成，不手工编辑 SVG：TinyLLM 用 `scripts/generate-tinyllm-figures.py`，mini-redis 用 `scripts/generate-mini-redis-figures.py`，Burn 用 `scripts/generate-burn-math-figures.py`。改图就改脚本，再重新运行。
- 数据图的数据来自真实运行。需要训练记录的图，把记录保存在 `scripts/data/`，脚本只负责读取和绘制。
- TinyLLM 补充机制图由主生成器调用 `scripts/tinyllm_mechanism_figures.py`，可用 `python scripts/generate-tinyllm-figures.py --only mechanisms` 单独刷新。梯度标记和 Agent token 计数读取已有章节 Notebook 的保存输出，其余结构图或解析曲线标明示意与公式口径。TinyLLM 正文配图使用指向原 SVG 的图片链接，支持点击放大。
- 智能体内容安全审核的补充机制图用 `python scripts/generate-qg-mechanism-figures.py` 刷新，`--check` 只读核对。数值读取 `docs/public/qwen3guard/outputs/` 的保存记录，机制图注明章节与固定来源；不为重绘加载模型或改写实验输出。正文配图保留原 SVG 链接，支持点击放大。
- Learn Agent by Rust 自制图由 `scripts/generate-learn-agent-rust-figures.py` 生成。经许可复用的参考站原图原样保留，由 `scripts/learn-agent-rust-upstream-assets.json` 登记来源、版本校验值与许可；运行 `python3 scripts/sync-learn-agent-rust-assets.py --fetch` 同步，`--check` 检查。不要手改原始 SVG；逐图来源与上游许可保留在资源目录，正文说明原图语境。
- 图片的替代文本写成一句完整描述，说明图中“看到了什么结论”，而不只是图名。
- 图下紧跟一段“怎么读这张图”，指出读者应该注意的地方。
- 配色：蓝 `#2563eb`、青 `#0f766e`、橙 `#b45309`、红 `#b91c1c`、灰 `#64748b`，浅灰底 `#f8fafc`。
- notebook 内的交互图表统一用 Plotly。

TinyLLM 与 mini-redis 各有一个全书架构图 Vue 组件：`TinyLLMMap.vue`、`MiniRedisMap.vue`（位于 `docs/.vitepress/theme/components/`）。在章节开头写 `<TinyLLMMap active="normalization" />` 或 `<MiniRedisMap active="tokio-server" />`，就会高亮本章负责的部件；架构或章节对应关系变化时只改组件文件。

能用图表达的结构（调用链、数据流、时间线、内存布局）不要再写成字符画；字节序列、程序输出、日志这类“原样文本”仍用代码块。

### 动画与交互

只有两类内容值得做成动画：**按时间展开的过程**（逐字生成、注意力的四个步骤、前向与反向传播、优化器轨迹、KV cache 的逐步增长）和**调一个参数看结果怎么变**（RoPE 的位置滑块）。讲结构的图（形状、架构）保持静态。

| 章 | 组件 | 数据 |
| --- | --- | --- |
| 快速体验 | `<QuickAttention />` | `tinyllm-quickstart-attention.json`（quickstart.py） |
| 第 1 章 | `<NextTokenPlayer stage="before" />`、`stage="after"` | `tinyllm-first-run-generation.json`（first-run.py） |
| 第 2 章 | `<BackpropFlow />` | `tinyllm-autograd-chain.json`（tensors-and-autograd.py） |
| 第 6 章 | `<AttentionStepper />` | `tinyllm-attention-steps.json`（self-attention.py） |
| 第 7 章 | `<RopeSlider />` | `tinyllm-rope-demo.json`（position-encoding.py） |
| 第 9 章 | `<ResidualStreamLens />` | `tinyllm-block-depth.json`（transformer-block.py） |
| 第 16 章 | `<OptimizerRace />` | `tinyllm-optimizer-paths.json`（tinyllm-figure-data.py） |
| 第 28 章 | `<KVCacheRace />` | `tinyllm-kv-cache-counts.json`（inference-efficiency.py） |

做法约定：

- 组件在 `docs/.vitepress/theme/components/`，在 `theme/index.ts` 注册；播放逻辑统一用 `usePlayer.ts`（帧号、播放 / 暂停、单步、从头、拖动），控制条统一用 `PlayerControls.vue`，外框用全局样式 `.anim-card`，说明文字用 `.anim-caption`。
- 数据从 `scripts/data/*.json` 导入，由章节脚本真实运行导出，并在 `scripts/build-tinyllm-code.py` 的 `ARTIFACTS` 里登记；组件不手写数值。脚本导出数据时不能改变其他输出：需要随机数就先保存状态、用完恢复，并核对导出的结果和正文打印的一致。
- 单步类动画默认停在最后一帧，读者先看到完整结果（等同于原来的静态图），点“播放”从头重演；不自动播放；动效遵守 `prefers-reduced-motion`；颜色用 VitePress 主题变量，深色模式下也要检查。
- 被动画替换的静态图继续由脚本生成，并在动画图注里给出“打开静态图”链接，供打印或不便播放时使用。
- 改完后构建站点，用浏览器截取初始帧和中间帧检查，并确认控制台没有报错。
- 新增的交互组件要把外框的类名加进阅读工具的跳过列表（`theme/reader/anchor.ts` 的 `SKIP`），否则读者在组件里划词高亮时插入的 `<mark>` 会和组件重新渲染冲突。

**阅读工具。** 所有文档页默认带书签、划词高亮与批注、章末“本章笔记”，汇总在 `/notes`（“我的笔记”）。代码在 `docs/.vitepress/theme/reader/`，由 `Layout.vue` 挂载；数据只存在读者浏览器的 localStorage（键 `lewis-reader-v1`），不上传。某页不需要时在 frontmatter 写 `readerTools: false`。高亮按“原文 + 前后各 32 个字”记录，改稿后原文还在就能找回；整段改写会让旧高亮在章末列表里显示为“页面上找不到这段文字”，不影响页面。新增一本书时，把它的路径和书名加进 `theme/reader/store.ts` 的 `BOOKS`，“我的笔记”才会按书分组。

## 7. 配套代码

**原则：代码只有一个来源，文章只引用、不手抄。** 正文里手抄的代码会缺 `import`、依赖前文变量，改了 notebook 也没人会发现两边对不上。

- TinyLLM：每章一个能独立运行的完整脚本，放在 `docs/public/tinyllm/code/<文件名>.py`，与正文同名，自带全部 `import`，`python <文件>` 从头跑到尾能复现正文中的所有输出。（已成文的 9 章都已按此迁移。）
- 正文中的代码块用 VitePress 片段导入。在脚本里圈出片段：

  ```python
  # region model
  class TinyLLM(nn.Module):
      ...
  # endregion model
  ```

  Markdown 里写一行 `<<< @/public/tinyllm/code/first-run.py#model`，构建时会把这段代码原样嵌入页面（标记行本身不会显示）。每章第一个代码块之前放一个 `::: info` 框，说明代码出处并给出完整脚本的下载和 GitHub 链接。
- 只为说明某个 API 参数、本身不打算运行的几行示意代码，可以留在 Markdown 里，旁边写明“示意”并链接完整脚本。
- notebook 由脚本生成，不要手改：脚本里 `# %%` 开始一个代码格，`# %% [markdown]` 开始一个说明格。运行 `python scripts/build-tinyllm-code.py <章节>` 会执行脚本、生成 `docs/public/tinyllm/notebooks/<文件名>.ipynb` 并保存输出；`--check` 只运行、不写文件。同时会生成站内只读预览页 `docs/tinyllm/notebooks/<文件名>.md`（网址 `/tinyllm/notebooks/<文件名>`），显示全部代码和保存的输出，并提供“在 Colab 中运行”“下载 .ipynb / .py”“在 GitHub 上查看”链接；正文提到 notebook 时链接到这个预览页，而不是 `.ipynb` 文件本身。只刷新预览页用 `--pages`。notebook 中回到正文的链接使用完整网址 `https://lewislau86.github.io/tinyllm/<文件名>`。
- Burn、mini-redis：学习包放在各自的 `docs/public/<课程>/` 下，并提供 zip 下载。mini-redis 的 zip 由 `scripts/package-mini-redis.py` 从源码快照生成，只含代码与实验，教程正文以网站为准。
- 正文中引用的输出（损失、生成样例、打印结果）必须来自实际运行，并写明运行环境。

《思考与行动之间》第 4.2、4.4 章的规模定律实验以 `docs/public/thinking-and-acting/code/scaling-law-lab.py` 为唯一源码（需要 `torch`、`tokenizers`，5 个种子约 20 分钟，结果缓存在 `.cache/` 可续跑）；在仓库根目录运行 `TINYLLM_DATA=docs/public/tinyllm/data/tang-poems.jsonl python docs/public/thinking-and-acting/code/scaling-law-lab.py --export scripts/data/thinking-acting/scaling-law-lab.json` 更新汇总（不设 `TINYLLM_DATA` 会从网站重新下载语料），再用 `--only kaplan` / `--only chinchilla` 重绘配图。正文里的输出块来自这次运行，改了脚本要重跑并核对。

《思考与行动之间》专题一的实验：1.0 的 `attention-parallel.py` 只需 `torch`，用 gloo 后端在本机起 4 个进程模拟 4 张卡（几秒钟，`--export` 更新 `attention-parallel.json`）；1.2、1.3 各有一个只需 `torch` 的独立脚本（`flashattention.py`、`flashattention-2-4.py`，几秒钟，`--export` 更新 `scripts/data/thinking-acting/` 下同名 JSON）；1.10 的 `kv-compression.py` 在 Qwen2.5-0.5B 上实验（可用 `QWEN_DIR` 指向本地模型目录，结果缓存可续跑）；1.11 的 `kv-serving.py` 只用标准库；1.12 的 `heads.py` 与 1.6 的真实模型实验 `attention-sink.py` 一样需要 `torch safetensors tokenizers huggingface_hub`，下载 EleutherAI/pythia-160m，自写 GPT-NeoX 前向以便改注意力掩码。1.4–1.9、1.6 的数值稳定一节与 1.13 共用 `docs/public/thinking-and-acting/code/attention-lab.py`（按字建模的唐诗小模型，`--part kv|rope|sink|numerics|linear|sparse|hybrid|frontier`，全部约 3 小时；结果与训练到一半的状态缓存在 `.cache/attention-lab/`，可用 `--max-seconds` 分段续跑）；在仓库根目录用 `TINYLLM_DATA=docs/public/tinyllm/data/tang-poems.jsonl python docs/public/thinking-and-acting/code/attention-lab.py --part <章> --export scripts/data/thinking-acting/attention-lab.json` 按章合并更新汇总，再用对应的 `--only` 重绘配图。正文输出块来自这些运行，改了脚本要重跑并核对。

《思考与行动之间》专题二（模型架构）的实验共用 `docs/public/thinking-and-acting/code/arch-lab.py`（只需 `torch`，`--part io` 另需 `tokenizers`；`--part history|block|residual|moe|io`，与 attention-lab.py 同一份数据和训练配方，全部约 3 小时，结果缓存在 `.cache/arch-lab/`，可用 `--max-seconds` 分段续跑、`--threads` 调线程数）；在仓库根目录用 `TINYLLM_DATA=docs/public/tinyllm/data/tang-poems.jsonl python docs/public/thinking-and-acting/code/arch-lab.py --part <章> --export scripts/data/thinking-acting/arch-lab.json` 更新汇总，再用 `--only arch` 重绘配图。

《思考与行动之间》专题三（激活函数）的实验在 `docs/public/thinking-and-acting/code/activation-lab.py`：`--part compare`（12 种前馈层激活、每种 3 个种子，只需 `torch`，约 1 小时；`--only` 可以把激活分给几个进程并行）、`--part align`（4 倍步数的长训练，约 15 分钟）、`--part qwen`（Qwen2.5-0.5B 上的离群值、截断、FP8 与激活稀疏，依赖与 kv-compression.py 相同，可用 `QWEN_DIR` 指向本地模型目录）；结果缓存在 `.cache/activation-lab/`，可用 `--max-seconds` 分段续跑。用 `--export scripts/data/thinking-acting/activation-lab.json` 更新汇总，再用 `--only act` 重绘配图。正文输出块来自这些运行，改了脚本要重跑并核对。

《思考与行动之间》专题五前半部分（5.0–5.6，推理模型；5.7 没有实验）的实验在 `docs/public/thinking-and-acting/code/reasoning-lab.py`，自己写 Qwen3-0.6B 的前向、分段 KV 缓存（可引用别的序列的前缀而不复制）和带抢占的连续批处理，不依赖 transformers 或 vLLM：`--part think`（GSM8K 前 60 题的思考轨迹，记录解码时的 logprob，约 1 小时）、`--part budget`（整段预填充复算 logprob，再从缓存前缀分叉做预算强制和“Wait”，约 40 分钟）、`--part sc`（非思考模式每题 8 个样本）、`--part hint`（错误的权威提示，前 20 题）、`--part cache`（用 Qwen3 的对话模板量多轮复用，只用分词器）、`--part kv`（每个 token 的 KV 字节数，标准库）、`--part toy`（“三个数凑目标”的玩具强化学习：GRPO、Dr. GRPO、Clip-Higher、随机奖励、蒸馏，各 3 个种子，只需 `torch`，约 40 分钟）。依赖 `torch safetensors tokenizers huggingface_hub`，`--part cache` 另需 `jinja2`；可用 `QWEN3_DIR` 指向放着 `model.safetensors`、`tokenizer.json`、`tokenizer_config.json` 的目录，`GSM8K` 指向测试集 jsonl。结果与未做完序列的 KV 缓存存在 `.cache/reasoning-lab/`，可用 `--max-seconds` 分段续跑；用 `--n 60 --export scripts/data/thinking-acting/reasoning-lab.json` 按 part 合并汇总，再用 `--only reason` 重绘配图。bf16 的结果和 CPU 型号、批组成有关，单条轨迹不能逐位复现，汇总数字的量级一致。专题五后半部分（5.8–5.12，推理系统）没有实验：5.8 是导读，逐项链接到 TinyLLM 第六部分、《从 Strata 学推理系统》、《GGUF 量化内幕》和专题一的已有章节，新章节只研读站内此前没有覆盖的论文。

《思考与行动之间》专题八（自我改进：模型与 Agent）的两个小实验在 `docs/public/thinking-and-acting/code/rsi-lab.py`，只用 Python 标准库：`--part selftrain`（8.3，“三个数凑目标”上的自我训练，54 个候选上的对数线性策略，真裁判、随机噪声、宽松裁判、自洽四种裁判各 3 个种子、24 轮，约 30 秒）、`--part takeoff`（8.10，软件智能爆炸的玩具模型，几秒钟）。在仓库根目录用 `python docs/public/thinking-and-acting/code/rsi-lab.py --part <part> --export scripts/data/thinking-acting/rsi-lab.json` 按 part 合并更新汇总；结果逐位可复现，正文输出块来自这次运行，改了脚本要重跑并核对。专题八其余各章没有实验。

《思考与行动之间》的 Hy-Memory 接入实验以 `docs/public/thinking-and-acting/code/hy-memory-agent.py` 为唯一源码，运行 `python scripts/build-hy-memory-agent.py` 执行离线 SDK 流程并生成 notebook、预览页、逐题 JSON 和正文结果表；`--check` 重跑并核对源码与关键成绩，忽略随机 SDK ID 和时间样本差异。构建环境需要 `hy-memory==2.0.17 nbformat nbclient ipykernel`。运行 `python scripts/generate-thinking-acting-figures.py --only hy-memory` 刷新配图；作者基准数据和本地 fixture 结果分开读取、标注，默认不调用真实模型。

### Learn Agent by Rust 全书实验代码库

实验唯一源码仍是 `docs/public/learn-agent-rust/code/`。`scripts/learn-agent-rust-experiments.json` 登记每个已成文章节的验证器、章节包、依赖条件和统一运行步骤，必须与课程清单逐项对应。

`experiments/learn-agent-rust/` 是生成的独立代码库；`docs/public/learn-agent-rust/learn-agent-rust-experiments.zip` 是读者下载包。两者都由 `scripts/package-agent-experiments.py` 生成，不手改其中的源码、README、清单和校验值。文章片段继续引用网站的唯一源码。统一包从各章已验证包提取内容，并逐文件核对唯一源码，补齐章节输出和证据。

维护时先更新相关章节实验及其产物，再执行：

```sh
python3 scripts/verify-agent-experiments.py             # 顺序运行全书原验证器，记录真实结果
python3 scripts/package-agent-experiments.py            # 生成独立目录、zip 和下载索引
python3 scripts/package-agent-experiments.py --check    # 核对缺章、来源摘要和生成文件
python3 scripts/check-agent-experiment-download.py      # 解压最终 zip，重跑读者的 test --all
npm run docs:build
```

原验证器负责各章正常与故障场景、正文输出及章节包；独立包 `run.py test --all` 负责格式、Rust 测试、Clippy 和清单登记的演示，均由各章 Rust 程序自己驱动。两者范围分别报告。P01/P04 需要 PostgreSQL 服务端工具，显式跳过时记录 skipped，不能称为全章通过；P03 默认只用本地 fixture，真实 provider 调用另外验收。

### 对照实验的写法

- **控制变量。** 被比较的模型按同一组预先生成的 batch 训练：用单独的 `torch.Generator` 生成 batch 计划，第几步就用第几个 batch；随机种子只决定初始参数，避免不同结构初始化时消耗的随机数改变 batch 顺序。
- **多种子。** 用来下结论的对比至少跑 3 个种子，报告平均和范围；受运行时间限制只能跑一个种子时，正文写明“单个种子”，不解读很小的差别。
- **标清指标口径。** 训练集损失、验证集损失（训练时没用过的数据）、合成任务测试集（新生成的数据）分开写；在训练语料上的评估只能说明“背没背下来”或某个因素（如长度）的影响，不当作泛化结果。
- **写明实验边界。** 例如“用 PyTorch 默认初始化，不是最终配方”“最多测到 8 层、100 步”。结论只说到实验条件支持的程度；同时改了两样东西时，要么补单独改一样的对照组，要么写明只验证了组合。
- **核对。** 正文 ```text 块里引用的输出由 `scripts/check-tinyllm-outputs.py` 与 notebook 逐行核对；不是程序输出的示意块，在前一行写 `<!-- output-check: skip -->`。

## 8. 调整顺序与旧地址跳转

文件名不含编号，所以调整顺序通常只需要：

1. 修改侧栏 JSON 中的顺序与“第 N 章”文字；
2. 修改各章标题、frontmatter 的 `title` 和顶部导航中的上一章 / 下一章；
3. 全文搜索“第 N 章”的文字引用并更新。

如果确实要改文件名，在原位置保留一个跳转页，避免外部链接失效：

```md
---
title: 页面已移动
search: false
sidebar: false
outline: false
head:
  - - meta
    - http-equiv: refresh
      content: "0; url=/tinyllm/new-name.html"
---

# 页面已移动

请继续阅读[第 N 章：标题](./new-name.md)。
```

TinyLLM 的 `chapterN_*.md`、mini-redis 的 `NN-*.md`、Burn 的旧编号页都是这样的跳转页。

## 9. 发布前检查

`npm run docs:build` 会先检查正文里 `<<< @/…` 引用的文件，以及正文中根路径 Markdown 图片是否存在且已纳入 Git。仅执行 `git add -N` 的占位路径不能通过检查，必须实际暂存文件内容。章节引用的代码、运行输出和配图要随正文一起提交，避免本地构建成功而 CI 缺文件。也可单独运行 `npm run docs:check-snippets`；该检查需在 Git 工作区内执行。

```sh
python scripts/generate-tinyllm-figures.py   # 改了配图时
npm run docs:build                           # 构建会报告死链
npm run docs:preview
```

在预览中至少检查：新章节的侧栏位置、顶部导航、配图在浅色和深色模式下都清晰、notebook 能下载。
