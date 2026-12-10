# %% [markdown]
# # 从编码器到持续更新的表征系统
# 训练小型编码器，实际落盘向量索引与发布指针，验证混版本拒绝、质量门禁和回滚。
# 运行：python representation-systems.py；安装 requirements.txt。CPU 单线程，无外部数据。
# 正文：https://lewislau86.github.io/representation-learning/representation-systems

# %% [markdown]
# ## 入门手算：同版本与混版本的二维检索
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(flip_query):
    query=torch.tensor([1.,0.])
    documents=torch.tensor([[1.,0.],[-1.,0.]])
    original=query@documents.T
    consistent=(-query)@(-documents).T
    mixed=(-query if flip_query else query)@documents.T
    assert torch.equal(original,consistent)
    return dict(v1=original.tolist(),v2_complete=consistent.tolist(),mixed=mixed.tolist(),
                current_pointer_example='index-v2.pt')
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 flip_query 改为 False，混用诊断回到原排名。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_flip_query = True
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_flip_query)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 flip_query 改为 False，混用诊断回到原排名。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
import plotly.graph_objects as go
from plotly.subplots import make_subplots

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
SEEDS = (11, 22, 33)


def digest(tensors):
    """摘要含 dtype、shape 和连续字节，防止只比较种子而忽略实际输入。"""
    h = hashlib.sha256()
    for t in tensors:
        h.update(str((str(t.dtype), list(t.shape))).encode())
        h.update(t.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def summary(values):
    return f'{np.mean(values):.6f} [{min(values):.6f}, {max(values):.6f}]'
# %% [markdown]
# ### 工具函数：`bars`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def bars(title, ylabel, names, values):
    return dict(title=title, ylabel=ylabel, labels=names, groups=values)
# %% [markdown]
# ### 工具函数：`line`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def line(title, xlabel, ylabel, traces):
    return dict(title=title, xlabel=xlabel, ylabel=ylabel, traces=traces)
# %% [markdown]
# ### 工具函数：`trace`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def trace(name, y):
    return dict(name=name, x=list(range(len(y))), y=y)
# %% [markdown]
# ### 工具函数：`heat`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def heat(title, z):
    return dict(kind='heatmap', title=title, z=z.tolist(), xlabel='feature', ylabel='feature')

# %%
# region data
def samples(n,seed):
    g=torch.Generator().manual_seed(seed)
    labels=torch.randint(8,(n,),generator=g)
    x=torch.randn(n,12,generator=g)*.45
    x[:,:8]+=F.one_hot(labels,8)*3.
    x[:,8:]*=10  # 四个高幅度无关字段，让原始距离受到干扰。
    return x,labels

train,y_train=samples(640,3000)
corpus,y_corpus=samples(160,3001)
validation,y_validation=samples(128,3002)
test,y_test=samples(256,3003)
mean,scale=train.mean(0),train.std(0).clamp_min(.01)
batches=torch.randint(640,(180,64),generator=torch.Generator().manual_seed(3004))
corpus_id=digest([corpus,y_corpus])
# endregion data

# %%
# region contracts
def encoder():
    return nn.Sequential(nn.Linear(12,24),nn.Tanh(),nn.Linear(24,6))


def model_contract(net):
    # 版本由实际权重、预处理、归一化与输入 schema 派生，名称只供人阅读。
    contract=dict(schema='fields12-f32-v1',preprocessing=digest([mean,scale]),
                  encoder=digest(list(net.parameters())),architecture=repr(net),dimension=6,metric='cosine',normalization='l2-eps1e-12')
    version=hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()
    return version,contract


def release(net, name, corpus_vectors):
    version,contract=model_contract(net)
    return dict(name=name,version=version,contract=contract,corpus=corpus_id,
                vectors=corpus_vectors,document_ids=torch.arange(len(corpus)),labels=y_corpus,
                vectors_sha256=digest([corpus_vectors]))


def encode(net,x):
    with torch.no_grad():return F.normalize(net((x-mean)/scale),dim=1)


def retrieve(bundle, query, query_version):
    if query_version != bundle['version']:
        raise ValueError('query/index version mismatch')
    vectors=bundle['vectors']
    if digest([vectors]) != bundle['vectors_sha256']:
        raise ValueError('index integrity mismatch')
    if not torch.isfinite(query).all() or not torch.allclose(query.norm(dim=1),torch.ones(len(query)),atol=1e-5):
        raise ValueError('invalid query norms')
    return bundle['labels'][(query@vectors.T).argmax(1)]
# %% [markdown]
# ### 工具函数：`quality`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def quality(bundle,net,x,y):
    # 查询版本来自实际编码器，不能照抄索引版本来绕过兼容检查。
    query_version,_=model_contract(net)
    return (retrieve(bundle,encode(net,x),query_version)==y).float().mean().item()
# %% [markdown]
# ### 工具函数：`activate`
# 先运行本格以定义它；调用处再核对输入、输出和形状。第一次阅读可先跳过函数内部细节。

# %%


def activate(folder,bundle,net):
    # 此小系统为单进程本地文件演示；先验证再写不可变产物，最后原子替换小指针。
    score=quality(bundle,net,validation,y_validation)
    if score < .90:raise ValueError('validation gate rejected')
    path=folder/(bundle['version']+'.pt')
    torch.save(bundle,path)
    loaded=torch.load(path,weights_only=True)
    assert loaded['version']==bundle['version']
    assert digest([loaded['vectors']])==loaded['vectors_sha256']
    temp=folder/'CURRENT.tmp'
    temp.write_text(bundle['version'])
    os.replace(temp,folder/'CURRENT')
    return score
# endregion contracts

# %%
# region experiment
rows=[]
for seed in SEEDS:
    torch.manual_seed(seed);v1=encoder();head=nn.Linear(6,8)
    opt=torch.optim.Adam(list(v1.parameters())+list(head.parameters()),lr=.006)
    for idx in batches:
        loss=F.cross_entropy(head(v1((train[idx]-mean)/scale)),y_train[idx])
        opt.zero_grad();loss.backward();opt.step()
    v1.eval()
    # v2 是最后输出层整体取反的受控升级，内部距离和同版本检索应严格保持。
    # 它不是质量提升；用已知几何等价关系隔离“向量坐标版本”问题。
    v2=copy.deepcopy(v1)
    with torch.no_grad():v2[-1].weight.mul_(-1);v2[-1].bias.mul_(-1)
    bad=nn.Linear(12,6,bias=False)
    with torch.no_grad():
        bad.weight.zero_();bad.weight[:4,8:]=torch.eye(4)
        bad.weight[4,8]=1;bad.weight[5,9]=1
    bundles=[release(net,name,encode(net,corpus)) for net,name in ((v1,'v1'),(v2,'v2'),(bad,'nuisance-only'))]
    b1,b2,bb= bundles
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        val1=activate(folder,b1,v1)
        try:retrieve(b1,encode(v2,validation),b2['version'])
        except ValueError:version_rejected=True
        else:version_rejected=False
        assert version_rejected
        val2=activate(folder,b2,v2)
        assert (folder/'CURRENT').read_text()==b2['version']
        try:activate(folder,bb,bad)
        except ValueError:gate_rejected=True
        else:gate_rejected=False
        assert gate_rejected and (folder/'CURRENT').read_text()==b2['version']
        # 读取当前完整索引提供查询，再把指针回滚到之前真实保存的版本。
        active=torch.load(folder/((folder/'CURRENT').read_text()+'.pt'),weights_only=True)
        active_score=quality(active,v2,test,y_test)
        activate(folder,b1,v1)
        rollback=torch.load(folder/((folder/'CURRENT').read_text()+'.pt'),weights_only=True)
        rollback_score=quality(rollback,v1,test,y_test)
        assert active_score==rollback_score
    # 仅诊断分支绕过契约，展示不保护时的后果；正式 retrieve 已拒绝。
    mixed=((encode(v2,test)@b1['vectors'].T).argmax(1))
    mixed_score=(y_corpus[mixed]==y_test).float().mean().item()
    raw=F.normalize(test,dim=1)@F.normalize(corpus,dim=1).T
    raw_score=(y_corpus[raw.argmax(1)]==y_test).float().mean().item()
    row=dict(seed=seed,raw_accuracy=raw_score,v1_accuracy=quality(b1,v1,test,y_test),
        mixed_accuracy=mixed_score,v2_accuracy=active_score,rollback_accuracy=rollback_score,
        bad_validation_accuracy=quality(bb,bad,validation,y_validation),validation=[val1,val2],
        mismatch_rejected=version_rejected,bad_release_rejected=gate_rejected,
        versions=[b['version'] for b in bundles])
    rows.append(row)
    if seed==11:
        example=dict(raw=raw[:24,:32],mixed=encode(v2,test[:24])@b1['vectors'][:32].T,
            v1=encode(v1,test[:24])@b1['vectors'][:32].T,v2=encode(v2,test[:24])@b2['vectors'][:32].T)
    print(f'seed{seed}: raw={raw_score:.6f}; v1={row["v1_accuracy"]:.6f}; unsafe mixed={mixed_score:.6f}; rebuilt v2={active_score:.6f}; rollback={rollback_score:.6f}; contracts/gate rejected={version_rejected}/{gate_rejected}')
print('Validation-only gate >=0.90; test queried after releases fixed. Atomic pointer is local single-writer; no concurrent-service or durability claim')
# endregion experiment
views=[dict(kind='heatmap',title=title,z=example[k].tolist(),xlabel='first32 corpus documents',ylabel='first24 held-out queries',vmin=-1,vmax=1)
       for k,title in (('raw','Before: raw cosine, nuisance-dominated'),('v1','After: learned v1, matching index'),
                       ('mixed','Failure: v2 query against v1 corpus'),('v2','After rebuild: v2 query and v2 index'))]
result=dict(rows=rows,views=views,
    panels=[bars('Synthetic held-out retrieval; mean and range','Top-1 class match',['raw','v1','unsafe mix','rebuilt v2','rollback'],
        [[r[k+'_accuracy'] for r in rows] for k in ('raw','v1','mixed','v2','rollback')]),
        bars('Rejected degraded candidate on validation, no test tuning','Validation accuracy',['v1','v2','bad'],
        [[r['validation'][0] for r in rows],[r['validation'][1] for r in rows],[r['bad_validation_accuracy'] for r in rows]])])
result['reader_walkthrough'] = reader_example
SLUG='representation-systems'
SCOPE='Synthetic class retrieval, learned encoder plus exactly equivalent sign-flip release; real local index save/load, version rejection, validation gate and pointer rollback; no production concurrency or ANN test'
PROTOCOL=dict(split=[640,160,128,256],data_seeds=[3000,3001,3002,3003],batch_seed=3004,steps=180,batch=64,validation_threshold=.90,corpus_digest=corpus_id)

# %%
# region evidence
result['scope'] = SCOPE
result['seeds'] = list(SEEDS)
result['protocol'] = PROTOCOL
output_dir = os.environ.get('REPRESENTATION_OUTPUT_DIR')
if output_dir:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / (SLUG + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
# endregion evidence

# %% [markdown]
# ## 读图练习
# 先检查每张图的样本、轴、单位与对照条件；再联系实际指标解释。
# 误差线为三次实验的最小到最大范围，不是置信区间。性能耗时图使用实测重复，
# 每次重跑都可变化；内存账本与设备分配器峰值是不同口径。

# %%
# region plotting
# 命令行运行只保存数值；在 notebook 内增加交互图，不改变训练随机数和输出记录。
if 'ipykernel' in sys.modules:
    for key, suffix in (('views', 'before-after'), ('panels', 'experiment')):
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
