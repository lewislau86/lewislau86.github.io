# %% [markdown]
# # 词元与嵌入空间
# 固定词表与输入嵌入，检查子词、未知词、词向量近邻与词序丢失。
# 运行：python token-embeddings.py
# 正文：https://lewislau86.github.io/representation-learning/token-embeddings

# %% [markdown]
# ## 入门手算：整数 ID 只负责查表
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(token_ids):
    table=torch.tensor([[1.,2.],[3.,4.],[5.,6.]])
    ids=torch.tensor(token_ids)
    output=table[ids]
    return dict(ids=ids.tolist(), vectors=output.tolist(), shape=list(output.shape))
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把第一个 ID 从 1 改成 2，只会换成表的第三行。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_token_ids = (1,0,1)
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_token_ids)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把第一个 ID 从 1 改成 2，只会换成表的第三行。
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

import numpy as np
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
# 先预测：改变词序会改变词袋平均吗？英文词表会怎样处理中文？
# 这里直接读取 input embedding；BERT 的位置和类型嵌入属于下一步，不混入本节余弦。

# %%
# region lookup
texts=['the bank accepted deposits','the bank borders a river','representations are contextual','liquidity microstructure','流动性 风险']
token_rows=[]
for text in texts:
    ids=tokenizer(text,add_special_tokens=False)['input_ids']
    token_rows.append({'text':text,'tokens':tokenizer.convert_ids_to_tokens(ids),'ids':ids})
    print(f'{text!r}: {token_rows[-1]["tokens"]}')
weight=model.get_input_embeddings().weight.detach()
ids=torch.tensor(token_rows[0]['ids'])
assert torch.equal(F.embedding(ids,weight),weight[ids])
bank=tokenizer.convert_tokens_to_ids('bank')
normalized=F.normalize(weight,dim=1)
scores=normalized@normalized[bank]
scores[bank]=float('-inf')
neighbors=scores.topk(8).indices.tolist()
print('bank input-embedding neighbors: '+', '.join(tokenizer.convert_ids_to_tokens(neighbors)))
# endregion lookup

# %%
# region order
a='the buyer paid the seller'
b='the seller paid the buyer'
def input_mean(text):
    ids=tokenizer(text,add_special_tokens=False)['input_ids']
    return weight[ids].mean(0)
mean_a,mean_b=input_mean(a),input_mean(b)
order_error=(mean_a-mean_b).abs().max().item()
assert torch.allclose(mean_a,mean_b,atol=1e-6)
print(f'Input-embedding mean, reversed roles: max difference={order_error:.3e}')
context=embed([a,b])
context_cos=F.cosine_similarity(context[0],context[1],dim=0).item()
print(f'Contextual last-layer mean, reversed roles: cosine={context_cos:.6f}')
# Same token ID always retrieves exactly the same static vector, regardless of sentence.
assert tokenizer(texts[0])['input_ids'][2]==tokenizer(texts[1])['input_ids'][2]==bank
# endregion order
print('Protocol: fixed pretrained model; one deterministic mechanism check; no training or semantic benchmark')
result={'tokens':token_rows,'neighbors':tokenizer.convert_ids_to_tokens(neighbors),
        'order_error':order_error,'context_cosine':context_cos,
        'panels':[{'title':'One word ID; static input neighbors','ylabel':'Input-embedding cosine','labels':tokenizer.convert_ids_to_tokens(neighbors),
                   'groups':[[scores[i].item()] for i in neighbors]},
                  {'title':'Word order and mean pooling','ylabel':'Pair cosine','labels':['input mean','context mean'],
                   'groups':[[F.cosine_similarity(mean_a,mean_b,dim=0).item()],[context_cos]]}]}
result['reader_walkthrough'] = reader_example

# %%
# region before_after
# 同一批词元，先查表再经过上下文层；只画前16维作数值示例，不将坐标解释成概念。
visual_texts=texts[:2]
visual_batch=tokenizer(visual_texts,padding=True,return_tensors='pt')
with torch.no_grad():
    visual_static=model.get_input_embeddings()(visual_batch['input_ids'])
    visual_context=model(**visual_batch).last_hidden_state
visual_labels=[];static_rows=[];context_rows=[]
for row in range(2):
    for position,token in enumerate(tokenizer.convert_ids_to_tokens(visual_batch['input_ids'][row].tolist())):
        if visual_batch['attention_mask'][row,position] and token not in ('[CLS]','[SEP]'):
            visual_labels.append(f'{row+1}: {token}')
            static_rows.append(visual_static[row,position,:16].tolist())
            context_rows.append(visual_context[row,position,:16].tolist())
visual_bank_positions=[(visual_batch['input_ids'][i]==bank).nonzero().item() for i in range(2)]
static_bank=torch.stack([visual_static[i,j] for i,j in enumerate(visual_bank_positions)])
context_bank=torch.stack([visual_context[i,j] for i,j in enumerate(visual_bank_positions)])
assert torch.equal(static_bank[0],static_bank[1])
result['views']=[
    dict(kind='heatmap',title='Before context: input lookup, same bank ID',z=static_rows,x=list(range(16)),y=visual_labels,xlabel='first 16 of 128 coordinates',ylabel='sentence: token'),
    dict(kind='heatmap',title='After context: same tokens, last hidden layer',z=context_rows,x=list(range(16)),y=visual_labels,xlabel='first 16 of 128 coordinates',ylabel='sentence: token'),
    dict(title='Before: bank lookup is identical in two sentences',xlabel='embedding coordinate',ylabel='input embedding',traces=[dict(name=f'sentence {i+1}',x=list(range(128)),y=static_bank[i].tolist()) for i in range(2)]),
    dict(title='After: bank state changes with context',xlabel='hidden coordinate',ylabel='last hidden state',traces=[dict(name=f'sentence {i+1}',x=list(range(128)),y=context_bank[i].tolist()) for i in range(2)])]
# endregion before_after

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
    (target / 'token-embeddings.json').write_text(json.dumps(result, indent=2) + '\n')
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

# %% [markdown]
# 前后图只检查固定检查点的计算变化，不证明词义已被可靠分离。

# %%
SLUG='token-embeddings'
# %%
# region plotting
# 命令行运行只保存数值；在 notebook 内增加交互图，不改变训练随机数和输出记录。
if 'ipykernel' in sys.modules:
    for key, suffix in (('views', 'before-after'),):
        panels = result[key]
        columns = min(2, len(panels))
        rows_count = (len(panels) + columns - 1) // columns
        fig = make_subplots(rows=rows_count, cols=columns,
                            subplot_titles=[p['title'] for p in panels])
        for j, p in enumerate(panels):
            r, c = j // columns + 1, j % columns + 1
            if p.get('kind') == 'heatmap':
                subplot = fig.get_subplot(r,c)
                xd,yd = subplot.xaxis.domain,subplot.yaxis.domain
                fig.add_trace(go.Heatmap(z=p['z'], x=p.get('x'), y=p.get('y'),
                    colorscale='Viridis', showscale=True, zmin=p.get('vmin'), zmax=p.get('vmax'),
                    colorbar=dict(x=xd[1]+.01,y=(yd[0]+yd[1])/2,len=yd[1]-yd[0],
                                  thickness=10,tickfont=dict(size=9))), row=r, col=c)
                if p.get('image'): fig.update_yaxes(autorange='reversed', row=r, col=c)
            elif p.get('kind') == 'scatter':
                xy, labels = np.array(p['points']), np.array(p['labels'])
                for edge in p.get('edges', []):
                    v = xy[edge]
                    fig.add_trace(go.Scatter(x=v[:,0], y=v[:,1], mode='lines',
                        line=dict(color='#cbd5e1', width=1), showlegend=False), row=r,col=c)
                for label in sorted(set(labels.tolist())):
                    pts = xy[labels == label]
                    fig.add_trace(go.Scatter(x=pts[:,0], y=pts[:,1], mode='markers',
                        marker=dict(size=6, color=['#1f77b4','#ff7f0e','#2ca02c','#d62728','#9467bd','#8c564b','#e377c2','#7f7f7f','#bcbd22','#17becf'][int(label)%10]), name=f'class {label}',
                        showlegend=j == next(k for k,q in enumerate(panels) if q.get('kind') == 'scatter')), row=r,col=c)
            elif 'groups' in p:
                means = [float(np.mean(v)) for v in p['groups']]
                fig.add_trace(go.Bar(x=p['labels'], y=means, showlegend=False,
                    error_y=dict(type='data', symmetric=False,
                        array=[max(v)-m for v,m in zip(p['groups'],means)],
                        arrayminus=[m-min(v) for v,m in zip(p['groups'],means)])), row=r,col=c)
            else:
                for t in p['traces']:
                    fig.add_trace(go.Scatter(x=t['x'], y=t['y'], name=t['name'],
                        mode='lines', showlegend=True), row=r,col=c)
            fig.update_xaxes(title_text=p.get('xlabel',''), row=r,col=c)
            fig.update_yaxes(title_text=p.get('ylabel',''), row=r,col=c)
        # 预览生成器据此对应静态图，避免多张交互图都指向同一张指标图。
        fig.update_layout(template='plotly_white', height=360*rows_count, width=1100,
                          meta=dict(artifact=SLUG + '-' + suffix + '.svg'))
        fig.show(renderer='plotly_mimetype')
# endregion plotting
