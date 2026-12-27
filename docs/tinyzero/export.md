---
title: "第 12 章：把自己的 AI 放进浏览器"
description: "把双头网络导出为 JSON，在浏览器里复现 PyTorch 前向计算，亲自和训练后的棋手对局。"
pageClass: tinyzero-course
---

# 第 12 章：把自己的 AI 放进浏览器

[全书目录](./index.md) · [上一章 · 新版本真的更强吗](./arena.md) · [和自己的模型对局](./play.md)

::: tip 本章学习目标
- 导出自己的模型，检查输入通道、合法点、概率和价值是否一致。
- 在网页切换初始权重、训练后权重和自己的模型，保存并回放对局。

**前置**　[第 11 章 · 新版本真的更强吗](./arena.md)

**实践方式**　[export.ipynb](./notebooks/export.md) 用 PyTorch 在本地或 Colab 运行，站内可编辑和下载。
:::

回到[第 0 章的棋盘](./play.md)。白棋选「训练后」，你下 D4。电脑把子落在 C1，竟然放过了 F5。先别急着说模型走错了。还有另一种可能，网页读错了权重。怎样区分这两件事？

<TinyZeroMap active="evaluation" />

::: info 实验代码
<a href="/tinyzero/standalone/export.py" download>下载独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/export.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装后，在实验包根目录运行 `python code/export.py`（使用虚拟环境里的 Python）。本章记录来自 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 留下浏览器真正需要的东西

这个棋手只有三个线性层。每层需要一张权重表和一组偏置。先算一遍大小。

| 层 | 权重形状 | 含偏置的参数量 |
| --- | --- | --- |
| 共享层 | 32 × 162 | 5,216 |
| 策略头 | 81 × 32 | 2,673 |
| 价值头 | 1 × 32 | 33 |

合计 7,922 个数。我们可以直接保留这些数值，再附一个格式名。浏览器已经有了运行棋盘的 Python 环境，接下来用它做几次乘加就够了。

<<< @/public/tinyzero/code/export.py#export

```text
tinyzero-model.json 参数 7922
```

默认用第 9 章的种子 7 和两轮训练重新生成模型。若想带上自己的棋手，把 `checkpoint` 设为自己保存的文件路径，例如 `"tinyzero-7.pt"`。脚本会在当前目录写入 `tinyzero-model.json`，再次运行会覆盖这个同名输出。只加载自己生成或信任的权重。

也可以直接下载本站的<a href="/tinyzero/models/initial.json" download>初始权重</a>和<a href="/tinyzero/models/trained.json" download>训练后权重</a>。两份都能通过网页的文件选择器载入。

## 2. 用标准库还原一次前向

[![网络的参数保存为 JSON，网页读取后在 D4 之后为白棋选择 C1。](/tinyzero/figures/export.svg)](/tinyzero/figures/export.svg)

看右边的白方选择。网页必须把白子放进前 81 个数，黑子放进后 81 个数。若颜色反了，同一份 JSON 也会算出另一组回答。

<<< @/public/tinyzero/tinyzero/portable.py#portable

先跟一个神经元走一遍。假设只有两个输入 1 和 0，权重依次为 0.6 和 −0.2，偏置为 −0.1，乘加结果就是 0.5。共享层对 162 个输入做同样的事，再用 `max(0, y)` 去掉负值。两头读取同一份隐藏向量。

策略只给合法位置算指数。先减去合法分数中的最大值，最大的指数就等于 1，避免很大的分数使指数溢出。分子和分母同除一个常数，不改变最终比例。价值头仍用 `tanh`。

### 每个分数都减掉最大值，概率为什么不变？ {#stable}

沿用[第 5 章的合法集合](./encoding.md#mask)。记最大的合法分数为 $M$，把分子分母都乘 $e^{-M}$，就有

$$
\frac{e^{\ell_a}}{\sum_b e^{\ell_b}}
=\frac{e^{\ell_a-M}}{\sum_b e^{\ell_b-M}}.
$$

拿 1000 和 999 试一下。直接计算 $e^{1000}$ 会超出常用浮点数的范围。先做减法，两个分数变成 0 和 −1，第一项概率是 $1/(1+e^{-1})\approx0.7311$。实现时先减后取指数，避免在相除前就溢出。训练还要求对数，可以对照[交叉熵里的数值稳定性](../math-for-llms/cross-entropy.md#stable)。

[![把 1000 和 999 同时减去 1000，指数权重变成 1 和约 0.368，较大项得到约 73.1%。](/tinyzero/figures/stable-softmax.svg)](/tinyzero/figures/stable-softmax.svg)

先沿左列看最大值怎样变成 1，再沿右列找小数 0.3679。最后一步用两列之和作分母，概率大小仍由原来的一分之差决定。

## 3. 核对四个局面

<<< @/public/tinyzero/code/export.py#verify

```text
81 个合法点 H3 价值 0.0627
73 个合法点 G9 价值 -0.4350
72 个合法点 C1 价值 0.3412
72 个合法点 F9 价值 0.0030
```

四行依次是空盘、原防守题、防守题加 D4、进攻题加 I9。前两行黑走，后两行白走。这里在本地比较了 PyTorch 和网页所用的标准库函数，逐一检查合法集合、81 个概率、最高概率的编号和价值。允许的绝对误差是 $10^{-6}$。PyTorch 用单精度，Python 逐项求和时通常用双精度，不必要求最后一位完全相同。

用同样四份棋谱在 Chrome 中调用棋盘的 Python 工作线程，分别加载种子 7 的初始和训练后权重。八组合法动作集合逐项相同，概率的最大绝对误差小于 0.000000003，价值的最大绝对误差小于 0.00000004。

只对首选点有风险。比如模型已经压倒性偏爱一个位置，你就算把其余位置的概率排错，它也能通过。反过来，两个点几乎并列时，极小的舍入差也可能改变首选。遇到这种情况先打印前两名的概率差。

## 动手实验 · 换三个白方，走同一颗黑子

1. 进入[五子棋实验室](./play.md)，点「防守练习」。保持规则玩家，下 D4。白棋将走 F5 并取胜。点「悔棋」。
2. 把白方切到「训练后」，再下 D4。核对第三行的 C1。点「悔棋」，切到「训练前」，记下它的回答。
3. 选择「载入自己的模型」，打开刚才的 `tinyzero-model.json`。页面会切到「我的模型」。重新开始，仍下 D4。对照自己运行的最后一格。如果换过种子或训练轮数，以自己文件的输出为准。
4. 切到「自由对局」，从 E5 开始下一整盘。点「保存棋谱」，把文件带回终端，运行 `python . --load tinyzero-game.txt --replay`。找出第一次出现连续四子时，对手有没有处理。

```text
白棋首选 C1 F5 概率 0.01423
```

这个版本在本地也只给 F5 约 1.42% 的概率。现在可以把问题定位到模型的决策。回到第 10 章，选走 G9 的是黑方，这里的 C1 是你走完 D4 后白方的回答，两次预测的输入不同。

::: warning 常见误区
网页只接收第 12 章格式的 JSON，文件上限 512 KB，并检查各层维度和参数范围。`.pt` 请留在本地。自由对局开始后锁定对手，请在下一盘开始前切换模型。手动载入的文件刷新后需要重新选择，个人训练场的进度另存于本机。
:::

## 本章结论

从第一章开始，棋盘只要求玩家交出一个合法编号。现在规则玩家、初始网络、自己训练的网络都能在同一个棋盘上受检。网页模型直接选概率最高的合法点，保留了模型本身的失误。

下一次实验，可以只改第 9 章的一项，例如把训练轮数从 2 改成 4。先另存两个模型，保留旧版本，再按第 11 章准备新开局、交换先后手。记录它在哪些棋形上进步，又在哪些棋形上退步。

## 检查理解

**假如两套实现的每项概率差都不超过 $\varepsilon$，第一名领先多少才保证首选相同？**

<details><summary>参考答案</summary>

在第一套结果里，第一名领先第二名严格超过 $2\varepsilon$ 就够了。最坏时第一名下降 $\varepsilon$，追赶者上升 $\varepsilon$。如果正好相差 $2\varepsilon$，仍可能打平，再由动作编号决定首选。

</details>

**如果黑方局面的概率都一致，白方却对不上，先查哪里？**

<details><summary>参考答案</summary>

优先查行动方和输入的两个通道。拿白棋行动的 D4 后局面，逐个核对前 81 个数是否代表白棋，再检查动作编号方向和掩码。

</details>

**网页和 PyTorch 的价值完全相同，能据此断言策略也相同吗？**

<details><summary>参考答案</summary>

不能。两个头共享输入，权重和输出各自独立。策略还多了合法点筛选和归一化，需要单独比较。

</details>

## 参考资料

- [PyTorch · Linear 的权重布局](https://docs.pytorch.org/docs/stable/generated/torch.nn.Linear.html)
- [Pyodide · 在 Web Worker 中运行 Python](https://pyodide.org/en/stable/usage/webworker.html)
- [TinyZero 网页推理源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/engine.js)

载入模型后，对局期间参数保持固定。想让棋手从一局棋里继续学习，可以保存棋谱，试试[第 23 章](./online-learning.md)，或在[个人训练场](./play.md#studio)主动开始训练。

[和自己的模型对局](./play.md) · [第 13 章 · 输棋该怪哪一步 →](./credit-assignment.md)
