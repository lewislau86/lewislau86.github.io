---
title: "实验环境：运行前五章的 PyTorch 实验"
description: "安装最小依赖，下载独立脚本或已执行 notebook，说明实际验证范围和结果复核方式。"
pageClass: representation-learning-course
prev:
  text: 参考资料与来源
  link: /representation-learning/references
next:
  text: 第 1 章 · 从原始数据到可用表征
  link: /representation-learning/what-is-a-representation
---

# 实验环境：运行前五章的 PyTorch 实验

[全书目录](./index.md#book-contents) · [实验约定](./experiment-protocol.md) · [开始第 1 章](./what-is-a-representation.md)

前五章都使用脚本内生成的合成数据，CPU 即可，不下载模型或数据。正文从完整脚本引用代码，notebook 从同一脚本生成并保存执行输出。

## 1. 选择一种运行方式

| 方式 | 入口 | 适合做什么 |
| --- | --- | --- |
| 下载整包 | [第 1～5 章实验包](/representation-learning/representation-learning-code.zip) | 独立运行所有脚本，查看依赖、原始记录和输出 |
| 逐章 notebook | 下表中的预览页 | 先读代码和输出，再下载或打开 Colab |
| 网站仓库 | `docs/public/representation-learning/code/` | 修改唯一脚本，再生成 notebook、输出和图 |

| 章节 | 已执行 notebook |
| --- | --- |
| 1 · 原始输入到表征 | [what-is-a-representation.ipynb](./notebooks/what-is-a-representation.md) |
| 2 · 距离与相似度 | [geometry-and-similarity.ipynb](./notebooks/geometry-and-similarity.md) |
| 3 · PCA | [low-dimensional-structure.ipynb](./notebooks/low-dimensional-structure.md) |
| 4 · 评估协议 | [evaluating-representations.ipynb](./notebooks/evaluating-representations.md) |
| 5 · 自编码器 | [autoencoders.ipynb](./notebooks/autoencoders.md) |

Colab 入口指向网站仓库的 `master` 分支；新文件推送前该入口还不能获取本轮文件。下载整包和本地脚本不依赖 Colab。Colab 打开后需先按下节安装依赖，本轮没有验证远程 Colab 环境。

## 2. 安装并运行

本次验证使用 Python 3.13.5、PyTorch 2.11.0、Plotly 5.24.1，macOS arm64、CPU 单线程。版本来自实际环境，不代表“最新版本”。精确环境记录可查看[环境 JSON](/representation-learning/outputs/environment.json)。

解压实验包，进入 `representation-learning/`。下面是运行命令，完整程序以下载的脚本为准：

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python code/what-is-a-representation.py
python code/geometry-and-similarity.py
python code/low-dimensional-structure.py
python code/evaluating-representations.py
python code/autoencoders.py
```

Windows 激活命令使用 `.venv\Scripts\activate`。Windows、Linux 和 GPU 本轮未验收；不同硬件、BLAS 或版本可能出现浮点差异。脚本固定随机源并启用确定性算法，但不承诺跨环境逐字节一致。

本地打开 notebook 可自行安装 Jupyter，再选择装有上述依赖的 Python 内核。交互图只在 notebook 中显示；命令行输出简洁的指标，不自动弹出浏览器。

## 3. 查看原始数值与检查项

每个脚本可用环境变量 `REPRESENTATION_OUTPUT_DIR` 指定 JSON 输出目录。整包 `data/` 已带本次执行记录，`outputs/` 包含标准输出，便于查看每个种子的结果和训练曲线。

| 章节 | 自动检查的关键性质 |
| --- | --- |
| 1 | 固定批次计划形状，输出指标有限 |
| 2 | 单位球面恒等式、正缩放不变性、拒绝零向量、训练统计量 |
| 3 | 全维投影可恢复输入，保留更多主成分不增加同一测试集的重构误差 |
| 4 | 跨边界标签被移除，安全训练标签均早于分界 |
| 5 | 重构误差有限，探针拟合前后编码器权重完全一致 |

这些检查验证实现与设定，不把“测试通过”当作真实业务有效性。模型优劣仍由正文的任务、预算和留出数据支持。

## 4. 网站维护者怎样刷新

在网站仓库根目录使用已经安装依赖的 Python：

```sh
python -m pip install -r docs/public/representation-learning/requirements-authoring.txt
python scripts/build-representation-learning-code.py
python scripts/generate-representation-learning-experiment-figures.py
python scripts/build-representation-learning-code.py --check
python scripts/generate-representation-learning-experiment-figures.py --check
python scripts/sync-representation-learning-course.py --check
npm run docs:build
```

正常构建分别执行独立脚本和 notebook，比较两者 stdout 与 JSON，再保存结果。`--check` 在独立目录重跑脚本，核对数据、输出、notebook 源码摘要和已保存 stdout、预览页与整包；它不重新执行 notebook，也不验证 Plotly 的交互行为。更新代码后使用正常构建重新执行 notebook。

图由生成脚本读取真实 JSON 渲染，不手改 SVG。`--pages` 仅根据已有 notebook 刷新只读预览页，不执行模型。精确输出检查针对本次验证环境；更换环境时应审查差异和更新记录，而不是盲目覆盖结果。

本轮只验收前五章合成实验。第 31 章仍为论文导读，其他章的脚本与 notebook 尚未实现。

开始阅读：[第 1 章：从原始数据到可用表征 →](./what-is-a-representation.md)。
