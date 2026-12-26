---
title: "训练机器狗 Huggy · Notebook"
pageClass: deep-rl-book
outline: 2
editLink: false
search: false
prev: {"text": "训练机器狗 Huggy", "link": "/deep-rl/huggy-train"}
next: false
---

<!-- 由 scripts/import-deep-rl.py 生成，来源 huggingface-cn/deep-rl-class-zh-CN@98e99e1021913ffecf261519155e6cd518726592 notebooks/bonus-unit1/bonus-unit1.ipynb -->

# 训练机器狗 Huggy · Notebook

[返回中文实践](../huggy-train.md) · <a href="/deep-rl/notebooks/huggy-train.ipynb" download>下载 .ipynb</a> · [在 Colab 打开](https://colab.research.google.com/github/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/notebooks/bonus-unit1/bonus-unit1.ipynb) · [查看原文件](https://github.com/huggingface-cn/deep-rl-class-zh-CN/blob/98e99e1021913ffecf261519155e6cd518726592/notebooks/bonus-unit1/bonus-unit1.ipynb)

::: info 原课实验
按顺序展示英文说明和代码，本站未重跑训练。请在独立环境核对依赖和下载地址，按需使用自己的账号上传模型。原课排行榜已停用。
:::

## Bonus Unit 1: Let's train Huggy the Dog 🐶 to fetch a stick

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit2/thumbnail.png" alt="Bonus Unit 1Thumbnail" />

In this notebook, we'll reinforce what we learned in the first Unit by <strong>teaching Huggy the Dog to fetch the stick and then play with it directly in your browser</strong>

⬇️ Here is an example of what <strong>you will achieve at the end of the unit.</strong> ⬇️ (launch ▶ to see)

````python
%%html
<video controls autoplay><source src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/huggy.mp4" type="video/mp4"></video>
````

### The environment 🎮

- Huggy the Dog, an environment created by [Thomas Simonini](https://twitter.com/ThomasSimonini) based on [Puppo The Corgi](https://blog.unity.com/technology/puppo-the-corgi-cuteness-overload-with-the-unity-ml-agents-toolkit)

### The library used 📚

- [MLAgents (Hugging Face version)](https://github.com/huggingface/ml-agents)

We're constantly trying to improve our tutorials, so <strong>if you find some issues in this notebook</strong>, please [open an issue on the Github Repo](https://github.com/huggingface/deep-rl-class/issues).

## Objectives of this notebook 🏆

At the end of the notebook, you will:

- Understand <strong>the state space, action space and reward function used to train Huggy</strong>.
- <strong>Train your own Huggy</strong> to fetch the stick.
- Be able to play <strong>with your trained Huggy directly in your browser</strong>.

## This notebook is from Deep Reinforcement Learning Course

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/deep-rl-course-illustration.jpg" alt="Deep RL Course illustration" />

In this free course, you will:

- 📖 Study Deep Reinforcement Learning in <strong>theory and practice</strong>.
- 🧑‍💻 Learn to <strong>use famous Deep RL libraries</strong> such as Stable Baselines3, RL Baselines3 Zoo, CleanRL and Sample Factory 2.0.
- 🤖 Train <strong>agents in unique environments</strong>

And more check 📚 the syllabus 👉 https://simoninithomas.github.io/deep-rl-course

Don’t forget to <strong><a href="http://eepurl.com/ic5ZUD">sign up to the course</a></strong> (we are collecting your email to be able to <strong>send you the links when each Unit is published and give you information about the challenges and updates).</strong>

The best way to keep in touch is to join our discord server to exchange with the community and with us 👉🏻 https://discord.gg/ydHrjt3WP5

## Prerequisites 🏗️

Before diving into the notebook, you need to:

🔲 📚 <strong>Develop an understanding of the foundations of Reinforcement learning</strong> (MC, TD, Rewards hypothesis...) by doing Unit 1

🔲 📚 <strong>Read the introduction to Huggy</strong> by doing Bonus Unit 1

## Set the GPU 💪
- To <strong>accelerate the agent's training, we'll use a GPU</strong>. To do that, go to `Runtime > Change Runtime type`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step1.jpg" alt="GPU Step 1" />

- `Hardware Accelerator > GPU`

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/gpu-step2.jpg" alt="GPU Step 2" />

## Clone the repository and install the dependencies 🔽

- We need to clone the repository, that <strong>contains the experimental version of the library that allows you to push your trained agent to the Hub.</strong>

````python
%%capture
# Clone this specific repository (can take 3min)
!git clone --depth 1 --branch hf-integration-save https://github.com/huggingface/ml-agents
````

````python
%%capture
# Go inside the repository and install the package (can take 3min)
%cd ml-agents
!pip3 install -e ./ml-agents-envs
!pip3 install -e ./ml-agents
````

````python
%%capture
# Due to some conflicts between mlagents and tensorflow we need to uninstall it
!pip3 uninstall tensorflow -y
````

## Download and move the environment zip file in `./trained-envs-executables/linux/`

- Our environment executable is in a zip file.
- We need to download it and place it to `./trained-envs-executables/linux/`

````python
!mkdir ./trained-envs-executables
!mkdir ./trained-envs-executables/linux
````

````python
!wget --load-cookies /tmp/cookies.txt "https://docs.google.com/uc?export=download&confirm=$(wget --quiet --save-cookies /tmp/cookies.txt --keep-session-cookies --no-check-certificate 'https://docs.google.com/uc?export=download&id=1zv3M95ZJTWHUVOWT6ckq_cm98nft8gdF' -O- | sed -rn 's/.*confirm=([0-9A-Za-z_]+).*/\1\n/p')&id=1zv3M95ZJTWHUVOWT6ckq_cm98nft8gdF" -O ./trained-envs-executables/linux/Huggy.zip && rm -rf /tmp/cookies.txt
````

Download the file Huggy.zip from https://drive.google.com/uc?export=download&id=1zv3M95ZJTWHUVOWT6ckq_cm98nft8gdF using `wget`. Check out the full solution to download large files from GDrive [here](https://bcrf.biochem.wisc.edu/2021/02/05/download-google-drive-files-using-wget/)

````python
%%capture
!unzip -d ./trained-envs-executables/linux/ ./trained-envs-executables/linux/Huggy.zip
````

Make sure your file is accessible

````python
!chmod -R 755 ./trained-envs-executables/linux/Huggy
````

## Let's recap how this environment works

### The State Space: what Huggy "perceives."

Huggy doesn't "see" his environment. Instead, we provide him information about the environment:

- The target (stick) position
- The relative position between himself and the target
- The orientation of his legs.

Given all this information, Huggy <strong>can decide which action to take next to fulfill his goal</strong>.

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/huggy.jpg" alt="Huggy" />

### The Action Space: what moves Huggy can do

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/huggy-action.jpg" alt="Huggy action" />

<strong>Joint motors drive huggy legs</strong>. It means that to get the target, Huggy needs to <strong>learn to rotate the joint motors of each of his legs correctly so he can move</strong>.

### The Reward Function

The reward function is designed so that <strong>Huggy will fulfill his goal</strong> : fetch the stick.

Remember that one of the foundations of Reinforcement Learning is the *reward hypothesis*: a goal can be described as the <strong>maximization of the expected cumulative reward</strong>.

Here, our goal is that Huggy <strong>goes towards the stick but without spinning too much</strong>. Hence, our reward function must translate this goal.

Our reward function:

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/reward.jpg" alt="Huggy reward function" />

- *Orientation bonus*: we <strong>reward him for getting close to the target</strong>.
- *Time penalty*: a fixed-time penalty given at every action to <strong>force him to get to the stick as fast as possible</strong>.
- *Rotation penalty*: we penalize Huggy if <strong>he spins too much and turns too quickly</strong>.
- *Getting to the target reward*: we reward Huggy for <strong>reaching the target</strong>.

## Check the Huggy config file

- In ML-Agents, you define the <strong>training hyperparameters into config.yaml files.</strong>

- For the scope of this notebook, we're not going to modify the hyperparameters, but if you want to try as an experiment, you should also try to modify some other hyperparameters, Unity provides very [good documentation explaining each of them here](https://github.com/Unity-Technologies/ml-agents/blob/main/docs/Training-Configuration-File.md).

- <strong>In the case you want to modify the hyperparameters</strong>, in Google Colab notebook, you can click here to open the config.yaml: `/content/ml-agents/config/ppo/Huggy.yaml`

- For instance <strong>if you want to save more models during the training</strong> (for now, we save every 200,000 training timesteps). You need to modify:
  - `checkpoint_interval`: The number of training timesteps collected between each checkpoint.
  - `keep_checkpoints`: The maximum number of model checkpoints to keep.

=> Just keep in mind that <strong>decreasing the `checkpoint_interval` means more models to upload to the Hub and so a longer uploading time</strong>
We’re now ready to train our agent 🔥.

## Train our agent

To train our agent, we just need to <strong>launch mlagents-learn and select the executable containing the environment.</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/mllearn.png" alt="ml learn function" />

With ML Agents, we run a training script. We define four parameters:

1. `mlagents-learn <config>`: the path where the hyperparameter config file is.
2. `--env`: where the environment executable is.
3. `--run_id`: the name you want to give to your training run id.
4. `--no-graphics`: to not launch the visualization during the training.

Train the model and use the `--resume` flag to continue training in case of interruption.

> It will fail first time when you use `--resume`, try running the block again to bypass the error.

The training will take 30 to 45min depending on your machine (don't forget to <strong>set up a GPU</strong>), go take a ☕️you deserve it 🤗.

````python
!mlagents-learn ./config/ppo/Huggy.yaml --env=./trained-envs-executables/linux/Huggy/Huggy --run-id="Huggy" --no-graphics
````

## Push the agent to the 🤗 Hub

- Now that we trained our agent, we’re <strong>ready to push it to the Hub to be able to play with Huggy on your browser🔥.</strong>

To be able to share your model with the community there are three more steps to follow:

1️⃣ (If it's not already done) create an account to HF ➡ https://huggingface.co/join

2️⃣ Sign in and then, you need to store your authentication token from the Hugging Face website.
- Create a new token (https://huggingface.co/settings/tokens) <strong>with write role</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/create-token.jpg" alt="Create HF Token" />

- Copy the token
- Run the cell below and paste the token

````python
from huggingface_hub import notebook_login
notebook_login()
````

If you don't want to use a Google Colab or a Jupyter Notebook, you need to use this command instead: `huggingface-cli login`

Then, we simply need to run `mlagents-push-to-hf`.

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/mlpush.png" alt="ml learn function" />

And we define 4 parameters:

1. `--run-id`: the name of the training run id.
2. `--local-dir`: where the agent was saved, it’s results/&lt;run_id&gt;, so in my case results/First Training.
3. `--repo-id`: the name of the Hugging Face repo you want to create or update. It’s always `用户名/仓库名`
If the repo does not exist <strong>it will be created automatically</strong>
4. `--commit-message`: since HF repos are git repository you need to define a commit message.

````python
!mlagents-push-to-hf --run-id="HuggyTraining" --local-dir="./results/Huggy" --repo-id="ThomasSimonini/ppo-Huggy" --commit-message="Huggy"
````

Else, if everything worked you should have this at the end of the process(but with a different url 😆) :

```
Your model is pushed to the hub. You can view your model here: https://huggingface.co/ThomasSimonini/ppo-Huggy
```

It’s the link to your model repository. The repository contains a model card that explains how to use the model, your Tensorboard logs and your config file. <strong>What’s awesome is that it’s a git repository, which means you can have different commits, update your repository with a new push, open Pull Requests, etc.</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/modelcard.png" alt="ml learn function" />

But now comes the best: <strong>being able to play with Huggy online 👀.</strong>

## Play with your Huggy 🐕

This step is the simplest:

- Open the game Huggy in your browser: https://huggingface.co/spaces/ThomasSimonini/Huggy

- Click on Play with my Huggy model

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/load-huggy.jpg" alt="load-huggy" />

1. In step 1, choose your model repository which is the model id (in my case ThomasSimonini/ppo-Huggy).

2. In step 2, <strong>choose what model you want to replay</strong>:
  - I have multiple ones, since we saved a model every 500000 timesteps.
  - But since I want the more recent, I choose `Huggy.onnx`

👉 What’s nice <strong>is to try with different models steps to see the improvement of the agent.</strong>

Congrats on finishing this bonus unit!

You can now sit and enjoy playing with your Huggy 🐶. And don't <strong>forget to spread the love by sharing Huggy with your friends 🤗</strong>. And if you share about it on social media, <strong>please tag us @huggingface and me @simoninithomas</strong>

<img loading="lazy" src="https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/notebooks/unit-bonus1/huggy-cover.jpeg" alt="Huggy cover" />

## Keep Learning, Stay  awesome 🤗
