---
title: "Unity ML-Agents · 在 Unity 环境中训练智能体"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit5/hands-on.mdx -->

# Unity ML-Agents · 在 Unity 环境中训练智能体

[知识库首页](../index.md) · [全书目录](./index.md#part-9) · [上一篇](./unity-curiosity.md) · [下一篇](./unity-bonus.md) · [实验 Notebook](./notebooks/unity-hands-on.md)

::: info 版本提示
这是 2023 年的社区译稿。原课排行榜和第 7 单元在线对战已停用，实验依赖、报名和证书信息请核对[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)和当前课程页面。
:::

我们了解了 ML-Agents 是什么以及它是如何工作的。我们还研究了我们将要使用的两种环境。现在我们准备好训练我们的智能体了！

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/envs.png" alt="Environments" />

Hub 上的 ML-Agents 部分<strong>仍处于试验阶段</strong>。将来会添加一些功能。但就目前而言，要验证认证过程的实际操作，你只需将经过训练的模型推送到 Hub 上。验证此动手尝试没有最低限度结果。但如果你想获得不错的结果，你可以尝试在下面结果之上：

- 针对 [Pyramids 环境](https://singularite.itch.io/pyramids): 平均奖励 = 1.75
- 针对 [SnowballTarget 环境](https://singularite.itch.io/snowballtarget): 平均奖励 = 一回合 15 或 30 个目标射击。

有关认证过程的更多信息，请查看此部分 👉 [认证流程](./setup-introduction.md#认证过程)

<strong>点击下方开始尝试本次实验</strong> 👇 :

[打开本节 Notebook](./notebooks/unity-hands-on.md)

我们强烈<strong>建议学生使用 Google Colab 进行动手练习</strong>，而不是在个人电脑上运行它们。

通过使用 Google Colab，<strong>你可以专注于学习和实验，而不用担心设置环境的技术问题</strong>。

## 第 5 单元： ML-Agents 简介

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/thumbnail.png" alt="Thumbnail" />

在本 notebook 中， 你将了解 ML-Agents 并训练两个智能体。

- 第一个将学习<strong>将雪球射到生成的目标上</strong>。
- 第二个需要按一个按钮来生成金字塔，然后导航到金字塔，将其打倒，<strong>然后移动到顶部的金砖</strong>。为此，它需要探索其环境，我们将使用一种称为好奇心的技术。

之后，你将能够直接在<strong>浏览器上观看你的智能体运行。</strong>

有关认证过程的更多信息，请查看此部分 👉 [认证流程](./setup-introduction.md#认证过程)

⬇️ <strong>这是您将在本单元结束时实现</strong>的示例。⬇️

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/pyramids.gif" alt="Pyramids" />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/snowballtarget.gif" alt="SnowballTarget" />

### 🎮 环境:

- [Pyramids](https://github.com/Unity-Technologies/ml-agents/blob/main/docs/Learning-Environment-Examples.md#pyramids)
- SnowballTarget

### 📚 RL-库:

- [ML-Agents (HuggingFace 实验版本)](https://github.com/huggingface/ml-agents)

⚠ 我们将使用一个实验版本的 ML-Agents ，你可以将其推送到 Hub 并从 Hub 中加载 Unity ML-Agents 模型。请注意，<strong>你需要安装相同的版本</strong>。

我们会持续提升我们的教程质量，<strong>如果你在本 notebook 中发现了什么问题</strong>请 [在 Github Repo 上提出 issue](https://github.com/huggingface/deep-rl-class/issues)。

## 本 notebook 的目标 🏆

在 notebook 结束后，你将会得到：

- 了解环境库和 <strong>ML-Agents</strong> 的工作原理。
- 能够在 <strong>Unity 环境中训练智能体</strong>。

## 前置准备 🏗️
在进入 notebook 前，你需要：

🔲 📚 <strong>通过阅读第 5 单元内容学习[什么是 ML-Agents 并且他是怎么工作的](./unity-introduction.md)</strong>  🤗

## 让我们训练我们的智能体 🚀

## 设置 GPU  💪

- 为了 <strong>加速智能体的训练，我们将使用 GPU</strong>. 点击 `Runtime > Change Runtime type`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step1.jpg" alt="GPU Step 1" />

- `Hardware Accelerator > GPU`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step2.jpg" alt="GPU Step 2" />

## 克隆仓库并安装依赖 🔽
- 我们需要克隆仓库，该仓库<strong>包含该库的实验版本允许你将训练好的智能体推送到 Hub 上。</strong>

```python
%%capture
# Clone the repository
!git clone --depth 1 --branch hf-integration-save https://github.com/huggingface/ml-agents
```

```python
%%capture
# Go inside the repository and install the package
%cd ml-agents
!pip3 install -e ./ml-agents-envs
!pip3 install -e ./ml-agents
```

## SnowballTarget ⛄

如果你需要回顾一下该环境怎么运行，请查看这部分 👉
https://huggingface.co/deep-rl-course/unit5/snowball-target

### 下载并移动环境 zip 文件到 `./training-envs-executables/linux/`
- 我们的环境的可执行文件在一个 zip 文件中。
- 我们需要下载它并将其放到 `./training-envs-executables/linux/`
- 因为我们使用 colab 所以我们使用 Linux 可执行文件，colab 的机器操作系统是 Ubuntu (linux)

```python
# Here, we create training-envs-executables and linux
!mkdir ./training-envs-executables
!mkdir ./training-envs-executables/linux
```

用 `wget` 从 https://drive.google.com/file/d/1YHHLjyj6gaZ3Gemx1hQgqrPgSS2ZhmB5 下载文件 SnowballTarget.zip。

[在此处](https://bcrf.biochem.wisc.edu/2021/02/05/download-google-drive-files-using-wget/) 查看从 GDrive 下载大文件的完整解决方案

```python
!wget --load-cookies /tmp/cookies.txt "https://docs.google.com/uc?export=download&confirm=$(wget --quiet --save-cookies /tmp/cookies.txt --keep-session-cookies --no-check-certificate 'https://docs.google.com/uc?export=download&id=1YHHLjyj6gaZ3Gemx1hQgqrPgSS2ZhmB5' -O- | sed -rn 's/.*confirm=([0-9A-Za-z_]+).*/\1\n/p')&id=1YHHLjyj6gaZ3Gemx1hQgqrPgSS2ZhmB5" -O ./training-envs-executables/linux/SnowballTarget.zip && rm -rf /tmp/cookies.txt
```

解压 executable.zip 文件

```python
%%capture
!unzip -d ./training-envs-executables/linux/ ./training-envs-executables/linux/SnowballTarget.zip
```

确保你的文件可访问

```python
!chmod -R 755 ./training-envs-executables/linux/SnowballTarget
```

### 定义 SnowballTarget 配置文件
- 在 ML-Agents 中, 你需要在 config.yaml 文件中定义<strong>训练的超参数</strong>。

这里有多种超参数。为了更好了解他们，你应该在[文档](https://github.com/Unity-Technologies/ml-agents/blob/release_20_docs/docs/Training-Configuration-File.md)中检查每个超参数的含义。

你需要在 ./content/ml-agents/config/ppo/ 下创建一个 `SnowballTarget.yaml` 配置文件。

我们将会给你第一版的配置(将其复制粘贴到 `SnowballTarget.yaml file`)，<strong>但你需要优化它</strong>

```yaml
behaviors:
  SnowballTarget:
    trainer_type: ppo
    summary_freq: 10000
    keep_checkpoints: 10
    checkpoint_interval: 50000
    max_steps: 200000
    time_horizon: 64
    threaded: true
    hyperparameters:
      learning_rate: 0.0003
      learning_rate_schedule: linear
      batch_size: 128
      buffer_size: 2048
      beta: 0.005
      epsilon: 0.2
      lambd: 0.95
      num_epoch: 3
    network_settings:
      normalize: false
      hidden_units: 256
      num_layers: 2
      vis_encode_type: simple
    reward_signals:
      extrinsic:
        gamma: 0.99
        strength: 1.0
```

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/snowballfight_config1.png" alt="Config SnowballTarget" />

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/snowballfight_config2.png" alt="Config SnowballTarget" />

作为实验，尽量优化一些其他超参数。Unity 在这里提供了[非常好的文档去解释每一个超参数](https://github.com/Unity-Technologies/ml-agents/blob/main/docs/Training-Configuration-File.md)。

现在你已经创建了配置文件并且理解大部分超参数的含义，我们就准备开始训练我们的智能体了 🔥。

### 训练智能体

为了训练我们的智能体，我们需要去<strong>运行 mlagents-learn 并且选择可执行的环境容器。</strong>

我们定义四个参数：

1. `mlagents-learn <config>`: 超参数配置文件的路径。
2. `--env`: 可执行环境位置。
3. `--run_id`: 为你的训练运行 ID 指定名称。
4. `--no-graphics`: 防止在训练中可视化。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/mlagentslearn.png" alt="MlAgents learn" />

训练模型并且使用 `--resume` 标记在打断情况下继续训练。

> 如果您使用了 `--resume` 参数，第一次运行可能会失败。请尝试重新运行该代码块以跳过错误。

训练将根据你的配置需要 10 至 35 分钟不等。去享受一杯 ☕️吧，你值得拥有它 🤗。

```bash
!mlagents-learn ./config/ppo/SnowballTarget.yaml --env=./training-envs-executables/linux/SnowballTarget/SnowballTarget --run-id="SnowballTarget1" --no-graphics
```

### 将智能体推送到 Hugging Face Hub

- 现在我们已经训练了我们的智能体，我们<strong>准备将它推送到 Hub，以便能够在你的浏览器上可视化播放它🔥。</strong>

为了能够分享你的模型到社区，你需要遵循以下三个步骤：

1️⃣ (如果没有) 创建一个 HF 账号 ➡ https://huggingface.co/join

2️⃣ 登陆, 从网站中获取认证 token。
- 创建一个具有<strong>写权限</strong>的新 token (https://huggingface.co/settings/tokens)

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/create-token.jpg" alt="Create HF Token" />

- 复制 token
- 运行下面单元格代码并粘贴 token

```python
from huggingface_hub import notebook_login

notebook_login()
```

如果你不想使用 Google Colab 或者 Jupyter Notebook，你需要用这行命令替代：`huggingface-cli login` (or `login`)

下面，我们需要运行 `mlagents-push-to-hf`.

然后我们定义四个参数：

1. `--run-id`: 训练运行 ID 的名字。
2. `--local-dir`: 智能体保存位置，写为 results/&lt;run_id&gt;, 这里我的例子是 results/First Training。
3. `--repo-id`: 你想创建或更新Hugging Face repo。 格式是 <你的 huggingface 用户名>/<仓库名>
如果仓库不存在<strong>他会自动创建一个</strong>
4. `--commit-message`: 自动 HF 仓库使用 git 管理，你需要定义提交信息。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/mlagentspushtohub.png" alt="Push to Hub" />

示例：

`!mlagents-push-to-hf  --run-id="SnowballTarget1" --local-dir="./results/SnowballTarget1" --repo-id="ThomasSimonini/ppo-SnowballTarget"  --commit-message="First Push"`

```python
!mlagents-push-to-hf  --run-id= # Add your run id  --local-dir= # Your local dir  --repo-id= # Your repo id  --commit-message= # Your commit message
```

否则，如果一切正常，你应该在过程结束时有这个（但使用不同的 url 😆）：

```
你的模型会被推送到 Hub。你可以在此处查看你的模型： https://huggingface.co/ThomasSimonini/ppo-SnowballTarget
```

它是你模型的链接。它包含一张解释如何使用它的模型卡、你的 Tensorboard 和你的配置文件。<strong>更棒的是它是一个 git 仓库，这意味着你可以有不同的提交，用新的推送更新你仓库，等等。</strong>

但现在最好的部分来了：<strong>可以在线可视化您的智能体 👀。</strong>

### 观看你的智能体 👀

步骤很简单：

1. 记住你的 repo-id

2. 转到这里： https://singularite.itch.io/snowballtarget

3. 运行游戏并且通过右下角按钮进入全屏

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/snowballtarget_load.png" alt="Snowballtarget load" />

1. 步骤 1 ，选择你的模型仓库I，就是你的模型 id(我这里是 ThomasSimonini/ppo-SnowballTarget)。

2. 步骤 2，<strong>选择你想要回放的模型</strong>：
  - 我每隔 500000 时间戳保存一次所以有多个模型。
  - 但如果我们想要最近就选择 `SnowballTarget.onnx`

👉 最好去<strong>尝试不同的模型步骤看智能体的提升。</strong>

不要犹豫，将你的智能体获得的最佳得分的分享到 Discord 上的 #rl-i-made-this 频道中 🔥

现在让我们尝试更有挑战性的环境叫做 Pyramids。

## Pyramids 🏆

### 下载并移动环境 zip 文件到 `./training-envs-executables/linux/`
- 我们的环境的可执行文件在一个 zip 文件中。
- 我们需要下载它并将其放到 `./training-envs-executables/linux/`
- 因为我们使用 colab 所以我们使用 Liunx 可执行文件，colab 的机器操作系统是 Ubuntu (linux)

使用 `wget` 从 https://drive.google.com/uc?export=download&id=1UiFNdKlsH0NTu32xV-giYUEVKV4-vc7H 中下载 Pyramids.zip 文件。[在这里](https://bcrf.biochem.wisc.edu/2021/02/05/download-google-drive-files-using-wget/)查看从 GDrive 下载大文件的完整解决方案。

```python
!wget --load-cookies /tmp/cookies.txt "https://docs.google.com/uc?export=download&confirm=$(wget --quiet --save-cookies /tmp/cookies.txt --keep-session-cookies --no-check-certificate 'https://docs.google.com/uc?export=download&id=1UiFNdKlsH0NTu32xV-giYUEVKV4-vc7H' -O- | sed -rn 's/.*confirm=([0-9A-Za-z_]+).*/\1\n/p')&id=1UiFNdKlsH0NTu32xV-giYUEVKV4-vc7H" -O ./training-envs-executables/linux/Pyramids.zip && rm -rf /tmp/cookies.txt
```

解压它

```python
%%capture
!unzip -d ./training-envs-executables/linux/ ./training-envs-executables/linux/Pyramids.zip
```

确保你的文件可访问

```python
!chmod -R 755 ./training-envs-executables/linux/Pyramids/Pyramids
```

### 修改 PyramidsRND 配置文件
- 与第一个环境不同，Pyramids <strong>是由 Unity 团队制作的</strong>。
- PyramidsRND 配置文件已经存在于 ./content/ml-agents/config/ppo/PyramidsRND.yaml 中。
- 你可能会问为什么 PyramidsRND 中有 “RND”。RND 代表*随机网络蒸馏*，这是一种生成好奇心奖励的方法。如果你想了解更多信息，请参阅我们撰写的有关该技术的文章：https://medium.com/data-from-the-trenches/curiosity-driven-learning-through-random-network-distillation-488ffd8e5938

对于此次训练，我们将修改一项内容：
- 总训练步骤超参数太高，因为我们只需要 100 万次训练步骤就可以达到基准(平均奖励=1.75)。
👉 为此，我们进入 config/ppo/PyramidsRND.yaml，<strong>并将 max_steps 修改为 1000000。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/pyramids-config.png" alt="Pyramids config" />

作为实验，尽量优化一些其他超参数。Unity 在这里提供了[非常好的文档去解释每一个超参数](https://github.com/Unity-Technologies/ml-agents/blob/main/docs/Training-Configuration-File.md)。

我们现在准备好训练我们的智能体了 🔥。

### 训练智能体

训练将根据你的配置需要 30 至 45 分钟不等。去享受一杯 ☕️吧，你值得拥有它 🤗。

```python
!mlagents-learn ./config/ppo/PyramidsRND.yaml --env=./training-envs-executables/linux/Pyramids/Pyramids --run-id="Pyramids Training" --no-graphics
```

### 将智能体推送到 Hugging Face Hub

- 现在我们已经训练了我们的智能体，我们<strong>准备将它推送到 Hub，以便能够在你的浏览器上可视化播放它🔥。</strong>

```bash
!mlagents-push-to-hf  --run-id= # Add your run id  --local-dir= # Your local dir  --repo-id= # Your repo id  --commit-message= # Your commit message
```

### 观看你的智能体👀

Pyramids demo 的临时链接: https://singularite.itch.io/pyramids

### 🎁 奖励内容：为什么不在另一个环境上进行训练？
现在你知道怎么用 MLAgents 训练一个智能体，为什么不尝试另一个环境呢？

MLAgents 提供了18种不同的环境，并且我们用的就是最寻常的一个。最好的学习方法是尝试自己的事情，从中获得乐趣。。

![cover](https://miro.medium.com/max/1400/0*xERdThTRRM2k_U9f.png)

你有 Hugging Face 上当前可用的完整列表 👉 https://github.com/huggingface/ml-agents#the-environments

对于可视化你的智能体示例，临时链接是：https://singularite.itch.io (临时链接，因为我们还将示例放在 Hugging Face Space 上)

目前我们已经整合了：
- [Worm](https://singularite.itch.io/worm) 教<strong>蠕虫爬行</strong>的示例。
- [Walker](https://singularite.itch.io/walker) 教智能体<strong>走向特定目标</strong>的示例。

如果你想加入一些新的示例，请开一个 issue: https://github.com/huggingface/deep-rl-class 🤗

这是今天的全部内容，恭喜完成本章教程！

最好的学习方法是练习和尝试。为什么不尝试另一个环境？ML-Agents 有 18 种不同的环境，但你也可以创建自己的环境，查看文档，玩得开心！

我们第 6 单元见 🔥,

## 保持热爱，奔赴山海 🤗

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit5/hands-on.mdx)
