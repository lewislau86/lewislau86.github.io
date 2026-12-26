---
title: "深度 Q 学习 · 用 DQN 玩 Atari"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit3/hands-on.mdx -->

# 深度 Q 学习 · 用 DQN 玩 Atari

[知识库首页](../index.md) · [全书目录](./index.md#part-6) · [上一篇](./dqn-glossary.md) · [下一篇](./dqn-quiz.md) · [实验 Notebook](./notebooks/dqn-hands-on.md)

::: info 版本提示
这是 2023 年的社区译稿。原课排行榜和第 7 单元在线对战已停用，实验依赖、报名和证书信息请核对[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)和当前课程页面。
:::

现在你已经学习了深度 Q-learning 背后的理论，<strong>你已经准备好训练你的深度 Q-learning 智能体去玩雅达利游戏了</strong>。我们将从太空侵略者开始，但是你可以用在任何你想要的雅达利系列游戏里 🔥。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit4/atari-envs.gif" alt="Environments" />

我们使用的[RL-Baselines-3 Zoo 集成](https://github.com/DLR-RM/rl-baselines3-zoo), 一个深度 Q-learning 的基础版本，没有像双 DQN，竞争DQN 或者优先经验回放的扩展。

同样如果在本次动手尝试后你亲自想了解执行深度 Q-Learning。你一定要看一看 CleanRL 的执行：https://github.com/vwxyzjn/cleanrl/blob/master/cleanrl/dqn_atari.py

为了对此次动手尝试进行认证，你需要把你的训练好的模型推送到 Hub 上并且<strong>获得 >=200 的结果</strong>。

要找到你的结果，去 leaderboaed 里面找你的模型， <strong>其结果=平均奖励-标准差奖励</strong>

关于认证信息的更多过程请查看这个部分 👉 [认证流程](./setup-introduction.md#认证过程)

你可以在这查看进程 👉 https://huggingface.co/spaces/ThomasSimonini/Check-my-progress-Deep-RL-Course

<strong>点击下方开始尝试本次实验</strong> 👇 :

[打开本节 Notebook](./notebooks/dqn-hands-on.md)

## 第 3 单元: 用 RL Baselines3 Zoo 进行深度 Q-learning 来玩雅达利游戏 👾

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit4/thumbnail.jpg" alt="Unit 3 Thumbnail" />

在笔记中，你将使用 [RL Baselines3 Zoo](https://github.com/DLR-RM/rl-baselines3-zoo) ,一个基于 [Stable-Baselines3](https://stable-baselines3.readthedocs.io/en/master/) 的训练框架其可以使用脚本去训练，评估调整超参数图示结果和视频记录，训练一个深度 Q-learning 智能体去玩太空侵略者游戏。

我们使用 [RL-Baselines-3 Zoo 集成, 深度 Q-learning 的原始版本](https://stable-baselines3.readthedocs.io/en/master/modules/dqn.html) 其不包含像双 DQN，竞争 DQN 或者优先级经验回放的扩充。

### 🎮 环境：

- [SpacesInvadersNoFrameskip-v4](https://gymnasium.farama.org/environments/atari/space_invaders/)

你可以在这里查看 Space Invaders 版本之间的区别👉 https://gymnasium.farama.org/environments/atari/space_invaders/#variants

### 📚 RL-库:

- [RL-Baselines3-Zoo](https://github.com/DLR-RM/rl-baselines3-zoo)

## 目标 🏆

在本 notebook 结束，你将会得到：

- 能够对  <strong>RL Baselines3 Zoo 怎么运作</strong>有更深的理解。
- 能够把你训练的智能体和代码推送到 Hub 上并展示一个不错的视频效果和评估分数 🔥。

## 前置准备 🏗️
在进入本笔记前，你需要：

🔲 📚 <strong>[学习 Unit 3 的深度 Q-learning  ](./dqn-introduction.md)</strong>  🤗

我们会持续提升我们的教程质量，如果你在本笔记中发现了什么问题请 [在 Github Repo 上提出 issue](https://github.com/huggingface/deep-rl-class/issues)。

## 让我们训练一个深度 Q-learning 智能体去玩雅达利太空侵略者 👾 并把他上传到 Hub。

我们强烈建议学生<strong>使用 Google Colab 进行动手练习，而不是在个人电脑上运行它们</strong>。

通过使用 Google Colab，<strong>你可以专注于学习和实验，而不用担心设置环境的技术问题</strong>。

为了通过认证过程验证这个动手练习，你需要将你训练过的模型推送到Hub，并且<strong>获得 >= 200 的结果</strong>。

要查找你的结果，请转到排行榜并找到你的模型，<strong>结果 = 平均奖励 - 奖励标准差</strong>

有关认证过程的更多信息，请查看此部分👉 [认证流程](./setup-introduction.md#认证过程)

## 设置 GPU 💪

- 为了 <strong>加速智能体的训练，我们将使用 GPU</strong>. 点击 `Runtime > Change Runtime type`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step1.jpg" alt="GPU Step 1" />

- `Hardware Accelerator > GPU`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step2.jpg" alt="GPU Step 2" />

## 安装 RL-Baselines3 Zoo 和他的依赖 📚

如果你看到`ERROR: pip's dependency resolver does not currently take into account all the packages that are installed.`，<strong>这是正常的，不是一个严重的错误</strong>，这是版本冲突。但我们需要的包已经安装。

```python
# For now we install this update of RL-Baselines3 Zoo
pip install git+https://github.com/DLR-RM/rl-baselines3-zoo@update/hf
```

仅当上面的版本不再存在时，取消注释并安装下面的版本。

```python
#pip install rl_zoo3==2.0.0a9
```

```bash
apt-get install swig cmake ffmpeg
```

为了能够在 Gymnasium 中使用 Atari 游戏，我们需要安装 atari 包。并接受 rom 许可证以下载 rom 文件（游戏文件）。

```python
!pip install gymnasium[atari]
!pip install gymnasium[accept-rom-license]
```

## 创建一个虚拟显示 🔽

在 Notebook 中, 我们需要生成一个回放视频。在 colab 中，<strong>我们需要一个虚拟屏幕去渲染环境</strong>（并记录帧）。

所以参照下面单元格安装相关库并运行虚拟屏幕 🖥

```bash
apt install python-opengl
apt install ffmpeg
apt install xvfb
pip3 install pyvirtualdisplay
```

```python
# 虚拟显示
from pyvirtualdisplay import Display

virtual_display = Display(visible=0, size=(1400, 900))
virtual_display.start()
```

## 训练我们的深度 Q-learning 智能体去玩太空侵略者👾

要用 RL-Baselines3-Zoo 训练智能体，我们仅需做两件事：

1. 创建一个名为`dqn.yml`的超参数配置文件，其中包含我们的训练超参数。

这是一个模板示例：

```
SpaceInvadersNoFrameskip-v4:
  env_wrapper:
    - stable_baselines3.common.atari_wrappers.AtariWrapper
  frame_stack: 4
  policy: 'CnnPolicy'
  n_timesteps: !!float 1e7
  buffer_size: 100000
  learning_rate: !!float 1e-4
  batch_size: 32
  learning_starts: 100000
  target_update_interval: 1000
  train_freq: 4
  gradient_steps: 1
  exploration_fraction: 0.1
  exploration_final_eps: 0.01
  # If True, you need to deactivate handle_timeout_termination
  # in the replay_buffer_kwargs
  optimize_memory_usage: False
```

我们可以看到：
- 使用 `Atari Wrapper` 进行预加载 (缩减帧, 灰度, 堆叠四帧),
- 使用 `CnnPolicy`, 用卷积层加载帧。
- 我们用一千万 `n_timesteps` 训练模型。
- 内存大小 (经验回放) 大小是 100000 ,也就是你保存的经验步数量再次训练智能体。

💡 我的建议是<strong>减少训练的时间步到 1M</strong>，这大概在 P100 的机器上花 90min。 `!nvidia-smi` 命令会显示你的 GPU 运行情况。在一千万步下,他将花 9 个小时 ，这有可能导致 Coblab 超时。这里建议你在你本地的机子（或其他）上面跑代码，只需要点击： `File>Download`。

为了优化超参数，我的建议是聚焦下面三个超参数：
- `learning_rate`
- `buffer_size (Experience Memory size)`
- `batch_size`

经验告诉我们, 你需要<strong>检查文档并理解每个超参数的意义</strong>： https://stable-baselines3.readthedocs.io/en/master/modules/dqn.html#parameters

2. 运行 `train.py` 并把模型保存在 `logs` 文件夹 📁

- 在 `--algo` 后面定义算法，在 `-f` 后面保存模型，在 `-c` 后面是超参数配置。

```bash
python -m rl_zoo3.train --algo ________ --env SpaceInvadersNoFrameskip-v4  -f _________  -c _________
```

#### 参考答案

```bash
python -m rl_zoo3.train --algo dqn  --env SpaceInvadersNoFrameskip-v4 -f logs/ -c dqn.yml
```

## 让我们评估我们的智能体 👀

- RL-Baselines3-Zoo 提供 `enjoy.py` 文件, 一个评估智能体的 python 脚本。在大多数 RL 库中，我们都把评估脚本叫做 `enjoy.py`.
- 让我们用 5000 步评估一下  🔥

```bash
python -m rl_zoo3.enjoy  --algo dqn  --env SpaceInvadersNoFrameskip-v4  --no-render  --n-timesteps _________  --folder logs/
```

#### 参考答案

```bash
python -m rl_zoo3.enjoy  --algo dqn  --env SpaceInvadersNoFrameskip-v4  --no-render  --n-timesteps 5000  --folder logs/
```

## 把我们训练的模型发布在 Hub 上 🚀
现在经过训练后我们得到了不错的分数，我们可以通过以下一行代码将我们训练的模型发布到 Hub 🤗上。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit3/space-invaders-model.gif" alt="Space Invaders model" />

使用 `rl_zoo3.push_to_hub.py`, <strong>你评估记录重演，生成了你智能体的模型卡，并把他推送到了 Hub</strong>。

这边：
- 你可以 <strong>展示我们的工作</strong> 🔥
- 你可以 <strong>可视化你的智能体运行</strong> 👀
- 你可以 <strong>在社区分享一个他人可用的智能体</strong> 💾
- 你可以 <strong>获取 leaderboard 🏆 和你的同学对比查看你的智能体的表现性能</strong> 👉  https://huggingface.co/spaces/huggingface-projects/Deep-Reinforcement-Learning-Leaderboard

为了将你的模型分享到社区，你需要遵循下面步骤：

1️⃣ (如果还没做) 在 HF 创建一个账号 ➡ https://huggingface.co/join

2️⃣ 登录 HF 获取你的认证 token 。
- 创建<strong>带有写权限</strong>的新的 token (https://huggingface.co/settings/tokens)

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/create-token.jpg" alt="Create HF Token" />

- 复制 token
- 运行下面单元格并粘贴 token

```bash
from huggingface_hub import notebook_login # To log to our Hugging Face account to be able to upload models to the Hub.
notebook_login()
!git config --global credential.helper store
```

如果你不想使用 Google Colab 或者 Jupyter Notebook，你需要用这个命令代替：`huggingface-cli login`

3️⃣ 我们现在已经准备好推送你的智能体到 Hub 🤗了 🔥

让我们运行 push_to_hub.py 文件，将我们训练好的代理上传到 Hub。

`--repo-name`：仓库的名称

`-orga`：你的 Hugging Face 用户名

`-f`：训练好的模型文件夹所在位置（在我们的例子中是 `logs`）

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit3/select-id.png" alt="Select Id" />

```bash
python -m rl_zoo3.push_to_hub  --algo dqn  --env SpaceInvadersNoFrameskip-v4  --repo-name _____________________ -orga _____________________ -f logs/
```

#### 参考答案

```bash
python -m rl_zoo3.push_to_hub  --algo dqn  --env SpaceInvadersNoFrameskip-v4  --repo-name dqn-SpaceInvadersNoFrameskip-v4  -orga ThomasSimonini  -f logs/
```

恭喜 🥳 你已经完成训练并上传了你的第一个用 RL-Baselines-3 Zoo 的深度 Q-learning 智能体。上面的脚本已经展示了一个模型仓库的链接像 https://huggingface.co/ThomasSimonini/dqn-SpaceInvadersNoFrameskip-v4。当你点击这个链接，你可以：

- 在右边看见你<strong>智能体的预览</strong>。
- 点击 "Files and versions" 查看所有仓库中的文件。
- 点击 "Use in stable-baselines3" 获取怎么加载模型的代码片段。
- 模型卡 (`README.md` 文件) 描述了模型和你使用的超参数。

底层看，Hub 使用基于 git 的仓库（如果你不知道啥是 git ，别担心）。这意味这你可以更新版本并提升你的智能体模型。

<strong>和你的同伴比较一下结果</strong> 使用 [leaderboard](https://huggingface.co/spaces/huggingface-projects/Deep-Reinforcement-Learning-Leaderboard) 🏆

## 加载一个优秀的训练好的模型 🔥

Stable-Baselines3 团队在 Hub 上<strong>上传了超过 150 给训练好的深度强化学习智能体</strong>。你可以下载并观察他们怎么运行！

你可以在这里找到他们：👉 https://huggingface.co/sb3

一些例子：
- Asteroids: https://huggingface.co/sb3/dqn-AsteroidsNoFrameskip-v4
- Beam Rider: https://huggingface.co/sb3/dqn-BeamRiderNoFrameskip-v4
- Breakout: https://huggingface.co/sb3/dqn-BreakoutNoFrameskip-v4
- Road Runner: https://huggingface.co/sb3/dqn-RoadRunnerNoFrameskip-v4

让我们加载一个智能体去玩 Beam Rider: https://huggingface.co/sb3/dqn-BeamRiderNoFrameskip-v4

```python
<video controls autoplay><source src="https://huggingface.co/sb3/dqn-BeamRiderNoFrameskip-v4/resolve/main/replay.mp4" type="video/mp4"></video>
```

1. 我们使用 `rl_zoo3.load_from_hub` 下载模型, 然后把他放到 `rl_trained` 的新文件夹里

```bash
# Download model and save it into the logs/ folder
python -m rl_zoo3.load_from_hub --algo dqn --env BeamRiderNoFrameskip-v4 -orga sb3 -f rl_trained/
```

2. 让我们运行 5000 步评估一下

```bash
python -m rl_zoo3.enjoy --algo dqn --env BeamRiderNoFrameskip-v4 -n 5000  -f rl_trained/ --no-render
```

为啥不试着训练一下你自己的<strong>深度 Q-learning 智能体去玩 BeamRiderNoFrameskip-v4? 🏆.</strong>

如果你想尝试, 查看链接 https://huggingface.co/sb3/dqn-BeamRiderNoFrameskip-v4#hyperparameters. 这里, <strong>在模型卡里，你会获得训练好的智能体超参数。</strong>

但是找到超参数是一件艰巨的事情，幸运的是，我们将会在下一个奖励单元中展示<strong>怎样使用 Optuna 优化你的超参数 🔥。</strong>

## 一些额外的挑战 🏆

最佳的学习方式就是<strong>亲自尝试</strong>！

在 [Leaderboard](https://huggingface.co/spaces/huggingface-projects/Deep-Reinforcement-Learning-Leaderboard) 你将会找到你的智能体。你能打榜登顶吗？

这里有一份环境列表你可以尝试训练你的智能体：
- BeamRiderNoFrameskip-v4
- BreakoutNoFrameskip-v4
- EnduroNoFrameskip-v4
- PongNoFrameskip-v4

同样，<strong>如果你想要学习自己执行深度 Q-learning</strong>,你一定要看一看 CleanRL 运行过程 https://github.com/vwxyzjn/cleanrl/blob/master/cleanrl/dqn_atari.py

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit4/atari-envs.gif" alt="Environments" />

________________________________________________________________________
恭喜你完成本章!

如果你仍旧对某些部分感到困惑...完全正常！<strong>这对于所有学习 RL 的人都一样</strong>。

在继续下一章之前请花时间<strong>仔细回顾并尝试额外挑战</strong>。这对于稳固基础十分重要。

在下一单元，我们<strong>将要学习 [Optuna](https://optuna.org/)</strong>. 一个深度强化学习中最关键的任务，寻找最优超参数。 Optuna 是一个帮助你进行自动搜索的库

### 这是一个为你👷🏿‍♀️打造的课程

最后，我们希望根据你的反馈不断改进和更新课程。如果你有任何反馈，请填写此表格👉 https://forms.gle/3HgA7bEHwAmmLfwh9

我们一直在努力改进我们的教程，所以<strong>如果你在这个 notebook 中发现了一些问题</strong>，请在 [Github Repo 上提出问题](https://github.com/huggingface/deep-rl-class/issues)。

让我们在奖励单元 2 再见! 🔥

### 保持热爱，奔赴山海 🤗

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit3/hands-on.mdx)
