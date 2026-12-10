#!/usr/bin/env python3
"""Generate beginner concept diagrams; coordinates and hand examples are explicit, not benchmarks."""
import argparse
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/public/representation-learning/figures'
BLUE, TEAL, ORANGE, GRAY = '#2563eb', '#0f766e', '#b45309', '#64748b'


def text(x, y, value, size=17, color='#0f172a', anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(value)}</text>'


def line(x1, y1, x2, y2, color=GRAY, arrow=True):
    return f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{color}" stroke-width="2" fill="none"' + (' marker-end="url(#arrow)"' if arrow else '') + '/>'


def card(x, y, w, title, body, color=BLUE, h=76):
    content=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="white" stroke="{color}" stroke-width="1.6"/>'
    content+=text(x+16,y+27,title,18,color)
    for i, value in enumerate(body): content+=text(x+16,y+51+i*23,value,15)
    return content


def svg(title, body, height, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}" role="img" aria-labelledby="title desc">'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>'
            '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="#64748b"/></marker></defs>'
            f'<rect width="760" height="{height}" rx="16" fill="#f8fafc"/>'
            '<g font-family="system-ui,-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif">'+text(28,36,title,23)+body+'</g></svg>\n')


def training():
    body=card(28,64,320,'A · 输入 → 编码器','x → z；编码器含可训练参数'.split('|'))
    body+=line(350,103,407,103)
    body+=card(412,64,320,'B · 表征 → 预测头',['z → logit；头含可训练参数'])
    body+=line(572,142,572,180)
    body+=card(412,186,320,'C · 分数 + 标签 → 损失',['logit 与 y 比较，得到一个标量'],ORANGE)
    body+=line(410,224,352,224)
    body+=card(28,186,320,'D · 梯度 → 参数更新',['backward 算梯度；step 改参数'],TEAL)
    body+=line(190,184,190,145)
    body+=card(28,294,704,'手算核对：固定人工表征，只更新一个线性头',[
        'x=(2,1) → z=(2,5)；本例头只用 z₁；y=1；w=b=0',
        '梯度：(−1, −0.5)；学习率 0.1 → w=0.1，b=0.05',
        '新 logit=0.25；概率≈0.5622；损失从≈0.6931降至≈0.5759'],h=126)
    body+=text(28,451,'完整实验同时训练编码器与头；入门手算先固定编码器，缩小观察范围。',15,GRAY)
    return svg('一次训练：先计算，再沿梯度更新',body,478,'数据前向流到损失；梯度返回编码器和预测头。数字对应第一章确定性手算。')


def evaluation():
    labels=[('A · 拟合编码器','训练输入 + 当前训练目标；测试数据保持封存',BLUE),
            ('B · 冻结表征，拟合新探针','编码器参数固定；只用训练标签拟合读出头',TEAL),
            ('C · 用验证集选择候选配置','如训练 0 或 20 步；先比较验证损失，再锁定配置',ORANGE),
            ('D · 最后一次测试','选定之后才读取测试标签，报告留出指标',BLUE)]
    body=''
    for i,(title,desc,color) in enumerate(labels):
        y=65+108*i;body+=card(28,y,704,title,[desc],color)
        if i<3:body+=line(380,y+78,380,y+102)
    body+=text(28,510,'eval() 控制层的行为；冻结还需关闭参数梯度，并从优化器移除这些参数。',15,GRAY)
    return svg('评估的四个阶段：谁用标签，谁被更新',body,540,'图解冻结评估；第四章小例子固定人工表征，只演示后两阶段的验证选择。')


def language():
    rows=[('文本 → 分词','例如词或子词 → token ID；ID 是查表下标，不是语义大小'),
          ('输入嵌入 E[ID]','[B,T,D]；同一个 ID 查到相同输入向量'),
          ('上下文编码器 → 隐藏状态 H','[B,T,D]；同一个词的输出会随可见上下文变化'),
          ('有效位置池化 → 句向量 z','[B,D]；供相似度、检索、读出使用')]
    body=''
    for i,(title,desc) in enumerate(rows):
        y=64+i*106;body+=card(28,y,704,title,[desc],TEAL if i==3 else BLUE)
        if i<3:body+=line(380,y+78,380,y+101)
    body+=text(28,504,'另一条输出：隐藏状态 → 词表 logits [B,T,V]，用于词表预测。',17,ORANGE)
    body+=text(28,535,'本书实际运行两层英文 BERT；生成式大模型需另验分词、因果可见性与池化。',15,GRAY)
    return svg('语言表征：先分清四种向量',body,562,'查表向量、上下文隐藏状态、句向量和词表分数承担不同用途。')


def masks():
    body=text(28,76,'行：当前查询位置；列：可读取的位置。蓝色=允许，浅灰=禁止。',17)
    tokens=['t₁','t₂','t₃','PAD']
    for x,title,causal in [(46,'双向编码器（有效查询行）',False),(414,'因果解码器（有效查询行）',True)]:
        body+=text(x,115,title,18,BLUE)
        for j,t in enumerate(tokens):body+=text(x+72+j*57,149,t,15,anchor='middle')
        for i in range(3):
            body+=text(x+12,188+i*54,tokens[i],16)
            for j in range(4):
                ok=j<3 and (not causal or j<=i)
                body+=f'<rect x="{x+45+j*57}" y="{163+i*54}" width="50" height="46" rx="5" fill="{BLUE if ok else "#e2e8f0"}"/>'
    body+=card(28,350,704,'PAD 有两处需要处理',[
        '注意力：有效 token 不读 PAD 列；图中省略了无效查询行。',
        '池化：只汇总有效输出；屏蔽 PAD 列不保证 PAD 输出自动为零。',
        '例：[1,0]、[0,1]、PAD=[9,9]；有效均值=[0.5,0.5]。'],TEAL,h=126)
    return svg('注意力掩码与池化掩码各管一步',body,504,'两种注意力可见范围示意及有效位置均值池化手算。')


def order_book():
    body=text(28,76,'教学快照；价格单位一致；tick=0.01；数量为聚合挂单量。',17)
    body+=card(28,102,340,'买方：从最高价向下',['买一 100.00    数量 30','买二   99.99    数量 20','买三   99.98    数量 10'],BLUE,h=132)
    body+=card(392,102,340,'卖方：从最低价向上',['卖一 100.02    数量 10','卖二 100.03    数量 20','卖三 100.04    数量 10'],ORANGE,h=132)
    body+=card(28,264,704,'最优报价决定当前参考量',[
        '价差=100.02−100.00=0.02=2 tick',
        '中间价=(100.00+100.02)/2=100.01',
        '未来中间价=100.02 → 收益≈0.9999 bps'],TEAL,h=126)
    body+=text(28,424,'中间价是预测参考；实际买入、卖出还需考虑报价、深度、延迟和费用。',15,GRAY)
    return svg('认清三档盘口，再定义预测目标',body,451,'三档教学数字与第十八、十九章手算一致。')


def graph():
    body=text(28,76,'三节点链；特征为 1、2、3。加自环后，每个节点也保留自身。',17)
    for i,(v,d) in enumerate([(1,2),(2,3),(3,2)]):
        x=150+230*i
        body+=f'<circle cx="{x}" cy="160" r="43" fill="white" stroke="{BLUE}" stroke-width="2"/>'
        body+=text(x,167,f'x={v}',21,BLUE,'middle')+text(x,232,f'度={d}',17,TEAL,'middle')
        body+=f'<path d="M{x-24},124 C{x-65},66 {x+65},66 {x+24},124" fill="none" stroke="{TEAL}" stroke-width="2" marker-end="url(#arrow)"/>'
        if i<2:body+=line(x+45,160,x+184,160,arrow=False)
    body+=card(28,275,704,'对称归一化：相邻项乘 1 / √(dᵢdⱼ)',[
        '左节点：1/2 × 1 + 1/√6 × 2 ≈ 1.3165',
        '中节点：1/√6 × 1 + 1/3 × 2 + 1/√6 × 3 ≈ 2.2997',
        '右节点：1/√6 × 2 + 1/2 × 3 ≈ 2.3165'],TEAL,h=126)
    body+=text(28,434,'本次只算一次汇总，尚未训练权重；图结构可见性和标签可见性分别约定。',15,GRAY)
    return svg('图表征：沿边汇总，也保留自身',body,463,'三节点含自环的对称归一化聚合，与第二十四章张量手算相同。')


def system():
    body=card(28,65,704,'一次请求：先固定本次版本',['读取 CURRENT → 锁定契约、编码器、索引 → 编码查询 → 检索'],BLUE)
    body+=card(28,174,704,'一次升级：先备齐完整候选',['新编码器 + 匹配的新索引 + 预处理与版本契约'],TEAL)
    body+=line(380,252,380,283)
    body+=card(28,289,704,'验证候选 → 切换 CURRENT',['校验维度、内容摘要与版本 → 原子替换版本指针'],ORANGE)
    body+=line(380,367,380,398)
    body+=card(28,404,704,'保留上一版 → 必要时回滚',['整套恢复编码器、索引、契约；在途请求继续使用已锁定版本'],TEAL)
    body+=text(28,518,'二维例子：查询与库同时取反，相似度保持；只改一侧，相似度会改变。',15,GRAY)
    return svg('表征系统：查询与版本升级各走一条链',body,547,'版本绑定示意；完整实验在本地文件系统验证拒绝不兼容索引与回滚。')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    makers={'training-flow':training,'evaluation-stages':evaluation,'language-levels':language,
            'language-masks':masks,'order-book':order_book,'graph-aggregation':graph,'system-release':system}
    for name,make in makers.items():
        path=OUT/f'reader-{name}.svg';content=make()
        if args.check:
            if not path.exists() or path.read_text()!=content:raise SystemExit(f'Stale: {path}')
        else:path.write_text(content)
    print(f'{len(makers)} reader diagrams '+('verified' if args.check else 'generated'))

if __name__=='__main__':main()
