---
title: "SFT 实践 · Notebook"
description: "监督微调实践"
pageClass: post-training-book
outline: 2
editLink: false
search: false
prev: {"text": "监督微调实践", "link": "/post-training/datawhale/sft-practice"}
next: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 caeb066fb13ff059e2572c7d067be532d47d3441 -->

# SFT 实践 · Notebook

[返回正文](../datawhale/sft-practice.md) · <a href="/post-training/notebooks/sft.ipynb" download>下载 .ipynb</a> · [下载本节配套文件](/post-training/labs/sft.zip) · [查看原文件](https://github.com/datawhalechina/post-training-of-llms/blob/caeb066fb13ff059e2572c7d067be532d47d3441/docs/chapter2/chapter2_2/SFT_in_practice.ipynb)

::: info 实验环境
以下按原顺序展示说明和代码，原文件中的输出可下载查看。本站未重跑训练。请解压学习包，在独立 Python 环境中核对依赖、模型路径及数据集访问条件。原课程平台的文件菜单说明仅适用于原环境。
:::

```python
# 在 colab 中进行实验时，需要安装特定版本的 trl 和 datasets 库。
!pip install trl==0.14.0
!pip install datasets==2.14.6
```

## L3: SFT in practice

在这个实验中，我们将使用一个小的训练集创建一个 SFT Pipeline。

在实验中，我们将从一个基础语言模型开始，
并准备用于聊天和指令遵循的标注数据。
接着进行 SFT，得到一个能与用户聊天的微调模型。

```python
# 过滤 warning
import warnings
warnings.filterwarnings('ignore')
```

## 导入相关的库

```python
import torch
import pandas as pd
from datasets import load_dataset, Dataset
from transformers import TrainingArguments, AutoTokenizer, AutoModelForCausalLM
from trl import SFTTrainer, DataCollatorForCompletionOnlyLM, SFTConfig
```

## 定义训练中相关的函数

```python
# 模型推理函数，用于生成通用回复。它的参数包括模型本身、分词器、用户消息，以及可选的 system prompt等。
def generate_responses(model, tokenizer, user_message, system_message=None,
                       max_new_tokens=100):
    # 将输入的 prompt 使用 chat message
    messages = []
    if system_message:
        messages.append({"role": "system", "content": system_message})

    # 假设所有的数据都是单轮对话（Q-A）
    messages.append({"role": "user", "content": user_message})

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )

    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )
    input_len = inputs["input_ids"].shape[1]
    generated_ids = outputs[0][input_len:]
    response = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

    return response
```

```python
# 测试模型生成效果
def test_model_with_questions(model, tokenizer, questions,
                              system_message=None, title="Model Output"):
    print(f"\n=== {title} ===")
    for i, question in enumerate(questions, 1):
        response = generate_responses(model, tokenizer, question,
                                      system_message)
        print(f"\nModel Input {i}:\n{question}\nModel Output {i}:\n{response}\n")
```

```python
# 加载模型并定义 tokenizer
def load_model_and_tokenizer(model_name, use_gpu = False):

    # 加载基座模型和 tokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name)

    if use_gpu:
        model.to("cuda")

    # 定义默认的 chat tempalte
    # 如你所见，在使用 LLM 时，模型看到的信息是由 chat message list 转换而来的一个 token sequence，从而继续一个一个生成下一个 token。
    if not tokenizer.chat_template:
        tokenizer.chat_template = """{% for message in messages %}
                {% if message['role'] == 'system' %}System: {{ message['content'] }}\n
                {% elif message['role'] == 'user' %}User: {{ message['content'] }}\n
                {% elif message['role'] == 'assistant' %}Assistant: {{ message['content'] }} <|endoftext|>
                {% endif %}
                {% endfor %}"""

    # 将用于填充的 pad token 设置为用于结尾的 eos token
    if not tokenizer.pad_token:
        tokenizer.pad_token = tokenizer.eos_token

    return model, tokenizer
```

```python
# 可视化数据集
def display_dataset(dataset):
    rows = []
    for i in range(3):
        example = dataset[i]
        user_msg = next(m['content'] for m in example['messages']
                        if m['role'] == 'user')
        assistant_msg = next(m['content'] for m in example['messages']
                             if m['role'] == 'assistant')
        rows.append({
            'User Prompt': user_msg,
            'Assistant Response': assistant_msg
        })

    # Display as table
    df = pd.DataFrame(rows)
    pd.set_option('display.max_colwidth', None)  # Avoid truncating long strings
    display(df)
```

## 加载 Qwen3-0.6B 的 Base 模型并针对简单问题进行测试

```python
USE_GPU = True

questions = [
    "Give me an 1-sentence introduction of LLM.",
    "Calculate 1+1-1",
    "What's the difference between thread and process?"
]
```

```python
model, tokenizer = load_model_and_tokenizer("Qwen/Qwen3-0.6B-Base", USE_GPU)

test_model_with_questions(model, tokenizer, questions,
                          title="Base Model (Before SFT) Output")

del model, tokenizer
```

## Qwen3-0.6B 模型的 SFT 结果
在本节中，我们将回顾之前完成的 SFT 训练的结果。由于资源有限，我们不会对像 Qwen3-0.6B 这样规模较大的模型进行完整的训练。不过，在本笔记本的下一节中，您将使用较小的模型和轻量级的数据集来完成完整的训练过程。

```python
model, tokenizer = load_model_and_tokenizer("Qwen/Qwen3-0.6B", USE_GPU)

test_model_with_questions(model, tokenizer, questions,
                          title="Base Model (After SFT) Output")

del model, tokenizer
```

## 在小尺寸的模型上应用 SFT

注意：我们正在使用一个小型的 HuggingFaceTB/SmolLM2-135M 模型以及一个较小的训练数据集进行 SFT（序列到序列生成）操作，以确保整个训练过程能够在有限的计算资源上顺利进行。如果您在自己的机器上运行这些笔记本，并且能够使用 GPU，那么您可以切换到更大的模型（例如 Qwen/Qwen3-0.6B-Base）来执行完整的 SFT 操作并重现上述结果。

```python
model_name = "HuggingFaceTB/SmolLM2-135M"
model, tokenizer = load_model_and_tokenizer(model_name, USE_GPU)
```

```python
train_dataset = load_dataset("banghua/DL-SFT-Dataset")["train"]
if not USE_GPU:
    train_dataset=train_dataset.select(range(100))

display_dataset(train_dataset)
```

```python
# SFTTrainer 设置
sft_config = SFTConfig(
    learning_rate=8e-5,
    num_train_epochs=1,
    per_device_train_batch_size=1, # 每块 GPU 的 batch size。
    gradient_accumulation_steps=8, # 梯度累积次数。
    gradient_checkpointing=False, # 启用梯度检查点机制，以降低训练期间的内存使用量，但会以训练速度变慢为代价。
    logging_steps=2,  # 每两个 step 打印一次 log。
)
```

```python
sft_trainer = SFTTrainer(
    model=model,
    args=sft_config,
    train_dataset=train_dataset,
    processing_class=tokenizer,
)
sft_trainer.train()
```

## 在小型模型和小型数据集上测试训练结果

**注意:** 以下结果是基于我们用于 SFT 训练的小型模型和数据集得出的，这是由于计算资源有限所致。若要查看在更大模型上进行全量训练的结果，请参阅上方的“SFT 在 Qwen3-0.6B 模型上的结果”部分。启用梯度检查点机制，以降低训练期间的内存使用量，但会以训练速度变慢为代价。

```python
if not USE_GPU:
    sft_trainer.model.to("cpu")
test_model_with_questions(sft_trainer.model, tokenizer, questions,
                          title="Base Model (After SFT) Output")
```
