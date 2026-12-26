---
title: "策略梯度 · 用 PyTorch 实现 REINFORCE"
pageClass: deep-rl-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 units/zh-CN/unit4/hands-on.mdx -->

# 策略梯度 · 用 PyTorch 实现 REINFORCE

[知识库首页](../index.md) · [全书目录](./index.md#part-8) · [上一篇](./policy-pg-theorem.md) · [下一篇](./policy-quiz.md) · [实验 Notebook](./notebooks/policy-hands-on.md)

::: info 版本提示
这是 2023 年的社区译稿。原课排行榜和第 7 单元在线对战已停用，实验依赖、报名和证书信息请核对[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)和当前课程页面。
:::

现在我们已经学习了强化算法背后的理论，<strong>你已经准备好用 PyTorch 编写你的强化算法智能体了</strong>。并且你会用 CartPole-v1 和 PixelCopter 来测试其鲁棒性。

你可以针对更高级的环境来迭代并改进这个实现。

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/envs.gif" alt="Environments" />

为了通过认证过程中的实践验证，你需要将训练好的模型推送到 Hub 上。

- `Cartpole-v1` 的结果 >= 350。
- `PixelCopter` 的结果 >= 5。

要查看你的结果，请转到 leaderboard 并找到你的模型，<strong>结果=平均奖励-奖励的标准差</strong>。<strong>如果在 leaderboard 上找不到你的模型，请转到页面底部并单击刷新按钮。</strong>

<strong>如果你找不到你的模型，请转到页面底部并单击刷新按钮。</strong>

更多关于认证过程，点击这一部分 👉 [认证流程](./setup-introduction.md#认证过程)

并且你可以在这里检查你的过程 👉 https://huggingface.co/spaces/ThomasSimonini/Check-my-progress-Deep-RL-Course

<strong>点击打开下方按键开始</strong> 👇 :

[打开本节 Notebook](./notebooks/policy-hands-on.md)

我们强烈建议学生<strong>使用 Google Colab 进行动手练习，而不是在个人电脑上运行它们</strong>。

通过使用 Google Colab，<strong>你可以专注于学习和实验，而不用担心设置环境的技术问题</strong>。

## 第 4 单元: 用 PyTorch 编写你的第一个深度强化学习算法：强化算法，并测试他的鲁棒性 💪

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/thumbnail.png" alt="thumbnail" />

在本 notebook 中, 你将从头开始编写你的第一个深度强化学习算法：强化算法（也称为蒙特卡洛策略梯度）。

强化算法是一种*基于策略的方法*，一种深度强化学习算法，试图直接优化策略而不使用动作值函数。

更精确地说，强化算法是*基于策略的梯度方法*，是*基于策略的方法*的一个子类，旨在通过使用梯度上升估计最优策略的权重来直接优化策略。

为了测试其鲁棒性，我们将在两个不同的简单环境中进行训练：
- Cartpole-v1
- PixelcopterEnv

⬇️ 以下是此 notebook 结束时你将能够实现的示例。⬇️

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/envs.gif" alt="Environments" />

### 🎮 环境：

- [CartPole-v1](https://www.gymlibrary.dev/environments/classic_control/cart_pole/)
- [PixelCopter](https://pygame-learning-environment.readthedocs.io/en/latest/user/games/pixelcopter.html)

### 📚 RL-库:

- Python
- PyTorch

我们会持续提升我们的教程质量，如果你在 notebook 中发现了什么问题请 [在 Github Repo 上提出 issue](https://github.com/huggingface/deep-rl-class/issues)。

## 目标 🏆

在 notebook 结束，你将会得到：

- 能够<strong>使用 PyTorch 从头开始编写强化算法</strong>。
- 能够使用<strong>简单的环境测试你的智能体的鲁棒性</strong>。
- 能够将<strong>你训练的智能体推送到 Hub</strong>，并提供一个漂亮的视频回放和评估得分。🔥

## 前置准备 🏗️

在进入 notebook 前，你需要：

🔲 📚 [学习第 4 单元的策略梯度](./policy-introduction.md)

## 让我们从头开始编写一个强化学习算法 🔥

## 建议 💡

最好将这个 colab 复制到你的 Google Drive 中运行，这样如果<strong>它超时了</strong>，你仍然可以在你的 Google Drive 中保存已保存的笔记本，而不需要重新开始。

要做到这一点，你可以使用 `Ctrl + S` 或 `File > Save a copy in Google Drive`。

## 设置 GPU 💪

- 为了 <strong>加速智能体的训练，我们将使用 GPU</strong>. 点击 `Runtime > Change Runtime type`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step1.jpg" alt="GPU Step 1" />

- `Hardware Accelerator > GPU`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step2.jpg" alt="GPU Step 2" />

## 创建一个虚拟显示 🖥

在 Notebook 中, 我们需要生成一个回放视频。在 colab 中，<strong>我们需要一个虚拟屏幕去渲染环境</strong>（并记录帧）。

所以参照下面单元格安装相关库并运行虚拟屏幕 🖥

```python
%%capture
!apt install python-opengl
!apt install ffmpeg
!apt install xvfb
!pip install pyvirtualdisplay
!pip install pyglet==1.5.1
```

```python
# Virtual display
from pyvirtualdisplay import Display

virtual_display = Display(visible=0, size=(1400, 900))
virtual_display.start()
```

## 安装依赖 🔽

第一步是安装依赖，我们将会安装多个依赖：

- `gym`
- `gym-games`: 使用 PyGame 制作的额外 gym 环境。
- `huggingface_hub`: Hub 是一个中心化的平台，任何人都可以在其中分享和探索模型和数据集。它提供版本控制、度量、可视化等功能，使你能够轻松地与他人合作。

你可能想知道为什么我们安装了 gym 而不是更近的 gymnasium 版本？<strong>因为我们使用的 gym-games 还没有与 gymnasium 更新</strong>。

你会在这里遇到的差异：
- 在 `gym` 中，我们没有 `terminated` 和 `truncated`，只有 `done`。
- 在 `gym` 中，使用 `env.step()` 返回 `state, reward, done, info`

你可以在这里了解有关 Gym 和 Gymnasium 之间差异的更多信息👉 https://gymnasium.farama.org/content/migration-guide/

你可以在这里看到所有的可用的强化学习模型 👉 https://huggingface.co/models?other=reinforce

并且你在这里可以找到所有的深度强化学习模型 👉 https://huggingface.co/models?pipeline_tag=reinforcement-learning

```bash
!pip install -r https://raw.githubusercontent.com/huggingface/deep-rl-class/main/notebooks/unit4/requirements-unit4.txt
```

## 导入包 📦

除了导入安装过的库，我们同样要导入：

- `imageio`: 一个帮助我们生成视频回放的库

```python
import numpy as np

from collections import deque

import matplotlib.pyplot as plt
%matplotlib inline

# PyTorch
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.distributions import Categorical

# Gym
import gym
import gym_pygame

# Hugging Face Hub
from huggingface_hub import notebook_login # To log to our Hugging Face account to be able to upload models to the Hub.
import imageio
```

## 检查一下 GPU

- 让我们查看一下我们有没有 GPU
- 如果有则可以看见 `device:cuda0`

```python
device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
```

```python
print(device)
```

现在我们已经准备好强化学习的算法了 🔥

## 第一个智能体：使用 CartPole-v1 🤖

## 创建 CartPole 环境并理解它怎么运行的

### [环境 🎮](https://www.gymlibrary.dev/environments/classic_control/cart_pole/)

### 为什么使用像 CartPole-v1 这样简单的环境?

如 [强化学习技巧和技巧](https://stable-baselines3.readthedocs.io/en/master/guide/rl_tips.html) 中所述，当你从头开始实现你的智能体时，你需要确保它<strong>在简单环境中可以正确工作并找到易于出错的地方，然后再深入进行</strong>。因为在简单环境中发现错误将更容易。

> 尝试在玩具问题上有一些“生命的迹象”

> 通过在越来越困难的环境中运行来验证实现（可以将结果与 RL zoo 进行比较）。你通常需要运行超参数优化才能进行这一步。

### CartPole-v1环境

> 一个杆通过一个未激活的关节连接到一个小车上，小车沿着无摩擦轨道移动。将挂钩置于车上并通过在车的左右方向上施加力来保持杆的平衡。

因此，我们从 CartPole-v1 开始。目标是向左或向右推车，<strong>以便杆保持平衡</strong>。

如果以下任一条件成立，本轮片段就会结束：
- 杆的角度大于 ±12°
- 车的位置大于 ±2.4
- 本轮回合的持续时间大于 500

每个时间步，如果杆保持在平衡状态，则我们获得 +1 的奖励💰。

```python
env_id = "CartPole-v1"
# Create the env
env = gym.make(env_id)

# Create the evaluation env
eval_env = gym.make(env_id)

# Get the state space and action space
s_size = env.observation_space.shape[0]
a_size = env.action_space.n
```

```python
print("_____OBSERVATION SPACE_____ \n")
print("The State Space is: ", s_size)
print("Sample observation", env.observation_space.sample())  # Get a random observation
```

```python
print("\n _____ACTION SPACE_____ \n")
print("The Action Space is: ", a_size)
print("Action Space Sample", env.action_space.sample())  # Take a random action
```

## 让我们建立强化算法结构

这个过程基于以下三个过程：This implementation is based on three implementations:
- [PyTorch 官方强化学习示例](https://github.com/pytorch/examples/blob/main/reinforcement_learning/reinforce.py)
- [Udacity 强化算法](https://github.com/udacity/deep-reinforcement-learning/blob/master/reinforce/REINFORCE.ipynb)
- [Chris1nexus 改进的集成](https://github.com/huggingface/deep-rl-class/pull/95)

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/reinforce.png" alt="Reinforce" />

所以我们想要：
- 两个全连接层（fc1 和 fc2）。
- 使用 ReLU 作为 fc1 的激活函数
- 使用 Softmax 来输出动作的概率分布

```python
class Policy(nn.Module):
    def __init__(self, s_size, a_size, h_size):
        super(Policy, self).__init__()
        # Create two fully connected layers



    def forward(self, x):
        # Define the forward pass
        # state goes to fc1 then we apply ReLU activation function

        # fc1 outputs goes to fc2

        # We output the softmax

    def act(self, state):
        """
        Given a state, take action
        """
        state = torch.from_numpy(state).float().unsqueeze(0).to(device)
        probs = self.forward(state).cpu()
        m = Categorical(probs)
        action = np.argmax(m)
        return action.item(), m.log_prob(action)
```

### 参考答案

```python
class Policy(nn.Module):
    def __init__(self, s_size, a_size, h_size):
        super(Policy, self).__init__()
        self.fc1 = nn.Linear(s_size, h_size)
        self.fc2 = nn.Linear(h_size, a_size)

    def forward(self, x):
        x = F.relu(self.fc1(x))
        x = self.fc2(x)
        return F.softmax(x, dim=1)

    def act(self, state):
        state = torch.from_numpy(state).float().unsqueeze(0).to(device)
        probs = self.forward(state).cpu()
        m = Categorical(probs)
        action = np.argmax(m)
        return action.item(), m.log_prob(action)
```

我犯了一个错误，你能找到他在那里吗？

- 为了找到错误，让我们进行一下前向传播：

```python
debug_policy = Policy(s_size, a_size, 64).to(device)
debug_policy.act(env.reset())
```

- 这里我们看到错误显示为 `ValueError: The value argument to log_prob must be a Tensor`

- 这意味着 `m.log_prob(action)` 中的 `action` 必须是一个 Tensor <strong>但它不是。</strong>

- 你知道为什么吗？检查 act 函数并尝试找出原因。

建议 💡: 这个实现中有些问题。记住，我们在 act 函数中 <strong>想要从动作的概率分布中采样一个动作。</strong>

### (真) 参考答案

```python
class Policy(nn.Module):
    def __init__(self, s_size, a_size, h_size):
        super(Policy, self).__init__()
        self.fc1 = nn.Linear(s_size, h_size)
        self.fc2 = nn.Linear(h_size, a_size)

    def forward(self, x):
        x = F.relu(self.fc1(x))
        x = self.fc2(x)
        return F.softmax(x, dim=1)

    def act(self, state):
        state = torch.from_numpy(state).float().unsqueeze(0).to(device)
        probs = self.forward(state).cpu()
        m = Categorical(probs)
        action = m.sample()
        return action.item(), m.log_prob(action)
```

通过使用 CartPole ，我们更容易调试，因为<strong>我们知道错误来自于我们的集成，而不是我们简单的环境</strong>。

- 由于<strong>我们想要从动作的概率分布中采用一个动作</strong>，我们就不能使用  `action = np.argmax(m)` 因为它总会输出概率最高的动作。

- 我们需要从概率分布 P(.|s) 采样来替代 `action = m.sample()` 。

### 让我们构建强化训练算法
下面是强化算法的伪代码：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/pg_pseudocode.png" alt="Policy gradient pseudocode" />

- 当我们计算回报 Gt（第 6 行）时，我们可以看到我们计算了<strong>从时间步 t 开始的折扣奖励总和</strong>。

- 为什么？因为我们的策略应该只基于后果强化行动：因此，在执行行动之前获得的奖励是无用的（因为它们不是因为行动而获得的），<strong>只有在行动之后获得的奖励才是有意义的</strong>。

- 在编码之前，你应该阅读本节[不要让过去分散你的注意力](https://spinningup.openai.com/en/latest/spinningup/rl_intro3.html#don-t-let-the-past-distract-you)，其中解释了为什么我们使用回报逐步策略梯度。

我们使用由 [Chris1nexus](https://github.com/Chris1nexus) 编写的一种有趣的技术来<strong>高效地计算每个时间步的回报</strong>。注释解释了该过程。还可以[检查 PR 解释](https://github.com/huggingface/deep-rl-class/pull/95)
但总的来说，我们的想法是<strong>高效地计算每个时间步的回报</strong>。

第二个问题是，为什么要<strong>最小化损失</strong>？我们不是在讲梯度上升吗，而不是梯度下降吗？

- 我们想要最大化效用函数 $J(\theta)$ ，但在 PyTorch 和 TensorFlow 中，最好<strong>最小化目标函数</strong>。
    - 假设我们想在某个时间步强化动作 3。在训练此动作 P 之前，为 0.25。
    - 所以我们想修改 $theta$，使得 $\pi_\theta(a_3|s; \theta) > 0.25$
    - 因为所有 P 必须总和为 1，max $pi_\theta(a_3|s; \theta)$ 将<strong>减小其他动作概率。</strong>
    - 因此，我们应该告诉 PyTorch <strong>最小化 $1-\pi_\theta(a_3|s; \theta)$。</strong>
    - 此损失函数在 $\pi_\theta(a_3|s; \theta)$ 接近 1 时趋近于 0。
    - 因此，我们鼓励梯度最大化 $\pi_\theta(a_3|s; \theta)$

```python
def reinforce(policy, optimizer, n_training_episodes, max_t, gamma, print_every):
    # Help us to calculate the score during the training
    scores_deque = deque(maxlen=100)
    scores = []
    # Line 3 of pseudocode
    for i_episode in range(1, n_training_episodes+1):
        saved_log_probs = []
        rewards = []
        state = # TODO: reset the environment
        # Line 4 of pseudocode
        for t in range(max_t):
            action, log_prob = # TODO get the action
            saved_log_probs.append(log_prob)
            state, reward, done, _ = # TODO: take an env step
            rewards.append(reward)
            if done:
                break
        scores_deque.append(sum(rewards))
        scores.append(sum(rewards))

        # Line 6 of pseudocode: calculate the return
        returns = deque(maxlen=max_t)
        n_steps = len(rewards)
        # Compute the discounted returns at each timestep,
        # as the sum of the gamma-discounted return at time t (G_t) + the reward at time t

        # In O(N) time, where N is the number of time steps
        # (this definition of the discounted return G_t follows the definition of this quantity
        # shown at page 44 of Sutton&Barto 2017 2nd draft)
        # G_t = r_(t+1) + r_(t+2) + ...

        # Given this formulation, the returns at each timestep t can be computed
        # by re-using the computed future returns G_(t+1) to compute the current return G_t
        # G_t = r_(t+1) + gamma*G_(t+1)
        # G_(t-1) = r_t + gamma* G_t
        # (this follows a dynamic programming approach, with which we memorize solutions in order
        # to avoid computing them multiple times)

        # This is correct since the above is equivalent to (see also page 46 of Sutton&Barto 2017 2nd draft)
        # G_(t-1) = r_t + gamma*r_(t+1) + gamma*gamma*r_(t+2) + ...


        ## Given the above, we calculate the returns at timestep t as:
        #               gamma[t] * return[t] + reward[t]
        #
        ## We compute this starting from the last timestep to the first, in order
        ## to employ the formula presented above and avoid redundant computations that would be needed
        ## if we were to do it from first to last.

        ## Hence, the queue "returns" will hold the returns in chronological order, from t=0 to t=n_steps
        ## thanks to the appendleft() function which allows to append to the position 0 in constant time O(1)
        ## a normal python list would instead require O(N) to do this.
        for t in range(n_steps)[::-1]:
            disc_return_t = (returns[0] if len(returns)>0 else 0)
            returns.appendleft(    ) # TODO: complete here

        ## standardization of the returns is employed to make training more stable
        eps = np.finfo(np.float32).eps.item()

        ## eps is the smallest representable float, which is
        # added to the standard deviation of the returns to avoid numerical instabilities
        returns = torch.tensor(returns)
        returns = (returns - returns.mean()) / (returns.std() + eps)

        # Line 7:
        policy_loss = []
        for log_prob, disc_return in zip(saved_log_probs, returns):
            policy_loss.append(-log_prob * disc_return)
        policy_loss = torch.cat(policy_loss).sum()

        # Line 8: PyTorch prefers gradient descent
        optimizer.zero_grad()
        policy_loss.backward()
        optimizer.step()

        if i_episode % print_every == 0:
            print('Episode {}\tAverage Score: {:.2f}'.format(i_episode, np.mean(scores_deque)))

    return scores
```

#### 参考答案

```python
def reinforce(policy, optimizer, n_training_episodes, max_t, gamma, print_every):
    # Help us to calculate the score during the training
    scores_deque = deque(maxlen=100)
    scores = []
    # Line 3 of pseudocode
    for i_episode in range(1, n_training_episodes + 1):
        saved_log_probs = []
        rewards = []
        state = env.reset()
        # Line 4 of pseudocode
        for t in range(max_t):
            action, log_prob = policy.act(state)
            saved_log_probs.append(log_prob)
            state, reward, done, _ = env.step(action)
            rewards.append(reward)
            if done:
                break
        scores_deque.append(sum(rewards))
        scores.append(sum(rewards))

        # Line 6 of pseudocode: calculate the return
        returns = deque(maxlen=max_t)
        n_steps = len(rewards)
        # Compute the discounted returns at each timestep,
        # as
        #      the sum of the gamma-discounted return at time t (G_t) + the reward at time t
        #
        # In O(N) time, where N is the number of time steps
        # (this definition of the discounted return G_t follows the definition of this quantity
        # shown at page 44 of Sutton&Barto 2017 2nd draft)
        # G_t = r_(t+1) + r_(t+2) + ...

        # Given this formulation, the returns at each timestep t can be computed
        # by re-using the computed future returns G_(t+1) to compute the current return G_t
        # G_t = r_(t+1) + gamma*G_(t+1)
        # G_(t-1) = r_t + gamma* G_t
        # (this follows a dynamic programming approach, with which we memorize solutions in order
        # to avoid computing them multiple times)

        # This is correct since the above is equivalent to (see also page 46 of Sutton&Barto 2017 2nd draft)
        # G_(t-1) = r_t + gamma*r_(t+1) + gamma*gamma*r_(t+2) + ...

        ## Given the above, we calculate the returns at timestep t as:
        #               gamma[t] * return[t] + reward[t]
        #
        ## We compute this starting from the last timestep to the first, in order
        ## to employ the formula presented above and avoid redundant computations that would be needed
        ## if we were to do it from first to last.

        ## Hence, the queue "returns" will hold the returns in chronological order, from t=0 to t=n_steps
        ## thanks to the appendleft() function which allows to append to the position 0 in constant time O(1)
        ## a normal python list would instead require O(N) to do this.
        for t in range(n_steps)[::-1]:
            disc_return_t = returns[0] if len(returns) > 0 else 0
            returns.appendleft(gamma * disc_return_t + rewards[t])

        ## standardization of the returns is employed to make training more stable
        eps = np.finfo(np.float32).eps.item()
        ## eps is the smallest representable float, which is
        # added to the standard deviation of the returns to avoid numerical instabilities
        returns = torch.tensor(returns)
        returns = (returns - returns.mean()) / (returns.std() + eps)

        # Line 7:
        policy_loss = []
        for log_prob, disc_return in zip(saved_log_probs, returns):
            policy_loss.append(-log_prob * disc_return)
        policy_loss = torch.cat(policy_loss).sum()

        # Line 8: PyTorch prefers gradient descent
        optimizer.zero_grad()
        policy_loss.backward()
        optimizer.step()

        if i_episode % print_every == 0:
            print("Episode {}\tAverage Score: {:.2f}".format(i_episode, np.mean(scores_deque)))

    return scores
```

##  训练他
- 我们现在已经准备好训练智能体了。
- 首先，我们定义一个变量包含所有超参数。
- 你可以更改训练参数（应该更改 😉）

```python
cartpole_hyperparameters = {
    "h_size": 16,
    "n_training_episodes": 1000,
    "n_evaluation_episodes": 10,
    "max_t": 1000,
    "gamma": 1.0,
    "lr": 1e-2,
    "env_id": env_id,
    "state_space": s_size,
    "action_space": a_size,
}
```

```python
# Create policy and place it to the device
cartpole_policy = Policy(
    cartpole_hyperparameters["state_space"],
    cartpole_hyperparameters["action_space"],
    cartpole_hyperparameters["h_size"],
).to(device)
cartpole_optimizer = optim.Adam(cartpole_policy.parameters(), lr=cartpole_hyperparameters["lr"])
```

```python
scores = reinforce(
    cartpole_policy,
    cartpole_optimizer,
    cartpole_hyperparameters["n_training_episodes"],
    cartpole_hyperparameters["max_t"],
    cartpole_hyperparameters["gamma"],
    100,
)
```

## 定义评估方法 📝
- 这里我们定义我们将要测试我们的强化智能体的评估方法。

```python
def evaluate_agent(env, max_steps, n_eval_episodes, policy):
    """
    Evaluate the agent for ``n_eval_episodes`` episodes and returns average reward and std of reward.
    :param env: The evaluation environment
    :param n_eval_episodes: Number of episode to evaluate the agent
    :param policy: The Reinforce agent
    """
    episode_rewards = []
    for episode in range(n_eval_episodes):
        state = env.reset()
        step = 0
        done = False
        total_rewards_ep = 0

        for step in range(max_steps):
            action, _ = policy.act(state)
            new_state, reward, done, info = env.step(action)
            total_rewards_ep += reward

            if done:
                break
            state = new_state
        episode_rewards.append(total_rewards_ep)
    mean_reward = np.mean(episode_rewards)
    std_reward = np.std(episode_rewards)

    return mean_reward, std_reward
```

## 评估我们的智能体 📈

```python
evaluate_agent(
    eval_env, cartpole_hyperparameters["max_t"], cartpole_hyperparameters["n_evaluation_episodes"], cartpole_policy
)
```

### 将我们训练的模型发布到 Hub 上 🔥
现在我们看到我们通过训练得到了非常好的结果，我们可以用一行代码把我们训练好的模型发布到 hub 🤗 上。

这里是模型卡的例子：

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit6/modelcard.png" alt="课程配图" />

### 推送到 hub
#### 请勿修改此代码

```python
from huggingface_hub import HfApi, snapshot_download
from huggingface_hub.repocard import metadata_eval_result, metadata_save

from pathlib import Path
import datetime
import json
import imageio

import tempfile

import os
```

```python
def record_video(env, policy, out_directory, fps=30):
    """
    Generate a replay video of the agent
    :param env
    :param Qtable: Qtable of our agent
    :param out_directory
    :param fps: how many frame per seconds (with taxi-v3 and frozenlake-v1 we use 1)
    """
    images = []
    done = False
    state = env.reset()
    img = env.render(mode="rgb_array")
    images.append(img)
    while not done:
        # Take the action (index) that have the maximum expected future reward given that state
        action, _ = policy.act(state)
        state, reward, done, info = env.step(action)  # We directly put next_state = state for recording logic
        img = env.render(mode="rgb_array")
        images.append(img)
    imageio.mimsave(out_directory, [np.array(img) for i, img in enumerate(images)], fps=fps)
```

```python
def push_to_hub(repo_id,
                model,
                hyperparameters,
                eval_env,
                video_fps=30
                ):
  """
  Evaluate, Generate a video and Upload a model to Hugging Face Hub.
  This method does the complete pipeline:
  - It evaluates the model
  - It generates the model card
  - It generates a replay video of the agent
  - It pushes everything to the Hub

  :param repo_id: repo_id: id of the model repository from the Hugging Face Hub
  :param model: the pytorch model we want to save
  :param hyperparameters: training hyperparameters
  :param eval_env: evaluation environment
  :param video_fps: how many frame per seconds to record our video replay
  """

  _, repo_name = repo_id.split("/")
  api = HfApi()

  # Step 1: Create the repo
  repo_url = api.create_repo(
        repo_id=repo_id,
        exist_ok=True,
  )

  with tempfile.TemporaryDirectory() as tmpdirname:
    local_directory = Path(tmpdirname)

    # Step 2: Save the model
    torch.save(model, local_directory / "model.pt")

    # Step 3: Save the hyperparameters to JSON
    with open(local_directory / "hyperparameters.json", "w") as outfile:
      json.dump(hyperparameters, outfile)

    # Step 4: Evaluate the model and build JSON
    mean_reward, std_reward = evaluate_agent(eval_env,
                                            hyperparameters["max_t"],
                                            hyperparameters["n_evaluation_episodes"],
                                            model)
    # Get datetime
    eval_datetime = datetime.datetime.now()
    eval_form_datetime = eval_datetime.isoformat()

    evaluate_data = {
          "env_id": hyperparameters["env_id"],
          "mean_reward": mean_reward,
          "n_evaluation_episodes": hyperparameters["n_evaluation_episodes"],
          "eval_datetime": eval_form_datetime,
    }

    # Write a JSON file
    with open(local_directory / "results.json", "w") as outfile:
        json.dump(evaluate_data, outfile)

    # Step 5: Create the model card
    env_name = hyperparameters["env_id"]

    metadata = {}
    metadata["tags"] = [
          env_name,
          "reinforce",
          "reinforcement-learning",
          "custom-implementation",
          "deep-rl-class"
      ]

    # Add metrics
    eval = metadata_eval_result(
        model_pretty_name=repo_name,
        task_pretty_name="reinforcement-learning",
        task_id="reinforcement-learning",
        metrics_pretty_name="mean_reward",
        metrics_id="mean_reward",
        metrics_value=f"{mean_reward:.2f} +/- {std_reward:.2f}",
        dataset_pretty_name=env_name,
        dataset_id=env_name,
      )

    # Merges both dictionaries
    metadata = {**metadata, **eval}

    model_card = f"""
  # **Reinforce** Agent playing **{env_id}**
  This is a trained model of a **Reinforce** agent playing **{env_id}** .
  To learn to use this model and train yours check Unit 4 of the Deep Reinforcement Learning Course: https://huggingface.co/deep-rl-course/unit4/introduction
  """

    readme_path = local_directory / "README.md"
    readme = ""
    if readme_path.exists():
        with readme_path.open("r", encoding="utf8") as f:
          readme = f.read()
    else:
      readme = model_card

    with readme_path.open("w", encoding="utf-8") as f:
      f.write(readme)

    # Save our metrics to Readme metadata
    metadata_save(readme_path, metadata)

    # Step 6: Record a video
    video_path =  local_directory / "replay.mp4"
    record_video(env, model, video_path, video_fps)

    # Step 7. Push everything to the Hub
    api.upload_folder(
          repo_id=repo_id,
          folder_path=local_directory,
          path_in_repo=".",
    )

    print(f"Your model is pushed to the Hub. You can view your model here: {repo_url}")
```

通过使用 `push_to_hub` ，<strong>你的评估，回放记录，已经生成的模型卡都已经推送到 Hub 上了</strong>。

这里：
- 你可以<strong>展示我们的工作</strong> 🔥
- 你可以<strong>可视化播放你的智能体</strong> 👀
- 你可以<strong>向社区分享一个别人可以用的智能体</strong> 💾
- 你可以<strong>在 leaderboard 🏆 上看你的智能体的表现并与同学对比</strong> 👉 https://huggingface.co/spaces/huggingface-projects/Deep-Reinforcement-Learning-Leaderboard

为了能够分享你的模型到社区，你需要遵循以下三个步骤：

1️⃣ (如果没有) 创建一个 HF 账号 ➡ https://huggingface.co/join

2️⃣ 登陆, 从网站中获取认证 token。
- 创建一个具有<strong>写权限</strong>的新 token (https://huggingface.co/settings/tokens)

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/create-token.jpg" alt="Create HF Token" />

```python
notebook_login()
```

如果你不想使用 Google Colab 或者 Jupyter Notebook，你需要用这行命令替代：`huggingface-cli login` (or `login`)

3️⃣ 我们现在准备用 `package_to_hub()` 函数推送我们训练好的智能体到 🤗 Hub 🔥 上。

```python
repo_id = ""  # TODO Define your repo id {username/Reinforce-{model-id}}
push_to_hub(
    repo_id,
    cartpole_policy,  # The model we want to save
    cartpole_hyperparameters,  # Hyperparameters
    eval_env,  # Evaluation environment
    video_fps=30
)
```

现在我们可以执行测试鲁棒性，让我们试一个更复杂的环境： PixelCopter 🚁

## 第二个智能体: PixelCopter 🚁

### 学习 PixelCopter 环境 👀
- [环境手册](https://pygame-learning-environment.readthedocs.io/en/latest/user/games/pixelcopter.html)

```python
env_id = "Pixelcopter-PLE-v0"
env = gym.make(env_id)
eval_env = gym.make(env_id)
s_size = env.observation_space.shape[0]
a_size = env.action_space.n
```

```python
print("_____OBSERVATION SPACE_____ \n")
print("The State Space is: ", s_size)
print("Sample observation", env.observation_space.sample())  # Get a random observation
```

```python
print("\n _____ACTION SPACE_____ \n")
print("The Action Space is: ", a_size)
print("Action Space Sample", env.action_space.sample())  # Take a random action
```

观测空间 (7) 👀:
- 玩家的y坐标
- 玩家速度
- 玩家到地面的距离
- 玩家到天花板的距离
- 下一个方块到玩家的x距离
- 下一个方块的上部y位置
- 下一个方块的下部y位置

动作空间 (2) 🎮:
- 向上（按下加速器）
- 什么都不做（不按加速器）

奖励函数 💰:
- 每穿过一个垂直的方块，它获得一个 +1 的正奖励。每当到达终止状态时，它会获得一个 -1 的负奖励。

### 定义新策略 🧠
- 因为环境更复杂我们需要一个更深的神经网络

```python
class Policy(nn.Module):
    def __init__(self, s_size, a_size, h_size):
        super(Policy, self).__init__()
        # Define the three layers here

    def forward(self, x):
        # Define the forward process here
        return F.softmax(x, dim=1)

    def act(self, state):
        state = torch.from_numpy(state).float().unsqueeze(0).to(device)
        probs = self.forward(state).cpu()
        m = Categorical(probs)
        action = m.sample()
        return action.item(), m.log_prob(action)
```

#### 参考答案

```python
class Policy(nn.Module):
    def __init__(self, s_size, a_size, h_size):
        super(Policy, self).__init__()
        self.fc1 = nn.Linear(s_size, h_size)
        self.fc2 = nn.Linear(h_size, h_size * 2)
        self.fc3 = nn.Linear(h_size * 2, a_size)

    def forward(self, x):
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))
        x = self.fc3(x)
        return F.softmax(x, dim=1)

    def act(self, state):
        state = torch.from_numpy(state).float().unsqueeze(0).to(device)
        probs = self.forward(state).cpu()
        m = Categorical(probs)
        action = m.sample()
        return action.item(), m.log_prob(action)
```

### 定义超参数 ⚙️
- 因为环境更复杂.
- 尤其对于隐藏层大小，我们需要更多的神经元.

```python
pixelcopter_hyperparameters = {
    "h_size": 64,
    "n_training_episodes": 50000,
    "n_evaluation_episodes": 10,
    "max_t": 10000,
    "gamma": 0.99,
    "lr": 1e-4,
    "env_id": env_id,
    "state_space": s_size,
    "action_space": a_size,
}
```

###  训练它
- 我们现在准备好训练我们的智能体了 🔥.

```python
# Create policy and place it to the device
# torch.manual_seed(50)
pixelcopter_policy = Policy(
    pixelcopter_hyperparameters["state_space"],
    pixelcopter_hyperparameters["action_space"],
    pixelcopter_hyperparameters["h_size"],
).to(device)
pixelcopter_optimizer = optim.Adam(pixelcopter_policy.parameters(), lr=pixelcopter_hyperparameters["lr"])
```

```python
scores = reinforce(
    pixelcopter_policy,
    pixelcopter_optimizer,
    pixelcopter_hyperparameters["n_training_episodes"],
    pixelcopter_hyperparameters["max_t"],
    pixelcopter_hyperparameters["gamma"],
    1000,
)
```

### 将模型发布到 Hub 🔥

```python
repo_id = ""  # TODO Define your repo id {username/Reinforce-{model-id}}
push_to_hub(
    repo_id,
    pixelcopter_policy,  # The model we want to save
    pixelcopter_hyperparameters,  # Hyperparameters
    eval_env,  # Evaluation environment
    video_fps=30
)
```

## 一些额外的挑战 🏆

最好的学习方法是<strong>自己尝试</strong>！正如你所看到的，当前的智能体效果并不好。作为第一个建议，可以尝试训练更多步骤。但也可以尝试找到更好的参数。

在 [Leaderboard](https://huggingface.co/spaces/huggingface-projects/Deep-Reinforcement-Learning-Leaderboard) 上你会找到你的智能体，你能打榜登顶吗？

这里有一些方便帮你达到：
* 训练更多的步骤
* 尝试不同的超参数看看你的同伴完成的 👉 https://huggingface.co/models?other=reinforce
* <strong>把新的模型推送到</strong> Hub 🔥
* <strong>使用更复杂的环境训练</strong> (举个例子，将网络更改为卷积神经网络来处理观测框架)?

________________________________________________________________________

<strong>恭喜你完成了本单元的学习</strong>！这是非常多信息的一个单元。祝贺你成功地使用 PyTorch 从头开始编写了你的第一个深度强化学习智能体，并分享到了 Hub 🥳。

如果你想进一步<strong>改进实现以处理更复杂的环境</strong>（例如将网络更改为卷积神经网络以处理观察帧），请随时迭代此单元。

在下一个单元中，<strong>我们将学习更多关于 Unity MLAgents 的内容</strong>，通过训练在 Unity 环境中的智能体，你将准备好参加 <strong>AI vs AI 挑战，训练你的智能体在雪球战和足球比赛中与其他智能体竞争</strong>。

听起来很有趣吧？下次见！

最后我们很乐意去听听你对于该课程的想法来帮助我们提升他。如果你有任何反馈请 👉 [填写表格](https://forms.gle/BzKXWzLAGZESGNaE9)。

期待在第五单元再见！🔥

### 保持热爱，奔赴山海 🤗

[查看社区原文](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/units/zh-CN/unit4/hands-on.mdx)
