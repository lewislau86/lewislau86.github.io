---
title: 终极 MoE 训练手册 · 中文译本
description: Hugging Face《The Ultimate MoE Training Handbook》的中文社区译本：基于 Megatron-LM 的混合专家（MoE）模型训练实战指南，按路由器、负载均衡、专家配置、训练稳定性和系统性能逐项讲解，保留原有的交互图表。
pageClass: moe-book
prev: false
outline: false
readerTools: false
---

# 终极 MoE 训练手册

如何按设置逐项、用实验数据支撑每一个选择，大规模训练混合专家模型。

<ClientOnly>
  <MoeHeadline />
</ClientOnly>

**作者：** [Nouamane Tazi](https://huggingface.co/nouamanetazi)、[Leandro von Werra](https://huggingface.co/lvwerra)、[Thomas Wolf](https://huggingface.co/thomwolf)（[Hugging Face](https://huggingface.co)）· **发布：** 2026 年 11 月 5 日 · **中文译者：** [leonyuhe](https://github.com/leonyuhe/moe-handbook-zh)

本站转载这份手册的中文社区译本，保留译文和原有的交互图表，按章拆成多页、换成本站排版，并接入站内搜索和[阅读工具](/notes)。原作阅读时间约 1～2 天；交互图较宽，建议在电脑上阅读。

<a class="reading-link" href="/moe-handbook-zh/1-introduction">从引言开始阅读 <span aria-hidden="true">→</span></a>

## 目录

- [1. 引言](./1-introduction.md)
- [2. 环境准备与首次运行](./2-setup-and-first-run.md)：测试硬件、构建镜像、分词、稠密基线、第一个 MoE
- [3. MoE 训练剖析](./3-anatomy-of-moe-training.md)：先开启监控
  - [3.1 路由器打分：logits 如何变成权重](./3-1-router-scoring.md)
  - [3.2 路由策略：由谁选择，以及如何选择](./3-2-routing-strategy.md)
  - [3.3 负载均衡](./3-3-load-balancing.md)
  - [3.4 专家：多少个、多大、是否共享](./3-4-experts.md)
  - [3.5 模块布局](./3-5-block-layout.md)
  - [3.6 训练：起点、优化器与稳定性](./3-6-training-and-stability.md)
  - [3.7 系统层面：时间花在哪里，如何拿回来](./3-7-systems.md)
- [4. 从训练到推理服务](./4-from-training-to-serving.md)：换 k、低位宽专家、专家并行、注意力与 FFN 解耦、RL 路由
- [5. 结论](./5-conclusion.md)
- [附录](./appendix.md)：监控详解与调试索引
- [参考文献](./references.md)

正文里的上标数字是出处：鼠标停在上面（手机上点一下）会浮出原文摘录和链接。

## 引用

学术场景中请按以下格式引用原作：

```text
Nouamane Tazi, Leandro von Werra, Thomas Wolf (2026). "The Ultimate MoE Training Handbook".
```

```bibtex
@misc{tazi2026_the_ultimate_moe_training_handbook,
  title={The Ultimate MoE Training Handbook},
  author={Nouamane Tazi and Leandro von Werra and Thomas Wolf},
  year={2026},
}
```

## 来源与许可

- 原文：[The Ultimate MoE Training Handbook](https://huggingface.co/spaces/huggingface/moe-blogpost)，Hugging Face，CC BY 4.0
- 译文：[leonyuhe/moe-handbook-zh](https://github.com/leonyuhe/moe-handbook-zh)，非 Hugging Face 官方中文版
- <a href="/moe-handbook-zh/LICENSE.txt" target="_blank">许可文件</a> · <a href="/moe-handbook-zh/NOTICE.txt" target="_blank">署名说明</a> · <a href="/moe-handbook-zh/SOURCE.txt" target="_blank">本站的转载方式</a>
