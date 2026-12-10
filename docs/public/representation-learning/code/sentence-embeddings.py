# %% [markdown]
# # 句向量与语义对比学习
# 冻结同一预训练 BERT，训练句子级共享投影，并在留出问法上检查检索。
# 运行：python sentence-embeddings.py
# 正文：https://lewislau86.github.io/representation-learning/sentence-embeddings

# %% [markdown]
# ## 入门手算：从正确名次复算检索指标
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(ranks):
    r=torch.tensor(ranks,dtype=torch.float64)
    assert (r>=1).all()
    return dict(recall_at_1=(r<=1).double().mean().item(),recall_at_3=(r<=3).double().mean().item(),
                mrr=(1/r).mean().item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把最后一个名次改为 3，比较 Recall@1、Recall@3 和 MRR。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_ranks = (1,2,6)
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_ranks)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把最后一个名次改为 3，比较 Recall@1、Recall@3 和 MRR。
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

# %%
# region fixtures
# Each row: id, canonical document, 3 training, 1 validation, 2 held-out test questions.
GENERAL=[
('password','Reset a forgotten account password.', ['I forgot my password','help reset my login secret','change the password for my account','recover my login password','I cannot remember my sign in password','how can I get a new account password']),
('card','Freeze a lost bank card.', ['freeze my missing card','my bank card was stolen','block a lost debit card','suspend the card I lost','I cannot find my payment card','stop anyone using my stolen card']),
('transfer','Send money to another bank account.', ['transfer money to another person','send funds to my friend','make a bank transfer','move cash to a different account','pay money into my friends bank account','how do I send an account to account payment']),
('refund','Request a refund for a purchase.', ['I want my purchase refunded','return the money for an item','request a purchase refund','get my money back after shopping','can I recover the amount I paid for this product','reverse the charge for my returned goods']),
('invoice','Download an invoice for a payment.', ['download my payment invoice','get a receipt for the bill','where is the purchase invoice','save my billing receipt','I need a document showing what I paid','obtain a copy of the invoice']),
('delete','Delete an online user account.', ['delete my account permanently','remove my user profile','close my online account','erase the profile I created','I no longer want this user account','permanently remove my membership']),
('flight','Book an airline ticket.', ['book a flight to another city','buy a plane ticket','reserve an airline seat','make a flight booking','I need to purchase an air ticket','find me a seat on a plane']),
('hotel','Reserve a hotel room.', ['book a room in a hotel','reserve overnight accommodation','find a hotel for my trip','make a hotel reservation','I need somewhere to stay tonight','arrange a room for my holiday']),
('baggage','Report a missing checked suitcase.', ['my checked bag is missing','report lost airline luggage','the airport lost my suitcase','find my checked baggage','my suitcase never arrived at the carousel','how do I recover a bag lost during my flight']),
('pasta','Cook pasta in boiling water.', ['how long should pasta boil','cook noodles in water','prepare spaghetti for dinner','boil some pasta for lunch','when do I take spaghetti out of hot water','what is the way to cook dried noodles']),
('bread','Bake bread in an oven.', ['bake a loaf of bread','make bread in my oven','how to cook bread dough','prepare a fresh loaf','what temperature is used to bake dough','I want homemade bread from the oven']),
('rice','Cook rice in a pot.', ['how much water for rice','cook rice on the stove','prepare steamed rice','boil rice in a saucepan','what is the water ratio when making rice','make a pot of rice for dinner'])]
DOMAIN=[
('market','Place a market order for immediate execution.', ['buy at the current market price','submit a market order','trade immediately at available prices','send an order that executes right away','I want to buy now without a price limit','which order takes the current available offer']),
('limit','Place a limit order with a maximum purchase price.', ['buy only below my chosen price','submit a limit order','set a maximum price for my buy','wait until the market reaches my limit price','I refuse to pay more than my specified amount','which order waits for my desired purchase price']),
('cancel','Cancel an unfilled trading order.', ['cancel my pending trade','withdraw an unfilled order','stop the order before execution','remove my outstanding trade instruction','my order is waiting and I want to cancel it','prevent the pending buy from being filled']),
('status','Check whether a trading order has filled.', ['check my order status','was my trade filled','is the order executed yet','show the execution state of my trade','did the exchange complete my buy','how do I know whether the trade is still pending']),
('deposit','Deposit funds into a brokerage account.', ['deposit cash into my broker','fund my trading account','add money to the brokerage','put funds in my investment account','how do I top up the cash used for trading','move money from my bank to my broker']),
('withdraw','Withdraw funds from a brokerage account.', ['withdraw cash from my broker','take money out of the trading account','send brokerage funds to my bank','remove cash from my investment account','how can I transfer my trading cash back to the bank','I want to cash out from my broker']),
('balance','Check available cash in a brokerage account.', ['check available trading cash','show my brokerage balance','how much cash can I trade with','find the funds available in my account','what amount is free for buying shares','display my uncommitted investment account cash']),
('fees','Find trading commissions and fees.', ['how much commission is charged','check my trading fees','what does this trade cost in fees','show brokerage charges','how much will the broker charge for execution','find the fee schedule for buying shares']),
('margin','Explain required collateral for a leveraged position.', ['how much margin is required','collateral needed for leverage','calculate initial trading margin','show the security deposit for this position','what funds must I pledge before borrowing to trade','explain the collateral requirement for leveraged buying']),
('liquidation','Explain forced liquidation after insufficient margin.', ['why was my position liquidated','forced closing after a margin shortage','what causes a margin liquidation','broker closed my trade for low collateral','why did inadequate margin trigger an automatic sale','explain forced position closure when collateral falls']),
('short','Explain borrowing and selling shares short.', ['how do I sell shares short','borrow stock to sell it','explain short selling','profit when a stock price falls','can I sell borrowed shares and buy them back later','how does selling stock I borrowed work']),
('spread','Explain the difference between bid and ask prices.', ['what is the bid ask spread','difference between buy and sell quotes','explain the quote gap','how far apart are bid and ask','why is the offer price above the bid','calculate the gap between the best buying and selling price'])]
# endregion fixtures

# %% [markdown]
# 冻结 BERT 后训练一个共享投影；每个批次恰好每个意图一个问题，避免同意图伪负例。
# 仅训练前三种问法，第四种记录验证，最后两种为固定留出；不由测试集选参。

# %%
# region training
class Adapter(nn.Module):
    def __init__(self):
        super().__init__()
        self.projection=nn.Linear(128,64,bias=False)
    def forward(self,x):
        return F.normalize(self.projection(x),dim=-1)


def make_plan(n,steps,seed):
    # 每步为每个意图选一种训练问法，计划生成器独立于投影初始化。
    return torch.randint(3,(steps,n),generator=torch.Generator().manual_seed(seed))


def pair_loss(adapter,query,document,temperature=.1):
    # 相似度矩阵 [意图数,意图数]；正确问答位于对角线，两个方向平均。
    logits=adapter(query)@adapter(document).T/temperature
    target=torch.arange(len(query))
    # 第i个问题匹配第i个文档；softmax 的其他列作为该步负例。
    return (F.cross_entropy(logits,target)+F.cross_entropy(logits.T,target))/2


def fit(adapter,queries,documents,plan,extra=None):
    # queries:[意图数,3,128]；每步每个意图取一个问题，降低同意图伪负例。
    opt=torch.optim.Adam(adapter.parameters(),lr=.003)
    history=[]
    for step,choices in enumerate(plan):
        query=queries[torch.arange(len(queries)),choices]
        loss=pair_loss(adapter,query,documents)
        if extra is not None:
            general_q,general_d,general_plan=extra
            other=general_q[torch.arange(len(general_q)),general_plan[step]]
            loss=(loss+pair_loss(adapter,other,general_d))/2
        opt.zero_grad();loss.backward();opt.step()
        if (step+1)%50==0:history.append({'step':step+1,'train_loss':loss.item()})
    return history


# %% [markdown]
# ### 工具函数：`retrieval`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%
@torch.no_grad()
def retrieval(adapter,query,documents,labels):
    # 对全部规范文档精确排序；labels 是每个查询唯一相关文档的下标。
    q=F.normalize(query,dim=-1) if adapter is None else adapter(query)
    d=F.normalize(documents,dim=-1) if adapter is None else adapter(documents)
    ranks=(q@d.T).argsort(dim=1,descending=True,stable=True)
    positions=(ranks==labels[:,None]).nonzero()[:,1]+1
    # nonzero 取每行命中列，再加1把零基下标变成检索名次。
    return {'recall1':(positions<=1).double().mean().item(),
            'recall3':(positions<=3).double().mean().item(),
            'mrr':(1/positions.double()).mean().item()}
# %% [markdown]
# ### 工具函数：`prepare`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def prepare(records):
    # 六种问法按3/1/2切分；候选规范文档训练可见，留出的是新问法。
    # The evaluation split is a question split; canonical documents remain shared.
    texts=[text for row in records for text in row[2]]
    assert len({row[0] for row in records})==len(records)
    assert all(len(row[2])==6 for row in records) and len(set(texts))==len(texts)
    documents=embed([row[1] for row in records])
    query=embed([text for row in records for text in row[2]]).reshape(len(records),6,128)
    labels=torch.arange(len(records)).repeat_interleave(2)
    return query[:,:3],query[:,3],query[:,4:].reshape(-1,128),documents,labels
# endregion training

# %%
# region experiment
train_q,val_q,test_q,documents,labels=prepare(GENERAL)
plan=make_plan(len(GENERAL),200,1510)
rows=[]
base=retrieval(None,test_q,documents,labels)
for seed in SEEDS:
    torch.manual_seed(seed)
    adapter=Adapter()
    history=fit(adapter,train_q,documents,plan)
    if seed == 11:
        with torch.no_grad():
            visual_after=adapter(test_q) @ adapter(documents).T
    rows.append({'seed':seed,**retrieval(adapter,test_q,documents,labels),
                 'validation':retrieval(adapter,val_q,documents,torch.arange(len(GENERAL))),
                 'history':history})
print('Frozen mean baseline: '+', '.join(f'{k}={v:.6f}' for k,v in base.items()))
for metric in ['recall1','recall3','mrr']:
    print(f'Trained shared projection {metric}: {summary([r[metric] for r in rows])}')
print('Protocol: 12 candidate intents; 36 train / 12 validation / 24 held-out queries; 200 updates; batch12; Adam0.003; temperature0.1; 3 projection seeds; BERT frozen')
# endregion experiment
result={'rows':rows,'baseline':base,'protocol':{'steps':200,'batch_seed':1510,'projection_parameters':8192,
        'split':'first3 train / fourth validation / final2 test; canonical documents shared as retrieval corpus'},
        'panels':[{'title':'Held-out queries; fixed 12-document corpus','ylabel':'Retrieval score','labels':['mean R@1','adapted R@1','mean MRR','adapted MRR'],
                   'groups':[[base['recall1']],[r['recall1'] for r in rows],[base['mrr']],[r['mrr'] for r in rows]]}]}
result['reader_walkthrough'] = reader_example

# %%
# region before_after
# 两张矩阵使用完全相同的24条留出问法和12篇训练可见规范文档。
# 规范文档不留出；测试只检验新问法，不能声称未见文档迁移。
with torch.no_grad():
    visual_before=F.normalize(test_q,dim=1) @ F.normalize(documents,dim=1).T
visual_names=[r[0] for r in GENERAL]
visual_query_names=[f'{visual_names[int(i)]} q{j%2+1}' for j,i in enumerate(labels)]
result['views']=[
    dict(kind='heatmap',title='Before adaptation: held-out query-document cosine',z=visual_before.tolist(),vmin=-1.,vmax=1.,x=visual_names,y=visual_query_names,xlabel='candidate document intent',ylabel='held-out query intent'),
    dict(kind='heatmap',title='After shared projection: same queries, seed11',z=visual_after.tolist(),vmin=-1.,vmax=1.,x=visual_names,y=visual_query_names,xlabel='candidate document intent',ylabel='held-out query intent')]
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
    (target / 'sentence-embeddings.json').write_text(json.dumps(result, indent=2) + '\n')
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
# 矩阵颜色范围统一为−1到1，查询和候选顺序固定；结论以完整三种子检索指标为准。

# %%
SLUG='sentence-embeddings'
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
