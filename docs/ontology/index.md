---
title: 本体工程
pageClass: ontology-book
editLink: false
---

<!-- 由 scripts/import-ontology.py 生成，来源 b09a2618ffeb57ebfec0ff67b7ebc121304b2d73 -->

# 本体工程：从业务语义到可信智能系统

销售说有 12 位客户，财务却只数出 9 位。如果销售按签约公司统计，财务按集团结算，怎样让报表和 AI 助手都能解释这三个名额的差异？

广州启明致远的这本书从这样的业务分歧出发，用六篇 30 章讲解概念建模、知识图谱、推理校验与 Agent 的行动边界。

[从前言开始](./preface.md) · [按小节查阅](./contents.md) · [练习参考答案](./answers.md) · [实验环境](./experiments.md)

::: tip 阅读路线
- **第一次建模**　从[定义业务问题](./scope.md)到[画出对象和关系](./conceptual-model.md)，再补上[时间和状态](./time.md)。
- **验证模型**　用 [RDF](./rdf.md) 记录事实，用 [SPARQL](./sparql.md) 查询，再用[测试](./validation.md)找出遗漏。
- **开发 Agent**　先核对 [RAG 的证据](./rag.md)，再检查[行动授权](./actions.md)和[执行回执](./runtime.md)。
:::

## 卷首

- [前言](./preface.md)
- [如何使用本书](./reading-guide.md)

## 第一篇　理解问题

- [第 1 章　从信息孤岛到可计算语义](./semantics.md)
- [第 2 章　本体的核心概念与工程价值](./concepts.md)
- [第 3 章　用业务问题定义项目范围](./scope.md)
- [第 4 章　本体工程的生命周期](./lifecycle.md)

## 第二篇　建立模型

- [第 5 章　领域分析与术语体系](./terminology.md)
- [第 6 章　概念模型：类、个体与关系](./conceptual-model.md)
- [第 7 章　身份、标识与实体消歧](./identity.md)
- [第 8 章　事件、时间、状态与变化](./time.md)
- [第 9 章　规则、约束与跨部门流程建模](./rules.md)
- [第 10 章　复用、模式与模块化](./reuse.md)

## 第三篇　形式化与验证

- [第 11 章　RDF：用三元组表达知识](./rdf.md)
- [第 12 章　RDFS 与 OWL：表达类、关系和语义约束](./owl.md)
- [第 13 章　SPARQL：查询知识与发现关系](./sparql.md)
- [第 14 章　推理、校验与本体测试](./validation.md)
- [第 15 章　评价模型质量](./quality.md)

## 第四篇　知识与智能应用

- [第 16 章　从文档与数据库构建可信知识](./extraction.md)
- [第 17 章　知识图谱的存储、查询与服务化](./graph-services.md)
- [第 18 章　本体与大模型 RAG 的协作](./rag.md)
- [第 19 章　本体驱动的 Agent 与受控业务行动](./actions.md)
- [第 20 章　Agent 运行时怎样使用本体](./runtime.md)
- [第 21 章　典型应用模式与反模式](./patterns.md)

## 第五篇　工程化与治理

- [第 22 章　企业本体系统的架构与技术选型](./architecture.md)
- [第 23 章　Palantir Ontology、AIP 与国内企业的适配](./palantir.md)
- [第 24 章　质量、版本、变更与协同治理](./governance.md)
- [第 25 章　从试点走向生产](./production.md)
- [第 26 章　行业迁移与复用方法](./transfer.md)

## 第六篇　企业本体工程实战

- [第 27 章　如何选择值得引入本体的业务场景](./use-cases.md)
- [第 28 章　跨部门协作与企业本体建模实战](./collaboration.md)
- [第 29 章　让企业数据真正为 AI 所用](./enterprise-data.md)
- [第 30 章　POC、投资回报与持续运营](./roi.md)

## 附录

- [附录 A　中英术语表](./glossary.md)
- [附录 B　本体建模规范](./modeling.md)
- [附录 C　建模与发布检查清单](./checklist.md)
- [附录 D　练习参考答案](./answers.md)
- [附录 E　实验环境与复现指南](./experiments.md)
- [附录 F　资料索引与延伸阅读](./references.md)

## 卷末

- [后言](./afterword.md)
