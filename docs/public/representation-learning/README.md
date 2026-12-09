# 表征学习实验：第 1～5 章

每章脚本独立运行，不下载数据或模型，不需要 GPU。合成数据由脚本内固定生成器产生。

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
```

代码是唯一来源；不要手改 notebook 和预览页。模型比较使用固定批次计划，训练比较至少三个初始化种子。
实验仅支持正文所述合成机制，不代表真实行情预测效果或金融收益。
