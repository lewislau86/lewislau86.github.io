"""Mechanism diagrams for TinyLLM, called by generate-tinyllm-figures.py.

No new training results: gradient marks and request counts are read from saved
chapter notebooks. Other panels are structural diagrams or exact formulas.
"""

import ast
import json
import math
import re

BLUE, TEAL, ORANGE, RED, GRAY = '#2563eb', '#0f766e', '#b45309', '#b91c1c', '#64748b'
INK, GRID = '#172033', '#cbd5e1'
PALE = {BLUE: '#eff6ff', TEAL: '#ecfdf5', ORANGE: '#fffbeb', RED: '#fef2f2', GRAY: '#f1f5f9'}


def generate(*, svg, text, box, arrow, path, circle, root):
    """Use the main generator's SVG primitives, palette and XML validation."""
    def heading(title, sub):
        return text(400, 37, title, 25, weight='bold') + text(400, 68, sub, 18, GRAY)

    def node(cx, y, label, sub='', color=BLUE, w=192):
        s = box(cx-w/2, y, w, 68, PALE[color], color)
        s += text(cx, y+29 if sub else y+42, label, 21, color, 'bold')
        if sub:
            s += text(cx, y+54, sub, 17, INK)
        return s

    def save(name, title, desc, h, body):
        svg(name+'.svg', title, desc, h, body, width=800)

    def outputs(slug):
        nb = json.loads((root / f'docs/public/tinyllm/notebooks/{slug}.ipynb').read_text())
        return '\n'.join(''.join(o.get('text', [])) for c in nb['cells'] for o in c.get('outputs', []))

    # 第 5 章：读取本章已有 Notebook 的真实逐行梯度，不编造热力值。
    out = outputs('embeddings-and-output')
    keys = ['输入嵌入各行梯度范数', '输出权重各行梯度范数', '共享表各行梯度范数']
    grads = [ast.literal_eval(re.search(k+r': (\[[^\n]+\])', out).group(1)) for k in keys]
    assert [i for i, g in enumerate(grads[0]) if g] == [2, 3, 4]
    assert all(g > 0 for g in grads[1]) and all(g > 0 for g in grads[2])
    b = heading('输入只查几行，输出却用到整张表', '颜色只标记梯度是否非零，不表示大小；来自本章保存的运行输出。')
    for cx, label, col in [(210, '输入查表 E', BLUE), (444, '输出分类 W', ORANGE), (678, '共享参数 E', TEAL)]:
        b += text(cx, 119, label, 22, col, 'bold')
    for i, token in enumerate(['<pad>', '<eos>', '我', '在', '学习', '数学']):
        y = 143+i*39
        b += text(84, y+25, token, 19)
        for j, cx in enumerate([210, 444, 678]):
            c = [BLUE, ORANGE, TEAL][j] if grads[j][i] > 0 else GRAY
            b += box(cx-62, y, 124, 32, PALE[c], c, width=1)
            b += text(cx, y+23, '非零' if grads[j][i] > 0 else '零', 18, c)
    b += arrow(281, 257, 336, 257, GRAY) + text(310, 239, '＋', 23, GRAY)
    b += arrow(516, 257, 598, 257, TEAL) + text(558, 239, '汇合', 18, TEAL)
    b += text(400, 423, '共享参数的梯度 = 输入路径贡献 + 输出路径贡献', 22, TEAL, 'bold')
    b += text(400, 458, '上面三列来自两个实验；共享列不是前两列梯度范数的数值相加。', 18, GRAY)
    save('embedding-gradient-rows', '共享嵌入表的两条梯度路径',
         '未共享时输入只有我、在、学习三行梯度非零，输出的所有行都有梯度；共享实验中所有行也都有梯度。颜色只表示是否非零。', 488, b)

    # 第 39 章：冻结参数不等于切断反向传播。
    b = heading('冻住 W，反向仍要穿过这一层', '灰色 W 不存参数梯度；绿色箭头把输入梯度继续传给前面的可训练层。')
    b += node(125, 137, '前一层', '产生输入 x', BLUE, 170)
    b += node(400, 113, 'W（冻结）', 'y = Wx', GRAY, 200)
    b += node(400, 251, 'LoRA 支路', 'Δy = (α/r)BAx', ORANGE, 220)
    b += node(680, 137, '后续计算', '产生损失 L', BLUE, 180)
    b += arrow(213, 159, 296, 146, BLUE) + arrow(503, 146, 587, 159, BLUE)
    b += path('M215 179 H250 V285 H286', ORANGE)
    b += path('M514 285 H551 V184 H587', ORANGE)
    b += arrow(586, 223, 505, 223, TEAL) + arrow(296, 223, 214, 223, TEAL)
    b += text(400, 222, '∂L/∂x 含 Wᵀ·∂L/∂y', 20, TEAL)
    b += path('M680 208 V352 H400 V322', TEAL)
    b += text(580, 381, 'A、B 要梯度', 20, ORANGE)
    b += text(400, 438, '仍需保存或重算激活：上游的 LoRA 参数还要靠这条链求导。', 21, TEAL)
    b += text(400, 473, '省下 W 的梯度和优化器状态；并未省掉整条反向链。', 19, GRAY)
    save('lora-backward', 'LoRA 冻结权重时仍保留输入梯度',
         '前向经过冻结的 W 和可训练的 A、B。反向不计算 W 的参数梯度，但仍用 W 的转置传播输入梯度，因而还需激活。', 503, b)

    # 第 40 章：已有图覆盖离线三种训练目标，这里补 on-policy 的前缀来源。
    b = heading('谁写前缀，老师就在哪些位置给反馈', '两条路径都对齐同一词表上的分布；差别在学生会遇到哪些上下文。')
    for y, title, prefix, col in [(128, '离线软标签', '固定文本前缀', BLUE), (328, 'on-policy', '学生采样前缀', TEAL)]:
        b += text(400, y-24, title, 22, col, 'bold')
        b += node(146, y, prefix, '送给老师和学生', col, 230)
        b += node(452, y-12, '老师', '给出下一词分布', GRAY, 180)
        b += node(452, y+77, '学生', '拟合老师的分布', col, 180)
        b += path(f'M263 {y+31} H302 V{y+22} H358', col)
        b += path(f'M302 {y+31} V{y+111} H358', col)
        b += arrow(546, y+22, 690, y+22, GRAY)
        b += arrow(546, y+111, 690, y+111, col)
        b += text(699, y+73, 'KL', 23, col)
    b += path('M451 474 V514 H146 V400', TEAL)
    b += text(430, 546, '更新学生，再采样：反馈覆盖学生自己会走到的前缀。', 21, TEAL)
    b += text(400, 583, '结构示意；本章实验运行离线蒸馏，未运行 on-policy 训练。', 18, GRAY)
    save('kd-on-policy', '离线与 on-policy 蒸馏的上下文来源',
         '离线蒸馏在固定文本前缀上比较师生分布；on-policy 蒸馏先让学生采样，再让老师评估学生产生的前缀，更新后继续采样。后者仅为机制示意。', 612, b)

    # 第 41 章：区分同一轮 rollout 的旧策略和长期冻结的参考模型。
    b = heading('PPO：末尾的评分怎样影响前面的 token', '每个回答 token 都有 KL 惩罚，奖励模型的整句评分只加在末尾。')
    b += text(85, 140, '回答', 20)
    for j, label in enumerate(['y₁', 'y₂', '…', 'yₜ / eos']):
        x=145+j*153
        b += box(x, 105, 138, 64, '#ffffff', BLUE) + text(x+69, 145, label, 23, BLUE)
        b += text(x+69, 208, '−β log(π旧/πref)', 17, GRAY)
    b += node(673, 245, '＋ r(x,y)', '末尾再加整句分', ORANGE, 184)
    b += arrow(673, 240, 673, 217, ORANGE)
    for x in [214, 367, 520]:
        b += arrow(x, 226, x, 342, TEAL, 2)
    b += path('M673 317 V342 H214', TEAL, 2)
    b += arrow(400, 342, 400, 354, TEAL, 2)
    b += text(400, 378, '价值估计 + GAE → 每个 token 的优势 Aₜ', 22, TEAL, 'bold')
    b += text(400, 417, '用优势更新当前策略；PPO 比值是 π新 / π旧。', 21)
    b += box(45, 445, 710, 104, PALE[GRAY], GRID)
    b += text(400, 477, 'π旧：本轮采样时的策略，更新这批样本时保持固定', 20)
    b += text(400, 513, 'πref：冻结的 SFT 参考，负责约束长期偏移', 20)
    b += text(400, 581, '裁剪限制目标中的收益，不保证概率比始终落在裁剪区间。', 18, GRAY)
    save('ppo-token-credit', 'PPO 的逐 token 奖励和优势传播',
         '每个回答 token 计算相对冻结参考模型的 KL 惩罚，末尾加奖励模型分数，经价值估计和 GAE 得到各位置优势。旧采样策略和 SFT 参考模型承担不同作用。', 610, b)

    # 第 44 章：模板、上下文、外部记忆分别回答不同的问题。
    b = heading('消息有角色，送入模型时是一条 token 序列', '沿用本章 render：角色标记分隔消息，assistant 后的内容才由模型生成。')
    rows=[('system', '策略', '策略', BLUE), ('user', '目标', '目标', BLUE),
          ('assistant', 'tool_calls 对象', '<call>{调用}<eos>', ORANGE),
          ('tool', '文件结果', '文件结果', GRAY),
          ('assistant', 'content 字符串', '{最终答案}<eos>', TEAL)]
    for i,(role, message, content, col) in enumerate(rows):
        y=105+i*79
        b += node(136,y,role,message,col,210)
        b += arrow(245,y+34,310,y+34,col)
        b += box(328,y,434,68,PALE[col],col)
        b += text(545,y+29,'<'+role+'>',21,col,'bold')
        b += text(545,y+54,content,19)
        if i<4:b += arrow(782,y+58,782,y+88,GRAY,2)
    b += text(400, 539, '训练：只在助手内容（含 <call>）和 <eos> 上算损失。', 21, TEAL)
    b += text(400, 575, '推理：先渲染已有消息到 <assistant>，再接着生成。', 20)
    b += text(400, 609, '工具执行与调用 id 的配对由程序完成；本章模板省略 tools schema。', 18, GRAY)
    save('agent-message-tokens', 'Agent 消息序列化为单条 token 流',
         '左侧五条角色消息分别渲染成角色标记和内容，按顺序拼成一条 token 序列。训练只计算助手内容的损失，推理渲染到待生成的助手标记为止。', 640, b)

    out = outputs('llm-agent-interaction')
    match = re.search(r'rust 用例两次请求的 usage：\s*(\{[^\n]+?\})\s*(\{[^\n]+?\})', out)
    usage = [ast.literal_eval(v) for v in match.groups()]
    p1,p2 = [v['prompt_tokens'] for v in usage]
    c1,c2 = [v['completion_tokens'] for v in usage]
    assert p2 > p1 and all(v['total_tokens']==v['prompt_tokens']+v['completion_tokens'] for v in usage)
    b = heading('工具返回后，下一次请求带上更长的历史', '长度按本章 rust 用例保存的 usage 绘制；颜色表示来源。')
    unit=3.45; left=100
    for y,label,p,c in [(143,'请求一',p1,c1),(299,'请求二',p2,c2)]:
        b += text(52,y+28,label,20,anchor='middle')
        b += box(left,y,p1*unit,51,PALE[BLUE],BLUE)
        b += text(left+p1*unit/2,y+32,f'原提示 {p1}',22,BLUE)
        end=left+p*unit
        if p>p1:
            b += box(left+p1*unit,y,(p-p1)*unit,51,PALE[ORANGE],ORANGE)
            b += text(left+(p+p1)*unit/2,y+32,f'新增 {p-p1}',21,ORANGE)
        b += box(end+8,y,c*unit,51,PALE[TEAL],TEAL)
        b += text(end+8+c*unit/2,y+32,str(c),22,TEAL)
        b += text(400,y+83,f'提示 {p} + 本轮生成 {c} = total_tokens {p+c}',20)
    b += path(f'M{left+p1*unit+8+c1*unit/2} 203 V260 H{left+(p2+p1)*unit/2} V288',ORANGE)
    b += text(380,254,'调用文本 + 工具结果进入下一轮',19,ORANGE)
    b += text(400,440,f'新增 {p2-p1} 个 token 含调用与工具结果，不能全部算作工具输出。',19)
    b += text(400,478,'前缀缓存可减少重算；它仍属于本轮上下文，占上下文预算。',20,TEAL)
    save('agent-context-growth', '两次 Agent 请求的上下文增长',
         f'实际 rust 用例第一次提示 {p1}、生成 {c1} 个 token，第二次提示 {p2}、生成 {c2} 个 token。第二次新增的提示包含先前工具调用和工具结果，前缀缓存不会缩短上下文。', 510,b)

    b = heading('外部记忆先找回原文，再进入本轮上下文', '检索向量用于找证据；模型内部的词嵌入用于处理已经送进来的 token。')
    b += node(150,117,'历史原文 + 来源','Agent 持久保存',GRAY,230)
    b += node(462,117,'独立文本编码器','整段文字 → 检索向量',ORANGE,244)
    b += arrow(268,151,337,151,ORANGE)
    b += node(462,245,'向量索引','问题向量 → 相似记录',ORANGE,244)
    b += arrow(462,188,462,240,ORANGE)
    b += node(150,245,'当前问题','编码后查询索引',BLUE,230)
    b += arrow(268,279,337,279,BLUE)
    b += node(462,377,'召回原文并核对','来源、时间、更新关系',TEAL,244)
    b += arrow(462,316,462,372,TEAL)
    b += node(150,509,'本轮提示词','问题 + 证据文本',BLUE,230)
    b += path('M338 411 H150 V504',TEAL)
    b += node(462,509,'分词 → 词嵌入表','进入语言模型前向',BLUE,244)
    b += arrow(268,543,337,543,BLUE)
    b += text(694,142,'跨会话',20,GRAY)
    b += text(694,276,'查找',20,ORANGE)
    b += text(694,410,'核对',20,TEAL)
    b += text(694,542,'本次请求',20,BLUE)
    b += text(400,625,'模型参数在推理时保持不变；KV cache 复用本轮前缀的计算结果。',19,GRAY)
    save('agent-memory-path', '外部记忆到当前上下文的路径',
         '历史原文由 Agent 保存，经独立编码模型建立检索索引，当前问题检索出原文并核对来源与时效后，作为文本放回提示词，再分词查词嵌入表进入语言模型。',655,b)

    # 第 45 章：横纵轴是真正的分组维度，不展示虚构的激活值。
    b = heading('K 按通道分组，V 按 token 分组', '矩阵每行是一个 token、每列是一个通道；色块只表示共用量化范围的组。')
    for x,label,col,vertical in [(116,'K：同一列跨 token',BLUE,True),(466,'V：同一行跨通道',ORANGE,False)]:
        b += text(x+110,115,label,22,col,'bold')
        for r in range(4):
            for c in range(4):
                b += box(x+55*c,145+38*r,49,32,PALE[col] if (c==1 if vertical else r==1) else '#ffffff',col if (c==1 if vertical else r==1) else GRID,width=1)
        b += text(x+110,326,'通道 →',19,GRAY)
        b += text(x-25,210,'t',21,GRAY)
    b += text(400,374,'分组示意只截取局部；本章每组 token 数为 16。',19,GRAY)
    b += text(400,425,'同一条前缀：攒满的组量化，没攒满的尾部保留原值',22,TEAL,'bold')
    group=16; seen=39; full=seen//group; tail=seen%group
    for i in range(full):
        x=70+i*228
        b += node(x+104,456,f'已满组 {i+1}',f'{group} 个 token → 量化',BLUE,208)
    b += node(650,456,'残差窗口',f'{tail} 个 token → 原值',TEAL,220)
    b += text(400,572,f'本图取已见 {seen} 个 token：{full} × {group} + {tail}。未来 token 不参与范围计算。',19)
    save('kivi-groups-window','KIVI 的量化分组与残差窗口',
         'K 每通道跨一组 token 量化，V 在每个 token 内跨通道量化。按本章组大小16举例，已见39个 token 时前两组量化，最后7个 token 保留原值。',604,b)

    b = heading('同一个缓存预算，名额分给不同的位置', '以下只画挑选规则；H2O 的高分位置由此前 query 的累计注意力决定。')
    b += text(400,113,'前缀位置从左到右：开头 → 较早历史 → 最近 → 当前',20,GRAY)
    rows=[('只留最近', ['旧','旧','旧','旧','近','近','近','近'], BLUE),
          ('StreamingLLM',['首','首','旧','旧','旧','旧','近','近'],ORANGE),
          ('H2O',['高','旧','高','旧','旧','旧','近','近'],TEAL)]
    for i,(title,labels,col) in enumerate(rows):
        y=160+i*118
        b += text(400,y-16,title,22,col,'bold')
        for j,label in enumerate(labels):
            x=70+j*83; active=label!='旧'
            b += box(x,y,72,48,PALE[col] if active else '#ffffff',col if active else GRID)
            b += text(x+36,y+31,label if active else '·',22,col if active else GRAY)
        b += text(400,y+79,['预算都给最近的 key','开头名额占用一部分最近窗口','一半最近，一半累计高分；高分位置依前缀而变'][i],19,GRAY)
    b += text(400,546,'色块数量仅为规则示意；实验预算为 32、16、8，结果见原图。',18,GRAY)
    b += text(400,581,'本章按完整前向的每个 query 做掩码，未模拟不可逆的在线淘汰。',19,TEAL)
    save('kv-eviction-rules','三种 KV 淘汰规则的名额分配',
         '规则示意：最近窗口只保留尾部；StreamingLLM为开头保留名额；H2O把预算分给最近位置和累计高分位置，示意高分位置不代表实验测得的位置。',612,b)

    b = heading('GQA 沿头共享，CLA 沿层共享', '每个实心小块代表一组独立存储的 K/V；箭头表示借用，不是复制缓存。')
    for col,(title,groups) in enumerate([('基线',4),('GQA',2),('CLA',4)]):
        x=48+col*254
        b += text(x+100,117,title,23,[GRAY,BLUE,TEAL][col],'bold')
        for layer in range(4):
            y=158+layer*79
            b += text(x+5,y+24,str(layer),19,GRAY)
            if col==2 and layer%2:
                b += arrow(x+110,y+16,x+110,y-26,TEAL)
                b += text(x+110,y+52,'用上一层 K/V',18,TEAL)
            else:
                for g in range(groups):
                    xx=x+32+g*(41 if groups==4 else 81)
                    b += box(xx,y,34 if groups==4 else 74,37,PALE[GRAY if col==0 else BLUE if col==1 else TEAL],[GRAY,BLUE,TEAL][col])
        b += text(x+105,512,['4 层 × 4 组','4 层 × 2 组','2 层 × 4 组'][col],21,[GRAY,BLUE,TEAL][col])
    b += text(400,554,'各层仍有自己的 Q；本章 GQA 与 CLA 都把 KV 存储组数减半。',19)
    b += text(400,589,'共享方式在训练时确定，不能直接让普通模型借用别层的 K/V。',19,TEAL)
    save('kv-head-layer-sharing','GQA 与 CLA 分别沿头和层共享缓存',
         '本章基线四层各存四组K/V，GQA每层只存两组，CLA的第1和3层借用第0和2层的K/V。后两种都只有八组独立K/V，各层查询仍独立。',620,b)

    # 附录 C：解析曲线，仅说明加上 epsilon 后分母增加的影响。
    b = heading('ε 的作用，取决于它和 √v̂ 谁更大', '固定 m̂ 和 v̂：实际更新 ÷ 忽略 ε 的更新 = u / (u + 1)，u = √v̂ / ε。')
    x0,y0,w,h=100,365,610,220
    b += arrow(x0,y0,x0+w+15,y0,GRAY,2) + arrow(x0,y0,x0,y0-h-15,GRAY,2)
    for exponent in [-3,-2,-1,0,1,2,3]:
        x=x0+(exponent+3)*w/6
        b += text(x,y0+31,f'10{str(exponent).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))}',18,GRAY)
    for val in [0,.5,1]:
        y=y0-val*h
        b += f'<path d="M{x0} {y} H{x0+w}" stroke="{GRID}" stroke-width="1"/>'
        b += text(77,y+6,str(val),18,GRAY)
    points=[]
    for k in range(241):
        logu=-3+k/40; u=10**logu
        points.append((x0+k/240*w,y0-h*u/(1+u)))
    b += '<polyline points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in points)+f'" fill="none" stroke="{TEAL}" stroke-width="4"/>'
    b += circle(x0+w/2,y0-h/2,6,PALE[TEAL],TEAL)
    b += text(525,215,'√v̂ = ε 时，更新剩一半',20,TEAL)
    b += text(400,440,'左端：ε 主导，更新被明显缩小　　右端：ε 的影响很小',20)
    b += text(400,483,'解析曲线，不是新的训练实验；不表示 m̂ = √v̂ 或步长恒等于学习率。',18,GRAY)
    save('adam-epsilon-scale','Adam 更新对 epsilon 相对大小的依赖',
         '横轴是梯度均方根与epsilon的比值，对数坐标；纵轴是固定动量时实际更新与忽略epsilon的更新之比。比值为1时只剩一半，远大于1时接近完整更新。',515,b)

    # 附录 D：训练端/采样端是两个概率来源，和 PPO 的新旧策略不同。
    b = heading('同一份参数，也可能算出两份概率', '采样端决定看见哪些回答，训练端决定对这些回答怎样求梯度。')
    b += node(400,105,'同一组模型参数','下发给两个运行时',GRAY,260)
    b += arrow(335,177,200,222,ORANGE) + arrow(465,177,600,222,BLUE)
    b += node(200,231,'采样端 μ','推理内核 / 量化',ORANGE,276)
    b += node(600,231,'训练端 π','本实验 FP32',BLUE,276)
    b += node(200,367,'采样回答 y','记录每个 token 的 log μ',ORANGE,276)
    b += arrow(200,302,200,362,ORANGE)
    b += node(600,367,'重算同一个 y','取得每个 token 的 log π',BLUE,276)
    b += arrow(600,302,600,362,BLUE)
    b += arrow(341,400,455,400,ORANGE)
    b += text(400,462,'TIS：每个 token 乘 min(exp(log π − log μ), C)',22,TEAL,'bold')
    b += text(400,508,'整条回答的 log 概率差 = 各 token 的 log 概率差之和',21)
    b += text(400,551,'评估分别从采样端和 FP32 策略生成，才能看见两者的差距。',19,GRAY)
    b += text(400,585,'逐 token、带截断的权重只修正部分偏差，稳定性仍由实验判断。',18,GRAY)
    save('rl-sampler-trainer','强化学习采样端与训练端的概率来源',
         '同一组参数在推理和训练运行时可能给出不同概率。推理端采样回答并保存log mu，训练端重算同一回答的log pi，截断重要性权重由两者的差得到。',615,b)
