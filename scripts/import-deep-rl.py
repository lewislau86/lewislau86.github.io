"""Import the Apache-2.0 huggingface-cn Deep RL edition, without running its code."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re

REV = '98e99e1021913ffecf261519155e6cd518726592'
DIGEST = '36a58f57963b30f329576ed37fbb7e963be2ef5e5cdc6eb5a643b3d707cc2c5e'
REPO = 'huggingface-cn/deep-rl-class-zh-CN'
SOURCE = f'https://github.com/{REPO}/blob/{REV}'
ROOT = Path(__file__).resolve().parents[1] / 'docs'
BASE = '/deep-rl/'
SITE = ROOT / BASE.strip('/')
PUBLIC = ROOT / 'public' / BASE.strip('/')
SIDEBAR = ROOT / '.vitepress/deep-rl-sidebar.json'
MEDIA = 'https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/'
# Separate the two PPO parts in the original order. Use topic names for URLs.
PARTS = [
    ('第 0 单元', '课程与环境', 'setup'),
    ('第 1 单元', '强化学习入门', 'basics'),
    ('加餐一', '机器狗 Huggy', 'huggy'),
    ('直播', '课程答疑', 'live'),
    ('第 2 单元', 'Q 学习', 'tabular'),
    ('第 3 单元', '深度 Q 学习', 'dqn'),
    ('加餐二', '超参数调优', 'optuna'),
    ('第 4 单元', '策略梯度', 'policy'),
    ('第 5 单元', 'Unity ML-Agents', 'unity'),
    ('第 6 单元', 'Actor-Critic', 'actor-critic'),
    ('第 7 单元', '多智能体', 'marl'),
    ('第 8 单元（上）', '近端策略优化', 'ppo'),
    ('第 8 单元（下）', 'PPO 与 Doom', 'doom'),
    ('加餐三', '强化学习前沿', 'advanced'),
    ('结课', '证书与回顾', 'closing'),
]
TITLES = {
    'unit0/setup': '配置学习环境', 'unit0/discord101': 'Discord 入门',
    'live1/live1': '课程答疑与 Huggy 演示', 'unit2/quiz2': 'Q 学习测验',
    'unit5/bonus': '在 Unity 中创建自己的环境',
    'unit7/hands-on': '训练一支足球队',
    'unit8/intuition-behind-ppo': 'PPO 的直觉',
    'unit8/clipped-surrogate-objective': '裁剪代理目标函数',
    'unit8/visualize': '可视化裁剪代理目标函数',
    'unitbonus3/rlhf': '基于人类反馈的强化学习（RLHF）',
    'unitbonus3/decision-transformers': '决策 Transformer 与离线强化学习',
    'communication/certification': '课程证书',
}
LABS = {
    'unit1/hands-on': ('unit1/unit1', '训练月球着陆器'),
    'unitbonus1/train': ('bonus-unit1/bonus-unit1', '训练机器狗 Huggy'),
    'unit2/hands-on': ('unit2/unit2', '用 Q 表走冰湖和开出租车'),
    'unit3/hands-on': ('unit3/unit3', '用 DQN 玩 Atari'),
    'unit4/hands-on': ('unit4/unit4', '用 PyTorch 实现 REINFORCE'),
    'unit5/hands-on': ('unit5/unit5', '在 Unity 环境中训练智能体'),
    'unit6/hands-on': ('unit6/unit6', '用 A2C 控制机械臂'),
    'unit8/hands-on-cleanrl': ('unit8/unit8_part1', '用 CleanRL 实现 PPO'),
    'unit8/hands-on-sf': ('unit8/unit8_part2', '用 Sample Factory 训练 Doom 智能体'),
}
GUIDES = {
    'basics': ('跟着月球着陆器走一步，分清观测、动作、奖励和回报。', '着陆前的一步得到负奖励，这一步一定选错了吗？',
               '还要看后面的回报。短暂点火会消耗燃料，却可能换来安全着陆。'),
    'huggy': ('找出机器狗能看到哪些信息、能控制哪些关节，以及哪些行为会得到奖励。', '只奖励靠近木棍，能保证机器狗把它叼回来吗？',
              '不能。靠近木棍就能得分，拿起木棍和返回起点还需要相应的任务目标。'),
    'tabular': ('在迷宫里手算一次 Q 表更新，找出即时奖励和下一状态的估计各占哪一项。', '初始 Q 表全为零。向右得到 1 分，学习率为 0.1，这一格变成多少？',
                '下一状态各动作的估值都为零，更新目标为 1。这一格从 0 变成 $0 + 0.1 × (1 - 0) = 0.1$。'),
    'dqn': ('看懂网络怎样用游戏画面估计动作价值，解释经验回放的作用。', '只看一帧球的位置，能判断它正往哪边飞吗？',
            '同一位置可以对应不同方向。比较连续几帧的位置变化，网络才有线索判断运动方向。'),
    'optuna': ('区分一次训练和一次超参数搜索，读懂 Optuna 用什么指标挑选配置。', '挑出最高分的配置后，还要换一组随机种子吗？',
               '需要。搜索过程已经用过这些分数，重新评估可以检查结果是否依赖碰巧有利的随机条件。'),
    'policy': ('从一次采样读懂 REINFORCE 怎样改变动作的概率。', '同一个状态下，动作的优势为正，策略梯度会把它的概率往哪推？',
               '只看这个样本的贡献，更新会提高所选动作的对数概率。其他样本也会影响最终参数。'),
    'unity': ('在 Unity 场景中定位观测、动作和奖励，比较外部任务奖励与好奇心奖励。', '智能体一直探索新区域，是否意味着它已经学会完成任务？',
              '探索可以获得内在奖励。还需要看任务成功率等外部指标。'),
    'actor-critic': ('分清负责选动作的策略和负责估值的评论员，理解优势的符号。', '估计回报是 6，状态价值基线是 8，优势是多少？',
                     '优势为 $6 - 8 = -2$。这次选择的结果低于该状态下的预期。'),
    'marl': ('跟着两支球队理解多智能体训练，分清合作、竞争与自我对弈。', '每轮都换对手，能直接用胜率变化判断自己进步了吗？',
             '对手水平也在变化。可以保留一组固定对手，在相同条件下比较不同版本。'),
    'ppo': ('从新旧策略的概率比出发，判断裁剪在哪一侧起作用。', '优势为正，裁剪参数为 0.2，概率比从 1.3 升到 1.4，裁剪目标会继续增加吗？',
            '不会。两次都取 1.2 乘以优势。裁剪限制的是这个样本带来的优化激励，实际概率比仍可能越过边界。'),
    'doom': ('跟着 Sample Factory 在 Doom 中采样，区分训练速度与策略表现。', '每秒采集的帧数翻倍，能说明智能体活得更久吗？',
             '帧数衡量采样速度。要判断生存能力，需要在相同评估条件下比较存活时间。'),
    'advanced': ('沿着反馈来源区分离线训练、在线交互与人类偏好学习。', '一对人工排序的回答能告诉我们每个词元分别值多少分吗？',
                 '排序直接给出整段回答的相对偏好。要把它用于逐步决策，还需要选择训练目标和信用分配方法。'),
}

# In the Chinese MDX these three <Question> tags have damaged attributes.
# Restore the choices and answer keys from units/en/unit1/quiz.mdx at REV.
BASICS = [
    (['动作 a₀、动作 a₀、状态 s₀、状态 s₁、奖励 r₁',
      '状态 s₀、状态 s₀、动作 a₀、新状态 s₁、奖励 r₁',
      '状态 s₀、状态 s₀、动作 a₀、状态 s₁、动作 a₁'], 'B',
     '智能体根据当前状态选择动作，环境返回新状态和这一步的奖励。'),
    (['状态完整描述了环境，没有隐藏信息。', '状态只描述了环境的一部分。',
      '观测一定能完整描述环境。', '在部分可观测的环境里，观测只揭示了部分状态。',
      '按本课的例子，国际象棋的完整棋局提供状态。', '国际象棋只提供局部观测。',
      '平台跳跃游戏的画面展示了整个关卡的状态。', '屏幕只显示角色周围的一部分关卡，提供局部观测。'],
     'A、D、E、H', '这里区分完整棋局与屏幕上可见的一段关卡。'),
    (['回合式任务', '递归任务', '对抗任务', '持续式任务'], 'A、D',
     '回合式任务有起点和终点，持续式任务没有自然终点。'),
]


def choices(options, key, explanation):
    lines = [f'- {chr(65+i)}. {value}' for i, value in enumerate(options)]
    return '\n'.join(lines) + f'\n\n<details><summary>参考答案</summary>\n\n{key}\n\n{explanation}\n\n</details>'


def question(match):
    entries = re.findall(r'text:\s*"([^"]+)",\s*explain:\s*"([^"]*)",?\s*(correct:\s*true)?', match[0])
    if len(entries) != match[0].count('text:') or not any(flag for _, _, flag in entries):
        raise ValueError(match[0])
    keys = '、'.join(chr(65+i) for i, (_, _, flag) in enumerate(entries) if flag)
    notes = '\n\n'.join(f'{chr(65+i)} 项　{note}' for i, (_, note, _) in enumerate(entries) if note)
    return choices([text for text, _, _ in entries], keys, notes)


def photo(match):
    attrs = dict(re.findall(r'(\w+)="([^"]*)"', match[0]))
    src = attrs['src'].replace('/en/unit1/huggy.jpg', '/en/notebooks/unit1/huggy.jpg')
    if src == 'https://vizdoom.cs.put.edu.pl/user/pages/01.tutorial/basic.png':
        return '\n\n[查看 ViZDoom 官方演示（Basic 场景）](https://vizdoom.farama.org/environments/default/#basic)\n\n'
    alt = html.escape(html.unescape(attrs.get('alt') or '课程配图'))
    return f'\n\n<img loading="lazy" src="{html.escape(src)}" alt="{alt}" />\n\n'


def prose(s):
    s = re.sub(r'<CourseFloatingBanner\b.*?/>|<coursefloatingbanner\b.*?</coursefloatingbanner>', '', s, flags=re.S)
    s = re.sub(r'<Question\b.*?/>', question, s, flags=re.S)
    if '<question ' in s:
        answers = iter(BASICS)
        s = re.sub(r'<question .*?</question>', lambda _: choices(*next(answers)), s)
    s = re.sub(r'<Youtube id="([\w-]+)"\s*/>', r'[观看原课视频（YouTube）](https://www.youtube.com/watch?v=\1)', s)
    s = re.sub(r'<iframe .*?</iframe><p>(.*?)</p>', r'\1', s)
    s = re.sub(r'<video\b[^>]*>\s*<source src="([^"]+)".*?</video>|<video src="([^"]+)"[^>]*/>',
               lambda m: '[观看演示视频](' + (m[1] or m[2]).replace('assets/63_deep_rl_intro/', MEDIA+'unit1/') + ')', s, flags=re.S)
    s = re.sub(r'</?figure\b[^>]*>|</img>', '', s)
    s = re.sub(r'\[(Image by \w+)\]\((https://www.freepik.com/[^#]+)#[^)]*\)',
               r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = re.sub(r'<figcaption[^>]*>(.*?)</figcaption>', r'\n\n<p class="post-caption">\1</p>\n\n', s, flags=re.S)
    s = re.sub(r'<img\b[^>]*>', photo, s)
    s = re.sub(r'<tip>', '\n\n::: tip\n', s, flags=re.I)
    s = re.sub(r'</tip>', '\n:::\n\n', s, flags=re.I)
    s = re.sub(r'<details>\s*<summary>(.*?)</summary>\s*', r'\n\n<details><summary>\1</summary>\n\n', s)
    s = s.replace('</details>', '\n\n</details>\n')
    s = re.sub(r'<run_id[^>]*>', '&lt;run_id&gt;', s)
    s = re.sub(r'<your huggingface[^>]*>/<the repo[^>]*>', '`用户名/仓库名`', s)
    s = re.sub(r'(<repo名称>|<你的Huggingface用户名>|<your [^>]*>|<the repo[^>]*>)', lambda m: html.escape(m[0]), s)
    s = re.sub(r'^(#+ .+?)\s*\[\[[^\n\]]+\]\]', r'\1', s, flags=re.M)
    s = re.sub(r'^# ', '## ', s, flags=re.M)
    s = s.replace(']((https://', '](https://')
    # The upstream uses both MDX and TeX delimiters, occasionally in the same line.
    s = s.replace(r'$\\(', r'\\(').replace(r'\\)$', r'\\)')
    s = s.replace(r'步骤(S_t,', r'步骤\(S_t,').replace(r'因此，(Q(S_t, A_t)\)', r'因此，\(Q(S_t, A_t)\)')
    s = s.replace(r'\\（这是可能的', r'\\)（这是可能的')
    s = re.sub(r'\\+\((.*?)\\+\)', lambda m: '$'+m[1].strip()+'$', s)
    # Chinese punctuation adjacent to a closing ** often prevents emphasis.
    s = s.replace('。* *', '。**').replace('标准* *', '标准**')
    s = re.sub(r'\*\*(.+?)\*\*', lambda m: '<strong>'+m[1].strip()+'</strong>', s)
    return s.replace('**', '')


def convert(s):
    s = re.sub(r'^```\n +<CourseFloatingBanner\b.*?/>\n```', '', s, flags=re.S | re.M)
    # Preserve the literal Markdown example inside the model card's Python string.
    s = s.replace('    ```python\n', '    ~~~python\n').replace('\n```\n\n    """', '\n~~~\n\n    """')
    chunks = re.split(r'(^```[^\n]*\n.*?^```[ \t]*$)', s, flags=re.M | re.S)
    for i in range(0, len(chunks), 2):
        chunks[i] = re.sub(r'\n(?:[ \t]*\n){2,}', '\n\n', prose(chunks[i]))
    return ''.join(chunks).strip()


def header(title, source, extra=''):
    return f'''---
title: {json.dumps(title, ensure_ascii=False)}
pageClass: deep-rl-book
outline: 2
editLink: false
{extra}---

<!-- 由 scripts/import-deep-rl.py 生成，来源 {REPO}@{REV} {source} -->

# {title}

'''


def notebook(outputs, root, slug, lab):
    name, title = lab
    path = 'notebooks/' + name + '.ipynb'
    data = (root / path).read_bytes()
    outputs[PUBLIC / 'notebooks' / (slug+'.ipynb')] = data
    links = [f'[返回中文实践](../{slug}.md)', f'<a href="{BASE}notebooks/{slug}.ipynb" download>下载 .ipynb</a>',
             f'[在 Colab 打开](https://colab.research.google.com/github/{REPO}/blob/{REV}/{path})',
             f'[查看原文件]({SOURCE}/{path})']
    for req in (root / path).parent.glob('requirements-*.txt'):
        outputs[PUBLIC / 'notebooks' / (slug+'.txt')] = req.read_bytes()
        links.append(f'[下载依赖清单]({BASE}notebooks/{slug}.txt)')
    back = json.dumps({'text': title, 'link': BASE+slug}, ensure_ascii=False)
    preview = header(title+' · Notebook', path, f'search: false\nprev: {back}\nnext: false\n')
    preview += ' · '.join(links) + '''

::: info 原课实验
按顺序展示英文说明和代码，本站未重跑训练。请在独立环境核对依赖和下载地址，按需使用自己的账号上传模型。原课排行榜已停用。
:::

'''
    for cell in json.loads(data)['cells']:
        value = ''.join(cell['source']).strip('\n')
        if not value.strip() or value.startswith('<a href="https://colab.research.google.com/'):
            continue
        if cell['cell_type'] == 'code':
            preview += '````python\n'+value+'\n````\n\n'
        else:
            preview += convert(value)+'\n\n'
    outputs[SITE / 'notebooks' / (slug+'.md')] = preview


def generate(root):
    inputs = [*root.joinpath('units/zh-CN').rglob('*.*'), *root.joinpath('notebooks').rglob('*.*'), root/'LICENSE.md']
    digest = hashlib.sha256()
    for path in sorted(inputs):
        digest.update(path.relative_to(root).as_posix().encode()+b'\0'+path.read_bytes())
    if digest.hexdigest() != DIGEST:
        raise ValueError(f'请使用 {REPO} 的 {REV} 版本，核对中文目录、Notebook 和许可。')
    outputs = {PUBLIC / 'LICENSE.txt': (root/'LICENSE.md').read_bytes()}
    sidebar = [{'text': 'Hugging Face 深度强化学习', 'items': [
        {'text': '全书目录', 'link': BASE}]}]
    toc = (SITE / 'index.md').read_text().split('<!-- toc -->')[0] + '<!-- toc -->\n'
    units = root / 'units/zh-CN'
    groups = re.split(r'^- title:.*$', (units/'_toctree.yml').read_text(), flags=re.M)[1:]
    pages = {}
    for i, (group, (label, name, prefix)) in enumerate(zip(groups, PARTS, strict=True), 1):
        items = []
        heading = f'{label} · {name}'
        sidebar.append({'text': heading, 'collapsed': True, 'items': items})
        toc += f'\n## {heading} {{#part-{i}}}\n\n'
        for key, title in re.findall(r'  - local: (.+)\n    title: (.+)', group):
            title = TITLES.get(key, title.strip())
            if key in LABS:
                title = LABS[key][1]
            topic = key.split('/')[1].replace('quiz2', 'quiz').replace('discord101','discord')
            slug = prefix+'-'+topic if topic not in (prefix, 'live1') else prefix
            items.append({'text': title, 'link': BASE+slug})
            toc += f'- [{title}](./{slug}.md)'
            if key in LABS:
                toc += f' · [Notebook](./notebooks/{slug}.md)'
            toc += '\n'
            pages[key] = (slug, name, title, i)
    files = {key: key.replace('unit2/glossary', 'unit2/golssary')+'.mdx' for key in pages}
    if set(files.values()) | {'unitbonus1/live1.mdx'} != {p.relative_to(units).as_posix() for p in units.rglob('*.mdx')}:
        raise ValueError('中文目录与文档不一致')
    slugs = [page[0] for page in pages.values()]
    if len(slugs) != len(set(slugs)):
        raise ValueError('重复网址')
    for n, (key, (slug, name, title, i)) in enumerate(pages.items()):
        path = files[key]
        content = (units / path).read_text().split('\n', 1)[1]
        if key == 'live1/live1':
            alt = (units / 'unitbonus1/live1.mdx').read_text().split('\n', 1)[1]
            content += '\n\n<details><summary>社区版另一份直播译稿</summary>\n\n'+alt+'\n\n</details>'
        if key in LABS:
            notebook(outputs, root, slug, LABS[key])
            content = re.sub(r'\[!\[.*?\]\(https://colab[^\n]+', f'[打开本节 Notebook](./notebooks/{slug}.md)', content)
        cert = 'https://huggingface.co/deep-rl-course/en/unit0/introduction#certification-process'
        content = content.replace(f'[{cert}]', '[认证流程]').replace(f']({cert})', '](./setup-introduction.md#认证过程)')
        content = content.replace(cert, '[认证流程](./setup-introduction.md#认证过程)')
        for unit in range(9):
            target = pages[f'unit{unit}/introduction'][0]
            content = re.sub(r'(?<=\]\()https://huggingface.co/(?:learn/)?deep-rl-course/(?:en/)?unit'+str(unit)+r'/introduction(?:\?fw=pt)?', './'+target+'.md', content)
        links = ['[知识库首页](../index.md)', f'[全书目录](./index.md#part-{i})']
        if n:
            links.append(f'[上一篇](./{slugs[n-1]}.md)')
        if n+1 < len(slugs):
            links.append(f'[下一篇](./{slugs[n+1]}.md)')
        if key in LABS:
            links.append(f'[实验 Notebook](./notebooks/{slug}.md)')
        page = header(name+' · '+title, 'units/zh-CN/'+path) + ' · '.join(links)+'\n\n'
        prefix = PARTS[i-1][2]
        if prefix in GUIDES and sidebar[i]['items'][0]['link'] == BASE+slug:
            page += f'::: tip 本单元学习目标\n{GUIDES[prefix][0]}\n:::\n\n<PostTrainingMap />\n\n'
        if key in LABS or key.startswith(('unit7/', 'unit0/', 'communication/')):
            page += '''::: info 版本提示
这是 2023 年的社区译稿。原课排行榜和第 7 单元在线对战已停用，实验依赖、报名和证书信息请核对[原课维护说明](https://github.com/huggingface/deep-rl-class#course-maintenance-notice-)和当前课程页面。
:::

'''
        page += convert(content)
        if prefix in GUIDES and sidebar[i]['items'][-1]['link'] == BASE+slug:
            _, prompt, answer = GUIDES[prefix]
            page += f'\n\n## 检查理解\n\n{prompt}\n\n<details><summary>参考答案</summary>\n\n{answer}\n\n</details>'
        if key == 'unitbonus3/rlhf':
            page += '\n\n## 站内延伸阅读\n\n[奖励建模](../post-training/rlhf/reward-models.md) · [策略梯度](../post-training/rlhf/policy-gradients.md) · [DPO 实践](../post-training/datawhale/dpo-practice.md)'
        page += f'\n\n[查看社区原文]({SOURCE}/units/zh-CN/{path})'
        outputs[SITE / (slug+'.md')] = page
    outputs[SITE / 'index.md'] = toc
    outputs[SIDEBAR] = json.dumps(sidebar, ensure_ascii=False, indent=2)
    # Keep old reading links usable without indexing duplicate book content.
    for path in list(outputs):
        if not path.is_relative_to(SITE) or path.suffix != '.md':
            continue
        relative = path.relative_to(SITE)
        url = BASE if relative.name == 'index.md' else BASE + relative.with_suffix('.html').as_posix()
        outputs[ROOT / 'post-training/deep-rl' / relative] = f'''---
title: 深度强化学习已移至独立书籍
search: false
readerTools: false
sidebar: false
outline: false
head:
  - - meta
    - http-equiv: refresh
      content: "0; url={url}"
---

<!-- 由 scripts/import-deep-rl.py 生成 -->

[继续阅读《深度强化学习》]({url})
'''
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    outputs = generate(args.source)
    errors = []
    for path, value in outputs.items():
        if isinstance(value, str):
            value = ('\n'.join(line.rstrip() for line in value.splitlines()).rstrip()+'\n').encode()
        if args.check:
            if not path.exists() or path.read_bytes() != value:
                errors.append(str(path))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
    for folder in (SITE, PUBLIC):
        errors.extend(str(p) for p in folder.rglob('*') if p.is_file() and p not in outputs and not p.name.startswith('.'))
    if errors:
        raise SystemExit('请检查以下文件\n'+'\n'.join(errors))
    print(f'{len(outputs)} files {"checked" if args.check else "generated"} at {REV}')


if __name__ == '__main__':
    main()
