---
title: "第 32 章：关掉网页，明天接着练"
description: "接着下棋需要参数，接着训练还需要优化器状态、经验池和可重现的随机数。网页按整局保存，恢复后才开始下一局。"
pageClass: tinyzero-course
---

# 第 32 章：关掉网页，明天接着练

[全书目录](./index.md) · [第 31 章 · 和过去的自己打一场联赛](./league.md) · [第 33 章 · 我的棋手真的变强了吗](./training-lab.md)

::: tip 本章学习目标
- 在浏览器用一小批棋局更新双头网络，并与 PyTorch 逐项核对。
- 暂停训练，刷新页面，检查恢复时需要保留哪些数据。

**前置**　[第 12 章 · 浏览器推理](./export.md) · [第 23 章 · 更新候选版](./online-learning.md)

**实践方式**　[browser-training.ipynb](./notebooks/browser-training.md) 可在站内编辑，下载后用本地 Jupyter 或 Colab 从头运行。
:::

你晚上让棋手练了几盘，明天想接着练。第 12 章导出的 JSON 足够让它下出同一手。还足够让它做出同一次更新吗？

<TinyZeroMap active="lab" />

::: info 实验代码
<a href="/tinyzero/standalone/browser-training.py" download>独立脚本</a> · [GitHub 源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/code/browser-training.py) · <a href="/tinyzero/tinyzero.zip" download>全书实验包</a>

按[第 0 章](./setup.md#install)安装训练依赖，在包内运行 `python code/browser-training.py`。参考环境为 Apple M4、Python 3.13.5、PyTorch 2.11.0、单线程 CPU。
:::

## 1. 先试一次暂停与恢复 {#resume}

打开[个人训练场](./play.md#studio)，选「自我对弈」，把局数改成 4。点「开始训练」，再点「本局后暂停」。等到出现已保存的提示，记下完成局数、经验池大小和冠军轮次。刷新页面，核对三项，再练一局。

训练由 Web Worker 里的 Pyodide 执行，只在主动点击后开始。浏览器主线程处理棋盘和按钮，每盘结束后将完整记录写入 IndexedDB。关掉网页，未完成的那盘会中断。下次从最近一笔完成的记录继续。训练数据留在当前浏览器和站点下，换浏览器、清空站点数据或退出隐私窗口都可能失去它。

<<< @/public/tinyzero/tinyzero/local.py#state

[![导出文件保留前向参数，浏览器训练断点还保存优化器动量、经验池和轮次。](/tinyzero/figures/snapshot.svg)](/tinyzero/figures/snapshot.svg)

试着用左列回答“上一次梯度往哪边推”和“下一批可以抽到哪些旧棋”。要复现这两件事，还得从右列找回动量和样本池。

候选者、陪练、冠军都有独立的参数、动量和经验池。每盘随机数由累计局数和固定起点 3100 生成，局中不做断点。因此局间只需恢复轮号就能重建下一盘的随机流。

## 2. 为什么网页不用装 PyTorch？

第 12 章已有纯 Python 前向计算。这里为相同的 32 维隐藏层补上反向计算。先取防守题的相邻两手，一个黑方输，一个白方赢。

<<< @/public/tinyzero/code/browser-training.py#step1

```text
批大小 2 参数组 6
```

给定合法点策略 $p$、目标 $\pi$、价值 $v=\tanh u$、回报 $z$，策略分数导数为 $p-\pi$，价值头线性输出的导数为 $2(v-z)(1-v^2)$。两路经过各自权重矩阵转置传回隐藏层，相加后只保留 ReLU 激活的分量。

::: details 展开网页实际使用的六组梯度

<<< @/public/tinyzero/tinyzero/local.py#gradients

:::

对一批梯度取平均，再按 $m_t=0.8m_{t-1}+\bar g_t$、$\theta_t=\theta_{t-1}-0.04m_t$ 更新。这套小训练器选择带动量的 SGD，浏览器和本地都能逐项复算。

<<< @/public/tinyzero/tinyzero/local.py#update

## 3. 先校验一步，再让它自己练

<<< @/public/tinyzero/code/browser-training.py#step2

```text
六组最大绝对误差均小于 0.000001
```

本地自动求导采用同样的合法掩码、两条样本和学习率。这里初始动量是零，一步对齐只验证了第一步。连续训练还要验证历史状态有没有一起恢复。

## 4. 两条路径从同一份权重再走一步

<<< @/public/tinyzero/code/browser-training.py#step3

```text
恢复后轮次 2 完整状态一致
只恢复权重仍一致 False
候选池 96 仅权重池 55
```

[![第二盘结束后，完整恢复的经验池里有 96 条决策，只加载权重的经验池里有 55 条。](/tinyzero/figures/browser-training.svg)](/tinyzero/figures/browser-training.svg)

一条路线把完整状态序列化再读回，另一条只复制当前权重和轮号。它们的下一盘起点和抽签计划相同。旧经验池与动量改变了更新，第二盘结束的权重分开了。经验池最多保留最近 96 手。

## 动手实验

在第二盘开始前只清空恢复副本的 `momentum`，保留经验池，检查完整状态断言。恢复原代码后再只清空 `pool`。这样能分开检查两种历史信息的作用。

::: warning 常见误区
「导出候选模型」只带走前向权重。训练断点存在本机数据库里。建议只开一个训练标签页，避免同一站点的两个页面先后写入进度。
:::

## 本章结论

接着下棋需要参数，接着训练还需要优化器状态、经验池和可重现的随机数。网页按整局保存，恢复后才开始下一局。

## 检查理解

**为什么暂停要等一局？**

<details><summary>参考答案</summary>

完整终局才有可靠的双方回报，且本实现只在局间保存随机进度。

</details>

**人类示范没有价值标签时如何处理？**

<details><summary>参考答案</summary>

这条样本的价值损失梯度取零，策略梯度仍会经过共享层，历史动量也可能继续推动参数。

</details>

## 参考资料

- [第 12 章 · 浏览器推理](./export.md)
- [TinyLLM · 优化器](../tinyllm/optimizers.md)
- [MDN · IndexedDB](https://developer.mozilla.org/zh-CN/docs/Web/API/IndexedDB_API)
- [MDN · Web Workers](https://developer.mozilla.org/zh-CN/docs/Web/API/Web_Workers_API)

[第 33 章 · 我的棋手真的变强了吗 →](./training-lab.md)
