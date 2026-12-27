---
title: "第 0 章：环境准备"
description: "从同一份八手棋谱出发，在网页、Jupyter 和本地 Python 中复现第九手，保存棋谱并跑通测试。"
pageClass: tinyzero-course
---

# 第 0 章：环境准备

[全书目录](./index.md) · [五子棋实验室](./play.md) · [配套 Notebook](./notebooks/setup.md) · [下一章 · 轮到你了](./board.md)

::: tip 本章学习目标
- 在浏览器里改一行 Python，观察第九手怎样改变胜负。
- 在终端打开同一盘棋，落子、悔棋，保存并回放棋谱。
- 给项目建一个独立的 Python 环境，跑通棋盘和玩家测试。

**前置**　会看五子棋的横线、竖线和斜线就可以开始。

**实践方式**　前半章用[站内 Notebook](./notebooks/setup.md)，后半章用 <a href="/tinyzero/tinyzero.zip" download>Python 实验包</a>。本章用 CPU 即可。
:::

先打开[五子棋实验室](./play.md)，保留默认的「防守练习」和「规则玩家」。你执黑。试着在 D4 落一子，看看电脑怎么答。然后点「悔棋」，回到第八手。

这回只看第五行。白棋已经占了 B5、C5、D5、E5，左边的 A5 是你的黑子。第九手下在哪里，才能让白棋没法接着连五？

[![前八手按顺序标在棋盘上，第七手黑棋在 A5，白棋第八手落在 E5。](/tinyzero/figures/opening.svg)](/tinyzero/figures/opening.svg)

先按右侧的顺序读一遍棋谱，再回到左图找出第 2、4、6、8 手。它们正好连成一排。

<TinyZeroMap active="board" />

## 1. 在 Notebook 里重放第八手

打开 [setup.ipynb](./notebooks/setup.md)，点击页面上方的「打开实验室」，再点「运行全部」。第一次运行会加载浏览器里的 Python 环境。等页面提示三格都已完成，再看第一格。

第一格读入一份棋谱。它只记坐标，从左到右依次是黑、白、黑、白。先猜一猜，9 行 9 列的棋盘上已经下了 8 手，还应该有多少个点是空的？

::: info 实验代码
本章的 Python 片段和 Notebook 来自同一份 <a href="/tinyzero/code/setup.py" download>setup.py</a>，也可以[在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/setup.py)。下方是 macOS 上用 Python 3.12.14 运行脚本得到的输出。
:::

<<< @/public/tinyzero/code/setup.py#record

```text
  A B C D E F G H I
1 . . . . . . . . .
2 . . . . . . . . .
3 . . X . X . . . .
4 . . . . . . . . .
5 X O O O O . . . .
6 . . . . . . . . .
7 . . . . . . X . .
8 . . . . . . . . .
9 . . . . . . . . .
空位数 73
```

`X` 是黑棋，`O` 是白棋，点号是空位。先核对 81 − 8 = 73，再核对第五行。哪怕空位数算对了，如果把行列读反，这四颗白子也会排到竖线上。

## 2. 电脑怎么找到 F5？

人习惯说“F 列第 5 行”。等我们要让网络给每个位置打分时，用一个编号取出对应的分数会更方便。试试 [AlphaGo-Zero-Gobang 的棋盘教程](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang/blob/main/docs/Board.md)里用整数表示落点的办法。

TinyZero 从左上角 A1 开始，先向右，再换行。**第一个点编号为 0。** 到第五行之前，已经走过 4 × 9 = 36 个点。从 A5 再向右移五格就是 F5。第二格用 Python 查一遍。

<<< @/public/tinyzero/code/setup.py#action

```text
F5 的动作编号 41
反查坐标 F5
```

[![第五行从编号 36 的 A5 开始，向右五格到编号 41 的 F5。](/tinyzero/figures/action-index.svg)](/tinyzero/figures/action-index.svg)

把两行对着读。E5 和 F5 只差一个编号，第五行的起点却比第一行多了整整 36。

这一步值得来回算一次。以后即使一个程序说“我选 41”，另一个说“我选 F5”，你也能知道它们有没有下在同一个点上。

## 3. 动手实验，只改第九手

第三格让黑棋先下 D4。如果 F5 还空着，就让白棋下在那里。先用手指在棋盘上比画一下，白棋能从哪个点连到哪个点？

<<< @/public/tinyzero/code/setup.py#trial

```text
黑棋落在 D4
白棋回应 F5
第五行 XOOOOO...
白棋在这一行连五了吗？ 是
```

现在把第三格的 `choice = "D4"` 改成 `choice = "F5"`，按 **Shift + Enter**。留意第五行末尾的变化。再试一次 `G5`，它和 F5 只隔一个交叉点。

<details><summary>对照三次结果</summary>

下 D4 时，白棋从 B5 连到 F5。改成 F5，第五行变成 `XOOOOX...`，两端都被黑棋占住。改成 G5，白棋仍然能在 F5 连五。

每次运行都先做 `board.copy()`，所以三次尝试都从第八手开始。可以把这一行理解为每次试棋前都先拍一张棋盘照片，只在副本上落子。

</details>

这段实验只检查第五行，白棋也只试 F5。回到网页再下 F5，你会看到白棋另选一个空位，对局继续。接下来把完整的棋盘程序带到本地。

### 一手棋和一个回合 {#episode}

读 [Hugging Face 的强化学习框架](../deep-rl/basics-rl-framework.md)时，可以把刚才的两次点击想成下面这段交互。棋盘和裁判组成环境，负责挑选落点的玩家就是智能体。我们按**每落一子算一步**来记时间。

| 已走手数 $t$ | 当前状态 $s_t$ | 动作 $a_t$ | 走完这步，黑方得到的奖励 |
| --- | --- | --- | --- |
| 8 | 黑走，白有四连 | D4 | 0，继续 |
| 9 | 白走，F5 还空着 | F5 | −1，结束 |

网页上你只点了一次，电脑自动应了一手，棋谱却多了两步。从空盘到终局的整盘棋叫一个[回合（episode）](../deep-rl/basics-tasks.md)。练习题替你走完了前八步。

这里把输赢放在最后一步，白方得到相反的分数。黑棋走错时还拿着 0，怎么让它知道问题出在第九手？[第 3 章](./rollout.md#return)会把这笔分数往回算。

## 4. 在终端开局

下载 <a href="/tinyzero/tinyzero.zip" download>TinyZero 实验包</a>，解压后，在能同时看到 `play.command`、`pyproject.toml` 和 `compare.py` 的目录打开终端。里面还有一个同名的 `tinyzero` 文件夹，先留在外面这一层。

需要 [Python 3.10 或更新版本](https://www.python.org/downloads/)，推荐 3.12。下面两组选一组执行。第一行检查版本，第二行末尾的点表示运行当前目录里的程序。

::: code-group

```sh [macOS / Linux]
python3 --version
python3 .
```

```powershell [Windows PowerShell]
py -3 --version
py -3 .
```

:::

现在应该能看见第一格打印的棋盘和 `请落子 >`。如果看到的是空盘，检查是否用了 `python -m tinyzero`，那是自由对局的入口。

在**棋盘的提示符**后逐条输入下面的内容，每次按回车。试着在运行前猜一猜，保存下来的棋谱里会有 D4 吗？

| 输入 | 观察 |
| --- | --- |
| `D4` | 白棋回应 F5，显示白胜 |
| `undo` | 刚才的两手都撤回，又轮到黑棋 |
| `F5` | 白棋另选一个点，棋局继续 |
| `save first.txt` | 在当前目录写入一份棋谱 |
| `quit` | 退出对局，回到系统终端 |

打开 `first.txt` 数一数，应该有十个坐标。前八手与 Notebook 相同，第九手是 F5。规则玩家没有立即取胜或必须防守的点时会随机下棋，所以第十手可能和你在网页上看到的不同。**想重现这一盘，保存实际走过的棋谱。**

## 5. 建好以后每章都能用的环境 {#install}

下棋和刚才的三格实验只用 Python 标准库。接下来要读取棋盘的数组快照，用到 NumPy，还要用 pytest 检查改动。把它们装在项目自己的 `.venv` 目录中。等第 5 章开始写网络时再装 PyTorch。

仍在刚才的目录执行。这里直接指定虚拟环境中的 Python，关掉终端再打开也用同一个路径。

::: code-group

```sh [macOS / Linux]
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[test]"
.venv/bin/python -m pytest -q
.venv/bin/python code/setup.py
.venv/bin/python . --load first.txt --replay
```

```powershell [Windows PowerShell]
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe code/setup.py
.\.venv\Scripts\python.exe . --load first.txt --replay
```

:::

这里 `-e` 表示用可编辑模式安装。以后改了 `tinyzero/players.py`，重新启动程序就能试新走法。`[test]` 会一起安装测试工具。

按顺序看最后三条命令的结果。

1. **测试**。本版实验包在 macOS、Python 3.12.14、NumPy 2.5.5、pytest 9.2.0 下通过了 32 项基础测试，其中一项专门检查 F5 和编号 41 能否互相转换。装好 PyTorch 后还会运行 3 项测试，核对梯度、训练和模型导出。
2. **脚本**。对照 Notebook 的原始输出。网页里编辑的是临时副本，实验包里的第九手仍然是 D4。若想留下你的改动，在实验室点「下载副本」。
3. **回放**。从空棋盘开始，走到第九手时应当看到黑棋落在 F5。再看第十手，应该与 `first.txt` 最后一个坐标一致。

还可以回到[网页棋盘](./play.md)，点「保存棋谱」，把下载的 `tinyzero-game.txt` 放到同一个目录。把最后一条命令里的 `first.txt` 换成这个文件名，就能在终端逐手回看网页上的那一局。

## 6. 后面的实验怎么跑

每一章都有三种入口。浏览器里的「打开实验室」沿用本站的 Jupyter 编辑器。第 0–4 章可以直接运行，第 5–34 章可在线编辑，下载后在本地 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。每份 Notebook 都带齐了依赖的项目源码，第一次请从头运行。

解压包里的 `code/` 用到同一层的 `tinyzero/` 库，适合改项目。按上一节完成可编辑安装后，把命令中的 `code/setup.py` 换成各章文件名。若只想运行单章，可从每章下载独立版脚本，里面已经包含用到的项目源码。两种脚本的实验部分相同。

到第 5 章时，在实验包根目录补装训练依赖，再跑一遍测试。

::: code-group

```sh [macOS / Linux]
.venv/bin/python -m pip install -e ".[train,test]"
.venv/bin/python -m pytest -q
.venv/bin/python code/encoding.py
```

```powershell [Windows PowerShell]
.\.venv\Scripts\python.exe -m pip install -e ".[train,test]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe code/encoding.py
```

:::

[第 32–33 章](./browser-training.md)还可以直接在[个人训练场](./play.md#studio)操作，训练记录保存在本机。要复核 PyTorch 参考计算，仍需下载 Notebook。

后半本的记录来自 macOS arm64、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。若要逐项核对，建议使用相同版本。不同平台的浮点舍入会影响搜索分支，自我对弈的具体棋谱也可能随之改变。

::: warning 常见误区
- 提示找不到 `__main__` 或 `pyproject.toml` 时，先检查所在目录。解压软件可能额外套了一层文件夹。
- 提示找不到 `pytest` 时，检查安装和运行是否都用了 `.venv` 里的 Python。
- 再次保存时如果提示文件已存在，请换一个文件名。回放时也要换成新文件名。
- 白棋会连五、黑棋会堵四，来自写好的规则。本章使用的随机玩家和规则玩家都没有经过训练。下拉菜单中的「训练后」会在第 12 章用到。
:::

## 本章结论

现在你能从一份棋谱恢复第八手，试走不同的第九手，再把选定的一局存下来。后面每写一个新棋手，都可以把它放回这个局面，直接看它选的是不是 41。

## 检查理解

1. 只看到“空位数 73”，能确定棋盘还原对了吗？

   <details><summary>参考答案</summary>

   还要核对坐标和颜色。比如把行列对调，空位数依然是 73，但 B5 到 E5 这条白线就不在原来的位置了。

   </details>

2. 黑棋下 F5 之后，Notebook 停了，终端里的白棋却继续落子。哪里造成了差别？

   <details><summary>参考答案</summary>

   第三格只试白棋能否下 F5，并检查第五行。终端里的玩家可以在整个棋盘上挑合法落点。堵住这一手后，双方还要继续下。

   </details>

3. 同学想重现你走过的第十手，你会发给他哪份文件？

   <details><summary>参考答案</summary>

   发保存的棋谱 `first.txt`，让他用 `--load first.txt --replay` 回放。只告诉他前九手，重新运行时电脑有可能选另一个空位。

   </details>

## 参考资料

- [Python 官方教程 · 虚拟环境与包](https://docs.python.org/zh-cn/3/tutorial/venv.html)
- [pytest · 开始使用](https://docs.pytest.org/en/stable/getting-started.html)
- [YoujiaZhang · 棋盘与游戏设计](https://github.com/YoujiaZhang/AlphaGo-Zero-Gobang/blob/main/docs/Board.md)
- [junxiaosong · AlphaZero_Gomoku](https://github.com/junxiaosong/AlphaZero_Gomoku)，可以从项目中的 `human_play.py` 和 `train.py` 看对局与训练怎样分开。

[下一章 · 轮到你了](./board.md) 将从一次落子开始，把实验里的棋谱变成能换手、判胜和悔棋的棋盘。
