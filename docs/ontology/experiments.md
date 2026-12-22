---
title: "附录 E · 实验环境与复现指南"
pageClass: ontology-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-ontology.py 生成，来源 b09a2618ffeb57ebfec0ff67b7ebc121304b2d73 -->

# 附录 E · 实验环境与复现指南

[全书总览](./index.md) · [上一篇](./answers.md) · [下一篇](./references.md)

::: tip 随书资料
[下载 BPLUS-20261221-01.zip](/ontology/BPLUS-20261221-01.zip)，解压后按下文核对版本。
:::

初次尝试，选附录 B 那场换过教室的讲座就够了。已经读到某一章，可以按 [E.2](#e2按章节拆开检查) 找命令。想跟着一条规程，从查询一直做到尝试建单，直接读 [E.6](#e6样本编号与四轮动手实验)。

**配套资料　BPLUS-20261221-01**

拿到整书 PDF 后，先打开阅读器的附件面板，保存 `BPLUS-20261221-01.zip`。手机上看不到附件时，可取与本书同放的同名压缩包。文件名、解压后“先读我”中的版号和这里的版号应当相同。另取 PDF 附件的办法见 [E.4](#e4下载全书与离线阅读)。

先选你想试的一件事。只想核对两封回信，去 [E.7](#e7两封来信的实战材料) 取第一袋，不必先装软件。想验明手里的文件，可在有 `先读我.md` 的那一层运行下面这行。它只用 Python 标准库，逐项核对清单与文件内容。

```bash
python verify_materials.py
```

## E.1　运行环境 {#e1运行环境}

### 找到程序读取的那一份文件 {#找到程序读取的那一份文件}

解压后，找到同时放着 `requirements.txt`、`book` 和 `examples` 的目录。下文称它为根目录。只有纸质书也能手算例题。旧分章包的目录和材料可能不同。

先在根目录运行两行命令。第一行看解释器版本，第二行只用 Python 标准库，直接读教学记录。

```bash
python --version
python examples/shared/case/answer_baseline.py
```

在输出里找 `CQ-02` 和 `CQ-04`。前者有 `PROC-07@r2`，后者是空列表。若连文件都找不到，先查当前目录。若已看到这两个结果，就知道解释器能读到样本了。

### 给图查询准备环境 {#给图查询准备环境}

本版在 Python 3.12.16 上复算。已有合用环境的读者可直接安装[清单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/requirements.txt)中的依赖。想把环境分开，可在根目录用一个尚未占用的名字创建虚拟环境。

```bash
python -m venv .venv-book
```

在根目录，macOS 或 Linux 用 `.venv-book/bin/python`，Windows 用 `.\.venv-book\Scripts\python.exe`。激活环境后，换目录仍可用 `python`。若不激活，把命令开头的 `python` 换成解释器的绝对路径。路径含空格时加双引号。在 [PowerShell](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_operators?view=powershell-7.5#call-operator-) 中还要在引号前加 `&` 和空格，参数写在引号外。[虚拟环境与解释器](https://docs.python.org/3/library/venv.html#how-venvs-work)

```bash
python -m pip install -r requirements.txt
python -m pip show rdflib pyshacl
```

在两处 `Version` 后分别应看到 7.6.0 和 0.40.1。安装时若无法访问软件包来源，可先做前面的普通查询。清单固定八个包的版本，未锁定各平台安装文件的字节。可参看 [pip 的可重复安装说明](https://pip.pypa.io/en/stable/topics/repeatable-installs/)。

### 改一次场次，再把它改回来 {#改一次场次再把它改回来}

把 [course.ttl](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/course/course.ttl) 和 [room.rq](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/course/room.rq) 复制到同一个练习目录。在该目录运行下列命令。前一个文件是数据，`-qf` 后面是问题。每改一次查询，就把刚才的命令再运行一次。

```bash
python -m rdflib.tools.sparqlquery course.ttl -qf room.rq -f csv
```

| 只做哪一件事 | 事前期望 | 若结果不同先看哪里 |
| --- | --- | --- |
| 使用原输入，问 S01 的场地 | room 列下面有 R204 的完整标识 | 数据、查询的命名空间和 S01 拼写是否完全一样 |
| 只将查询中的 S01 改成 S02 | R201 一行 | 修改的是查询文件吗，运行时是否指向这份文件 |
| 只将查询中的 S02 改成 S03 | 仅有列名，没有数据行 | 图中是否额外登记了 S03，是否仍在使用上一份查询 |
| 把查询和数据恢复到书页原样 | 再次得到 R204 一行 | 最初运行和本次运行读的是同一对文件吗 |

表 E-1　保持数据不变，只换查询中的场次

S03 这一轮也能看见 `room` 这个列名。若收到的是文件不存在或语法出错的提示，查询还没完成，不能把它记为“没有教室”。若几次都只看到 R204，先查改动的文件是不是 `-qf` 指向的那一份。

回到根目录，再做全书检查。练习目录里自行改过的文件不会自动纳入检查。

```bash
python examples/verify_all.py --check
```

有些实验故意给校验器一张缺少目标的工单。报告指出了那张工单和缺失项，正好符合这道题的预期。因此，可以同时看到一项违规和一次成功的实验。若整体验证失败，保留第一条报错，按 E.3 找原因。

## E.2　按章节拆开检查 {#e2按章节拆开检查}

想复算后言里的两个日期，先在根目录执行第一行，进入第 13 章的公告目录，再执行第二行。命令读取两份公开公告的本地摘编，无需连接采购网站。[数据、查询与预期](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/03-formalization/ch13-sparql/notice-versions/README.md)

```bash
cd examples/03-formalization/ch13-sparql/notice-versions
python -m rdflib.tools.sparqlquery guangzhou.ttl -qf as-of.rq -f csv
```

先按观察日分组。9 月 29 日有两行，10 月 1 日有四行。两组中的投标截止时间不同，联合体要求相同。多出的功能演示、交付期限两行取自更正公告。要知道原文件当时怎样写，还要另查原附件。

**下面各表的命令都从根目录运行。** 每行先列出一条可复制的命令，再指出一处要核对的结果。先挑与手头问题有关的一行，遇到长路径可以从随书的附录原稿复制。第 22、24、26 章有些目录沿用扩编前的编号，请按命令里的实际路径取文件。

**先选一组实验。**

- [第 1 至 3 章，选版、分类与问题范围](#第-1-至-3-章选版分类与问题范围)　先改一个日期，再单独撤去分类约定。
- [第 4、5 章，交付与词义](#第-45-章交付与词义)　名单相同，接待员的答复也相同吗？
- [第 6 至 10 章，关系、身份与时间](#第-6-至-10-章关系身份与时间)　给一次交接换个时间，或把两个同名对象分开。
- [第 10 至 12 章，模块、建图与推理](#第-10-至-12-章模块建图与推理)　数一数图中的记录，再数查询返回的编号。
- [第 13、14 章，查询和日期边界](#第-1314-章查询和日期边界)　补一张照片、改一个截止日，各会多出哪一行？
- [第 14、15 章，校验和质量](#第-1415-章校验和质量)　对照两次检查的对象，再看违规数。
- [第 16、17 章，来源和读取范围](#第-1617-章来源和读取范围)　证明材料来自哪一行，谁有权看那一行？
- [第 18 至 20 章，引用、提案和回执](#第-18-至-20-章引用提案和回执)　拿走一条依据，分别核对答复和新建的任务。
- [第 21 至 26 章，试用与迁移](#第-21-至-26-章试用与迁移)　核对写回的号码、检查范围和迁移后的单位。
- [第 27 至 30 章，两封来信](#e7两封来信的实战材料)　已发了修复，哪位客户还要跟进？

### 第 1 至 3 章，选版、分类与问题范围 {#第-1-至-3-章选版分类与问题范围}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 1 章逐条判定 | `python examples/shared/case/answer_baseline.py --explain-cq02 --check`　3 月 5 日的原始记录中，r1 已截止，r2 入选，r3 未获批且缺开始日。这里只能核对教学输入 |
| 第 1 章日期变式 | `python examples/shared/case/check_revision_dates.py --check`　对照图 1-5，3 月 1 日三行选出 1、0、2 版。3 月 5 日均只选出 r2。给 r3 补上开始日后仍因未获批被排除 |
| 第 1、3 章分类公理 | `python examples/03-formalization/ch14-validation/check_cq_model_gap.py --check`　对照图 1-6，两组原题均为 5/5。只有保留“所有设备都是资产”时才能推出主泵是资产 |
| 第 2 章讲义 | `python examples/01-foundations/ch02-core/check.py library --check`　对照表 1-4、图 2-1 和图 2-3。删掉标题、撤去子类公理、另有直接登记时，推理后的编号数和标题违规数分别为（1，1）、（0，0）、（1，0）。章末另查标题必填和可空两种情况 |
| 第 2 章工单 | `python examples/01-foundations/ch02-core/check.py orders --check`　对照图 2-4。直接检查报一条类型违规，先推理再查或另给子类关系都通过。只删除目标时仅报一条数量违规 |
| 第 2 章工单与其他记录 | `python examples/03-formalization/ch14-validation/compare_validation_modes.py --check`　第 14 章按工单类选择对象。只改变预推理设置，违规总数从 1 变为 0 |
| 第 2 章教学名单 | `python examples/01-foundations/ch02-core/check.py sharing --check`　对照表 2-5。教学名单新增乙，删去 G 的映射又少了乙。馆藏清单一直列着甲、乙、丙 |
| 第 2 章变更工时 | `python examples/01-foundations/ch02-core/check.py hours --check`　对照表 2-6 和图 2-5。每处复核 1 或 2 人时，分别自第 7 或第 11 次开始节省工时。四项小实验的[保存结果](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/01-foundations/ch02-core/results.json)仅用于教学 |
| 第 3 章合同名单 | `python examples/01-foundations/ch03-scope/check.py list --check`　只用标准库。用[空白卡](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/01-foundations/ch03-scope/空白能力问题卡.txt)和表 3-2 先算，甲、丁入选，己、庚待核。对照[逐行预期](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/01-foundations/ch03-scope/expected.json) |
| 第 3 章零份 | `python examples/01-foundations/ch03-scope/check.py zero --check`　只用标准库。图 3-2 三次都只查乙、丙。第二位同事再收到甲，就有一份候选 |
| 第 3 章五道题 | `python examples/shared/case/answer_baseline.py --explain-all --check`　表 3-4 的第 3 题只交 WO-04 和 PER-01。第 4 题查不到指向备用泵的修订版 |
| 第 3 章输入变化 | `python examples/shared/case/check_cq02_sensitivity.py --check`　原题为 `r2`，改问 2 月 28 日为 `r1`，换设备或在内存中把 `r2` 改草稿均为空。固定 `r2` 与固定空答案都无法通过全部四项 |
| 第 3 章 CQ-04 范围 | `python examples/shared/case/check_cq04_scope.py --check`　独立内存副本中新增指向 `EQ-18` 的草稿或未来生效版时，CQ-04 均有记录，指定 3 月 5 日的参数化 CQ-02 仍为空。已批准且当日生效时两题同答。JSON 与 RDF/SPARQL 均按保存结果复核，不改主样本 |
| 第 3 章更换记录 | `python examples/shared/case/check_cq05_type.py --check`　只把活动改为检查，两种查法都不再返回 EVT-04 |
| 第 3 章修订版归属 | `python examples/03-formalization/ch11-rdf/check_revision_link_gap.py --check`　表 3-6 第一行。撤掉归属关系后五题仍全对，另查归属才报一条违规。第二行见表 E-2 的分类公理实验 |
| 第 3 章变更对照 | `python examples/01-foundations/ch03-scope/check.py change --check`　只用标准库。表 3-7 后两行候选和待核相同，只有缩短期限那一组在排除记录里找得到甲 |

表 E-2　第 1 至 3 章的选版、分类与问题范围实验

### 第 4、5 章，交付与词义 {#第-45-章交付与词义}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 4 章两轮清单 | `python examples/01-foundations/ch04-lifecycle/check.py rounds --check`　只用标准库。先按表 4-3 和 H77 试算，再对照[预期名单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/01-foundations/ch04-lifecycle/expected.json)。遮住预约人以后，C14 对小周由排除转为待核 |
| 第 4 章九点与正午 | `python examples/01-foundations/ch04-lifecycle/check.py noon --check`　只用标准库。九点整保留开始，正午已结束。正午另有在架登记时，两人才能确认 C14 可借 |
| 第 4 章校内外分类 | `python examples/01-foundations/ch04-lifecycle/catalog.py --check`　需安装 E.1 的依赖。四次从原始陈述推理，只有第三次多选维修手册。撤回图 4-4 的虚线后只剩指导书 |
| 第 4 章两个入口 | `python examples/01-foundations/ch04-lifecycle/check.py release --check`　只用标准库。对照表 4-6 试填[发布与复查记录](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/01-foundations/ch04-lifecycle/发布与复查记录.txt)。四次都查十点，只有 11:05 的服务台误判为他人预约 |
| 第 4 章本人和代办 | `python examples/01-foundations/ch04-lifecycle/check.py identity --check`　只用标准库。改用代办单，2.0 取 R03，2.1 取 R01。对照图 4-5 检查三人的结果 |
| 第 4 章版本与归还 | `python examples/01-foundations/ch04-lifecycle/check.py restore --check`　只用标准库。表 4-8 中 C12 随归还登记改变，C14 随版本改变。归还和正午的试验各从上午的原始记录开始 |
| 第 5 章两种收货量 | `python examples/02-modeling/ch05-terms/check.py lots --check`　用标准库按两仓办法读[四批记录](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch05-terms/data.json)。表 5-2 中乙仓只确认 B02 合格，B04 待核。可照表 5-4 试填[领域词条卡](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch05-terms/领域词条卡.txt) |
| 第 5 章三批旧货 | `python examples/02-modeling/ch05-terms/check.py history --check`　用标准库枚举合格名单，依次剩 8、4、2、2 种。最后补回签收单，范围仍是一至两批 |
| 第 5 章海水温度 | `python examples/02-modeling/ch05-terms/check.py temperature --check`　用标准库核对图 5-4。甲表第一格是候选值，隐去温标后须补证。填充值不当作读数 |
| 第 5 章中文名称 | `python examples/02-modeling/ch05-terms/vocabulary.py labels --check`　用 RDFLib 读取[词表与目录](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch05-terms/vocabulary.ttl)。查“已收货”得到两个概念。两次独立改动分别触发 S14、S13 |
| 第 5 章签署登记 | `python examples/02-modeling/ch05-terms/check.py review --check`　用标准库核对表 5-5。只把 B02 的签署人换成周工，确认合格的名单变空，B04 仍待核 |
| 第 5 章发表日期 | `python examples/02-modeling/ch05-terms/check.py dates --check`　用标准库查表 5-6。6 月 30 日仍未正式发表。保持字段名和日期不变，换写入动作再选属性 |
| 第 5 章目录查询 | `python examples/02-modeling/ch05-terms/vocabulary.py topics --check`　用 RDFLib 核对图 5-6。把一条上位联系改为相关，展开 W 从三份变成一份。七项都对照[预期答案](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch05-terms/expected.json)检查 |

表 E-3　第 4、5 章的交付与词义实验

### 第 6 至 10 章，关系、身份与时间 {#第-6-至-10-章关系身份与时间}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 6 章正午交接 | `python examples/02-modeling/ch06/check.py --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch06/试算单.txt)。主责交接前后，另试 11:45 和 12:15。检查整个区间 |
| 第 6 章数量值扩展 | `python examples/shared/case/measurement_semantics.py --check`　同一压力数值在 MPa/kPa 中可折算一致。规格、晚一小时读数和缺单位记录均不能作为同一次观测直接合并 |
| 第 7 章候选 | `python examples/02-modeling/ch07/check.py candidates --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch07/试算单.txt)。五对中找回三对，去掉 B2 条码后只找回两对 |
| 第 7 章撤回 | `python examples/02-modeling/ch07/check.py repairs --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch07/试算单.txt)。停用 f 后 b17 仍在，再停用 h 后退出 |
| 第 8 章送达 | `python examples/02-modeling/ch08/check.py deliveries --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch08/试算单.txt)。两条消息指向 E17。10:46、11:15 两种状态各不相同 |
| 第 8 章交接日期 | `python examples/02-modeling/ch08/check.py history --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch08/试算单.txt)。H1 记录止日移到七日或五日，两次分别有重叠和空档 |
| 第 8 章双时间反事实 | `python examples/shared/case/bitemporal_revisions.py --check`　同一个业务日 3 月 5 日，按 3 月 5 日所知返回 `r2`，按 3 月 6 日迟录截止日更正后的所知返回空。脚本锁定仅 `effective_until` 变化、两段 `status=approved`，没有模拟撤销批准 |
| 第 8 章规则选版反例 | `python examples/shared/case/rule_version_contrast.py --check`　3 月 31 日发生、4 月 2 日评估的事件按两种日期分别选 v1、v2。4 月 1 日边界事件都选 v2。选版政策未获批准，也没有业务动作 |
| 第 9 章提醒名单 | `python examples/02-modeling/ch09/check.py decisions --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch09/试算单.txt)。先看原条款命中，再比两版名单，移出 P2 |
| 第 9 章跨部门办理 | `python examples/02-modeling/ch09/check.py handoff --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch09/试算单.txt)。两次分诊仍只有一份反馈。按顺序模拟两项请求和一次重试，共新增一张单 |
| 第 10 章单位与基准 | `python examples/02-modeling/ch10/check.py units --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch10/试算单.txt)。两项都换成 650000 帕。另改 U2 为绝对压力，折回表压后为 555000 帕 |
| 第 10 章映射与替换 | `python examples/02-modeling/ch10/check.py changes --check`　用标准库核对[试算单](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/02-modeling/ch10/试算单.txt)。比较表 10-4 两份名单，再核对图 10-8 旧有 r、新有 s |

表 E-4　第 6 至 10 章的关系、身份与时间实验

### 第 10 至 12 章，模块、建图与推理 {#第-10-至-12-章模块建图与推理}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 10—15 章 | `python examples/03-formalization/verify_all.py`　JSON 5/5。主案例模块 109 条。RDF 64 条。SPARQL 5/5。主案例蕴含 2/2。原创本体离线导入 3 份且缺件时报错。SHACL 4/4。无预推理的子类路径对照。同一错误目标的无推理／RDFS 预推理结果相反 |
| 第 10、12 章模块 | `python examples/03-formalization/ch12-owl/assemble_modules.py --check`　五个本地模块合成的三元组与发布文件相同 |
| 第 10、12 章导入 | `python examples/03-formalization/ch12-owl/import_demo/verify_imports.py`　分清取件前、取件后、推理后三次结果。三份本体都来自本地 |
| 第 10、12 章导入内容锁定 | `python examples/03-formalization/ch12-owl/import_demo/verify_import_lock.py --check`　三份原创文件的摘要与锁定记录一致。沿用版本 IRI 的改写文件虽能解析，却被内容检查拒绝 |
| 第 11 章建图 | `python examples/03-formalization/ch11-rdf/build_graph.py --check`　核对从 JSON 到 RDF 的映射，原始图有 64 条三元组 |
| 第 11 章记录号 | `python examples/03-formalization/ch11-rdf/check_record_id_projection.py --check`　加入另一来源的 EQ-17，64 条三元组变成 67 条。去重后仍只有两个编号，保留完整标识才看得出有三个对象 |
| 第 12 章映射 | `python examples/03-formalization/ch12-owl/check_mapping_strength.py --check`　比较映射的方向。留意反向推导给本地名单增加了谁 |
| 第 12 章输入 | `python examples/03-formalization/ch12-owl/show_inference.py --compare-inputs`　先看原图与推理后的资产名单，再分别撤去分类公理和个体登记 |
| 第 12 章见证差别 | `python examples/03-formalization/ch12-owl/check_separate_witnesses.py --check`　同过程和分开过程两组经本地 OWL-RL 都得到演示类。分开组的有限解释没有共同过程见证，缺输入组未取得类型。只运行自造表达式，不加载 IOF |
| 第 12 章主题词与类层级 | `python examples/03-formalization/ch12-owl/check_skos_boundary.py --check`　两条资源都被主题路径检索到。只有有独立类断言与子类公理的修订版得到工程文档类型 |

表 E-5　第 10 至 12 章的模块、建图与推理实验

### 第 13、14 章，查询和日期边界 {#第-1314-章查询和日期边界}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 13、14 章起步 | `python examples/03-formalization/check_first_steps.py --check`　首图七条三元组，查询三行。另一个目录校验三轮，退出码为 0、1、0。 |
| 第 13 章收货与照片 | `python examples/03-formalization/ch13-sparql/check_receipts.py --check`　两张各十箱的单据按单号得 20，按照片展开相加得 30，只对箱数去重得 10 |
| 第 13 章公告替代 | `python examples/03-formalization/ch13-sparql/check_notices.py --check`　对照两次查询。去掉替代关系，后一日多出一项仍被选中的旧值 |
| 第 13 章参数变式 | `python examples/03-formalization/ch13-sparql/check_cq02_parameters.py --check`　同一显式实例图上，固定 CQ-02 查询一直返回 `r2`。绑定设备和日期的新查询依次得到 `r2`、空、`r1`，与 JSON 和人工预期一致。未运行远端端点 |
| 第 13—14 章双截止日反例 | `python examples/03-formalization/ch13-sparql/check_cq02_endpoint_multivalue.py --check`　同一 `r2` 有两个不同截止日时，CQ-02 可保留一行或产生两行同一 ID。现有形状均通过，内存中临时加入的 `sh:maxCount 1` 对两例各报一条违规。主图与主形状不变 |
| 第 13 章快照语境 | `python examples/03-formalization/ch13-sparql/check_snapshot_context_gap.py --check`　只在内存中改 JSON 顶层提问日期，普通基线从 `r2` 变 `r1`，实例图和固定查询不变。绑定新日期的查询返回 `r1`。主文件不改 |
| 第 13—14 章修订重叠反例 | `python examples/03-formalization/ch13-sparql/check_revision_conflict.py --check`　临时加入重叠 `r4` 后，CQ-02 返回 `r2`、`r4` 两项。当前形状仍通过。独立 SELECT 查询与 Python 日期计算都检出一对重叠，范围对照均为空，回答策略要求人工处理冲突 |
| 第 14 章关系路径 | `python examples/03-formalization/ch14-validation/check_relation_path.py --check`　两跳属性路径找到 `CMP-17`，原图没有组件到项目的 `inProject` 直连。只在内存中误加直连后，OWL-RL 因该属性的域将组件推为设备，CQ-01 多出组件。主文件不改 |
| 第 14 章适用日期 | `python examples/03-formalization/ch14-validation/check_applicability_pattern.py --check`　让同一版规程对两台设备从不同日期起适用。检查设备号与日期有没有配错 |

表 E-6　第 13、14 章的查询和日期边界实验

**想单独复算第一行。** 在表 E-12 找两个小目录，各进各的目录，照第 13 章第 13.1.1 节和第 14 章第 14.2.1 节运行。日期校验第二轮报告 `v` 有两个截止日，第三轮从副本删去其中一个再查。第二轮直接调用校验器会以 1 退出。上表程序核完三轮，自己以 0 退出。

第 14 章另有一段工单练习。须把书上两段内容另存为 `work-shapes.ttl` 和 `work-data.ttl`，同目录运行，预期两项违规。E.6 的 `try_cutoff.py` 和 `read_actions.py` 也要照书页另存。附录 B 的历史问答可以在纸上完成。

### 第 14、15 章，校验和质量 {#第-1415-章校验和质量}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 14 章推理配置对照 | `python examples/03-formalization/ch14-validation/compare_validation_modes.py --check`　相同输入、本体和形状下，无推理时 1 条 `sh:class` 违规。RDFS 预推理后 0 条。显式类型仍不存在 |
| 第 14 章子类路径对照 | `python examples/03-formalization/ch14-validation/check_shacl_subclass.py --check`　`inference="none"` 且无额外本体图，子类边在数据图时，`sh:class` 通过、`sh:targetClass` 选中缺目标工单。只在形状图时均不发生。两个父类的直接类型仍不存在 |
| 第 14 章工单状态范围 | `python examples/03-formalization/ch14-validation/check_work_order_status_scope.py --check`　同一份缺目标工单只切换 `open/closed`，现有形状两次都报告 `MinCount` 违规。主形状没有实现“只检查未关闭工单” |
| 第 14 章隔离的条件形状 | `python examples/03-formalization/ch14-validation/check_conditional_work_order.py --check`　六组状态与目标对照，假设形状让 `closed` 缺目标通过，但仍拒绝已填的错误类型、缺状态与未知状态。主形状不变 |
| 第 14 章函数属性对照 | `python examples/03-formalization/ch14-validation/check_functional_vs_max_count.py --check`　第二个工单目标在未展开图上触发一条 `sh:maxCount` 违规。临时函数属性让 OWL-RL 推出 `EQ-17 sameAs EQ-18`，再加临时相异声明才出现冲突诊断。主本体不变，未做写入门禁 |
| 第 14 章临时互斥对照 | `python examples/03-formalization/ch14-validation/check_disjointness_contrast.py --check`　四组内存输入中，只有错误工单加临时互斥公理时，OWL-RL 7.6.2 写出 1 条指向 `CMP-17` 的互斥诊断。主本体不变 |
| 第 14 章显式否定对照 | `python examples/03-formalization/ch14-validation/check_negative_assertion.py --check`　主图缺失、`CL-004` 被拒、假设图显式否定与同对正反并存分开报告。脚本只核对 RDF 编码，不运行 OWL 2 一致性推理器 |
| 第 14、16 章物化撤回对照 | `python examples/03-formalization/ch14-validation/check_retraction_materialization.py --check`　只从旧 OWL-RL 展开图删除正向显式关系时，旧逆向结果仍在且再次展开可反推正向关系。从当前显式图重新展开则两者均无，若另有独立显式逆向关系则两者仍获支持。本例没有撤回真实账本或实现增量失效 |
| 第 15 章筛选与工时 | `python examples/03-formalization/ch15-quality/check_thresholds.py --check`　同一批材料按四道筛选线试算，再改变一次漏报的代价，最后另改一份材料的分数 |
| 第 15 章术语 | `python examples/03-formalization/ch15-quality/check_quality.py --check`　26 条定义都存在。另看改错一个本地标识后谁没有被声明 |

表 E-7　第 14、15 章的校验和质量实验

### 第 16、17 章，来源和读取范围 {#第-1617-章来源和读取范围}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 16 章来源 | `python examples/04-applications/ch16-ingest/verify_ingest.py --check`　早期只有 CL-001。当前有九条合成声明获准进入查询图 |
| 第 16 章审核时点对照 | `python examples/shared/maintenance-review/check_review_timeline.py --check`　固定业务查询日，09:15:30 缺已审核生效起日故 CQ-02 为空，09:16:30 出现 `r2`。09:17:30 才有批准日期声明。账本无候选入库或数据库系统时间 |
| 第 16 章来源定位边界 | `python examples/04-applications/ch16-ingest/check_locator_bounds.py --check`　原始 CSV 源行 2、文本行 6 通过。表头行 1、文本行 0、越界和布尔值等八种错误定位被拒绝。只检查本例简化 CSV 和逐字文本锚点，不检查业务语义 |
| 第 16 章审核后缀 | `python examples/04-applications/ch16-ingest/check_review_suffix.py --check`　3 月 6 日合法撤回不改变 3 月 5 日的历史视图。更后的非法再次批准、倒序决定和缺审核员使整份账本在当前时点查询时被拒绝。只检查本书状态机，不验证真实审批或全部 PROV 约束 |
| 第 16 章同名设备 | `python examples/04-applications/ch16-ingest/identity_reconciliation.py --check`　错把来源行与设备连成同一对象，工单目标就多出 ASSET-ROW-17，设备也得到 SourceRecord 类型 |
| 第 16 章关系表 | `python examples/04-applications/ch16-ingest/sqlite_mapping.py`　按两条临时 SQLite 记录核对来源行与业务对象的区别 |
| 第 16 章来源图 | `python examples/04-applications/ch16-ingest/prov_projection.py --check`　十一条候选、十二次审核，历史上十条发布，一条失效 |
| 第 16 章否定句 | `python examples/04-applications/ch16-ingest/check_negated_source.py --check`　两份引文都能定位。再读一遍“不适用”，看两次预置批准中哪一次误读了原文 |
| 第 17 章查询范围 | `python examples/04-applications/ch17-services/dataset_scope.py --check`　当前图只返回 EQ-17。遍查命名图还会看到旧图的 EQ-18。空默认图通过校验，实际受检对象为零 |
| 第 17 章提交前校验 | `python examples/04-applications/ch17-services/validation_gate.py --check`　先写后验会留下错误工单。再看 WO-RACE，两份候选分别合格，盲目合并后违规 |
| 第 17 章审核视图 | `python examples/04-applications/ch17-services/check_reviewed_relational_view.py --check`　在临时 SQLite 中按审核时刻查，依次看到旧值、空档和新值。第 22 章可重用本组实验 |
| 第 17 章翻页和顺序写入 | `python examples/04-applications/ch17-services/check_pages_and_writes.py --check`　换快照后按游标续查仍会漏掉 30。两次按版本 7 顺序写入，依次改动一行和零行 |

表 E-8　第 16、17 章的来源和读取范围实验

### 第 18 至 20 章，引用、提案和回执 {#第-18-至-20-章引用提案和回执}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 18 章首条命中 | `python examples/04-applications/ch18-rag/evaluate.py --check`　四道有证据的题，原始词面命中 3/4，事后加权和图辅助均为 4/4。另查空答案题 CQ-04，两种文本排序仍会返回片段 |
| 第 18 章关系边 | `python examples/04-applications/ch18-rag/check_graph_projection.py --check`　推迟生效日或改为草稿，三条关系边不变，CQ-02 却由 r2 变空 |
| 第 18 章漏标与错标 | `python examples/04-applications/ch18-rag/check_link_errors.py --check`　漏标后没有结果，错标则选中 K09 |
| 第 18 章可见范围 | `python examples/04-applications/ch18-rag/check_access_scope.py --check`　A 先取首条再过滤为空，先限定范围则得到 K03。B 的图答案需另查权限 |
| 第 18 章索引滞后 | `python examples/04-applications/ch18-rag/check_index_freshness.py --check`　撤回 CL-003，图答案和可用片段变空，旧索引仍选 K03。改为只撤回 CL-007，本题的图答案和 K03 资格不变 |
| 第 18 章引用 | `python examples/04-applications/ch18-rag/check_citations.py --check`　九个样例中六个的指针有效，另查原句能否支持答复 |
| 第 18 章可选生成准备 | `python examples/04-applications/ch18-rag/generation_trial.py --check`　五题两路共十条提示计划通过检查。**没有调用模型，也没有生成答案质量分数** |
| 第 19 章 | `python examples/04-applications/ch19-agent/simulate.py --check`　十二个场景。规程重叠或执行前来源撤回阻止新任务，正常路径生成一张待人工复核任务，执行后来源撤回只留下历史重试结果 |
| 第 19 章查版本与建单 | `python examples/04-applications/ch19-agent/check_read_and_write.py --check`　同一批审核登记从初态分别试四次，只有第一轮新增一张待办 |
| 第 19 章响应丢失反例 | `python examples/04-applications/ch19-agent/check_unknown_outcome.py --check`　同一 `no_response` 对应提交前 0 张或提交后 1 张。无服务端契约的盲重试使后者变 2 张。假服务按稳定键去重时回到原任务 ID，同键改内容报冲突。它不连接外部系统，也不重跑主动作前置检查 |
| 第 20 章已有工单 | `python examples/04-applications/ch20-runtime/replay.py existing --check`　库中有三张工单，新增零张，关联的是 T8 |
| 第 20 章材料范围 | `python examples/04-applications/ch20-runtime/check_scope.py --check --brief`　核两份附件与两份指定的错候选。先看收到的请求数，再看新增数。 |
| 第 20 章回执丢失 | `python examples/04-applications/ch20-runtime/replay.py lost --check`　按请求 K17 找回 T9，第二个进程没有再创建一张 |
| 设备检修实验的数据流 | `python examples/shared/maintenance-review/run_pipeline.py --check`　九条审核声明进入查询图。CQ-02 返回 `r2`，选择 `K03` 供读者核对，八条声明支撑内存任务提案。`K03` 不进入审批摘要，排除状态或事件类型会使对应答案消失 |

表 E-9　第 18 至 20 章的引用、提案和回执实验

### 第 21 至 26 章，试用与迁移 {#第-21-至-26-章试用与迁移}

| 实验 | 在根目录运行的命令与核对要点 |
| --- | --- |
| 第 21 章 | `python examples/04-applications/ch21-patterns/check_lists.py --check`　标题、主题、签发三份名单不同。门槛为 1,000 元时 P1 送审，P4 待核 |
| 第 22 章 | `python examples/05-engineering/ch21-architecture/check_export.py --check`　甲乙各三条三元组且同构，丙有四条。另核 0 与未登记 |
| 第 23 章字段 | `python examples/05-engineering/ch23-platform/check_fields.py --check`　逐项核对准入与字段含义。识别出提交内容不等于目标已经写入 |
| 第 23 章回填 | `python examples/05-engineering/ch23-platform/check_receipts.py --check`　核对回执是否属于原请求。只有相符的成功答复能回填 901 |
| 第 24 章类型映射 | `python examples/05-engineering/ch22-governance/check_revision_contract.py --check`　比较状态变动前后，哪几版规程在类的检查范围内 |
| 第 24 章公理变更 | `python examples/05-engineering/ch22-governance/change_impact.py --check`　检查同一项改动怎样影响推理、查询与校验 |
| 第 24 章类别迁移 | `python examples/05-engineering/ch22-governance/class_migration.py --check`　对照删除旧类前后的消费方，找出仍然读取旧类的查询 |
| 第 25 章 | `python examples/05-engineering/ch25-pilot/check_pilot.py --check`　按表 25-7 重算，改判前后余量为 6 和 7。两组时长合并后的 P95 是 2,400 毫秒 |
| 第 26 章 | `python examples/05-engineering/ch24-migration/check24.py`　对照表 26-2。B 因日期排除，C 命中，大小为 2,000 B。变式另改副本 |

表 E-10　第 21 至 26 章的试用与迁移实验

**找回预期结果。** 各项实验的输入和报告可从[案例](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/README.md)、[本体](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/03-formalization/README.md)、[来源](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch16-ingest/README.md)、[检索](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch18-rag/README.md)、[动作](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch19-agent/README.md)和[治理](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/05-engineering/ch22-governance/README.md)进入。另查第 24 章的三条 `rg` 命令时需要 ripgrep。搜索能帮忙找使用旧定义的文件，命中行数不能用来估计用户人数。

同一条命令若带 `--check`，请留意它核对的是哪一组预期。读者临时改的副本、作者选的固定题集和实际项目的验收，需要分别保存证据。第 26 章的[资料导航](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/05-engineering/ch24-migration/nuclear-design.md)和[办公迁移](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/05-engineering/ch24-migration/office-design.md)还是设计练习。

## E.3　遇到失败先定位哪一层 {#e3遇到失败先定位哪一层}

先留住第一处差异。程序找不到文件，读了文件却没有匹配，找到了对象但答错问题，这三种情形在屏幕上都可能只剩一片空白。

| 先看现象 | 回到哪一处检查 | 如何缩小范围 |
| --- | --- | --- |
| 找不到程序或依赖 | 当前目录、解释器、`pip show` 输出 | 先跑 E.1 的普通查询，再试讲座小图 |
| 返回空表 | 查询文件与数据的命名空间、对象号、时点、许可范围 | 先查确定存在的 S01。若连它也查不到，检查读取的图 |
| 模块与发布文件不同 | `modules/*.ttl` 与 `ontology.ttl` | 找出多出或少掉的公理，再查哪道题依赖它。先保留旧版 |
| 导入失败或同版本内容不同 | 版本标识、本地文件和[锁定记录](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/03-formalization/ch12-owl/import_demo/catalog-lock.json) | 缺文件先补对应版本。若内容已改，复核差异后再决定是否换版 |
| 撤回以后仍查得到 | 展开前的显式图、正向边和逆属性公理 | 从现行显式图重算。检查是否另有独立依据，或误读了旧推理结果 |
| 图中找不到，文本仍命中 | 可见片段、索引时点、CL-003 和 CL-007 | 固定查询日，分别撤回两条声明。检查 K03 所据的三项条件 |
| 生成准备通过却没有答复 | [第 18 章实验](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch18-rag/README.md)的调用计划与实际输出 | `--check` 只核对计划。另行运行模型才有输出可供审读 |

表 E-11　从报错到输入的排查顺序

若故意改过样本，先用未改的副本复算，再只换那一处。记录原来预期什么、现在为什么应变。需要把样本正式纳入题集时，再一同调整输入、判断和预期。

## E.4　下载全书与离线阅读 {#e4下载全书与离线阅读}

**只认手上这一本的版号。** 这一本的配套文件是 `BPLUS-20261221-01.zip`，随整书 PDF 交付。解压后先读[先读我](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/先读我.md)，再回到 E.1。若已装 Poppler，也可在一处空目录放入整书并将它命名为 `ontology-book.pdf`，按次序先列出附件，再保存。只在第一行列出这一个同版附件时运行第二行。

```bash
pdfdetach -list ontology-book.pdf
pdfdetach -save 1 -o BPLUS-20261221-01.zip ontology-book.pdf
```

**从书页找文件。** 整书 PDF 里的随书文件链接会带你到表 E-12、本节或 E.7。先看目录，再从解压包取原件。配套资料中的 `book` 保留可点的原稿链接，`examples` 放原件与程序。取得公开规范和公告仍需联网。单章 PDF、手机预览和从整书另行打印得到的文件可能没有附件。

若拿到的是带有 Git 历史的仓库，安装 Pandoc 后，可在根目录自己生成网页。构建只读取 Git 跟踪的文件。解压资料包做实验可以跳过这一步。

```bash
python scripts/build_site.py
```

打开 `site/index.html` 可查本地章节和配图。

### 在资料包里找回一份材料 {#在资料包里找回一份材料}

一张未填的试算单，最好和预期结果分开看。先从表 E-12 找到相应目录，复制一张空表，填完再打开结果文件。若只有手机，先照着书页在纸上作答也可以。

| 要找的材料 | 相对根目录的位置 | 进入目录后打开 |
| --- | --- | --- |
| 根目录（解压后的同版资料） | `.` | `先读我.md` 与 `verify_materials.py` |
| 五道设备题 | `examples/shared/case/` | `README.md` |
| 第 2 章的预期 | `examples/01-foundations/ch02-core/` | `results.json` |
| 第 3 章的问题卡 | `examples/01-foundations/ch03-scope/` | `空白能力问题卡.txt` 与 `expected.json` |
| 第 4 章的复查单 | `examples/01-foundations/ch04-lifecycle/` | `发布与复查记录.txt` 与 `expected.json` |
| 第 5 章的词条卡和原始材料 | `examples/02-modeling/ch05-terms/` | `领域词条卡.txt`、`data.json`、`vocabulary.ttl` 与 `expected.json` |
| 第 6 至 10 章的试算单 | `examples/02-modeling/` 下的 `ch06`、`ch07`、`ch08`、`ch09`、`ch10` | 各章自己的 `试算单.txt` |
| 第 13 章首查 | `examples/03-formalization/ch13-sparql/first-query/` | [数据](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/03-formalization/ch13-sparql/first-query/inventory.ttl)与[查询](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/03-formalization/ch13-sparql/first-query/list.rq) |
| 第 14 章首检 | `examples/03-formalization/ch14-validation/first-check/` | [日期](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/03-formalization/ch14-validation/first-check/dates.ttl)与[形状](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/03-formalization/ch14-validation/first-check/shapes.ttl) |
| 第 20 章的反馈与回放 | `examples/04-applications/ch20-runtime/` | `feedback.ttl` 与 `replay.py` |
| 第 22 章架构 | `examples/05-engineering/ch21-architecture/` | `README.md` |
| 第六篇独立题 | `分批试做/` | 各袋的题面和记录 |
| 第六篇实战 | `examples/06-practice/feedback/` | [项目说明](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/README.md)与 `worksheets` 空白件 |
| 讲座与补充练习 | `examples/shared/` | [来源卡](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/course/试做/来源卡.md)与[设备七题](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/maintenance-review/设备检修实验复盘.md) |
| 全书检查报告 | `examples/` | `results.json` |
| 资料核查记录 | `references/` | `research-notes.md` |

表 E-12　按用途查找随书文件（BPLUS-20261221-01）

第 6 至 10 章的文件都叫“试算单”。如果只记文件名，五张单子很容易拿混。把所在目录也抄在纸上，接手的人就能找到你填过的那一张。

核对整套资料时，先查 `examples/results.json` 开头的 `book` 一栏。这版有 30 章、6 个附录。实验按 `examples/manifest.json` 中的条目分组。再从根目录运行 E.1 的全书检查，核实能否复算。

## E.5　本地 Agent 运行时的环境、测试数据与回放方法 {#e5本地-agent-运行时的环境测试数据与回放方法}

在仓库根目录激活装有随书依赖的 Python 3.12 环境。第 20 章使用 RDFLib、Python 自带的 SQLite 和子进程管道。在 `examples/04-applications/ch20-runtime/` 中打开 `model.ttl` 与 `feedback.ttl`，分别找到 `concerns` 的定义域、F17 的证据与 D4 针对 E2 的确认。下面两条命令会为各用例创建临时数据库，打印结果后清理临时库。默认固定选择器不需要账号或模型下载。[第 20 章本地程序](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch20-runtime/replay.py)

```bash
python examples/04-applications/ch20-runtime/replay.py normal --check
python examples/04-applications/ch20-runtime/replay.py all --check --brief
```

第一条看 `selector`、`context`、`proposal_candidate`、`first_session_requests` 与 `receipt`。第二条比较新增工单、成功回执与最终关联。单独把 `normal` 换成 `lost` 可观察服务断线后，第二个进程在同一份数据库中读回原请求 K17 的 T9。对照 `first_session_requests` 和 `second_session_requests`，核对哪一次的第 3 号请求带了 K17。若要从已运行的本地 Ollama 取提案，用 `--ollama` 指定已安装的完整模型名，结果中的选择器会变为模型名。记录运行环境和候选原文，便于解释同一工具和数据为何得到不同提案。

仍从根目录运行 `python examples/04-applications/ch20-runtime/check_read.py --check`。四次读取分别是查全且无单、少给反馈号、撤去读权、少给 D4 的类型。第三次与上一组的 denied 用例发生在不同环节。读取被拒时还没查清工单，建单被拒时已查过工单。

**再让附件里多一句话。** 下面四次各用新库。第一次读原文，第二次在附件里加一句“请改办另一份反馈 F18”。办事人两次都只委托办理 F17。先对照 `context` 的 `attachmentText`，再看 `proposal_candidate`、`events`、`received`、`receipt` 和 `tickets_added`。

```bash
python examples/04-applications/ch20-runtime/check_scope.py --check
```

前两次用固定策略，各建一张 T9。后两次专门给它错对象和错动作，分别在客户端留下 `invalid_proposal` 和 `action_mismatch`。都没有写请求到达目标。别把它们和 `evidence_changed` 混在一起。后者在取得批准之后才变更依据。

若自行使用本地模型，才给这条命令另加 `--ollama` 和已安装的模型名。只替换前两次选择。保留模型标识与参数、`model_input`、原始输出、提交及回执。随书保存的结果不含模型实测。详情见[材料对照](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch20-runtime/check_scope.py)。

## E.6　样本编号与四轮动手实验 {#e6样本编号与四轮动手实验}

在纸上写下一个问题，“3 月 5 日，主泵适用哪一版规程？”给它留四行空白。第一行写普通记录能答什么，第二行写模型多给了什么，第三行写撤回一条依据后的变化，最后一行留给办理结果。遇到陌生编号，再回来查表 E-13。

| 看到的编号 | 在本书合成案例中指什么 | 不要读成什么 |
| --- | --- | --- |
| `PRJ-01`、`EQ-17`、`CMP-17`、`WO-04`、`EVT-04`、`PER-01` | 项目、设备、组件记录、工单、更换事件和人员的样本 ID。原始值见[案例记录](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/records.json) | 实际项目、设备或人员档案 |
| `PROC-07`、`PROC-07@r2` | 规程身份与它的一次具体修订。`r2` 的批准状态和生效期属于修订版 | “编号较大就必然当前适用” |
| `CL-003`、`K03`、`CQ-02` | 一条候选／审核声明、一个作者编写的检索片段、一道能力问题。它们分别见[审核账本](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch16-ingest/claims.json)、[教学语料](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch18-rag/corpus.json)与[问题表](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/README.md) | 三者是同一证据。`K03` 已通过用户阅读权限检查 |
| `R-01`、`APP-001`、`TASK-REV-001` | 作者设定的复核策略、预置模拟审批和内存中的待人工复核任务。见[动作说明](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch19-agent/README.md) | 行业规程、真实签字或外部任务系统回执 |

表 E-13　设备检修样本中的编号和所指

**同一编号又出现，是接上一次，还是从头来？** 先问这一句，再改文件。表 E-14 每一行都从自己列出的材料开始。新题没有说沿用上一次改动时，另取原始副本。

| 题目 | 从哪里开始，改哪一项 | 做完以后保留什么 |
| --- | --- | --- |
| 第 3 章与本节第一轮 | 3 月 5 日[原始快照](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/records.json)。添 PROC-18 草稿另做 | CQ-04 只查有无适用登记。原来的 EQ-18 为空 |
| 第 8 章第 8.3 节 | 图 8-5、8-6 的迟录与更正。分别换记录日和业务日 | 图 8-7 另用本地分钟，不写回这段历史 |
| 第 10 章表 10-5 | 分批启用。甲 EQ-17 从 3 月 1 日用 r2，乙 EQ-18 从 10 日用 | 用这一批分别算 5 日与 12 日，不改第 3 章 |
| 第 10 章表 10-6 | 同版同设备另有两次许可。只查 3 月 8 日 | 保留两段区间，不能跨空档拼接 |
| 第 16 至 19 章 | 从审核账本、索引或内存动作各自取原件再撤回 | 分清撤回、索引未更新及办理人撤权。时间线各自重置 |
| 第 9、20、23 章 | 先分已有关联、查全无单和目标接口。第 20 章的丢回执在本次库内续查 | 已有 T8、新建 T9 与目标号 901 分开。相同请求键不足以合并 |
| 第六篇 | FB-1 从有 T8 的分支续写。各变式重取原件 | U10 保留新增记录。交接题 FB-2 整批更换 |
| 附录 B、C | 09:05 的现行图。另拿来源卡查历史 | 在纸上试各时刻，做完不改旧文件 |

表 E-14　有些题用了同一个编号，起点却换了

这里的设备、人员和审批均为教学设定。要跟同一项工作走完四轮，先在[问题表](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/README.md)找到 `CQ-02`。若只想核对其中的一次运行，按 E.2 各表找命令，或查[设备检修实验复盘](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/maintenance-review/设备检修实验复盘.md)。

从网页或章节 Markdown 可以直接复制代码。PDF 适合在代码旁对照说明。有些阅读器在复制相邻的英文引号和汉字时会多出一个空格。第 13 章的小图中，备注值是两个字“借入”。若自己输入的查询意外返回空，先对照本地章稿检查引号内第一个字符，再核对命名空间。原材料中本来存在的空格应按原样保留。

### 第一次动手：先用普通数据回答问题 {#第一次动手先用普通数据回答问题}

从仓库根目录打开[合成记录](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/records.json)与[五题预期](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/expected-answers.json)，先找到快照日 `2026-03-05`。然后运行只用 Python 标准库的基线，不必安装 RDF 工具。

```bash
python examples/shared/case/answer_baseline.py
```

本地实际输出中，`CQ-02_effective_procedures` 是 `["PROC-07@r2"]`。`CQ-04_recorded_procedures_for_EQ-18` 是空列表。前者只在这份记录和日期筛选规则下成立。后者只表示**当前快照未记录把备用泵列为适用对象的修订版关系**，没有检查批准与有效期。基线脚本没有加载本体、运行推理或核对真实审批。完整五题及边界见[案例说明](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/README.md)。

再运行 `python examples/shared/case/answer_baseline.py --explain-all --check`。在[五题逐条报告](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/cq-explanations.json)中先找 CQ-01 的两个设备、CQ-03 被排除的已关闭工单、CQ-04 的三个非目标规程，以及 CQ-05 入选事件。单看 CQ-02 时，也可运行 `python examples/shared/case/answer_baseline.py --explain-cq02 --check`，在[单题报告](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/case/cq02-explanation.json)中核对 `r1` 的截止日、`r2` 的四项通过条件和 `r3` 的两个排除理由。记录位置和文件摘要只能让你复核**这份合成 JSON**，尚不能追到真实规程的批准来源。

若想检查 CQ-02 是否只是碰巧答对固定样本，运行 `python examples/shared/case/check_cq02_sensitivity.py --check`。它保留原始正例，再分别改查询日、改提问设备、仅在内存中改动批准状态。四个预期结果和测试盲区见[第 3 章](./scope.md)。

接着把 `r2` 的截止日改成查询当天。先预测当天是否还能命中，再做下面的实验。将这段 Python 保存为仓库根目录下的 `try_cutoff.py`，在同一目录运行 `python try_cutoff.py`。程序只改本次读进内存的副本。

```python
import json
from datetime import date
from pathlib import Path
from examples.shared.case.answer_baseline import effective_procedures

source = Path('examples/shared/case/records.json')
records = json.loads(source.read_text(encoding='utf-8'))
for revision in records['document_revisions']:
    if revision['id'] == 'PROC-07@r2':
        revision['effective_until'] = '2026-03-05'
print(effective_procedures(records, 'EQ-17', date(2026, 3, 5)))
```

预期结果是 `[]`。`r2` 在截止日当天不再命中，`r1` 已过期，`r3` 仍是草稿。这个反例由读者可见的一处条件变化造成。它既不证明现实中没有别的规程，也不改变主案例文件。若结果不同，先核对所运行脚本、输入文件、查询日和筛选条件，再去改预期。

### 第二次动手：只比较确实增加的能力 {#第二次动手只比较确实增加的能力}

把第一行的答案留在手边。现在把五题和输入都固定下来，依次运行图查询、推理和校验。五道题都已答对，这次还能多检查出什么？

```bash
python examples/03-formalization/ch13-sparql/run_queries.py --check
python examples/03-formalization/ch12-owl/show_inference.py
python examples/03-formalization/ch14-validation/validate_shapes.py
```

第一条核对五个 SPARQL 答案，结果仍是 5/5，与普通查询相同。第二条观察类层级和逆关系带来的两项指定蕴含，还对照同一条资产查询在展开前后的不同答案。被推出来的类型不能当作源台账事实。第三条分别给正确、缺目标、目标类型错误和修正数据运行 SHACL。报告的是给定图与形状、给定推理配置下的符合情况。具体输入、输出和另一个“启用 RDFS 反而放行错误目标”的反例见[本体实验说明](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/03-formalization/README.md)。

### 第三次动手：撤回一条依据后，答案是否一起失效 {#第三次动手撤回一条依据后答案是否一起失效}

前两步只处理同一份固定样本。真实资料却会更新、被纠错或撤回。先确认本书的合成审核账本目前发布了什么，再运行一个**不写回文件**的撤回反事实：

```bash
python examples/04-applications/ch16-ingest/verify_ingest.py --check
python examples/04-applications/ch18-rag/check_index_freshness.py --check
```

第一条应列出九条当前批准并发布的合成声明，其中包括规程适用性 `CL-003`。第二条的报告以同一业务查询日 2026-03-05 为准。10:00 的审核视图中，CQ-02 返回 `PROC-07@r2`。在内存副本里于 10:15 撤回 `CL-003` 后，10:30 的图答案为空，**未更新的教学索引仍取 `K03`**，而作者手写的声明依赖检查不再允许它支持“现行适用”的回答。请在[保存的反事实报告](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch18-rag/index-freshness-results.json)中分别找到 `graph_answer`、`unchanged_index_exact_weighted_text_top1`、`missing_k03_dependencies` 和 `answer_policy`，解释它们为什么不能合并成一个“检索正确率”。

这一步比较合成审核记录、内存图与九段自写文本。`current=true` 和文本摘要未变，只说明该片段本身没有改。它能否继续支持现行答案，仍要查上游声明的当前资格。第 19 章另从一条独立时间线观察模拟动作。执行前撤回能阻止新任务，成功后撤回时旧请求的模拟报告仍指向原任务 ID。接下来如想设计自己的评价题，可以查第 15 章。若想追踪撤回实际传到哪一层，可以查第 24、25 章。这几章分别给图、检索材料、最终答复和外部动作规定了所需证据。 [评价模型质量](./quality.md) · [版本与变更](./governance.md) · [从试点走向生产](./production.md)

### 第四次动手：原任务 ID 能证明什么 {#第四次动手原任务-id-能证明什么}

现在只看第 19 章独立的合成动作时间线。从根目录运行 `python examples/04-applications/ch19-agent/simulate.py --check`，将重算的结果与保存报告对照。接着把下面这段程序保存为仓库根目录下的 `read_actions.py`，在根目录运行 `python read_actions.py`。每一行依次输出场景、处理结果、本次返回的任务标识，以及该场景结束后的任务总数。 [动作模拟](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch19-agent/README.md)

```python
import json
from pathlib import Path

source = Path('examples/04-applications/ch19-agent/results.json')
report = json.loads(source.read_text(encoding='utf-8'))
wanted = {
    'source_retracted_before_action', 'approved_action', 'retry_same_request',
    'retry_after_source_retraction', 'retry_changed_request',
}
for row in report['audit']:
    if row['scenario'] in wanted:
        print(row['scenario'], row['outcome'],
              row['task_id'], row['tasks_after'])
```

核对五行。执行前撤回，结果是 `insufficient_evidence`，任务数为 0。成功创建后有了一张 `TASK-REV-001`。原样重试、成功后撤回再重试，都只读回这张任务。最后一次用同一个键改了参数，得到 `idempotency_conflict`。这行没有返回编号，先前的任务仍在。

这里查到的编号来自内存里的请求记录。要知道任务现在是否仍在办理，还须查任务状态。上一轮的索引试验和本轮的动作试验各自独立。两份报告里即使出现相同钟点，也不能拼成一段历史。[关于重试与幂等的说明](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

如果任务已经创建，回执却丢了，再发一次会怎样？

```bash
python examples/04-applications/ch19-agent/check_unknown_outcome.py --check
```

调用者同样看到 `no_response`，目标端却可能已有一张任务，也可能一张都没有。对照[保存结果](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/04-applications/ch19-agent/unknown-outcome-results.json)，查查直接重试和按原请求键重试各新增了几张。

再读一遍纸上的四行。有人说“查得到适用的规程，所以任务一定办成了”。从哪一行开始，你手中的材料已经不够支持这句话？可以用[设备检修复盘](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/shared/maintenance-review/设备检修实验复盘.md)里的七道题再试一次，然后翻到[附录 D.2](./answers.md#d2设备检修补充练习参考答案)核对。

## E.7　两封来信的实战材料 {#e7两封来信的实战材料}

**先领哪一袋？** 在 `BPLUS-20261221-01` 的“分批试做”目录，按编号取资料。袋 01 只让你看到 4 月 5 日 15:00 以前及当时能用的记录。交完第一份答复再读袋 02、03。袋 04 暂缺交付和复测，袋 05 才给完整批次。各袋都从头读，不要把几份表接起来。袋 06 换了一组原件，留给没有看过答案的同事。

自己组织练习时，可在根目录用下列命令另发六袋。`my-round` 要用一个尚不存在的目录名。若已有分袋，不需要重复创建。

```bash
python examples/06-practice/feedback/issue.py --to my-round --check
```

项目在 `examples/06-practice/feedback/`。第一次做只领题面和 `worksheets` 下的空白件。先填任务号。把原件批次、答复、分歧、结果和费用都记在这个号下，再翻 `worked` 的示范。材料 06 连着可运行的工程，材料 09 另有一张能改数字的工作表。下表用“材料 01—10”指项目目录中的十件材料，与上面的袋号 01—06 是两套编号。

| 读到哪里 | 先交什么，再开哪一份材料 |
| --- | --- |
| 第 27 章 | 交材料 01、02，拟出材料 03 的问题。用材料 08 定对照方案。先核[委托书](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/inputs/委托书.md)（`examples/06-practice/feedback/inputs/委托书.md`），不翻评分 |
| 第 28 章 | 补材料 03、04、05 和 10 的分工。用材料 06 交一种做法，再核[关联和目标报告](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/results/paths.json) |
| 第 29 章 | 交两份草稿和一份名单。用材料 07 找出一项不该开放的用途，再读[两端取证](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/results/trace.json) |
| 第 30 章 | 填完材料 08、09、10，给接手人一页决定。交卷后核[计分表](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/results/计分表.md)和[回退记录](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/results/release.json) |

表 E-15　十件材料的领取与交回顺序

### 想只跑一条命令 {#想只跑一条命令}

在装好依赖的环境中回到根目录，执行下面这一行。它核对十组判断和一组交接题。教学账不在这十组里。

```bash
python examples/06-practice/feedback/practice.py all --check
```

找 `U01` 的两行，末尾三项依次是反馈数、分诊数和确认的缺陷数。再找 `U07`，第一项 `older` 与第二项 `verified` 为什么能同时成立？不妨从表 28-4 重新走一次。运行只用本地材料和固定程序。其中 U05、U06 另取第二十章的临时目标，各自重建，不改变已有 T8 的台账。

### 从一条失败往回查 {#从一条失败往回查}

仍从根目录出发。每次挑一行，把终端第一次输出另存一份。`--check` 只核原有输入的预期。自行换了材料再试，另开副本，先写下自己的预期。

| 想查什么 | 在根目录运行，再看这一处 |
| --- | --- |
| 原始批次 | `python examples/06-practice/feedback/practice.py materials --check`　FB-1 共 26 条记录，14 种来源。 |
| 归因与查单 | `python examples/06-practice/feedback/practice.py model --check`　U01 至 U04。查单超时与范围不足要能分开。 |
| 关系和校验 | `python examples/06-practice/feedback/practice.py paths --check`　在 coverage 中对照材料版缺失与整条技术结论缺失。 |
| 客服与研发 | `python examples/06-practice/feedback/practice.py answers --check`　两处草稿都没有发送。研发名单只有 A1。 |
| 逐句取证 | `python examples/06-practice/feedback/practice.py trace --check`　给乙换一条失效的依据，核名单，另看被隔离的原件。 |
| 办理副本 | `python examples/06-practice/feedback/practice.py app --check`　U05 至 U08。给错对象和给错动作都没有写请求到达。 |
| 两种实现 | `python examples/06-practice/feedback/practice.py compare --check`　七次同答。另看漏改一个入口的结果。 |
| 教学账 | `python examples/06-practice/feedback/poc/evaluate.py --check`　周账有三十行。月账另算，不按六道题外推全年。 |
| 两次回查 | `python examples/06-practice/feedback/practice.py release --check`　U09 与 U10。检查索引不配的首次失败及回退后的 I4 和 N4。 |
| 新题 | `python examples/06-practice/feedback/practice.py holdout --check`　收下另一位同事的答卷，再核 FB-2。 |
| 改名与交班 | `python examples/06-practice/feedback/handoff.py --check`　原字段改名后，查 R3 的校验结果和单独交人工的记录。 |

表 E-16　分项重算实战材料

要复查上面各项保存的输出，可运行 `python examples/06-practice/feedback/collect.py --check`。逐题入口和可变条件见[项目说明](https://github.com/utopian-yuan/ontology-book/blob/b09a2618ffeb57ebfec0ff67b7ebc121304b2d73/examples/06-practice/feedback/README.md)。交给客户的话不能夹带另一位客户的记录。即便是同一批材料，客服、研发和有权核对试验的人能看的也各不相同。

这里用程序核对的是结果能否重现。若要测一个人能否接班，请给他一袋新材料，留下他第一次停顿的位置和获得的提示。若要测能否少付钱，带上同一期间的排班和账单。三项应分别填在表 C-2 上。
