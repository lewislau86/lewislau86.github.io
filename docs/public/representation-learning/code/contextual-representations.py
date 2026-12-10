# %% [markdown]
# # 大模型内部的上下文表征
# 对同一个预训练模型比较层与池化，并检查 padding 掩码和目标词上下文。
# 运行：python contextual-representations.py
# 正文：https://lewislau86.github.io/representation-learning/contextual-representations

# %% [markdown]
# ## 入门手算：池化显式排除 padding
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(padding_value):
    hidden=torch.tensor([[1.,0.],[0.,1.],[padding_value,padding_value]],dtype=torch.float64)
    content=torch.tensor([True,True,False])
    correct=hidden[content].mean(0)
    naive=hidden.mean(0)
    assert torch.equal(correct,torch.tensor([.5,.5],dtype=correct.dtype))
    return dict(masked_mean=correct.tolist(),naive_mean=naive.tolist())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 padding_value 改为 99，正确均值仍是 [0.5,0.5]。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_padding_value = 9.
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_padding_value)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 padding_value 改为 99，正确均值仍是 [0.5,0.5]。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import urllib.request

import torch
from torch import nn
import torch.nn.functional as F
from transformers import BertModel, BertTokenizerFast
from transformers.utils import logging as transformers_logging
import plotly.graph_objects as go
from plotly.subplots import make_subplots

transformers_logging.set_verbosity_error()
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
SEEDS = (11,22,33)


def summary(values):
    return f'{sum(values)/len(values):.6f} [{min(values):.6f}, {max(values):.6f}]'

# %% [markdown]
# 固定预训练模型。首次运行只下载三个带 SHA-256 校验的文件；之后使用本地缓存。
# 这是一台 2 层、128 维的英文 BERT 教学模型，不代表大规模语言模型性能。

# %%
# region model
# 固定 revision 与逐文件校验值，避免模型更新后旧向量、缓存与实验结果混用。
MODEL_ID = 'prajjwal1/bert-tiny'
REVISION = '6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837'
MODEL_FILES = {
    'config.json': 'cf3179684f7c360dd6185962d480e7d426ceb8fe49f5db7b64bdc15dba0b8798',
    'vocab.txt': '07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3',
    'pytorch_model.bin': 'dab2c2bddcfb48ea430ef63fd76d46d67d704487844d967256a50dd7d7fd0a66',
}
cache = Path(os.environ.get('REPRESENTATION_MODEL_CACHE', str(Path.home()/'.cache/representation-learning/bert-tiny'))) / REVISION
cache.mkdir(parents=True, exist_ok=True)
for name, digest in MODEL_FILES.items():
    path = cache / name
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        url = f'https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{name}'
        with urllib.request.urlopen(url,timeout=90) as response:
            content = response.read()
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError(f'Model checksum mismatch: {name}')
        temporary = cache / (name + f'.{os.getpid()}.tmp')
        temporary.write_bytes(content)
        temporary.replace(path)
tokenizer = BertTokenizerFast(vocab_file=str(cache/'vocab.txt'),do_lower_case=True)
model = BertModel.from_pretrained(str(cache),local_files_only=True,attn_implementation='eager').eval()
_ = model.requires_grad_(False)

@torch.no_grad()
def states(texts,max_length=64):
    # tokens:[B,T]；hidden_states 每层为 [B,T,128]，content 排除补齐和特殊词元。
    batch = tokenizer(texts,padding=True,truncation=True,max_length=max_length,
                      return_tensors='pt',return_special_tokens_mask=True)
    special = batch.pop('special_tokens_mask')
    # 特殊词元掩码只供我们池化使用，不是 BertModel 的输入参数。
    output = model(**batch,output_hidden_states=True)
    content = batch['attention_mask'].bool() & ~special.bool()
    assert content.any(1).all(), 'Each text must contain at least one content token'
    return output.hidden_states,batch,content
# %% [markdown]
# ### 工具函数：`masked_mean`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def masked_mean(hidden,mask):
    # mask:[B,T] 扩成 [B,T,1]，只平均内容位置，输出 [B,128]。
    return (hidden*mask[...,None]).sum(1)/mask.sum(1,keepdim=True).clamp_min(1)


# %% [markdown]
# ### 工具函数：`embed`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%
@torch.no_grad()
def embed(texts):
    # 分批提取最后层内容均值，返回 [文本数,128]；编码器保持冻结。
    parts=[]
    for start in range(0,len(texts),32):
        hs,_,mask=states(texts[start:start+32])
        parts.append(masked_mean(hs[-1],mask))
    return torch.cat(parts)
# endregion model

# %% [markdown]
# 小型 bank 词义任务。训练和测试问句不同，标签由作者按上下文标注。
# 所有层、池化、岭参数预先固定；这不识别预训练数据是否曾包含类似文本。

# %%
# region data
finance_train=['the bank approved my loan','the bank accepted the deposit','the bank opened a savings account','the bank issued a debit card','the bank transferred funds','the bank charged interest']
river_train=['the bank beside the river is steep','the bank was covered with wet grass','the bank collapsed into the stream','the bank of the river flooded','the bank supports nesting birds','the bank was muddy after rain']
finance_test=['the bank handles international payments','the bank manages a mortgage','the bank has cash reserves','the bank offers credit to customers']
river_test=['the bank slopes down to the water','the bank near the stream has trees','the bank eroded during the flood','the bank forms the edge of the river']
train_text=finance_train+river_train
test_text=finance_test+river_test
train_y=torch.tensor([1.]*6+[-1.]*6,dtype=torch.float64)
test_y=torch.tensor([True]*4+[False]*4)
hs,batch,content=states(train_text+test_text)
bank_id=tokenizer.convert_tokens_to_ids('bank')
positions=(batch['input_ids']==bank_id)
assert (positions.sum(1)==1).all()
# endregion data

# %%
# region pooling
def readout(train_z,test_z):
    mean=train_z.mean(0)
    scale=train_z.std(0).clamp_min(1e-4)
    def design(z):
        z=((z-mean)/scale).double()
        return torch.cat((z,torch.ones(len(z),1,dtype=z.dtype)),1)
    a,b=design(train_z),design(test_z)
    penalty=torch.eye(a.shape[1],dtype=a.dtype)*1.
    penalty[-1,-1]=0
    w=torch.linalg.solve(a.T@a+penalty,a.T@train_y)
    return ((b@w>0)==test_y).double().mean().item()

rows={}
for layer,hidden in enumerate(hs):
    pooled={'bank':hidden[positions],'cls':hidden[:,0],
            'mean':masked_mean(hidden,content),'naive_mean':hidden.mean(1)}
    rows[str(layer)]={}
    for method,z in pooled.items():
        rows[str(layer)][method]=readout(z[:12],z[12:])
    print(f'layer{layer}: '+', '.join(f'{k}={v:.6f}' for k,v in rows[str(layer)].items()))
# endregion pooling

# %%
# region padding
short='the bank approved my loan'
long='the bank approved my loan after a detailed assessment of collateral and income'
h1,_,m1=states([short])
h2,b2,m2=states([short,long])
masked_error=(masked_mean(h1[-1],m1)[0]-masked_mean(h2[-1],m2)[0]).abs().max().item()
naive_error=(h1[-1].mean(1)[0]-h2[-1].mean(1)[0]).abs().max().item()
assert masked_error<1e-4
# Padding queries may produce nonzero states even when valid queries cannot attend to padding keys.
print(f'Padding composition: masked mean max difference={masked_error:.3e}; naive mean max difference={naive_error:.6f}')
print('Protocol: 12 labeled train / 8 held-out template sentences; fixed ridge1.0; layer0 includes position/type/LayerNorm; single frozen checkpoint')
# endregion padding
result={'rows':rows,'padding':{'masked_error':masked_error,'naive_error':naive_error},
        'texts':{'train':train_text,'test':test_text},
        'panels':[{'title':'Frozen bank-sense probe; 8 held-out sentences','ylabel':'Accuracy','xlabel':'Hidden-state index',
                   'traces':[{'name':method,'x':[0,1,2],'y':[rows[str(i)][method] for i in range(3)]} for method in ['bank','cls','mean']]},
                  {'title':'Same sentence; different padding batch','ylabel':'Max coordinate difference','labels':['masked mean','naive mean'],
                   'groups':[[masked_error],[naive_error]]}]}
result['reader_walkthrough'] = reader_example

# %%
# region evidence
# 保存同一运行的数值证据，正文输出、notebook 与配图由构建器逐项核对。
for panel in result['panels']:
    values = panel.get('groups', []) + [trace['y'] for trace in panel.get('traces', [])]
    assert all(torch.isfinite(torch.tensor(v)).all() for v in values)
result['model'] = {'id': MODEL_ID, 'revision': REVISION, 'sha256': MODEL_FILES,
                   'parameters': sum(p.numel() for p in model.parameters())}
if 'GENERAL' in globals():
    result['fixture_sha256'] = hashlib.sha256(json.dumps([GENERAL,DOMAIN],ensure_ascii=False).encode()).hexdigest()
output_dir = os.environ.get('REPRESENTATION_OUTPUT_DIR')
if output_dir:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    (target / 'contextual-representations.json').write_text(json.dumps(result, indent=2) + '\n')
# endregion evidence

# %% [markdown]
# 图中误差线是三个训练初始化的最小值到最大值；固定模型机制检查只有一次运行。
# 练习：先预测一种预处理或训练条件改变的影响，再改动完整脚本重新执行。
# 核对任务定义、数据切分和实际输出，不只比较训练损失。

# %%
if 'ipykernel' in sys.modules:
    panels = result['panels']
    fig = make_subplots(rows=1, cols=len(panels), subplot_titles=[p['title'] for p in panels])
    for i, panel in enumerate(panels, 1):
        if 'groups' in panel:
            means = [sum(v) / len(v) for v in panel['groups']]
            fig.add_trace(go.Bar(x=panel['labels'], y=means,
                error_y=dict(type='data', symmetric=False,
                    array=[max(v)-m for v,m in zip(panel['groups'],means)],
                    arrayminus=[m-min(v) for v,m in zip(panel['groups'],means)]), showlegend=False), row=1,col=i)
        else:
            for trace in panel['traces']:
                fig.add_trace(go.Scatter(x=trace['x'],y=trace['y'],name=trace['name'],mode='lines+markers'),row=1,col=i)
        fig.update_yaxes(title_text=panel['ylabel'],row=1,col=i)
        fig.update_xaxes(title_text=panel.get('xlabel',''),row=1,col=i)
    fig.update_layout(template='plotly_white',height=440,width=1100)
    fig.show(renderer='plotly_mimetype')
