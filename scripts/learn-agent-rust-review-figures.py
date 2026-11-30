"""Generate the course-review teaching schematics; P06 figures moved to learn-agent-rust-capstone-adk-figures.py."""


def generate(root, text, panel, arrow, save):

    body = ''
    levels = [
        ('受控输入', '脚本模型 / 故障夹具：核对控制规则', '#2563eb'),
        ('真实边界', '文件 / 线程 / stdio / 数据库：核对实际效果', '#0f766e'),
        ('恢复与重放', '在指定故障窗口重启，核对身份与累计状态', '#0f766e'),
        ('跨机制集成', '沿同一用户任务，核对模块之间的接缝', '#b45309'),
        ('真实模型与生产', '独立任务验收、成本、长期负载与事故恢复', '#b45309'),
    ]
    for i, (heading, line, color) in enumerate(levels):
        y = 85 + i * 125
        body += panel(45, y, 870, 95, heading, [line], color)
        if i < len(levels)-1:
            body += arrow(f'M480 {y+95} V{y+117}')
    body += text(480, 750, '概念检查图：上层证据不自动推出下一层通过，也不构成难度排名。', 18, '#475569')
    save('review-evidence-layers.svg', '每项成功，都要指出它跨过了哪条真实边界', '受控输入、真实效果、恢复、集成和生产分别需要证据，不以一项通过替代其他项。', 795, body)

    body = ''
    steps = [('先预测', '写下会发生什么'), ('再运行', '核对轨迹与产物'), ('造反例', '只破坏一个条件'), ('说边界', '结论到哪里为止'), ('做迁移', '换业务后如何判断')]
    for i, (heading, line) in enumerate(steps):
        y = 88 + i * 116
        body += panel(95, y, 770, 90, heading, [line], '#0f766e' if i in (1, 4) else '#2563eb')
        if i < len(steps)-1:
            body += arrow(f'M480 {y+90} V{y+109}')
    body += text(480, 735, '“理解”表现为能解释反例、设计验证，并在新问题中作出有依据的选择。', 18, '#475569')
    save('review-learning-chain.svg', '让章节成为一次可迁移的推理练习', '先预测，再实验，改变单一条件构造反例，界定边界，再把机制迁移到新的业务问题。', 780, body)

    body = panel(45, 100, 260, 150, '一手资料', ['日期与版本', '影响哪些章节'])
    body += arrow('M305 176 H343')
    body += panel(350, 100, 260, 150, '迁移假设', ['哪个旧合同会失效？', '保留基线和反例'], '#b45309')
    body += arrow('M610 176 H648')
    body += panel(655, 100, 260, 150, '隔离验收', ['相同任务与额度', '正常 + 故障路径'], '#0f766e')
    body += arrow('M785 250 V315 H480 V348')
    body += panel(95, 356, 770, 135, '进入课程基线', ['代码、锁文件、输出、配图、文档与学习包共同更新', '没有运行的迁移，明确标为未验收'])
    body += text(480, 548, '追踪技术的目标：更新判断依据，并保留可复现的旧证据。', 19, '#475569')
    save('review-technology-migration.svg', '新技术经过对照实验，再成为可教学的实现', '查阅资料，提出迁移假设，在隔离实验中验证，然后统一更新课程基线。', 590, body)
