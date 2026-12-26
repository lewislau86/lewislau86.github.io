---
title: "GRPO 实践 · Notebook"
description: "在线强化学习实践"
pageClass: post-training-book
outline: 2
editLink: false
search: false
prev: {"text": "在线强化学习实践", "link": "/post-training/datawhale/grpo-practice"}
next: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 caeb066fb13ff059e2572c7d067be532d47d3441 -->

# GRPO 实践 · Notebook

[返回正文](../datawhale/grpo-practice.md) · <a href="/post-training/notebooks/grpo.ipynb" download>下载 .ipynb</a> · [下载本节配套文件](/post-training/labs/grpo.zip) · [查看原文件](https://github.com/datawhalechina/post-training-of-llms/blob/caeb066fb13ff059e2572c7d067be532d47d3441/docs/chapter4/chapter4_2/Lesson_7.ipynb)

::: info 实验环境
以下按原顺序展示说明和代码，原文件中的输出可下载查看。本站未重跑训练。请解压学习包，在独立 Python 环境中核对依赖、模型路径及数据集访问条件。原课程平台的文件菜单说明仅适用于原环境。
:::

## L7: Online RL

⏳ Note (Kernel Starting): This notebook takes about 30 seconds to be ready to use. You may start and watch the video while you wait.

```python
# Warning control
import warnings
warnings.filterwarnings('ignore')
```

## Import libraries

```python
import torch
from transformers import TrainingArguments, AutoTokenizer, AutoModelForCausalLM
from trl import GRPOTrainer, GRPOConfig
from datasets import load_dataset, Dataset
from helper import generate_responses, test_model_with_questions, load_model_and_tokenizer
import re
import pandas as pd
from tqdm import tqdm
```

💻 &nbsp; Access requirements.txt and helper.py files: 1) click on the "File" option on the top menu of the notebook and then 2) click on "Open".

 ⬇ &nbsp; Download Notebooks: 1) click on the "File" option on the top menu of the notebook and then 2) click on "Download as" and select "Notebook (.ipynb)".

 📒 &nbsp; For more help, please see the "Appendix – Tips, Help, and Download" Lesson.

## Prepare for evaluation dataset for Math: GSM8K

```python
USE_GPU = False

SYSTEM_PROMPT = (
    "You are a helpful assistant that solves problems step-by-step. "
    "Always include the final numeric answer inside \\boxed{}."
)
```

```python
def reward_func(completions, ground_truth, **kwargs):
    # Regular expression to capture content inside \boxed{}
    matches = [re.search(r"\\boxed\{(.*?)\}", completion[0]['content']) for completion in completions]
    contents = [match.group(1) if match else "" for match in matches]
    # Reward 1 if the content is the same as the ground truth, 0 otherwise
    return [1.0 if c == gt else 0.0 for c, gt in zip(contents, ground_truth)]
```

```python
sample_pred = [[{"role": "assistant",
                 "content": r"...Calculating the answer. \boxed{72}"}]]
ground_truth = ["72"]
reward = reward_func(sample_pred, ground_truth)
print(f"Positive Sample Reward: {reward}")
```

```python
sample_pred = [[{"role": "assistant",
                 "content": r"...Calculating the answer \boxed{71}"}]]
ground_truth = ["72"]
reward = reward_func(sample_pred, ground_truth)
print(f"Negative Sample Reward: {reward}")
```

## Load the Evaluation Dataset

```python
# 选取前5个样本进行评价
data_num = 5
eval_dataset = load_dataset("openai/gsm8k", "main")["test"].select(range(data_num))
sample_df = eval_dataset.to_pandas()
display(sample_df)
```

```python
# 随机选取20个样本进行评价， 如需要可取消注释，并将上方代码注释

# # Define the number of examples to randomly select
# num_examples_to_select = 20

# # Load the full test dataset
# full_test_dataset = load_dataset("openai/gsm8k", "main")["test"]

# # Randomly select 20 examples
# # You can use the 'shuffle' method and then 'select' the first N examples
# eval_dataset = full_test_dataset.shuffle(seed=42).select(range(num_examples_to_select)) # Using a seed for reproducibility

# # Convert the selected dataset to a Pandas DataFrame for display or further use
# eval_df = eval_dataset_random_20.to_pandas()

# # Display the head of the DataFrame to see the selected examples
# print(f"Randomly selected {num_examples_to_select} examples for evaluation:")
# display(eval_df)
```

```python
def post_processing(example):
    match = re.search(r"####\s*(-?\d+)", example["answer"])
    example["ground_truth"] = match.group(1) if match else None
    example["prompt"] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": example["question"]}
    ]
    return example
eval_dataset = eval_dataset.map(post_processing).remove_columns(["question", "answer"])
```

```python
sample_df = eval_dataset.select(range(5)).to_pandas()
display(sample_df)
```

## Load the model and evaluate

```python
model, tokenizer = load_model_and_tokenizer("./models/Qwen/Qwen2.5-0.5B-Instruct", USE_GPU)
```

```python
# Store predictions and ground truths
all_preds = []
all_labels = []

for example in tqdm(eval_dataset):
    input_prompt = example["prompt"]
    ground_truth = example["ground_truth"]
    # Run the model to generate an answer
    with torch.no_grad():
        response = generate_responses(model, tokenizer, max_new_tokens = 300
                                      full_message = input_prompt)
    all_preds.append([{"role": "assistant", "content": response}])
    all_labels.append(ground_truth)
    print(response)
    print("Ground truth: ", ground_truth)

# 3. Evaluate using reward_func
rewards = reward_func(all_preds, all_labels)

# 4. Report accuracy
accuracy = sum(rewards) / len(rewards)
print(f"Evaluation Accuracy: {accuracy:.2%}")
del model, tokenizer
```

## Loading the training dataset

```python
dataset = load_dataset("openai/gsm8k", "main")
train_dataset = dataset["train"]

# Apply to dataset
train_dataset = train_dataset.map(post_processing)
train_dataset = train_dataset.remove_columns(["question", "answer"])
if not USE_GPU:
    train_dataset = train_dataset.select(range(10))
print(train_dataset[0])
```

## GRPO Training

```python
config = GRPOConfig(
    per_device_train_batch_size=1,
    gradient_accumulation_steps=8,
    num_generations=4, # Can set as high as 64 or 128
    num_train_epochs=1,
    learning_rate=5e-6,
    logging_steps=2,
    no_cuda= not USE_GPU     # keeps the whole run on CPU, incl. MPS
)
```

💻 &nbsp; Note: We're performing GROP on a small model HuggingFaceTB/SmolLM2-135M-Instruct and a smaller training dataset to to ensure the full training process can run on limited computational resources. If you're running the notebooks on your own machine and have access to a GPU, feel free to switch to a larger model—such as Qwen/Qwen2.5-0.5B-Instruct—to perform full GRPO and reproduce the results shown above.

```python
## If this block hangs or the kernel restarts during training, please skip loading the previous 0.5B model for evaluation

model, tokenizer = load_model_and_tokenizer("./models/HuggingFaceTB/SmolLM2-135M-Instruct", USE_GPU)

grpo_trainer = GRPOTrainer(
    model=model,
    args=config,
    reward_funcs=reward_func,
    train_dataset=train_dataset
)

grpo_trainer.train()
```

## Results of the fully trained Qwen model

**Note:** Due to limited computational resources, we used a small model and dataset for GRPO training. However, the following results are from a fully trained larger model—**Qwen2.5-0.5B**—to demonstrate the complete outcome of the GRPO process. To view results from the smaller model and dataset, set **fully_trained_qwen** to **False**.

```python
fully_trained_qwen = True
if fully_trained_qwen:
    local_path = "./models/banghua/Qwen2.5-0.5B-GRPO"
    hub_id = "banghua/Qwen2.5-0.5B-GRPO"

    if os.path.isdir(local_path):
        model, tokenizer = load_model_and_tokenizer(local_path, USE_GPU)
    else:
        # 本地未包含该模型，则从 Hugging Face Hub 加载
        model, tokenizer = load_model_and_tokenizer(hub_id, USE_GPU)
else:
    model = grpo_trainer.model

# Store predictions and ground truths
all_preds = []
all_labels = []

for example in tqdm(eval_dataset):
    input_prompt = example["prompt"]
    ground_truth = example["ground_truth"]
    # Run the model to generate an answer
    with torch.no_grad():
        response = generate_responses(model, tokenizer, max_new_tokens = 300
                                      full_message = input_prompt)
    all_preds.append([{"role": "assistant", "content": response}])
    all_labels.append(ground_truth)
    print(response)
    print("Ground truth: ", ground_truth)

# 3. Evaluate using reward_func
rewards = reward_func(all_preds, all_labels)

# 4. Report accuracy
accuracy = sum(rewards) / len(rewards)
print(f"Evaluation Accuracy: {accuracy:.2%}")
```
