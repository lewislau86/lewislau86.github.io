---
title: "实验环境：运行全书 31 章的 PyTorch 实验"
description: "安装最小依赖，下载独立脚本或已执行 notebook，说明实际验证范围和结果复核方式。"
pageClass: representation-learning-course
prev:
  text: 参考资料与来源
  link: /representation-learning/references
next:
  text: 第 1 章 · 从原始数据到可用表征
  link: /representation-learning/what-is-a-representation
---

# 实验环境：运行全书 31 章的 PyTorch 实验

[全书目录](./index.md#book-contents) · [实验约定](./experiment-protocol.md) · [开始第 1 章](./what-is-a-representation.md)

第 1～12 章使用脚本内生成的合成数据，不下载模型或数据。第 13～17 章使用固定英文预训练 BERT 和脚本内人工文本，首次需要下载权重；第 18～21 章为本地合成三档盘口；第 22～27 章使用公开小数据和合成数据，另安装轻量数据依赖。第 28～31 章为本地工程实验与前沿机制诊断，使用基础依赖。所有实验均使用 CPU。正文从完整脚本引用代码，notebook 从同一脚本生成并保存执行输出。

## 1. 选择一种运行方式

| 方式 | 入口 | 适合做什么 |
| --- | --- | --- |
| 下载整包 | [全书 31 章实验包](/representation-learning/representation-learning-code.zip) | 独立运行所有脚本，查看依赖、原始记录和输出 |
| 逐章 notebook | 下表中的预览页 | 先读代码和输出，再下载或打开 Colab |
| 网站仓库 | `docs/public/representation-learning/code/` | 修改唯一脚本，再生成 notebook、输出和图 |

| 章节 | 已执行 notebook | 直接下载 |
| --- | --- | --- |
| 1 · 原始输入到表征 | [what-is-a-representation.ipynb](./notebooks/what-is-a-representation.md) | <a href="/representation-learning/notebooks/what-is-a-representation.ipynb" download>下载 .ipynb</a> |
| 2 · 距离与相似度 | [geometry-and-similarity.ipynb](./notebooks/geometry-and-similarity.md) | <a href="/representation-learning/notebooks/geometry-and-similarity.ipynb" download>下载 .ipynb</a> |
| 3 · PCA | [low-dimensional-structure.ipynb](./notebooks/low-dimensional-structure.md) | <a href="/representation-learning/notebooks/low-dimensional-structure.ipynb" download>下载 .ipynb</a> |
| 4 · 评估协议 | [evaluating-representations.ipynb](./notebooks/evaluating-representations.md) | <a href="/representation-learning/notebooks/evaluating-representations.ipynb" download>下载 .ipynb</a> |
| 5 · 自编码器 | [autoencoders.ipynb](./notebooks/autoencoders.md) | <a href="/representation-learning/notebooks/autoencoders.ipynb" download>下载 .ipynb</a> |
| 6 · 去噪 | [denoising-representations.ipynb](./notebooks/denoising-representations.md) | <a href="/representation-learning/notebooks/denoising-representations.ipynb" download>下载 .ipynb</a> |
| 7 · 掩码建模 | [masked-modeling.ipynb](./notebooks/masked-modeling.md) | <a href="/representation-learning/notebooks/masked-modeling.ipynb" download>下载 .ipynb</a> |
| 8 · 预测式学习 | [predictive-learning.ipynb](./notebooks/predictive-learning.md) | <a href="/representation-learning/notebooks/predictive-learning.ipynb" download>下载 .ipynb</a> |
| 9 · 对比学习 | [contrastive-learning.ipynb](./notebooks/contrastive-learning.md) | <a href="/representation-learning/notebooks/contrastive-learning.ipynb" download>下载 .ipynb</a> |
| 10 · 非对比与坍塌 | [noncontrastive-learning.ipynb](./notebooks/noncontrastive-learning.md) | <a href="/representation-learning/notebooks/noncontrastive-learning.ipynb" download>下载 .ipynb</a> |
| 11 · 压缩与编码率 | [compression-and-coding.ipynb](./notebooks/compression-and-coding.md) | <a href="/representation-learning/notebooks/compression-and-coding.ipynb" download>下载 .ipynb</a> |
| 12 · 展开与白盒模型 | [unrolled-white-box-models.ipynb](./notebooks/unrolled-white-box-models.md) | <a href="/representation-learning/notebooks/unrolled-white-box-models.ipynb" download>下载 .ipynb</a> |
| 13 · 词元与嵌入 | [token-embeddings.ipynb](./notebooks/token-embeddings.md) | <a href="/representation-learning/notebooks/token-embeddings.ipynb" download>下载 .ipynb</a> |
| 14 · 上下文表征 | [contextual-representations.ipynb](./notebooks/contextual-representations.md) | <a href="/representation-learning/notebooks/contextual-representations.ipynb" download>下载 .ipynb</a> |
| 15 · 句向量 | [sentence-embeddings.ipynb](./notebooks/sentence-embeddings.md) | <a href="/representation-learning/notebooks/sentence-embeddings.ipynb" download>下载 .ipynb</a> |
| 16 · 领域适配 | [domain-adaptation.ipynb](./notebooks/domain-adaptation.md) | <a href="/representation-learning/notebooks/domain-adaptation.ipynb" download>下载 .ipynb</a> |
| 17 · 语义检索 | [semantic-retrieval.ipynb](./notebooks/semantic-retrieval.md) | <a href="/representation-learning/notebooks/semantic-retrieval.ipynb" download>下载 .ipynb</a> |
| 18 · 行情与标签 | [market-data-and-targets.ipynb](./notebooks/market-data-and-targets.md) | <a href="/representation-learning/notebooks/market-data-and-targets.ipynb" download>下载 .ipynb</a> |
| 19 · 盘口特征 | [order-book-features.ipynb](./notebooks/order-book-features.md) | <a href="/representation-learning/notebooks/order-book-features.ipynb" download>下载 .ipynb</a> |
| 20 · 序列预训练 | [sequence-representations.ipynb](./notebooks/sequence-representations.md) | <a href="/representation-learning/notebooks/sequence-representations.ipynb" download>下载 .ipynb</a> |
| 21 · 时间泛化 | [temporal-generalization.ipynb](./notebooks/temporal-generalization.md) | <a href="/representation-learning/notebooks/temporal-generalization.ipynb" download>下载 .ipynb</a> |
| 22 · 视觉表征 | [visual-representations.ipynb](./notebooks/visual-representations.md) | <a href="/representation-learning/notebooks/visual-representations.ipynb" download>下载 .ipynb</a> |
| 23 · 表格表征 | [tabular-representations.ipynb](./notebooks/tabular-representations.md) | <a href="/representation-learning/notebooks/tabular-representations.ipynb" download>下载 .ipynb</a> |
| 24 · 图表征 | [graph-representations.ipynb](./notebooks/graph-representations.md) | <a href="/representation-learning/notebooks/graph-representations.ipynb" download>下载 .ipynb</a> |
| 25 · 音频表征 | [audio-representations.ipynb](./notebooks/audio-representations.md) | <a href="/representation-learning/notebooks/audio-representations.ipynb" download>下载 .ipynb</a> |
| 26 · 多模态表征 | [multimodal-representations.ipynb](./notebooks/multimodal-representations.md) | <a href="/representation-learning/notebooks/multimodal-representations.ipynb" download>下载 .ipynb</a> |
| 27 · 状态与动态表征 | [state-and-dynamics.ipynb](./notebooks/state-and-dynamics.md) | <a href="/representation-learning/notebooks/state-and-dynamics.ipynb" download>下载 .ipynb</a> |
| 28 · 可复现实验 | [reproducible-experiments.ipynb](./notebooks/reproducible-experiments.md) | <a href="/representation-learning/notebooks/reproducible-experiments.ipynb" download>下载 .ipynb</a> |
| 29 · 性能与成本 | [performance-and-cost.ipynb](./notebooks/performance-and-cost.md) | <a href="/representation-learning/notebooks/performance-and-cost.ipynb" download>下载 .ipynb</a> |
| 30 · 向量系统更新 | [representation-systems.ipynb](./notebooks/representation-systems.md) | <a href="/representation-learning/notebooks/representation-systems.ipynb" download>下载 .ipynb</a> |
| 31 · 前沿机制诊断 | [frontier-research.ipynb](./notebooks/frontier-research.md) | <a href="/representation-learning/notebooks/frontier-research.ipynb" download>下载 .ipynb</a> |

Colab 入口指向网站仓库的 `master` 分支；新文件推送前该入口还不能获取本轮文件。下载整包和本地脚本不依赖 Colab。Colab 打开后需先按下节安装依赖，本轮没有验证远程 Colab 环境。

## 2. 第一次运行 notebook {#first-notebook}

第一次建议走本地 Jupyter 路线。终端负责创建 Python 环境，浏览器里的 Jupyter 负责逐格执行；本网站的 notebook 页面是保存输出的只读预览。需要先安装 Python，本次实际验证为 Python 3.13.5、PyTorch 2.11.0、Plotly 5.24.1、macOS arm64 CPU，精确版本见[环境 JSON](/representation-learning/outputs/environment.json)。其他系统的命令说明用于帮助开始，验收范围仍见下文。

### 第一步：解压并进入目录

下载上面的实验包，解压后应看见 `representation-learning/`，其中有 `code/`、`notebooks/`、`requirements.txt`。在这个目录打开终端。macOS 的终端、Windows 的 PowerShell 都是输入下面命令的地方；不要把安装命令当作 Python 语句输入。

若解压到 macOS 的下载目录：

```sh
cd ~/Downloads/representation-learning
python3.13 --version
python3.13 -m venv .venv
source .venv/bin/activate
```

若解压到 Windows 的下载目录，在 PowerShell 中：

```powershell
cd "$HOME\Downloads\representation-learning"
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

如果 PowerShell 阻止激活脚本，可以直接用 `.\.venv\Scripts\python.exe` 替换下文每个 `python` 命令；无需先修改系统执行策略。使用 cmd 时激活命令为 `.venv\Scripts\activate.bat`。若 Python 尚未安装或版本命令找不到，先安装对应 Python 解释器，再回到这一步。

### 第二步：安装并给内核起一个明确名字

环境激活后，下列 `python` 应指向 `.venv`；可用第一行查看它的位置。

```sh
python -c "import sys; print(sys.executable)"
python -m pip install -r requirements.txt
python -m pip install jupyterlab ipykernel
python -m ipykernel install --user --name representation-learning --display-name "表征学习（.venv）"
python -m jupyterlab
```

最后一行启动本机 Jupyter，并通常打开浏览器。按终端显示的本机地址访问即可；首次下载依赖需要网络。Jupyter/ipykernel 是运行 notebook 的工具，章节模型的依赖仍由 requirements 文件记录。

### 第三步：按顺序执行第一章

在 Jupyter 文件列表中打开 `notebooks/what-is-a-representation.ipynb`，选择内核“表征学习（.venv）”。先读“入门手算”，预测概率怎样变化，再选中代码格按 Shift+Enter 执行。第一次完整运行建议使用菜单中的 Restart Kernel and Run All Cells，避免依赖乱序运行留下的旧变量。

入门核对会输出特征 `[2,5]`、梯度 `[-1,-0.5]` 和一次更新后的概率约 0.562177。完整实验随后输出三组测试准确率：原始约 47.49%、人工约 99.74%、学习约 99.97%（当前验证环境的保存结果），并显示 Plotly 图。不同环境可能有浮点差异，先检查实验设置再解释分数。

先只把入门单元的 `reader_learning_rate` 改为 0，重新运行该格，预测损失不会下降；然后改回 0.1 并从头执行。不要同时改变完整实验的多个训练设置。

### 只想运行脚本时

仍在包含 `requirements.txt` 的实验包目录执行：

```sh
python code/what-is-a-representation.py
```

命令行会打印核对与指标，交互图只在 notebook 显示，不会自动弹出浏览器。其他章节替换脚本文件名即可；第 13～17、22～27 章还需下节对应依赖。

### 常见问题定位

| 现象 | 先检查什么 | 处理方法 |
| --- | --- | --- |
| 找不到 python 或 py | Python 是否安装、终端是否重开 | 先让版本命令成功，再创建虚拟环境 |
| 找不到脚本或 requirements | 当前目录是否为解压后的 `representation-learning/` | 文件列表里应直接有 `code/` 和 requirements 文件 |
| 终端 import 成功，notebook 提示缺模块 | 内核是不是同一个 `.venv` | 在 notebook 运行下方诊断格，切换到命名内核；用该解释器安装依赖 |
| Jupyter 只有旧结果，没有本次执行编号 | 是否只打开了网站预览，或尚未执行单元 | 用本地 Jupyter 打开下载文件，从上到下执行 |
| 没有图但脚本没有报错 | 是否在命令行运行 | 交互图到 notebook 查看；原始数值可另保存 JSON |
| 语言模型下载失败或摘要不符 | 网络、缓存目录、固定提交文件是否完整 | 按[语言实验说明](#language-labs)检查；脚本不会静默退回随机模型 |

以下诊断格直接导入第一章独立脚本的 `environment` 区域，也已收入对应 notebook：

<<< @/public/representation-learning/code/what-is-a-representation.py#environment

Windows、Linux、GPU 和远程 Colab 本轮未验收。脚本固定随机源并启用确定性算法，逐字节复核限于已验证环境；其他环境不保证完全相同。

## 3. 语言实验：模型、下载与边界 {#language-labs}

第 13～17 章另安装已验证的语言依赖：

```sh
python -m pip install -r requirements-language.txt
python code/token-embeddings.py
python code/contextual-representations.py
python code/sentence-embeddings.py
python code/domain-adaptation.py
python code/semantic-retrieval.py
```

验证版本：Transformers 4.57.3、Tokenizers 0.22.2、Hugging Face Hub 0.36.2、Safetensors 0.8.0。没有使用 Sentence Transformers 包，训练与精确搜索直接使用 PyTorch；语言依赖不影响只运行前十二章的最小环境。

固定模型为 [prajjwal1/bert-tiny](https://huggingface.co/prajjwal1/bert-tiny/tree/6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837)，完整 revision 为 `6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837`：2 层、128 维、30,522 词表，权重约 17.8 MB。模型卡标记英文与 MIT，并介绍原始紧凑 BERT 的来源；本书没有重新分发模型权重。

完整脚本从固定提交下载配置、词表和权重，对三者逐个校验 SHA-256。默认缓存为 `~/.cache/representation-learning/bert-tiny/<revision>/`；可用 `REPRESENTATION_MODEL_CACHE` 指定其父目录。首次运行需要网络，缓存齐备且校验通过后可离线运行。下载失败或校验错误会直接报错，不退回随机模型。

使用受限网络时，可将同一提交的三个文件完整复制到上述 revision 目录；脚本仍会核对。`REPRESENTATION_MODEL_CACHE` 和 `REPRESENTATION_OUTPUT_DIR` 分别控制模型缓存与本轮结果，互不混用。

第 13～14 章是单个固定预训练检查点的分词、层、池化机制检查；第 15～17 章为冻结 BERT、训练共享投影或配对 MLP 的三初始化实验。人工编写的英文问题按固定问法留出，规范文档训练可见。它们验证当前教学任务，不代表中文语义、真实大参数 LLM、公开检索榜单或生产准确率。

模型参数、词表与文件摘要，以及文本集合摘要保存在各章 JSON；包内脚本含完整问题和意图标签。第 17 章另保存种子 11 的检索失败案例。第 13～17 章同样没有验收 GPU、Windows、Linux 或远程 Colab。

## 4. 行情实验：合成快照与时间边界 {#market-labs}

第 18～21 章只需要基础 `requirements.txt`，不使用语言模型依赖或外部行情：

```sh
python code/market-data-and-targets.py
python code/order-book-features.py
python code/sequence-representations.py
python code/temporal-generalization.py
```

每个脚本包含完整合成器、字段校验与窗口代码，自带中文注释；无需导入其他章节。每片段 384 条三档聚合快照，过去 12 条输入、未来 4 事件中间价收益（bps）。数据源有意植入压力信号，不是交易所数据或逐笔委托消息。

训练、验证、测试先按片段隔离，窗口和未来目标全部落在各自片段内；统计量只拟合训练范围。第 18 章检查坏数据、标签和接收时间，第 19～21 章训练对照均报告三初始化。GRU 预训练只见训练日，185 个监督标签仍来自相关的滑动窗口。

第 21 章保留每折验证候选，再评价未来日；未见资产、噪声与反转均为受控合成情景。所有结果用于表征与预测流程教学，未验收真实行情、成交模拟或交易收益。全书关键 demo 注释已同步到 notebook 与源码预览。

## 5. 其他模态：表征前后图与实验边界 {#modality-labs}

第 22～27 章先安装轻量数据依赖，然后分别运行：

```sh
python -m pip install -r requirements-modalities.txt
python code/visual-representations.py
python code/tabular-representations.py
python code/graph-representations.py
python code/audio-representations.py
python code/multimodal-representations.py
python code/state-and-dynamics.py
```

本轮验证 scikit-learn 1.7.1、NetworkX 3.6.1。digits 随 scikit-learn 提供，Zachary 图由 NetworkX 提供，脚本不额外下载数据；原始来源见对应章。表格、声音、动态轨迹在本地生成。各章均为 CPU 小实验，没有下载视觉、音频或多模态预训练大模型。

每章保存原始输入与处理后特征的前后图：图像／局部特征、字段尺度／编码空间、图连接／节点向量、波形／时频、跨模态相似矩阵、观测／动态状态。正文使用 JSON 生成的 SVG，notebook 内为同数据的 Plotly 交互图；`layout.meta.artifact` 对应各自静态图，避免重复映射。

涉及 PCA 时只拟合训练数据；同一批留出样本按固定顺序展示，模型示例固定种子 11，定量比较报告三初始化均值与范围。确定性人工特征重复值相同，并非三个独立数据划分。图不能代替高维指标；视觉和动态实验保留学习模型未超过简单基线的结果。

第 5、6、9、13、15、19～21 章也补充了前后图，并在代码中保留完整绘图步骤。所有 31 个独立脚本都有已执行 `.ipynb` 和逐章直接下载入口；第 31 章增加了小型机制诊断，未复现前沿论文模型。

## 第六、七部分：工程与前沿诊断 {#engineering-labs}

只需基础 `requirements.txt`，不下载权重或外部数据：

```sh
python code/reproducible-experiments.py
python code/performance-and-cost.py
python code/representation-systems.py
python code/frontier-research.py
```

第 28 章在真实临时文件中保存与读取检查点，比较连续、完整恢复、不完整恢复，并拒绝篡改清单。第 29 章固定逻辑 batch128、80 次更新，比较 microbatch16/64/128；保存 notebook 实测的 CPU 耗时，内存仅为显式张量账本，未测 GPU 峰值。

第 30 章实际写入索引与发布指针，验证版本拒绝、验证集质量门禁、完整重编码和回滚；仅本地单进程，不是生产服务验收。第 31 章三个数据种子诊断坍塌/白化、关系与置换、已知小电路的读出与干预，没有训练前沿论文模型或恢复真实因果因素。

四章都有由真实 JSON 生成的前后图、指标图与同数据 Plotly 图。性能计时允许重跑变化：检查采样数量、有限正值、分段加和、图与记录一致；训练指标、协议和字节账本仍精确核对。

## 6. 查看原始数值与检查项

每个脚本可用环境变量 `REPRESENTATION_OUTPUT_DIR` 指定 JSON 输出目录。整包 `data/` 已带本次执行记录，`outputs/` 包含标准输出，便于查看每个种子的结果和训练曲线。

| 章节 | 自动检查的关键性质 |
| --- | --- |
| 1 | 固定批次计划形状，输出指标有限 |
| 2 | 单位球面恒等式、正缩放不变性、拒绝零向量、训练统计量 |
| 3 | 全维投影可恢复输入，保留更多主成分不增加同一测试集的重构误差 |
| 4 | 跨边界标签被移除，安全训练标签均早于分界 |
| 5 | 重构误差有限，探针拟合前后编码器权重完全一致 |
| 6 | 同一干净目标下的扰动对照，重构与读出均为有限数值 |
| 7 | 隐藏目标不影响模型输入，可见位置误差不进入掩码损失，掩码数量精确 |
| 8 | 教师无梯度，全零匹配反例；不同目标统一用未来任务读出 |
| 9 | 双视图正样本索引，正确配对优于错位配对 |
| 10 | 常数表示秩为 0，重复列秩为 1，分别记录尺度与读出 |
| 11 | log-det 符号、旋转不变性、尺度敏感性 |
| 12 | 固定 ISTA 层间下降，投影编码率解析梯度与 autograd 一致，注意力归一化与非负稀疏输出 |
| 13 | 查表等价、同 ID 静态向量相同、同词袋均值在容差内不变 |
| 14 | 唯一 bank 位置、内容池化对批次补齐保持容差内一致 |
| 15 | 固定意图批次、仅训练问法参与拟合、有限检索分数 |
| 16 | 每种子适配分支复制同一起点，分别报告两域指标 |
| 17 | 截断输入完全相同、解析排名 fixture、父文档去重、前五重排覆盖不变 |
| 18 | 五种坏数据被拒绝、手算标签、接收先于标签、完整输入／标签支持不跨界 |
| 19 | 三条 OFI 手算、价格／数量缩放近似不变、相同窗口与批次 |
| 20 | 训练日内下一特征目标、共同初始化和收益头、冻结／微调更新口径 |
| 21 | 验证均值选择步数、未来段评价、固定训练统计用于未见资产与状态 |
| 22 | 图片索引互斥、数据摘要、训练库与测试查询分离 |
| 23 | 训练均值填补、未知类别单列、缺失标记与字段尺寸 |
| 24 | 无向78边、8/4/22节点划分、标签不进入属性、仅训练索引损失 |
| 25 | 显式采样率与STFT参数、独立声音划分、128维池化尺寸 |
| 26 | 样本级错误配对、类别计数保留、已知名称与测试图像分工 |
| 27 | 按轨迹先切分、未来支持不越界、训练统计复用到压力轨迹 |
| 28 | 完整恢复参数与逐步损失一致、不完整恢复产生差异、错误清单拒绝 |
| 29 | 同逻辑预算下参数差异容差、真实计时采样/分段/图一致、GPU未测标null |
| 30 | 版本失配拒绝、坏候选不切换、实际文件读写、完整升级与回滚一致 |
| 31 | 已知未使用通道可读出、消融不改变输出、donor替换遵循已知电路 |

这些检查验证实现与设定，不把“测试通过”当作真实业务有效性。模型优劣仍由正文的任务、预算和留出数据支持。

## 7. 网站维护者怎样刷新

在网站仓库根目录使用已经安装依赖的 Python：

```sh
python -m pip install -r docs/public/representation-learning/requirements-authoring.txt
python scripts/build-representation-learning-code.py
python scripts/generate-representation-learning-experiment-figures.py
python scripts/build-representation-learning-code.py --check
python scripts/generate-representation-learning-experiment-figures.py --check
python scripts/generate-representation-learning-reader-figures.py --check
python scripts/sync-representation-learning-course.py --check
npm run docs:build
```

正常构建分别执行独立脚本和 notebook，比较两者 stdout 与确定性 JSON，再保存结果。第 29 章耗时记录单独验证测量协议及图与数据的一致性，采用 notebook 的实际计时。`--check` 在独立目录重跑脚本，核对数据、输出、notebook 源码摘要和已保存 stdout、预览页与整包；它不重新执行 notebook，也不验证 Plotly 的交互行为。更新代码后使用正常构建重新执行 notebook。

图由生成脚本读取真实 JSON 渲染，不手改 SVG。`--pages` 仅根据已有 notebook 刷新只读预览页，不执行模型。精确输出检查针对本次验证环境；更换环境时应审查差异和更新记录，而不是盲目覆盖结果。

全书 31 章配套实践均已执行并保存 notebook。第 1～12 章为合成机制，第 13～17 章为固定预训练文本，第 18～21 章为合成行情，第 22～27 章为小型模态实验，第 28～30 章为工程实验，第 31 章为论文导读及机制诊断。真实行情收益、GPU 性能、生产并发服务与前沿论文完整训练未验收。

开始阅读：[第 1 章：从原始数据到可用表征 →](./what-is-a-representation.md)。
