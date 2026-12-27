# TinyZero · 五子棋实验包

[全书目录](https://lewislau86.github.io/tinyzero/) · [环境准备](https://lewislau86.github.io/tinyzero/setup.html) · [网页棋盘](https://lewislau86.github.io/tinyzero/play.html)

在有 pyproject.toml 和 play.command 的目录打开终端。Python 3.10+，教学示例用 CPU。

## 先落子

运行 `python3 .` 打开防守练习，输入 D4、undo、F5，看看白棋的回应。macOS 还可双击 play.command。用 `python3 . --race` 试进攻题，`python3 -m tinyzero` 从空盘开始。Windows 可用 `py -3` 代替 `python3`。

棋盘 9×9，黑先，横竖斜连续五子或以上获胜，无禁手。输入 random 或 rule 切换随机或规则玩家，replay 逐步回放，save first.txt 保存棋谱，quit 退出。已存在的棋谱不会覆盖。运行 `python3 . --load first.txt --replay` 回放。只记录坐标，不回滚随机数。

## 运行实验

- `standalone/` 中的第 1–34 章单文件包含依赖的项目源码。第 0 章直接运行 `python3 code/setup.py`。前五章只用标准库，第 5 章起需要 PyTorch。
- `notebooks/` 提供相同实验的 Jupyter 文件，包含保存的输出。从头运行全部单元，也可上传到 Colab。
- 想改项目，在当前目录使用下面的安装命令和 `code/`。共享库只改 `tinyzero/` 即可，独立版和 Notebook 是打包时的快照。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[test,train]"
.venv/bin/python -m pytest -q
.venv/bin/python compare.py
.venv/bin/python code/board.py
.venv/bin/python code/training.py
.venv/bin/python code/arena.py
.venv/bin/python code/export.py
.venv/bin/python code/human-games.py
```

Windows PowerShell 将 .venv/bin/python 换成 .\.venv\Scripts\python.exe。只做前五章可以仅安装 ".[test]"。第 9 章写入 tinyzero-7.pt，第 12 章默认从头训练，改 checkpoint 路径可加载自己的权重。导出的 tinyzero-model.json 可以在网页「载入自己的模型」中使用。再次运行会更新工作目录中的同名输出。

第 27 章自带 [Gomoku Party](https://gomokuparty.com/database/) 的 CC0 真人棋谱和 Rapfi 250615 的逐手建议，运行时无需联网或安装引擎。解压 `data/human-games.zip` 可查看原始 SGF、筛选结果与回放文件。运行后生成的 `tinyzero-human.json` 对应种子 7 真人模仿后自弈三盘的模型，可载入网页。

## 进阶实验

读过第 8 章后，运行 `python code/credit-assignment.py` 复盘 B7。用 `python code/beyond-imitation.py` 比较四轮训练，用 `python code/league.py` 查看换色联赛。第 19、22、26 章将 `show_time` 改成 True 可读本机时间。

第 23 章会写入或覆盖 `tinyzero-review.json`，可修改脚本中的 path 读入自由对局导出的文件。第 32、33 章的纯 Python 训练器与[浏览器个人训练场](https://lewislau86.github.io/tinyzero/play.html#studio)共用代码。网页需要主动开始训练，断点保存在站点的 IndexedDB，导出 JSON 只保留推理参数。

## 复核

参考环境为 macOS arm64、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。浮点差异可能改变搜索分支和具体棋谱。models/initial.json 和 trained.json 对应种子 7 的初始和训练后权重。models/history.json 记录三个初始化种子的训练棋谱、末批损失与 48 局评测，side 是新模型颜色，score 从新模型视角计分。公开练习用于调试。小规模训练不保证棋力提升。
