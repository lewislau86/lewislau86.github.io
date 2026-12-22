---
title: "附录 F · 资料索引与延伸阅读"
pageClass: ontology-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-ontology.py 生成，来源 b09a2618ffeb57ebfec0ff67b7ebc121304b2d73 -->

# 附录 F · 资料索引与延伸阅读

[全书总览](./index.md) · [上一篇](./experiments.md) · [下一篇](./afterword.md)

遇到一个拿不准的说法，先把它写成一句能查证的话。例如，“对方回了 202，这张单就已经建好。”接下来要查两件事。协议怎样解释 202？这一次请求在对方系统里留下了什么？两件事各有自己的出处。

## F.1　资料索引与许可状态 {#f1资料索引与许可状态}

| 你要核对的事 | 第一份材料 | 还要补的一步 |
| --- | --- | --- |
| 规范怎样定义一个词 | F.3 列出的固定版本和小节 | 用书里的正例和反例各读一次，核对适用前提 |
| 某个程序在这批输入上怎样做 | [附录 E](./experiments.md)的命令、输入和预期 | 运行后留住实际输出，注明用的版本 |
| 一项要求在哪天改过 | [原公告](https://www.ccgp.gov.cn/cggg/dfgg/gkzb/202509/t20250910_25328363.htm)与[更正公告](https://www.ccgp.gov.cn/cggg/dfgg/gzgg/202509/t20250930_25469288.htm) | 查第 13 章的采购包、条款和观察日。沿用的要求也要能指回原文 |
| 一项操作是否完成 | F.4 的协议语义、F.5 的目标接口 | 还要找到这次请求对应的结果和目标编号 |

表 F-1　从要核对的说法选择材料

[资料核查记录](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/references/research-notes.md)收有规范、论文、项目和产品资料的出处。本版引用的在线规范、产品与项目页面于 2026 年 12 月核对；其中活动页面未固定到某次发布，查阅时记下所见版本和日期。若要解释以前的一次运行，还应找回当时的输入及记录。

随书仓库采用 [MIT 许可](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/LICENSE)。随书图表由本书绘制并随仓库许可发布；规范、公告、论文、第 13 章节录的采购公告文字及所链接的第三方页面各有自己的使用条件。引用或转载时，回到原始出处核对署名和许可范围。[随书资料说明](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/先读我.md)列出验证范围。

## F.2　本体工程方法与 NeOn {#f2本体工程方法与-neon}

- **第一次划定范围。** Noy 和 McGuinness 的 *Ontology Development 101* 在 Step 1 先问用途、范围和使用者，Step 2 再考察可复用的现有本体。可拿第 3 章的一道合同问题对照阅读，记下哪项区别会改变名单，以及哪项资料虽在合同里出现、却与问题无关。[Stanford 原文 PDF](https://protege.stanford.edu/publications/ontology_development/ontology101.pdf#page=5)
- **把项目拆成可以交接的活动。** 先在 LOT 的方法图上找到需求、实现、发布和维护，再看欧盟电子采购本体如何安排领域专家确认与候选发布。回到第 4 章，分别指出预约政策、来源记录和服务台回读由谁提供。两份材料可以对照通用活动与具体项目的分工。[LOT 方法](https://lot.linkeddata.es/) · [欧洲联盟出版局的 ePO 方法](https://docs.ted.europa.eu/epo-home/methodology2024.html)
- **多个既有模型怎样一起使用。** 文集 *Ontology Engineering in a Networked World* 的方法章介绍 NeOn Methodology。读第 10 章时，可从书目中找出“复用非本体资源”“复用本体资源”“评价”等不同议题，再查自己正在做的那一种。词表给了一个名称、外部模型贡献一条分类公理，这两种复用对本地答案的影响不同。[文集目录](https://link.springer.com/book/10.1007/978-3-642-24794-1) · [NeOn 方法章](https://link.springer.com/chapter/10.1007/978-3-642-24794-1_2)

## F.3　RDF、OWL、SPARQL 与 SHACL 标准 {#f3rdfowlsparql-与-shacl-标准}

查 W3C 标准时，先从书里选一句需要验证的话，再去读相应小节。下面四个问题分别涉及登记、推理、查询和校验。读到一段定义时，试着指出它在书中的哪一行数据上起作用。

| 想弄清的问题 | 打开原文后看哪里 |
| --- | --- |
| 哪条陈述确实记在图里？ | 《RDF 1.1 Concepts》§3.1 解释三元组的三个位置。拿第 11 章的一行，圈出主语、谓语和宾语，再看语言标签究竟附在哪个值上。[RDF 三元组](https://www.w3.org/TR/2014/REC-rdf11-concepts-20140225/#section-triples) |
| 哪个类型可以推出？存在条件还缺什么才能指名具体对象？ | 先沿 RDFS 的子类关系往上读，再读 OWL 2 Primer §5.2 的属性限制。用第 2 章的文件负责人对照“存在一人”和“可以说出姓名”这两个问句。[RDFS 子类](https://www.w3.org/TR/2014/REC-rdf-schema-20140225/#ch_subclassof) · [OWL 属性限制](https://www.w3.org/TR/2012/REC-owl2-primer-20121211/#Property_Restrictions) |
| 哪些变量在查询的这一步有值？ | 拿第 13 章一个图模式，先在纸上列候选绑定，再读 SPARQL 1.1 的基本图模式和可选匹配。若可选的一段配不上，检查原来的哪行仍应保留。[基本图模式](https://www.w3.org/TR/2013/REC-sparql11-query-20130321/#BasicGraphPatterns) · [可选匹配](https://www.w3.org/TR/2013/REC-sparql11-query-20130321/#optionals) |
| 为什么缺少一个值会出现在校验报告里？ | 第 14 章先给出焦点节点和属性路径。再读 SHACL §4.2.1，数沿路径找到的值节点，与形状规定的下限比较。换了焦点或数据图，要重新计数。[SHACL 最少值数](https://www.w3.org/TR/2017/REC-shacl-20170720/#MinCountConstraintComponent) |

表 F-2　把书中的疑问带到标准的相应小节

**复算时用哪个版本。** 第 16 章的来源实验使用 RDF 1.1 重述词汇。RDF 1.2 Concepts 在 2026 年 11 月 16 日发布为候选推荐草案（Candidate Recommendation Draft），其中用三元组项和 `rdf:reifies` 表达相关区别。复现实验时按数据实际采用的版本选择语法和工具。[RDF 1.1 Concepts](https://www.w3.org/TR/rdf11-concepts/) · [RDF 1.2 Concepts 固定版本](https://www.w3.org/TR/2026/CRD-rdf12-concepts-20261116/)

## F.4　知识图谱、数据治理与智能应用 {#f4知识图谱数据治理与智能应用}

- **从词表条目回到原始字段。** 做第 5 章练习时，先在 Argo 的 R03 集合说明里寻找数据文件的变量命名约定，再进 TEMP 第 3 版核对观测对象、温标与替代标签。碰到同名字段时，这两页分别回答“文件如何用这个词”和“这个词指什么”。[R03 集合说明](https://vocab.nerc.ac.uk/collection/R03/current/) · [TEMP 第 3 版](https://vocab.nerc.ac.uk/collection/R03/current/TEMP/3/)
- **身份、上下文与来源。** Hogan 等人的 *Knowledge Graphs* 在线版可按主题查阅 Identity 和 Context。需要描述谁生成、使用或修订了一份材料时，另看 W3C PROV-O 的起步词汇，用实体、活动和参与者逐项复述第 16 章的一条来源记录。此处也可作为主数据和实体解析的阅读起点。[Knowledge Graphs](https://kgbook.org/) · [PROV-O 起步词汇](https://www.w3.org/TR/2013/REC-prov-o-20130430/#description-starting-point-terms)
- **检索、生成与引用评价。** Lewis 等人的 RAG 原论文解释检索器与生成模型怎样配合。ALCE 论文可用于继续追问生成句与引用之间的支持关系。GraphRAG 的维护者另有查询模式说明。读第 18 章时，先确认自己比较的是候选片段、生成句还是引文，再选择原文对照。[RAG 原论文](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html) · [ALCE 原论文](https://aclanthology.org/2023.emnlp-main.398/) · [GraphRAG 查询文档](https://microsoft.github.io/graphrag/query/overview/)
- **操作回执与上线观察。** 第 19 章的模拟 Agent 收到回执时，可查 RFC 9110 对 HTTP 202 的定义，分清受理与处理完成。第 25 章另问发布是否影响使用者，Google 的 SRE Workbook 给出候选与对照的比较方法。把一次请求的结果和一段观察期内的测量分开记录。[HTTP 202](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.3) · [Canarying Releases](https://sre.google/workbook/canarying-releases/)

### 回到那张只有 202 的回执 {#回到那张只有-202-的回执}

在 [RFC 9110 第 15.3.3 节](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.3)找到 202 的定义。服务器已经接受请求，处理还没有完成。协议说明到这里就够了。要给客户报出工单号，还得按接口约定查询原请求的结果。

再回到[第 9 章](./rules.md)表 9-9 后的例子。把“已受理”那条消息留在桌上，暂时拿走后来那张写着 T9 的回执。读完一份规范，你现在知道这条消息能证明什么。把回执放回来，核对它属于 K17，才知道这一次具体办成了什么。

## F.5　TBox、ABox、MCP 与平台适配的一手资料 {#f5tboxaboxmcp-与平台适配的一手资料}

读第 2 章的两张卡时，可先查描述逻辑入门的 TBox 和 ABox 示例。到了第 12 章，再用 OWL 2 的子类公理和个体断言核对哪条输入支持推理结果。[A Description Logic Primer，§§1.1–1.2](https://arxiv.org/pdf/1201.4089#page=2) · [W3C OWL 2 直接语义](https://www.w3.org/TR/2012/REC-owl2-direct-semantics-20121211/)

第 20 章的两个本地进程使用 MCP 2025-06-18 版。在协议文档先找初始化，再找列工具和调工具的请求。将它们与自己的运行轨迹逐条比对，最后去工单台账查真正的写入结果。[MCP 生命周期](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle) · [MCP 工具](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)

核对服务端对参数错误的处理时，请同时记下协议版本。随书服务固定协商 2025-06-18。对已知工具传入缺少必填字段的参数，本地实现返回 JSON-RPC 错误 `-32602`。2025-11-25 版澄清此类输入校验错误应作为工具执行错误返回，结果带 `isError: true`。升级实现时可用同一份输入检验返回的层次。[本地服务](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch20-runtime/server.py) · [2025-11-25 协议变更](https://modelcontextprotocol.io/specification/2025-11-25/changelog)

读第 23 章时，先用 Palantir 文档查对象、动作和提交条件，再查看 webhook 两种执行顺序，把平台端发生的事和目标端发生的事分别记在纸上。[Ontology 概览](https://www.palantir.com/docs/foundry/ontologies/ontologies-overview) · [动作提交条件](https://www.palantir.com/docs/foundry/action-types/submission-criteria) · [Webhook 执行顺序](https://www.palantir.com/docs/foundry/action-types/webhooks)

最后查国内系统的两种回执。飞书的实例详情能查到这次审批的状态。禅道 v2 创建 Bug 的接口文档给出请求字段、成功状态和目标 ID。用同一行申请分别回答“批准了什么”和“实际创建了什么”。[飞书审批实例详情](https://open.feishu.cn/document/server-docs/approval-v4/instance/get) · [禅道 v2 创建 Bug](https://www.zentao.net/book/api/post-bugs-2192.html)

## F.6　沿两封来信找原件与实现 {#f6沿两封来信找原件与实现}

**谁需要共用同一套解释？** 读[工商银行 2025 年度报告](https://v.icbc.com.cn/userfiles/resources/icbcltd/download/2026/2026032706.pdf#page=114)印刷页第 113 页，再读建设银行刊发的[《小微企业信贷业务反欺诈研究》](https://www.ccb.com/chn/2021-07/28/article_2021082106142339402.shtml)第二节。前一份是机构报告，后一篇讨论一种业务方法。分别记下要处理的业务、有何种关系、谁要使用。缺少同题基线和同期总成本，别把两份材料凑成一次投资回报比较。

**谁把一条技术结论选进检查？** 对着第 28 章，先查 [SHACL 的类目标](https://www.w3.org/TR/2017/REC-shacl-20170720/#targetClass)，再看 [pySHACL 0.40.1 的校验入口](https://github.com/RDFLib/pySHACL/blob/v0.40.1/pyshacl/entrypoints.py#L33)中推理选项。先记实际选中了谁，再问报告为什么没报错。随书实验用同一份小图换一次处理选项。

**一封草稿用了哪些材料？** 在 LightRAG 同一版的[普通查询](https://github.com/HKUDS/LightRAG/blob/b7ac3c422e9accbb850855696509a32115a22419/lightrag/operate.py#L8445)和[图谱查询的上下文](https://github.com/HKUDS/LightRAG/blob/b7ac3c422e9accbb850855696509a32115a22419/lightrag/operate.py#L7521)里，分别找到传给下一步的内容。换到火山引擎的 [veKnow 知识编译说明](https://docs.volcengine.com/docs/veknow/knowledge-compile?lang=zh)，找出审阅、调整和发布的位置。带着第 29 章的 H2 再问，若它今天被撤回，谁去核对程序还在使用的那一份？

**读取过工单，能代人修改吗？** 对照 GitHub MCP Server 的[读取工具](https://github.com/github/github-mcp-server/blob/df181e566bda578db905b26aeac2d43dd87a5061/pkg/github/issues.go#L793)与[写入工具](https://github.com/github/github-mcp-server/blob/df181e566bda578db905b26aeac2d43dd87a5061/pkg/github/issues.go#L2713)。先圈出要指定哪个项目、哪一项，再找写入新增的参数。回到第 20 章，另查委托、执行前权限和目标回执。给出了参数，不等于得到了本次委托。

资料用来帮读者找到实现中的一个决定。第六篇没有接入以上平台，也没有用它们测速度。第 30 章的[一周底账](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/poc/week.csv)和[月度假设](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/poc/month.json)由本书另行编写。把数字换成自己的记录以前，先核对比较对象、费用范围和可兑现的凭据。
