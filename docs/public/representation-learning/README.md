# 表征学习实验：全书 31 章

每章脚本独立运行，不需要 GPU。第 1～12 章为本地合成数据；第 13～17 章使用固定英文预训练 BERT 与脚本内人工问题；第 18～21 章为本地合成三档盘口。

第一次运行推荐打开 notebook（完整逐步说明见 https://lewislau86.github.io/representation-learning/setup#first-notebook）：

1. 将本包解压到 Downloads，进入 `representation-learning` 目录；不要在压缩包内直接运行。
2. macOS/Linux 用 `python3.13 -m venv .venv`；Windows PowerShell 用 `py -3.13 -m venv .venv`。
3. 激活环境：macOS/Linux 为 `source .venv/bin/activate`；PowerShell 为 `.\.venv\Scripts\Activate.ps1`。若激活失败，后面的 `python` 分别替换为 `.venv/bin/python` 或 `.venv\Scripts\python.exe`。
4. `python -m pip install -r requirements.txt jupyterlab ipykernel`
5. `python -m ipykernel install --user --name representation-learning --display-name "表征学习（.venv）"`
6. `python -m jupyterlab`，在浏览器打开 `notebooks/what-is-a-representation.ipynb`，选择“表征学习（.venv）”内核，重启并运行全部单元。

每章开头先完成一组入门手算，只改指定的 `reader_...` 参数核对预期，再读完整实验。小例子与原实验分别保存，保持原始训练随机数与三种子对照。命令行运行输出数值；交互图在 notebook 中显示。

熟悉命令行后，在上述已安装依赖的环境内直接跑脚本：

```sh
python code/what-is-a-representation.py
python code/geometry-and-similarity.py
python code/low-dimensional-structure.py
python code/evaluating-representations.py
python code/autoencoders.py
python code/denoising-representations.py
python code/masked-modeling.py
python code/predictive-learning.py
python code/contrastive-learning.py
python code/noncontrastive-learning.py
python code/compression-and-coding.py
python code/unrolled-white-box-models.py
```

行情部分同样只用基础依赖：

```sh
python code/market-data-and-targets.py
python code/order-book-features.py
python code/sequence-representations.py
python code/temporal-generalization.py
```

第 18 章提供 16 行 CSV 适配练习（单资产、单连续片段；仍是合成数据）：

```sh
python code/market-data-and-targets.py --export-csv teaching-book.csv
python code/market-data-and-targets.py --csv teaching-book.csv
```

它实际读写文件，验证 `[1,12,12]` 的输入窗口、决策行 11 与标签行 15，并拒绝五种坏 CSV。自己的小文件映射到 `CSV_COLUMNS` 后可复用 `read_book_csv` 与 `make_windows`；后续章节的训练数据源需要另行接入。

每个脚本自带合成器，384条三档快照/片段，过去12条预测未来4事件收益；没有外部行情或真实交易盈亏。
先按片段切分再切窗，归一化和预训练目标仅用训练范围；第19～21章为三初始化比较。
代码中已加入中文注释，说明形状、数据边界和训练目标；notebook同步由唯一脚本生成。

语言部分另安装并运行：

```sh
python -m pip install -r requirements-language.txt
python code/token-embeddings.py
python code/contextual-representations.py
python code/sentence-embeddings.py
python code/domain-adaptation.py
python code/semantic-retrieval.py
```

固定模型：prajjwal1/bert-tiny，revision 6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837。
模型卡：https://huggingface.co/prajjwal1/bert-tiny/tree/6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837
模型卡标注英文与 MIT；权重不打入本包。首次运行从固定提交下载约 17.8 MB 权重及配置、词表，逐个核对 SHA-256。
默认缓存 ~/.cache/representation-learning/bert-tiny/<revision>/；REPRESENTATION_MODEL_CACHE 可改父目录，缓存齐备后可离线。
Transformers 4.57.3；Tokenizers 0.22.2；Hugging Face Hub 0.36.2；Safetensors 0.8.0。
第 13～14 章为固定模型单次机制检查，第 15～17 章为三种子冻结 BERT 后的投影／配对评分器训练。
人工文本与意图标签在脚本 fixtures 内，固定问法留出，规范文档训练可见，不代表公开基准或生产性能。

验证环境：Python 3.13.5、PyTorch 2.11.0、CPU 单线程、macOS arm64；详见 outputs/environment.json。
精确数值的复核限此环境，其他 BLAS、设备或版本可能产生浮点差异。
如需保存原始实验 JSON，设置环境变量 REPRESENTATION_OUTPUT_DIR 指向输出目录。
notebooks/ 是脚本生成的 notebook，包含已执行输出与 Plotly 交互图；本地用 Jupyter 打开时先安装 requirements.txt。
data/ 为这次执行生成的数值记录；outputs/ 是 stdout 和环境记录。

书籍正文：https://lewislau86.github.io/representation-learning/

归档不包含网站构建器。维护者在网站仓库运行：

```sh
python -m pip install -r docs/public/representation-learning/requirements-authoring.txt
python scripts/build-representation-learning-code.py
python scripts/build-representation-learning-code.py --check
python scripts/generate-representation-learning-experiment-figures.py
python scripts/generate-representation-learning-reader-figures.py
```

代码是唯一来源；不要手改 notebook 和预览页。模型比较使用固定批次计划，训练比较至少三个初始化种子；第 11 章为三个数据种子，第 12 章另有固定单次 token 机制检查。
实验仅支持正文所述合成机制和小型英文文本任务，不代表真实行情预测效果或金融收益。

第五部分先安装 `requirements-modalities.txt`（scikit-learn1.7.1、NetworkX3.6.1）。
第22～27章脚本为 visual-representations、tabular-representations、graph-representations、audio-representations、multimodal-representations、state-and-dynamics。
视觉与跨模态用公开8×8 digits，图使用公开Zachary网络；其他数据在本地合成。无需另下载视觉/音频预训练模型。
前后图及Plotly交互绘图在脚本和notebook中，数据保存到JSON的views字段；PCA轴只用训练特征拟合。
局部特征和二维投影是读图辅助，模型效果以原始留出指标为准，保留不如简单基线的结果。

第六、七部分使用基础 requirements.txt：

```sh
python code/reproducible-experiments.py
python code/performance-and-cost.py
python code/representation-systems.py
python code/frontier-research.py
```

第28章实际磁盘检查点恢复；第29章梯度累积分块、真实CPU计时与显式字节账本；第30章本地向量索引版本、门禁、切换与回滚；第31章坍塌/白化、CKA/置换及已知电路干预。
全书31个脚本均有已执行notebook。第31章三数据种子为机制诊断，未复现前沿模型训练、真实LLM电路或因果识别；第30章未验收并发生产服务。
性能耗时会随每次执行变化，发布JSON与图使用notebook实际采样；检查器精确核对训练指标和协议，另验证采样、分段与图数据一致。
独立运行时可设置 REPRESENTATION_OUTPUT_DIR 保存本次JSON；不设置时仍完成实验与关键断言，notebook显示交互图。
