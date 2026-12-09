#!/usr/bin/env python3
"""Generate original conceptual diagrams; these contain no benchmark data.

Run: python3 scripts/generate-representation-learning-figures.py
Sources and the distinction between diagrams and results are in frontier-research.md.
"""

from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/public/representation-learning/figures"

FIGURES = {
    "predictive-representations": (
        "预测式表征：监督信号放在哪里？",
        [("图像或视频", "可见区域与遮挡区域"), ("编码器与预测器", "从上下文预测特征"),
         ("目标分支", "提供目标特征"), ("下游验证", "局部结构与时间信息")],
        "概念图：各框概括研究问题，完整训练分支见原论文；并非性能对比。",
    ),
    "representation-geometry": (
        "表征几何：样本要相关，空间也要保留差异",
        [("同一样本的多视图", "约束预测一致性"), ("一批表征向量", "检查整体分布"),
         ("随机方向投影", "SIGReg 匹配目标分布"), ("冻结编码器评估", "验证下游信息是否保留")],
        "概念图：一致性、分布约束与任务效果分别评估；图中没有实验数值。",
    ),
    "dense-visual-features": (
        "通用视觉表征：整图语义与局部关系都要检查",
        [("同一张图像", "不同尺度与局部区域"), ("视觉编码器", "整图向量与 patch 特征"),
         ("Gram anchoring", "约束局部特征间的关系"), ("分任务评估", "分类、分割与深度")],
        "概念图：Gram anchoring 是训练约束；分任务评估检查不同粒度的信息。",
    ),
    "representation-alignment": (
        "表征趋同：先对齐样本，再比较关系",
        [("配对图文样本", "保持样本身份一致"), ("分别提取表征", "维度可以不同"),
         ("比较样本关系", "全局结构与局部邻居"), ("置换基线校准", "排除规模等混杂影响")],
        "概念图：共同邻居不意味着坐标相同，也不自动意味着表征可以互换。",
    ),
    "semantic-circuits": (
        "语义机制：从发现特征走向检验计算路径",
        [("模型内部激活", "指定输入与输出行为"), ("跨层 transcoder", "学习可解释的近似"),
         ("归因图", "提出特征间的路径假说"), ("干预与对照", "检验假说及近似误差")],
        "概念图：归因图来自近似模型，需回到原模型验证；并非完整思维记录。",
    ),
    "causal-factors": (
        "因果表征：辅助信息能帮助识别哪些潜在因素？",
        [("观测与可观测源", "区分输入和辅助信息"), ("结构与条件假设", "约束允许的数据机制"),
         ("潜在因素恢复", "允许子空间变换与置换"), ("假设外检查", "改变机制，检验边界")],
        "概念图：这是一条分析路线；图中箭头不代表论文的真实因果图。",
    ),
}


def draw(slug, title, nodes, caption):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 235" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(caption)}</desc>',
        '<rect width="1000" height="235" rx="12" fill="#f8fafc"/>',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#64748b"/></marker></defs>',
        '<g font-family="system-ui, -apple-system, sans-serif">',
        f'<text x="28" y="37" font-size="22" font-weight="600" fill="#0f172a">{escape(title)}</text>',
    ]
    for i, (label, detail) in enumerate(nodes):
        x = 28 + i * 244
        color = "#2563eb" if i % 2 == 0 else "#0f766e"
        parts.extend([
            f'<rect x="{x}" y="69" width="212" height="104" rx="10" fill="white" stroke="{color}" stroke-width="2"/>',
            f'<text x="{x + 106}" y="110" text-anchor="middle" font-size="19" font-weight="600" fill="{color}">{escape(label)}</text>',
            f'<text x="{x + 106}" y="143" text-anchor="middle" font-size="15" fill="#334155">{escape(detail)}</text>',
        ])
        if i < len(nodes) - 1:
            parts.append(f'<line x1="{x + 216}" y1="121" x2="{x + 238}" y2="121" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>')
    parts.extend([
        f'<text x="28" y="210" font-size="15" fill="#475569">{escape(caption)}</text>',
        '</g></svg>\n',
    ])
    (OUT / f"{slug}.svg").write_text("\n".join(parts), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for slug, (title, nodes, caption) in FIGURES.items():
        draw(slug, title, nodes, caption)
    print(f"Generated {len(FIGURES)} conceptual diagrams in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
