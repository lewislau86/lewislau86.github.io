---
title: "机器狗 Huggy · 训练机器狗 Huggy"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unitbonus1/train.mdx -->

# 机器狗 Huggy · 训练机器狗 Huggy

[知识库首页](../index.md) · [全书目录](./index.md#part-3) · [上一篇](./huggy-how-huggy-works.md) · [下一篇](./huggy-play.md) · [实验 Notebook](./notebooks/huggy-train.md)

::: info 版本提示
这是 2023 年的社区译稿。原课排行榜和第 7 单元在线对战已停用，实验依赖、报名和证书信息请核对[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)和当前课程页面。
:::

我们强烈<strong>建议学生使用Google Colab进行动手练习</strong>，而不是在个人电脑上运行它们。

通过使用 Google Colab，<strong>你可以专注于学习和实验，而不用担心设置环境的技术问题</strong>。

## 让我们训练 Huggy 🐶

<strong>要开始训练 Huggy ，请单击“在 Colab 中打开”按钮</strong> 👇：

[打开本节 Notebook](./notebooks/huggy-train.md)

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit2/thumbnail.png" alt="Bonus Unit 1Thumbnail" />

在本 notebook 中，我们将通过<strong>教 Huggy 狗拿起棍子然后直接在浏览器中玩它</strong>来巩固我们在第一个单元中学到的知识

⬇️ 这是<strong>你将在本单元结束时实现的示例。</strong> ⬇️（启动 ▶ 以查看）

```python
%%html
<video controls="None" autoplay="None"><source src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/huggy.mp4" type="video/mp4"></video>
```

### 环境🎮

-  Huggy 狗， [Thomas Simonini](https://twitter.com/ThomasSimonini) 基于 [Puppo The Corgi](https://blog.unity.com/technology/puppo-the-corgi-cuteness-overload-with-the-unity-ml-agents-toolkit)创建的环境

### 使用的库📚

- [MLAgents（Hugging Face 版本）](https://github.com/huggingface/ml-agents)

我们一直在努力改进我们的教程，所以<strong>如果你在此 Notebook 中发现一些问题</strong>，请[在 Github Repo 上打开一个 issue](https://github.com/huggingface/deep-rl-class/issues)。

## 本章的目标 🏆

在本章的末尾，你将：

- 了解<strong>用于训练 Huggy 的状态空间、动作空间和奖励函数</strong>。
- <strong>训练你自己的 Huggy</strong> 来拿棍子。
- 能够直接在<strong>浏览器中与训练有素的 Huggy 一起玩</strong>。

## 前置条件🏗️

在深入研究该章节之前，你需要：

🔲 📚 <strong>通过第 1 单元了解强化学习的基础</strong>（MC、TD、奖励假设...）

🔲 📚 <strong>通过奖励单元 1 阅读 Huggy 的介绍</strong>

## 设置 GPU 💪
- 为了<strong>加速智能体的训练，我们将使用 GPU</strong>。为此，请点击 `Runtime > Change Runtime type`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step1.jpg" alt="GPU Step 1" />

-`Hardware Accelerator > GPU`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step2.jpg" alt="GPU Step 2" />

## 克隆仓库并安装依赖项🔽

- 我们需要克隆仓库，它<strong>包含允许你将训练有素的代理推送到 Hub 的实验版本。</strong>

```bash
# 克隆这个特定的仓库（可能需要 3 分钟）
git clone https://github.com/huggingface/ml-agents/
```

```bash
# 进入存储库并安装包（可能需要 3 分钟）
%cd ml-agents
pip3 install -e ./ml-agents-envs
pip3 install -e ./ml-agents
```

## 下载并将环境压缩文件移动到 `./trained-envs-executables/linux/` 下

- 我们的环境可执行文件位于一个压缩文件中。
- 我们需要下载它并将其放置到`./trained-envs-executables/linux/` 位置下

```bash
mkdir ./trained-envs-executables
mkdir ./trained-envs-executables/linux
```

```bash
!wget --load-cookies /tmp/cookies.txt "https://docs.google.com/uc?export=download&confirm=$(wget --quiet --save-cookies /tmp/cookies.txt --keep-session-cookies --no-check-certificate 'https://docs.google.com/uc?export=download&id=1zv3M95ZJTWHUVOWT6ckq_cm98nft8gdF' -O- | sed -rn 's/.*confirm=([0-9A-Za-z_]+).*/\1\n/p')&id=1zv3M95ZJTWHUVOWT6ckq_cm98nft8gdF" -O ./trained-envs-executables/linux/Huggy.zip && rm -rf /tmp/cookies.txt
```

使用 `wget` 从 https://drive.google.com/uc?export=download&id=1zv3M95ZJTWHUVOWT6ckq_cm98nft8gdF 下载文件 Huggy.zip。查看在  GDrive 中完整方案并在此处[下载大文件](https://bcrf.biochem.wisc.edu/2021/02/05/download-google-drive-files-using-wget/)

```bash
%%capture
unzip -d ./trained-envs-executables/linux/ ./trained-envs-executables/linux/Huggy.zip
```

确保你的文件可访问

```bash
chmod -R 755 ./trained-envs-executables/linux/Huggy
```

## 让我们回顾一下这个环境是如何工作的

### 状态空间： Huggy 感知的内容。

 Huggy 不会“看到”他的环境。相反，我们向他提供有关环境的信息：

- 目标（摇杆）位置
- 自己和目标之间的相对位置
- 他腿的方向。

鉴于所有这些信息， Huggy <strong>可以决定接下来要采取什么行动来实现他的目标</strong>。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/huggy.jpg" alt="Huggy" />

### 动作空间： Huggy 可以做什么动作

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/huggy-action.jpg" alt="Huggy action" />

<strong>关节电机驱动抱腿</strong>。这意味着为了达到目标， Huggy 需要<strong>学会正确地旋转每条腿的关节马达，这样他才能移动</strong>。

### 奖励函数

奖励函数的设计是为了让 <strong>Huggy 实现他的目标</strong>：拿到棍子。

请记住，强化学习的基础之一是*奖励假设*：目标可以描述为<strong>预期累积奖励</strong>的最大化。

在这里，我们的目标是 Huggy <strong>朝着棍子走去，但不要旋转太多</strong>。因此，我们的奖励函数必须转化为这个目标。

我们的奖励函数：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/reward.jpg" alt="Huggy reward function" />

- *定向奖励*：我们<strong>奖励他接近目标</strong>。
- *时间惩罚*：在每个动作中给予的固定时间惩罚，以<strong>迫使他尽快到达棍子</strong>。
- *旋转惩罚*：如果 Huggy 旋转太多并且转得太快，我们会对 Huggy 进行惩罚。
- *达到目标奖励*：我们奖励 Huggy <strong>达到目标</strong>。

## 检查 Huggy 配置文件

- 在 ML-Agents 中，你将<strong>训练超参数定义到 config.yaml 文件中。</strong>

- 对于本笔记本的范围，我们不打算修改超参数，但如果你想尝试作为实验，你还应该尝试修改其他一些超参数，Unity 提供了非常好的文档，在这里解释了它们中的每一个] （https://github.com/Unity-Technologies/ml-agents/blob/main/docs/Training-Configuration-File.md）。

- <strong>如果你想修改超参数</strong>，在Google Colab notebook中，你可以点击这里打开config.yaml: `/content/ml-agents/config/ppo/Huggy.yaml`

我们现在准备好训练我们的智能体🔥。

## 训练我们的智能体

要训​​练我们的智能体，我们只需要<strong>启动 mlagents-learn 并选择包含环境的可执行文件。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/mllearn.png" alt="ml learn function" />

使用 ML 智能体，我们运行一个训练脚本。我们定义了四个参数：

1. `mlagents-learn <config>`：超参数配置文件所在路径。
2. `--env`：环境可执行文件所在的位置。
3. `--run_id`：你要为训练运行 ID 指定的名称。
4. `--no-graphics`：在训练期间不启动可视化。

训练模型并使用 `--resume` 标志在中断的情况下继续训练。

> 第一次使用 `--resume` 会失败，尝试再次运行该块以绕过错误。

训练将需要 30 到 45 分钟，具体取决于你的机器（不要忘记<strong>设置 GPU</strong>），去喝个咖啡☕️放松一下🤗。

```bash
mlagents-learn ./config/ppo/Huggy.yaml --env=./trained-envs-executables/linux/Huggy/Huggy --run-id="Huggy" --no-graphics
```

## 将智能体推送到🤗 Hub

- 现在我们已经训练了我们的智能体，我们<strong>准备将其推送到 Hub，以便能够在你的浏览器上与 Huggy 一起玩🔥。</strong>

为了能够与社区共享你的模型，还需要执行三个步骤：

1️⃣（如果尚未完成）创建一个 HF 帐户 ➡ https://huggingface.co/join

2️⃣ 登录，然后，你需要存储来自 Hugging Face 网站的身份验证 token。
- 创建一个新 token（https://huggingface.co/settings/tokens）<strong>具有写入权限</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/create-token.jpg" alt="Create HF Token" />

- 复制 token
- 运行下面的单元格并粘贴 token

```python
from huggingface_hub import notebook_login

notebook_login()
```

如果你不想使用 Google Colab 或 Jupyter Notebook，则需要改用此命令：`huggingface-cli login`
然后，我们只需要运行 mlagents-push-to-hf 即可。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/mlpush.png" alt="ml learn function" />

我们定义了 4 个参数：

1. `--run-id`：训练运行id的名称。
2. `--local-dir`：代理的保存位置，它是 results/&lt;run_id&gt;，所以在我的例子中是 results/First Training。
3. `--repo-id`：你要创建或更新的 Hugging Face 存储库的名称。总是`用户名/仓库名`
如果回购不存在<strong>它将自动创建</strong>
4. `--commit-message`：由于 HF 存储库是 git 存储库，因此你需要定义提交消息。

```bash
mlagents-push-to-hf --run-id="HuggyTraining" --local-dir="./results/Huggy" --repo-id="ThomasSimonini/ppo-Huggy" --commit-message="Huggy"
```

否则，如果一切正常，你应该在过程结束时有这个（但使用不同的 url 😆）：

```
Your model is pushed to the hub. You can view your model here: https://huggingface.co/ThomasSimonini/ppo-Huggy
```

它是你的模型存储库的链接。存储库包含一个模型卡，解释如何使用模型、你的 Tensorboard 日志和你的配置文件。 <strong>很棒的是它是一个 git 存储库，这意味着你可以进行不同的提交、使用新推送更新你的存储库、打开 Pull Requests 等。</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/modelcard.png" alt="ml learn function" />

但现在最好的是：<strong>能够在线玩 Huggy 👀。</strong>

## 和你的 Huggy 一起玩 🐕

这一步最简单：

- 在浏览器中打开游戏 Huggy ：https://singularite.itch.io/huggy

- 点击玩我的 Huggy 模型

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/load-huggy.jpg" alt="load-huggy" />

1. 在第 1 步中，选择你的模型存储库，即模型 ID（在我的例子中是 ThomasSimonini/ppo-Huggy）。

2. 在第 2 步中，<strong>选择你要重播的模型</strong>：
  - 我有多个，因为我们每 500000 个时间步保存一个模型。
  - 但因为我想要更新的，所以我选择 `Huggy.onnx`

👉很棒的是<strong>尝试使用不同的模型步骤来查看代理的改进。</strong>

恭喜你完成了这个奖励单元！

你现在可以坐下来享受和你的 Huggy 🐶 一起玩耍的乐趣了。并且不要 <strong>忘记通过与你的朋友分享 Huggy 来传播热爱 🤗</strong>。如果你在社交媒体上分享它，<strong>请声明我们@huggingface 和我@simoninithomas</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/huggy-cover.jpeg" alt="Huggy cover" />

## 保持热爱，奔赴山海🤗

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unitbonus1/train.mdx)
