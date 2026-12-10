# %% [markdown]
# # 领域语义与表征适配
# 从相同通用投影出发，比较纯领域与通用回放，分别检查两种留出任务。
# 运行：python domain-adaptation.py
# 正文：https://lewislau86.github.io/representation-learning/domain-adaptation

# %% [markdown]
# ## 入门手算：回放权重是怎样分配的
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(domain_weight):
    assert 0<=domain_weight<=1
    domain_loss,general_loss=2.,.5
    return dict(domain_weight=domain_weight, mixed_loss=domain_weight*domain_loss+(1-domain_weight)*general_loss)
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 domain_weight 改为 0.8，领域损失的权重变大；效果还要另训另测。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_domain_weight = 0.5
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_domain_weight)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 domain_weight 改为 0.8，领域损失的权重变大；效果还要另训另测。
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
# region adaptation
general=prepare(GENERAL)
domain=prepare(DOMAIN)
gq,gv,gt,gd,gl=general
dq,dv,dt,dd,dl=domain
preplan=make_plan(12,200,1510)
domainplan=make_plan(12,200,1610)
replayplan=make_plan(12,200,1611)
rows={name:[] for name in ['before','domain_only','replay']}
for seed in SEEDS:
    torch.manual_seed(seed)
    original=Adapter()
    _ = fit(original,gq,gd,preplan)
    for name in rows:
        adapter=Adapter()
        adapter.load_state_dict(original.state_dict())
        if name!='before':
            _ = fit(adapter,dq,dd,domainplan,extra=(gq,gd,replayplan) if name=='replay' else None)
        rows[name].append({'seed':seed,'general':retrieval(adapter,gt,gd,gl),
            'domain':retrieval(adapter,dt,dd,dl),
            'general_validation':retrieval(adapter,gv,gd,torch.arange(12)),
            'domain_validation':retrieval(adapter,dv,dd,torch.arange(12))})
# endregion adaptation
for name,rs in rows.items():
    print(f'{name}: general R@1 {summary([r["general"]["recall1"] for r in rs])}; domain R@1 {summary([r["domain"]["recall1"] for r in rs])}; general MRR {summary([r["general"]["mrr"] for r in rs])}; domain MRR {summary([r["domain"]["mrr"] for r in rs])}')
print('Protocol: each domain12 intents,36 train/12 validation/24 test queries; shared 200-update general pretraining; then200 domain updates; replay adds a separate12-pair general loss per update; BERT frozen; 3 seeds')
result={'rows':rows,'protocol':{'pretrain_plan':1510,'domain_plan':1610,'replay_plan':1611,
        'adaptation_steps':200,'replay_has_extra_compute':True},
        'panels':[{'title':'General held-out queries','ylabel':'Recall@1','labels':list(rows),
                   'groups':[[r['general']['recall1'] for r in rs] for rs in rows.values()]},
                  {'title':'Brokerage held-out queries','ylabel':'Recall@1','labels':list(rows),
                   'groups':[[r['domain']['recall1'] for r in rs] for rs in rows.values()]}]}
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
    (target / 'domain-adaptation.json').write_text(json.dumps(result, indent=2) + '\n')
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
