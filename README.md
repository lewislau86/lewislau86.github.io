# Lewis 的知识库

使用 VitePress 构建的中文文档库，替代原有 Jane 博客。

网站：https://lewislau86.github.io/

## 本地开发

使用 `.nvmrc` 固定的 Node.js 24.24.0，与部署 CI 保持一致。
安装了 nvm 时，先运行 `nvm use`；其他安装方式用 `node --version` 核对版本。

```sh
npm ci
npm run docs:dev
```

## 构建检查

```sh
npm run docs:build
npm run docs:preview
```

## 维护内容

- 文档：`docs/**/*.md`
- 导航、侧栏和搜索：`docs/.vitepress/config.mts`
- 主题样式：`docs/.vitepress/theme/style.css`
- 静态资源：`docs/public/`

新增文档后，在配置中加入侧栏链接。详细说明见 `docs/guide/writing.md`。

## 部署

GitHub Pages 的部署来源设置为 **GitHub Actions**。推送到 `master` 后，
`.github/workflows/deploy.yml` 自动安装依赖、构建并部署 `docs/.vitepress/dist`。

原 Jane 示例站点保留在 Git 历史中（迁移前提交：`4d739be`）。

## 依赖说明

VitePress 固定使用 1.6.4；通过 npm overrides 固定 Vite 8.4.6 与
`@vitejs/plugin-vue` 6.1.2，使用 Rolldown 降低全站打包的内存占用。
显式安装 esbuild 0.28.2，供 VitePress 的内联脚本转换使用。
浏览器编译目标保留升级前 Vite 6 的设置。`docs/.vitepress/lean-chunks.ts` 适配
VitePress 1.6.4 的 lean 脚本输出，构建后自动检查页面引用的脚本与样式是否存在。
升级 VitePress 后应重新评估覆盖配置、兼容层与缓存释放插件。
VitePress v1 开发模式仍会给出 Rolldown 兼容性提示；本站验证范围和限制见
[构建内存排查记录](reviews/build-memory/README.md)。

## 编写 Burn 教程

《深入理解 Burn 深度学习框架》位于 `docs/burn/`，由本站直接维护，通过 `/burn/` 访问。全书分七部分、18 章，从环境与数学、张量与 Rust、GPU/CUDA，逐步进入 Burn 模型、后端、训练、执行性能、部署扩展和源码实验。
`docs/.vitepress/burn-sidebar.json` 管理统一目录。正文路由使用主题名称，章节顺序由目录组织；旧地址直接跳转到对应正文。文章统一使用章节标题、学习目标、实践方式、描述性小标题与章间导航。
learn-cuda 固定版本的 15 个主题已分别在第 5、12、13、15 章讲解；GPU 实践主线使用 NVIDIA/cuda-rust，第 6 章展开 SIMT、Tile、三个小型 Rust GPU 程序与 CubeCL 的关系，第 17～18 章记录调用链与验收步骤。源码基线集中在 `references.md`，讲解覆盖不等于设备验证。

`docs/public/burn/learn-cuda-reference.rs` 提供 Rust 标准库数学参考，八组检查已通过。`docs/public/burn/nvidia-gpu-labs/` 提供固定 NVIDIA 提交与 Cargo.lock 的 Tile 加法、Softmax、小矩阵乘法；本机未编译或运行 CUDA。`learn-cuda-coverage.json` 记录源码、正文与验证状态，15 个主题的完整 Rust GPU 移植和硬件性能复现仍未完成。
`docs/public/burn/first-inference/` 提供固定 Burn 0.22.1 的 CPU 学习包。第 16 章用 `comparison.rs` 与 `pytorch_compare.py` 对照两套框架；第 11、14 章用 `regression_train.rs` / `regression_verify.rs` 验证训练、保存与新进程加载。Python 环境与 Cargo 依赖分别管理。

数学预备篇通过 `/burn/math-foundations` 访问，公式使用 VitePress 的 MathJax；图解保存在 `docs/public/burn/`。六张数学图可用 `python scripts/generate-burn-math-figures.py` 重新生成（需要 matplotlib、NumPy 和中文字体；Windows 自动选择微软雅黑，其他平台可安装 Noto Sans CJK SC）。

修改正文后运行 `npm run docs:build`；若修改学习包，重新验证程序并更新 `docs/public/burn/first-inference.zip`。
运行包内代码时应在解压目录构建，或为 Cargo 指定站点目录之外的 `CARGO_TARGET_DIR`，避免把编译产物作为静态资源发布。

## 编写 TinyLLM 教程

TinyLLM 位于 `docs/tinyllm/`，由本站直接维护（不再从 tinyllm 仓库导入），通过 `/tinyllm/` 访问。
课程分十部分、45 章：先用第 1 章跑通一个字符级小模型，再依次讲背景知识（张量与自动求导、架构演进）、沿数据流搭模型（分词 → 词嵌入 → 注意力 → 位置 → 前馈层 → Block）、让深层网络训得动（残差与初始化、归一化、完整模型）、预训练（数据与训练，含缩放定律与 MoE）、推理、中训练（退火、长上下文、继续预训练）、后训练（指令微调、LoRA、蒸馏、RLHF、DPO、GRPO）、应用，最后是推理专题（KV 缓存压缩）。
文件名使用主题名（如 `normalization.md`），章节顺序由 `docs/.vitepress/tinyllm-sidebar.json` 决定；
旧的 `chapterN_*.md` 地址保留为跳转页。

- 每章代码：`docs/public/tinyllm/code/<文件名>.py` 是唯一来源，正文用 `<<< @/public/tinyllm/code/<文件>.py#区域名` 引用其中片段；
  notebook `docs/public/tinyllm/notebooks/<文件名>.ipynb` 由 `python scripts/build-tinyllm-code.py` 从脚本生成（`--check` 只运行检查）。
  每个 notebook 还有站内只读预览页 `/tinyllm/notebooks/<文件名>`（由同一脚本生成，`--pages` 只刷新预览页）。
  已成文的 9 章都已迁移；预览页里的 Plotly 图表由 kaleido 导出为静态 SVG。协作约束见根目录 `AGENTS.md`。
- 配图：`python scripts/generate-tinyllm-figures.py` 重新生成 `docs/public/tinyllm/figures/` 下的 SVG
  （需要 matplotlib、NumPy 和中文字体）。第 1 章损失曲线读取 `scripts/data/tinyllm-first-run-log.json`，
  该文件由 `build-tinyllm-code.py` 运行 `first-run.py` 时自动更新。
- 全书架构图：`docs/.vitepress/theme/components/TinyLLMMap.vue`，章节中写 `<TinyLLMMap active="文件名" />`。
  章节成文后，同步更新组件中的 `done` 列表、侧栏和总览页。

三个课程共用的写作与目录规范见 `docs/guide/course-conventions.md`。

## 编写 mini-redis 教程

mini-redis 位于 `docs/mini-redis/`，由本站直接维护（不再从本地 mini-redis/docs 导入），通过 `/mini-redis/` 访问。
包含 14 章正文（第 0 章整体架构 + 第 1～13 章）、28 篇逐文件源码分析（`docs/mini-redis/source/`）、Rust 源码阅读说明、配套实验和验证记录。
章节文件名使用主题名（如 `tokio-server.md`），顺序由 `docs/.vitepress/mini-redis-sidebar.json` 决定；旧的 `NN-*.md` 地址保留为跳转页。
逐文件分析的侧栏是 `docs/.vitepress/mini-redis-source-sidebar.json`。

配图：`python scripts/generate-mini-redis-figures.py` 重新生成 `docs/public/mini-redis/figures/` 下的 SVG（只用 Python 标准库）。
全书架构图组件：`docs/.vitepress/theme/components/MiniRedisMap.vue`，章节中写 `<MiniRedisMap active="文件名" />`。

源码快照位于 `docs/public/mini-redis/source/`（发布快照 `e82795b`，含中文注释、TTL 测试修复与 `docs/labs` 实验）。
修改快照或实验后运行 `python scripts/package-mini-redis.py` 重新生成 `mini-redis-study.zip`。
保留原验证记录的时间和限制，发布检查不等于重新执行 Rust 实验。
