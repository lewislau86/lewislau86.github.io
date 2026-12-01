# AGENTS.md

本仓库是 VitePress 文档站（https://lewislau86.github.io/），包含 TinyLLM、mini-redis、Burn 三个系列教程。
任何人或 AI 助手修改本仓库前，先读这份文件，再读完整规范 `docs/guide/course-conventions.md`。
Learn Agent by Rust 已基于 ADK-Rust 3.0（发布候选版，固定提交）；改动该课程前先读计划与进度记录 [agent.md](./agent.md)。

## 必须遵守的约束

1. **网站是唯一来源。** 教程正文直接改 `docs/<课程>/`，不要从其他仓库导入或覆盖。
2. **文件名用主题名，不用编号。** 章节顺序由 `docs/.vitepress/<课程>-sidebar.json` 决定；改名时在原位置留跳转页。
3. **章节结构统一。** frontmatter、顶部导航、`::: tip 本章学习目标`、课程地图组件、正文、`::: warning 常见误区`、本章结论、检查理解（折叠答案）、参考资料、下一章链接。模板见规范第 4 节。
4. **配图由脚本生成，不手改 SVG。** TinyLLM：`scripts/generate-tinyllm-figures.py`（实验数据先跑 `scripts/tinyllm-figure-data.py`）；mini-redis：`scripts/generate-mini-redis-figures.py`；Burn：`scripts/generate-burn-math-figures.py`。图中数字必须来自真实运行或官方资料。
5. **教程代码必须能独立运行，文章只引用、不手抄。**（TinyLLM 已成文的 9 章都已按此迁移；新章节从一开始就照此编写）
   - 每章一个完整脚本：`docs/public/tinyllm/code/<章节文件名>.py`，自带全部 `import`，`python <文件>` 从头跑到尾能复现正文里的所有输出。
   - 正文中的代码块用 VitePress 片段导入：在脚本里用 `# region 名字` / `# endregion 名字` 圈出片段，Markdown 里写 `<<< @/public/tinyllm/code/<文件>.py#名字`。不要在 Markdown 里另抄一份可运行代码。
   - 只为说明某个 API 参数、本身不打算运行的几行示意代码，可以留在 Markdown 里，但要在旁边写明“示意”并链接完整脚本。
   - notebook 由脚本生成：`python scripts/build-tinyllm-code.py [章节]` 会运行脚本、生成 `docs/public/tinyllm/notebooks/<章节>.ipynb` 并保存输出，同时生成站内只读预览页 `docs/tinyllm/notebooks/<章节>.md`（网址 `/tinyllm/notebooks/<章节>`，带 Colab、下载、GitHub 链接）。不要手改 notebook 和预览页；只想刷新预览页用 `--pages`。
   - `build-tinyllm-code.py` 生成 notebook 后会自动运行 `scripts/package-tinyllm-code.py`，更新整包下载 `docs/public/tinyllm/tinyllm-code.zip`（供 [实验环境](docs/tinyllm/setup.md) 页面下载）；新增依赖时同步改 `docs/public/tinyllm/requirements.txt` 和实验环境页面。
   - 需要训练语料的章节一律用统一唐诗语料 `docs/public/tinyllm/data/tang-poems.jsonl`（由 `scripts/prepare-tinyllm-corpus.py` 生成，说明见同目录 README）：把 `scripts/snippets/corpus-loader.py` 里的 `# region corpus` 整段原样复制进脚本，用 `load_poems(n)` 取前 n 首、按 `split` 字段分训练/验证。检查脚本会核对这一段和校验值。
   - 每章“在真实模型里”一节（`<!-- real-model:start -->` 到 `<!-- real-model:end -->`）由 `scripts/tinyllm-real-model-refs.py` 生成，指向 transformers 固定版本的源码行；新章节成文时在脚本的 SPEC 里加一项，再依次运行 `--fetch /tmp/tf`（只下载 SPEC 用到的源码文件）、`--check /tmp/tf`、`/tmp/tf`，不要手改这一段。
   - 正文里提到 notebook 时链接到预览页 `[x.ipynb](/tinyllm/notebooks/x)`，不要直接链接 `.ipynb` 文件（那样浏览器只会下载）。
   - Plotly 图表在预览页里会自动导出为静态 SVG（需要 `plotly`、`kaleido>=1` 和本机 Chrome/Chromium）。
   - 改了任何 `code/*.py` 后重新生成对应 notebook，再运行 `python scripts/check-tinyllm-outputs.py`：它检查 notebook 是否和脚本一致、正文 ```text 块里的每一行是否出现在 notebook 输出里（不是程序输出的示意块，在前一行写 `<!-- output-check: skip -->`）。CI（`.github/workflows/check-code.yml`）还会用 `--check` 从头运行所有脚本。
6. **折叠答案写成多行。** `<details><summary>参考答案</summary>` 后、`</details>` 前各空一行，否则公式和行内代码不渲染，`<eos>` 这类尖括号还会让构建失败。
7. **加粗以中文标点结尾、后面紧跟文字时用 `<strong>`**，`**…。**后文` 不会被识别。
8. **提交前构建。** `npm run docs:build` 必须通过且没有死链。
9. **对照实验要控制变量、标清口径。** 被比较的模型按同一组预先生成的 batch 训练（用单独的 `torch.Generator`），随机种子只决定初始参数；结论性的对比至少 3 个种子，报告平均和范围，单种子结果要写明。指标标清楚是训练集、验证集（训练时没用过的数据）还是合成任务测试集；训练语料上的评估不能当泛化结果。写明实验边界（例如“用 PyTorch 默认初始化，不是最终配方”），结论只说到实验条件支持的程度。
10. **动画只放在讲“过程”或“调参数看变化”的地方，做成 Vue 组件。** 组件放在 `docs/.vitepress/theme/components/`，在 `theme/index.ts` 注册；播放逻辑用 `usePlayer.ts`，控制条用 `PlayerControls.vue`，外框用全局样式 `.anim-card`。
   - 数据只从 `scripts/data/*.json` 导入，由对应章节脚本真实运行得到（在 `scripts/build-tinyllm-code.py` 的 `ARTIFACTS` 里登记）；组件里不手写数值。导出数据不能改变脚本其他输出（需要随机数时先保存、用完恢复）。
   - 单步类动画默认停在最后一帧（`start: 'last'`），不运行脚本也能看到完整结果；点“播放”从头重演。不自动播放，遵守 `prefers-reduced-motion`。
   - 有对应静态图时在图注里给出“打开静态图”链接；SVG 里的 `<a>` 要用 `svgLinks.ts` 补 `pathname`，否则 VitePress 预取会报错。

## 常用命令

```sh
npm ci && npm run docs:dev                     # 本地预览
npm run docs:build                             # 构建（检查死链）
python scripts/build-tinyllm-code.py --check   # 运行所有 TinyLLM 章节脚本
python scripts/build-tinyllm-code.py           # 运行脚本并重新生成 notebook
python scripts/check-tinyllm-outputs.py        # notebook 是否过期、正文引用的输出是否一致
python scripts/tinyllm-figure-data.py          # 重跑配图用的实验数据（需要 torch）
python scripts/generate-tinyllm-figures.py     # 重新生成 TinyLLM 配图
python scripts/generate-mini-redis-figures.py  # 重新生成 mini-redis 配图
python scripts/package-mini-redis.py           # 重新打包 mini-redis 学习包
```
