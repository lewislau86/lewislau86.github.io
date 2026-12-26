"""导入两部 CC BY-NC-SA 4.0 教材。用法见 docs/guide/course-conventions.md。"""
import argparse
import html
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote, unquote
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import bibtexparser

DOCS = Path(__file__).resolve().parents[1] / 'docs'
SITE = DOCS / 'post-training'
PUBLIC = DOCS / 'public/post-training'
REPOS = {
    'datawhale': ('datawhalechina/post-training-of-llms', 'caeb066fb13ff059e2572c7d067be532d47d3441'),
    'rlhf': ('jweihe/RLHF-book-Chinese', 'af321f73f469019b9d481a4fd96403c9b6a871f1'),
}
TITLES = {'datawhale': '大语言模型后训练 · Datawhale', 'rlhf': 'RLHF 中文手册'}
PARTS = {
    'datawhale': {1: '第 1 章 · 走进后训练', 3: '第 2 章 · 监督微调', 5: '第 3 章 · 直接偏好优化',
                  7: '第 4 章 · 在线强化学习', 9: '第 5 章 · 方法选择'},
    'rlhf': {1: '第一部分 · 背景与流程', 5: '第二部分 · 偏好与奖励', 9: '第三部分 · 训练算法',
             13: '第四部分 · 反馈与推理', 16: '第五部分 · 评测与产品'},
}
# URL | 标题 | 目标 | 误区 | 结论 | 自测 | 参考答案
LESSONS = {
    'datawhale': """introduction|课程介绍|沿一个助手的训练过程，找出预训练和后训练各自的任务。|能续写对话，仍可能把用户的问题当成下一轮台词。|先确定希望助手做什么，再决定用哪种反馈来教它。|模型能解释 JSON，却总在 JSON 前加一句问候，先准备什么？|收集只含合法 JSON 的回复示范，另外保留一批新请求，用解析器核验格式。
feedback|后训练技术介绍|从同一个 SQL 任务构造示范、偏好对与可执行的奖励。|训练样本的数量要结合任务难度和标注质量来读。|示范提供目标回答，偏好提供相对次序，在线训练还要为新回答打分。|只有问题和一套能检查查询结果的程序，缺少人工答案，能做什么？|可以采样查询并验证执行结果。还要用多种测试数据排除偶然返回正确结果的错误查询。
sft|监督微调基础理论|从条件概率读懂 SFT 损失，比较全参数微调和参数高效微调。|屏蔽提示部分的损失后，提示仍然参与前向计算。|回答里的每个目标 token 都在已有上下文条件下提供一次监督。|回答的两个目标 token 条件概率依次为 0.5 和 0.25，联合概率是多少？|按链式法则相乘得到 0.125。若按 token 求和，负对数似然为 $-\\log(0.125)$。
sft-practice|监督微调实践|跟着训练单元检查聊天模板、数据集和模型切换的位置。|加载另一个已微调的模型会同时改变权重来源。|先固定提示和解码设置，再看同一模型微调前后的输出。|训练集里每条回答都以相同的问候开头，会发生什么？|问候本身也会得到监督。可以留出明确要求只返回数字的请求，检查模型是否仍然添加问候。
dpo|直接偏好优化基础理论|在 DPO 公式里找出优选、次选回答及各自的参考概率。|优选回答的绝对概率也可能下降。|DPO 关注两条回答相对于参考模型的对数概率差。|策略与参考模型完全相同时，单个偏好对的损失是多少？|两个对数比都是零，sigmoid 输出 0.5，损失为 $\\log 2$。
dpo-practice|直接偏好优化实践|把身份问答整理成共享同一提示的 chosen 和 rejected。|原例最后可以切换到另行训练的 Qwen 权重。该分支的输出不能作为本轮小模型的成绩。|先验证偏好对共用的对话历史，再确认评测实际加载了哪个模型。|把一条回答的角色标记放进提示，另一条留在回答里，会怎样？|两条回答的条件或计分区间会不同。先用同一聊天模板渲染，逐个核对回答开始的位置。
online-rl|在线强化学习基础理论|追踪一次采样、评分和更新，读懂 PPO 的概率比。|成对奖励模型的对数似然应最大化。若优化器做最小化，就要取负号。|在线训练持续向当前策略索取新样本，奖励决定哪些行为值得加强。|固定同一批提示反复使用，仍可做在线训练吗？|可以。每轮用更新后的策略重新生成回答并打分，回答分布就随策略变化。
grpo-practice|在线强化学习实践|沿 GSM8K 实例检查答案提取、奖励函数与 GRPO 分组。|解析失败和数学错误可能得到同一个零分。|可靠的组内比较依赖同一道题的多次采样和一致的评分规则。|一组回答全得零分，减去组均值后还剩什么？|各项都为零。先看原始回答和解析结果，再决定要调整题目难度还是修复评分程序。
summary|课程总结|为新任务选择反馈形式，并设计能力保持性检查。|课程中的能力保持趋势会随训练强度、数据配比和评测集变化。|先看能否写出示范、比较候选或验证答案，再决定训练方法。|目标任务提高了，怎样检查原有能力？|保留一组未用于调参的旧任务，在相同生成预算下成对比较训练前后的模型，分别报告新旧任务变化。""",
    'rlhf': """introduction|引言|从指令、偏好和可验证反馈辨认三类训练信号。|后训练还包含只用示范的训练。|RLHF 把人的判断转化为策略可以利用的反馈。|偏好标注者一定要写出标准答案吗？|不必。比较两个候选就可以提供相对偏好，但候选都很差时要能标记这一情况。
related-works|关键相关工作|沿控制、摘要和指令跟随的研究找出共同问题。|比较不同年代的实验要先核对任务与评价者。|当目标难以写成函数时，人仍可能比较两段行为。|为什么摘要任务适合收集比较数据？|同一篇文章有多种合理的压缩方式。给定原文后，人可以判断哪条摘要更忠实、更简洁。
setup|定义与背景|把语言模型的条件概率对应到状态、动作与轨迹。|奖励可以在整段生成结束后才给出。|生成一个 token 相当于选择一次动作，生成后的前缀成为新状态。|两次生成的末尾 token 相同，状态也相同吗？|未必。它们可能来自不同提示或不同前缀，下一步的条件分布也会不同。
optimization|训练概览|画出策略、参考模型和奖励模型的数据流。|上一轮用于采样的策略与长期冻结的参考策略承担不同角色。|评价候选、限制偏移和改变生成概率由不同环节完成。|采样一次以后，哪一个模型决定奖励分数？|在经典的奖励模型管线里，奖励模型读入提示和回答给出分数。参考策略提供正则化所需的对数概率。
preferences|偏好的本质|区分个人判断、群体偏好与可核验的事实。|多数票可能掩盖不同读者的稳定分歧。|偏好取决于判断者、上下文和比较标准。|两位读者对同一对回答给出相反意见，应先查什么？|核对两人的任务描述和评价标准。一人看重简洁、另一人看重细节，就可能形成稳定分歧。
preference-data|偏好数据|比较排序、打分和单条反馈保留了哪些信息。|从一次排序拆出的样本共享候选，统计上有关联。|采集界面和候选的来源共同决定模型能学到哪些差别。|四条回答的完整排序能拆成多少个无重复比较？|每次取两条，共有 6 对。划分训练和验证数据时应将这些比较放在同一侧。
reward-models|奖励建模|用 Bradley–Terry 模型把分差转换成胜率。|单条回答的奖励分值缺少统一的概率刻度。|成对偏好监督的是同一提示下两个候选的相对得分。|两个分数同时加 10，预测偏好会变吗？|分差保持不变，经过 sigmoid 后的偏好概率也保持不变。
regularization|正则化|分清采样 token 的对数比与全词表 KL 散度。|单个样本的对数概率比可以为负。|KL 惩罚用参考策略约束更新幅度，估计时要说清在哪个分布下取平均。|某个词在新策略下更少见，它对采样对数比有什么影响？|该词对应的对数比为负。对新策略的完整分布求期望后，KL 散度才保证非负。
instruction-tuning|指令微调|从一轮对话找出角色标记、回答和结束符。|训练和推理使用不同的聊天模板会改变前缀。|指令微调为后续采样提供一个会回应请求的起点。|训练时有助手标记，推理时漏掉它，先查哪里？|检查分词前的对话渲染结果，再比较训练与推理时回答开始位置之前的 token 序列。
rejection-sampling|拒绝采样|对同一批候选比较逐题筛选与全局筛选。|全局取最高分会改变训练题目的组成。|筛选规则既影响回答质量，也影响哪些提示有机会参与训练。|两题的最高分分别是 9 和 3，全局取前两名能覆盖两题吗？|如果第一题的次高分为 8，两个名额都会给第一题。逐题取一个才能保证两题都留下。
policy-gradients|策略梯度算法|比较 REINFORCE、PPO 和 GRPO 如何估计优势。|优势的正负取决于基线。一个正奖励也可能低于平均表现。|策略梯度把相对表现乘到生成动作的对数概率梯度上。|奖励为 2，基线为 3，最简单的优势估计是多少？|相减为 −1。在没有其他损失项的单样本更新中，这个动作受到负向权重。
direct-alignment|直接对齐算法|从参考策略的对数比读出 DPO 的隐式奖励。|离线偏好对覆盖不到的回答仍可能获得高概率。|DPO 用两条回答的相对变化直接训练生成策略。|两条回答的概率相对参考都减半，DPO 的偏好间隔怎样变？|两个对数比相等，差为零。仅凭这一对看不出两条回答的概率质量流向了哪里。
cai|宪法 AI 与 AI 反馈|分开检查评判原则、生成回答和提供反馈的模型。|自动评价也会继承原则和评判模型的偏差。|AI 反馈把部分标注工作移到原则设计与评判质量审核。|怎样发现评判模型偏爱排在首位的回答？|固定回答内容，交换候选顺序再判一次，统计同一内容获胜是否稳定。
reasoning|推理训练与推理时扩展|区分更新权重和增加推理时采样预算。|多次采样中存在正确答案，也可能选错。|推理的收益同时受生成候选与选择候选两种能力约束。|四条解法中一条正确，多数投票一定成功吗？|若另三条给出同一个错误答案，多数投票会失败。需要分开评估候选覆盖率和选择准确率。
synthetic|合成数据与蒸馏|辨认生成数据的教师、筛选过程与学习数据的学生。|生成的样本越多，同一种系统性错误也可能重复得越多。|合成数据的价值取决于任务覆盖与筛选质量。|只保存教师的最终文本，学生能直接看到教师的词表分布吗？|看不到。文本给出一次采样结果，若要拟合完整软标签，还需要相应的概率或 logits。
evaluation|评测|把提示、解码与判分方式纳入评测设计。|换模型的同时改变提示，会让结果难以归因。|可信的对照需要稳定的题集、生成条件和评判标准。|为什么要记录失败请求和超时？|只统计成功返回的子集会偏向容易完成的样本。应明确总题数、失败数与计分规则。
over-optimization|过度优化|比较训练用奖励与独立评价随优化强度的变化。|代理指标与真实目标的相关性可能在高分区间减弱。|需要独立评价来发现模型开始利用评分偏差的时刻。|奖励仍在上升，人工盲评却回落，该留哪个检查点？|先复核盲评的样本量与一致性，再按预设的独立验证指标选点，最后用保留集报告结果。
style|风格与信息|识别回答长度、排版和信息量之间的混淆。|更长的回答可能只是重复了更多次。|改变表达方式也会影响偏好，评测时要单独核对事实。|怎么检查评判者是否偏爱列表？|保留相同事实与顺序，分别写成列表和段落，随机交换显示位置再比较。
character|产品、用户体验与模型个性|从真实交互区分模型行为、系统提示和产品设计。|一次对话表现出来的语气可能由系统提示决定。|用户看到的助手行为来自模型与产品环境的共同作用。|如何定位一次语气变化？|锁定用户请求与生成配置，先固定模型换系统提示，再固定提示换模型，分别记录两组差异。"""
}

NOTEBOOKS = {'sft': 'SFT_in_practice.ipynb', 'sft-english': 'Lesson_3.ipynb',
             'dpo': 'DPO in practice.ipynb', 'grpo': 'Lesson_7.ipynb'}
ALT = dict(zip(['introduction' + str(n) for n in range(1, 9)], [
    '从通用模型到 SQL 助手的训练过程', '后训练的应用场景', '预训练逐个预测后续 token',
    '监督微调用提示与示范回答训练', '直接偏好优化比较同一提示的两条回答', '在线强化学习对新生成的回答评分',
    '后训练的模型、数据与评测', '不同任务对应的评测方式']))
ALT.update({'DPO1': '用偏好对改变身份回答', 'DPO2': 'DPO 损失中的两组概率比',
            'DPO3': '直接偏好优化的应用', 'DPO4': '构造偏好对的原则', 'DPO in Practice': '偏好优化实践流程',
            'summary1': '在线训练从模型自己的采样中学习', 'summary2': '监督微调从指定的示范中学习',
            'GSM8K数据集': 'GSM8K 数学问题与参考解答'})
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path, help='包含两份固定版本 Git 仓库的目录')
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
outputs = {}


def save(path, data):
    if isinstance(data, str):
        data = data.rstrip() + '\n'
        data = data.encode()
    if path in outputs and outputs[path] != data:
        raise ValueError(path)
    outputs[path] = data


def header(title, goal):
    return f'''---
title: {json.dumps(title, ensure_ascii=False)}
description: {json.dumps(goal, ensure_ascii=False)}
pageClass: post-training-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-post-training.py 生成，来源 {revision} -->

# {title}

'''


def notebook(slug, file, title):
    name = 'SFT 英文版' if slug == 'sft-english' else slug.upper()
    save(PUBLIC / 'notebooks' / (slug + '.ipynb'), file.read_bytes())
    preview = header(name + ' 实践 · Notebook', title)
    preview += f'''[返回正文](../datawhale/{slug.split('-')[0]}-practice.md) · <a href="/post-training/notebooks/{slug}.ipynb" download>下载 .ipynb</a> · [下载本节配套文件](/post-training/labs/{slug}.zip) · [查看原文件]({source_url(file)})

::: info 实验环境
以下按原顺序展示说明和代码，原文件中的输出可下载查看。本站未重跑训练。请解压学习包，在独立 Python 环境中核对依赖、模型路径及数据集访问条件。原课程平台的文件菜单说明仅适用于原环境。
:::

'''
    for cell in json.loads(file.read_text())['cells']:
        text = ''.join(cell['source']).strip()
        if not text:
            continue
        if cell['cell_type'] == 'code':
            preview += '```python\n' + text + '\n```\n\n'
        else:
            text = re.sub(r'<[^>]+>', '', text).strip()
            preview += re.sub('^# ', '## ', text) + '\n\n'
    back = {'text': title, 'link': '/post-training/datawhale/' + slug.split('-')[0] + '-practice'}
    preview = preview.replace('editLink: false', 'editLink: false\nsearch: false\nprev: ' + json.dumps(back, ensure_ascii=False) + '\nnext: false', 1)
    save(SITE / 'notebooks' / (slug + '.md'), '\n'.join(line.rstrip() for line in preview.splitlines()))
    data = BytesIO()
    with ZipFile(data, 'w', compression=ZIP_DEFLATED) as z:
        for item in (file, file.parent / 'requirements.txt', file.parent / 'helper.py'):
            if item.exists():
                z.writestr(ZipInfo(item.name), item.read_bytes(), compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('NOTICE.txt'), f'Datawhale · Post-Training of LLMs\n{source_url(file)}\nhttps://creativecommons.org/licenses/by-nc-sa/4.0/\n原课程 DeepLearning.AI。原文件未修改，不包含模型或数据集。\n')
    save(PUBLIC / 'labs' / (slug + '.zip'), data.getvalue())


def source_url(path):
    return f'https://github.com/{repo}/blob/{revision}/' + quote(path.relative_to(root).as_posix())


def image(match):
    alt, src = match.groups()
    file = unquote(src.split('/')[-1])
    path = next(root.rglob(file))
    alt = ALT.get(path.stem, alt)
    name = 'gsm8k.png' if file == 'GSM8K数据集.png' else file.lower().replace(' ', '-')
    save(PUBLIC / book / 'images' / name, path.read_bytes())
    caption = f'\n\n<p class="post-caption">{html.escape(alt)}</p>' if book == 'rlhf' else ''
    return f'![{alt}](/post-training/{book}/images/{name}){caption}'


def clean(text, citations):
    # 代码围栏内的模板、注释、特殊 token 原样保留。
    pieces = re.split(r'(^```[^\n]*\n.*?^```[ \t]*$)', text, flags=re.M | re.S)
    for i in range(0, len(pieces), 2):
        part = pieces[i].replace('</div>', '').replace('<hr>', '---')
        part = part.replace('GRPOConfig_来配置', '`GRPOConfig` 来配置')
        part = part.replace('自然生成分布**', '自然生成分布*').replace(r'\mathcal{L}\_', r'\mathcal{L}_')
        part = re.sub(r'\]\(\d\d-([a-z-]+)\.html\)', r'](./\1.md)', part)
        part = re.sub(r'(?m)^Table: ', '表 · ', part)
        part = re.sub(r'(?m)^([^\n]*?)\s*\{#((?:fig|tbl):[^ }]+)[^}]*\}', r'<span id="\2"></span>\n\n\1', part)
        part = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', image, part)
        part = re.sub(r'\$\$(\\(?:sigma|beta|pi(?:_\\theta)?|theta))\$\$', r'$\1$', part)
        part = re.sub(r'(?m)^[ \t]*\$\$(.*?)\$\$(?:[ \t]*\{#(eq:[^}]+)\})?',
                      lambda m: ('\n\n<span id="' + m[2] + '"></span>\n\n' if m[2] else '') +
                      '$$\n' + m[1].strip() + '\n$$', part, flags=re.S)
        part = re.sub(r'\[?@((?:fig|eq):[\w-]+)\]?', lambda m: labels[m[1]], part, flags=re.ASCII)

        def cite(match):
            key = match[1]
            n = citations.setdefault(key, len(citations) + 1)
            return f'<sup><a href="#ref-{n}">[{n}]</a></sup>'
        part = re.sub(r'\[@([^\]]+)\]', cite, part)
        part = re.sub(r'\*\*([^*\n]+[，。：；！])\*\*(?=\S)', r'<strong>\1</strong>', part)
        pieces[i] = re.sub(r'\n(?:[ \t]*\n){2,}', '\n\n', part)
    if book == 'datawhale':
        for i in range(1, len(pieces), 2):
            language = 'sh' if pieces[i].startswith('```\npip install') else 'python'
            pieces[i] = pieces[i].replace('```', '```' + language, 1)
    return '\n'.join(line.rstrip() for line in ''.join(pieces).strip().splitlines())


def reference(key, n):
    item = bib[key]
    title = re.sub(r'[{}]', '', item['title']).replace('\\&', '&')
    title = title.replace(r'T$\backslash$" ULU', 'TÜLU').replace(r'\textemdash', '—').replace(r'\%', '%')
    link = item.get('url', '')
    preprint = re.search(r'(?:arXiv:|abs/)(\d{4}\.\d{4,5})', item.get('journal', '') + item.get('volume', ''), re.I)
    if preprint:
        link = 'https://arxiv.org/abs/' + preprint[1]
    if item.get('eprint') and re.match(r'^\d{4}\.', item['eprint']):
        link = 'https://arxiv.org/abs/' + item['eprint']
    if not link and item.get('doi'):
        link = 'https://doi.org/' + item['doi']
    if not link:
        link = 'https://scholar.google.com/scholar?q=' + quote(title)
    return f'<p id="ref-{n}">[{n}] <a href="{html.escape(link)}" target="_blank" rel="noopener">{html.escape(title)}</a>（{item.get("year", "年份见原文")}）</p>'


def chapter(file, idx, name, lesson):
    slug, title, goal, warning, conclusion, question, answer = lesson
    prev = f' · [上一篇](./{lessons[idx-1][0]}.md)' if idx else ''
    following = f'./{lessons[idx+1][0]}.md' if idx + 1 < len(lessons) else '../index.md'
    next_name = lessons[idx+1][1] if idx + 1 < len(lessons) else '返回后训练专栏'
    nav = f'[后训练](../index.md) · [全书目录](./index.md){prev} · [下一篇]({following})'
    citations = {}
    lead = ''
    if slug.endswith('-practice'):
        lab = slug.split('-')[0]
        notebook(lab, next(file.parent.glob(NOTEBOOKS[lab])), title)
        lead = f'::: info 配套实验\n[预览 {lab.upper()} Notebook](../notebooks/{lab}.md) · [下载本节学习包](/post-training/labs/{lab}.zip)'
        if lab == 'sft':
            notebook('sft-english', file.parent / NOTEBOOKS['sft-english'], title)
            lead += ' · [英文版 Notebook](../notebooks/sft-english.md)'
        lead += '\n\n原课示例依赖特定模型和数据。本站保留原课代码供阅读，未重跑训练。\n:::\n\n'
    if slug == 'grpo-practice':
        lead += '下文 5 道题的前后对照来自原课。全量训练模型另行加载，不能用这组数字推断本次小模型训练的收益。\n\n'
    if file.suffix == '.ipynb':
        body = '''## 先看两次模型切换

打开[中文实验](../notebooks/sft.md)，先别运行训练。找到加载基础模型的单元，记下测试问题。接着找第二次加载模型的位置。这里换上已完成微调的权重，便于观察同一问题在微调前后得到的回答。

## 再跟一次小模型训练

继续向下读，找到 SmolLM2 和 `banghua/DL-SFT-Dataset`。取一条对话，分别圈出用户输入、助手回答和结束标记。将它与训练器实际收到的字符串对照，观察聊天模板怎样把角色边界写进文本。

在最后一个测试单元里核对传给生成函数的模型。把提示原样保留，再补一句训练时没有出现过的请求。比较两次回复时，分别记录“有没有按要求作答”和“内容是否正确”。

[逐格阅读完整实验 →](../notebooks/sft.md)'''
    else:
        text = re.split(r'^# [^\n]*\n', file.read_text(), maxsplit=1, flags=re.M)[1]
        body = clean(text, citations)
        if book == 'rlhf' and '```python' in body:
            lead = '::: info 代码阅读\n以下是原书的示意片段，依赖前文定义与张量形状。[对照原章](' + source_url(file) + ')。\n:::\n\n'
    refs = '\n\n'.join(reference(key, n) for key, n in citations.items())
    return header(name, goal) + f'''{nav}

::: tip 本章学习目标
{goal}
:::

<PostTrainingMap />

{lead}{body}

::: warning 常见误区
{warning}
:::

## 本章结论

{conclusion}

## 检查理解

{question}

<details><summary>参考答案</summary>

{answer}

</details>

## 参考资料

[{TITLES[book]} · 本节原稿]({source_url(file)})

{refs}

[继续阅读 · {next_name} →]({following})
'''


for book, (repo, revision) in REPOS.items():
    root = args.source / repo.split('/')[1]
    def git(*cmd):
        return subprocess.check_output(['git', '-C', str(root), *cmd], text=True).strip()
    if git('rev-parse', 'HEAD') != revision or git('status', '--porcelain'):
        raise SystemExit(f'{root} 需要无改动的版本 {revision}')
    lessons = [line.split('|') for line in LESSONS[book].splitlines()]
    if book == 'rlhf':
        files = sorted((root / 'chapters').glob('*.md'))
        config = bibtexparser.bparser.BibTexParser()
        config.ignore_nonstandard_types = False
        bib = bibtexparser.loads((root / 'chapters/bib.bib').read_text(), parser=config).entries_dict
        for kind in ['Content', 'Code']:
            save(PUBLIC / book / f'LICENSE-{kind}.txt', (root / f'LICENSE-{kind}.md').read_bytes())
    else:
        files = sorted((root / 'docs').glob('chapter*/**/*.md'))
        files.insert(3, next(root.rglob(NOTEBOOKS['sft'])))
    if len(files) != len(lessons):
        raise ValueError('上游目录变化，请核对章节')
    labels = {}
    for j, file in enumerate(files, 1):
        for tag, prefix in [('fig', '图'), ('eq', '式')]:
            for n, key in enumerate(re.findall(r'\{#(' + tag + r':[^ }]+)', file.read_text()), 1):
                labels[key] = f'[{prefix} {j}.{n}](./{lessons[j-1][0]}.md#{key})'
    base = '/post-training/' + book + '/'
    groups = [{'text': TITLES[book], 'items': [{'text': '后训练专栏', 'link': '/post-training/'},
                                              {'text': '全书目录', 'link': base}]}]
    toc = ''
    for idx, (file, lesson) in enumerate(zip(files, lessons)):
        slug, title, goal = lesson[:3]
        if idx + 1 in PARTS[book]:
            part = PARTS[book][idx + 1]
            toc += f'\n## {part} {{#part-{len(groups)}}}\n\n'
            groups.append({'text': part, 'collapsed': False, 'items': []})
        number = f'{idx // 2 + 1}.{idx % 2 + 1}' if book == 'datawhale' else f'第 {idx+1} 章'
        name = number + ' · ' + title
        groups[-1]['items'].append({'text': name, 'link': base + slug})
        toc += f'- [{name}](./{slug}.md)<br>{goal}\n'
        save(SITE / book / (slug + '.md'), chapter(file, idx, name, lesson))
    home = SITE / book / 'index.md'
    save(home, home.read_text().split('<!-- toc -->')[0].rstrip() + '\n\n<!-- toc -->\n' + toc)
    save(DOCS / f'.vitepress/post-training-{book}-sidebar.json', json.dumps(groups, ensure_ascii=False, indent=2))

for path, data in outputs.items():
    if args.check:
        if not path.exists() or path.read_bytes() != data:
            raise SystemExit(f'产物缺失或已过期 {path}')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
print(f'{len(outputs)} 个文件，Datawhale 9 节，RLHF 19 章，4 份 Notebook。')
