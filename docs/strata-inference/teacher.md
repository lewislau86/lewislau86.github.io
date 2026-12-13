---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "授课材料"
description: "《从 Strata 学推理系统》的 16 周授课安排与教师手册。"
pageClass: strata-book
outline: [2, 2]
---

# 授课材料

<div class="strata-body" v-pre>
<p class="strata-deck">16 周、64 学时（每学时 45 分钟）、分层路线、形成性测验与课程项目。考核的是解释与证据，不是学生拥有什么显卡。</p><h2 id="weeks" tabindex="-1">16 周安排 <a class="header-anchor" href="#weeks" aria-label="Permalink to “16 周安排”">&#8203;</a></h2><p class="strata-hint">每周 2 理论 + 2 实验学时</p><div class="table-wrap"><table><thead><tr><th>周</th><th>章节 / 主题</th><th>实验</th><th>本周交付</th></tr></thead><tbody><tr><td>1</td><td><strong>系统地图与概率</strong><br>01–02</td><td>journey / sampling</td><td>提交一张 token 数据路径图，标注证据等级。</td></tr><tr><td>2</td><td><strong>张量与量化</strong><br>03–04</td><td>matrix / quant</td><td>手算不对称矩阵、量化误差与真实 bits/weight。</td></tr><tr><td>3</td><td><strong>性能下界与加载</strong><br>05–06</td><td>roofline</td><td>构造区间溢出 / 错误维度负例。</td></tr><tr><td>4</td><td><strong>模型层与注意力</strong><br>07–08</td><td>kv</td><td>分别证明 L2、RMS 与 GQA 头数的区别。</td></tr><tr><td>5</td><td><strong>递归与专家路由</strong><br>09–10</td><td>gdn</td><td>提交 GDN 顺序负例及路由流量估计。</td></tr><tr><td>6</td><td><strong>查表与缓存</strong><br>11–12</td><td>cache</td><td>在训练/留出 trace 比较缓存策略。</td></tr><tr><td>7</td><td><strong>异构分工与异步</strong><br>13–14</td><td>hetero</td><td>双缓冲协议，附提前覆盖的失败测试。</td></tr><tr><td>8</td><td><strong>内核与图；期中考核</strong><br>15</td><td>roofline</td><td>画出动态 step buffer，完成中期论证题。</td></tr><tr><td>9</td><td><strong>分块与历史容量</strong><br>16–17</td><td>prefill / kv</td><td>一份有峰值和排除项的双层内存预算。</td></tr><tr><td>10</td><td><strong>投机正确性与控制</strong><br>18–19</td><td>commit / spec</td><td>条件接受率推导与未观测位置的处理。</td></tr><tr><td>11</td><td><strong>快照与多 GPU</strong><br>20–21</td><td>commit</td><td>状态清单与跨 stage checkpoint 时间线。</td></tr><tr><td>12</td><td><strong>可移植性与构建</strong><br>22</td><td>tiny_inference.py</td><td>运行 CPU 微型引擎并记录构建支持矩阵。</td></tr><tr><td>13</td><td><strong>协议与生命周期</strong><br>23–24</td><td>sse</td><td>所有字节切片长度下事件一致，注入取消。</td></tr><tr><td>14</td><td><strong>多用户扩展评审</strong><br>25</td><td>scheduler</td><td>预算抢占与会话隔离的反证评审。</td></tr><tr><td>15</td><td><strong>测试与性能科学</strong><br>26–27</td><td>tests / CSV</td><td>teacher-forced 验证计划和可复验报告。</td></tr><tr><td>16</td><td><strong>课程项目答辩</strong><br>28</td><td>任选一条项目线</td><td>现场重跑、负例演示、源码与假设质询。</td></tr></tbody></table></div><p>配套下载：<a href="/strata-inference/files/benchmark_template.csv" download>基准记录模板（CSV）</a> · <a href="/strata-inference/files/benchmark_protocol.md" target="_blank">基准测试规程</a></p><h2 id="guide-1" tabindex="-1">课程定位与学时 <a class="header-anchor" href="#guide-1" aria-label="Permalink to “课程定位与学时”">&#8203;</a></h2>
<p>本课程名为《从 Strata 学推理系统》。它把一个真实工程项目用作贯穿案例，不要求所有学生成为 CUDA 内核工程师。设 16 周，每周 2 学时理论、2 学时实验，共 <strong>64 学时</strong>；本计划每学时按 45 分钟，共 48 小时课堂活动，另建议每周 2–4 小时自主阅读。学院采用 50/60 分钟学时制时应重新换算。</p>
<p>通识学生沿 10 章路线学习机制、单位、风险与实验阅读；系统工程学生完成 28 章；研究专题学生在已有基础上关注异构、状态与验证。三条路线共享同一内容库，避免三份互相漂移的教材。</p>
<h2 id="guide-2" tabindex="-1">入学前诊断：不拿术语筛掉非计算机专业 <a class="header-anchor" href="#guide-2" aria-label="Permalink to “入学前诊断：不拿术语筛掉非计算机专业”">&#8203;</a></h2>
<p>第一课用四个问题诊断，而不是直接要求神经网络课程背景。① 3×4 的表有多少元素？② 每秒 20 MB，读取 100 MB 至少多久？③ 概率 [0.2,0.3,0.5] 是否归一？④ 两个步骤有先后依赖时，多一个人是否一定缩短时间？每题分别对应线性代数、单位、概率和依赖图。</p>
<p>答案依次为 12、5 秒、是、不一定。答错的学生先完成第 2–5 章手算；授课时把向量解释成有顺序的数表，把条件概率解释成“已知道前面的情况下”，再引入符号。工程推导可以二次阅读，不以初次看到公式的速度评分。</p>
<h2 id="guide-3" tabindex="-1">统一教学法：问题 → 原理 → 源码 → 反例 → 证据 <a class="header-anchor" href="#guide-3" aria-label="Permalink to “统一教学法：问题 → 原理 → 源码 → 反例 → 证据”">&#8203;</a></h2>
<p>每个知识点先提出一个可观测问题，例如“为什么模型文件大于显存仍可能运行”；再推导存储层级与工作集；定位实际代码；故意删掉一个必要条件；最后设计区分对错的测试。反例是课程的核心，不只是最后附赠的挑战题。</p>
<p>每章的三个学习目标可用出口题验证。学生必须把一个结论标为基础原理、代码事实、上游报告或教学推演；不接受没有测量的硬件倍率。源码中的历史说明也可成为作业，不要求学生对作者失误作动机推断。</p>
<h2 id="guide-4" tabindex="-1">90 分钟示范课：第 8 章注意力与容量 <a class="header-anchor" href="#guide-4" aria-label="Permalink to “90 分钟示范课：第 8 章注意力与容量”">&#8203;</a></h2>
<p>前 10 分钟展示“24 个 Q 头为什么只保存 2 组 KV”问题；随后 20 分钟手算两项注意力与共享头。再用 15 分钟推导 12×32768×2×256×2×2；明确最终单位是 768 MiB。用 20 分钟阅读固定几何和 QSA 页表公式，对照旧注释的单位问题；再用 15 分钟操作 KV 实验并增加会话数；最后 10 分钟出口题：“选择只读两千位置，为何还需要保存更长历史？”</p>
<p>实验课 90 分钟可分为：10 分钟先预测；25 分钟实现小页表与 gather；20 分钟注入错误置换；25 分钟记录并解释；10 分钟同伴复核。没有 GPU 的学生照样完成全部核心目标。</p>
<h2 id="guide-5" tabindex="-1">评价方案 <a class="header-anchor" href="#guide-5" aria-label="Permalink to “评价方案”">&#8203;</a></h2>
<div class="table-wrap"><table>
<thead>
<tr>
<th>项目</th>
<th style="text-align:right">权重</th>
<th>评分依据</th>
</tr>
</thead>
<tbody>
<tr>
<td>章节理解与参与</td>
<td style="text-align:right">10%</td>
<td>84 道自测用于形成性反馈，不作为保密考试</td>
</tr>
<tr>
<td>推导与源码作业</td>
<td style="text-align:right">15%</td>
<td>单位、前提、代码窗口和边界清楚</td>
</tr>
<tr>
<td>实验档案</td>
<td style="text-align:right">35%</td>
<td>至少 8 项浏览器实验 + 微型引擎，含负例与原始结果</td>
</tr>
<tr>
<td>期中论证</td>
<td style="text-align:right">15%</td>
<td>以下论证题，重视逻辑与测试设计</td>
</tr>
<tr>
<td>综合项目</td>
<td style="text-align:right">25%</td>
<td>按第 28 章 100 分量表折算</td>
</tr>
</tbody>
</table></div>
<p>只有网页自测答对不等于掌握。浏览器答案随页面公开，学习记录可本地编辑，因此不能作为有防作弊要求的成绩系统。正式考核由教师另行发布变体题和组织口试；本版没有学生账户、班级后台或服务器成绩簿。</p>
<h2 id="guide-6" tabindex="-1">期中试卷与参考评分点（60 分钟，100 分） <a class="header-anchor" href="#guide-6" aria-label="Permalink to “期中试卷与参考评分点（60 分钟，100 分）”">&#8203;</a></h2>
<p><strong>题一，20 分。</strong> 12 个 KV 层、2 个 KV 头、256 维，K/V 均 FP16，32768 个位置，计算载荷。答：805306368 字节、768 MiB；列出 GDN、indexer、量化元数据、scratch 等尚未包含的项目。公式 8 分、单位 6 分、排除项 6 分。</p>
<p><strong>题二，15 分。</strong> 20% 工作快 2 倍，总加速？答：1/0.9≈1.111；解释无限加速上限 1.25，且 f 必须来自目标负载关键路径。</p>
<p><strong>题三，20 分。</strong> GDN 一维状态 S=2、α=0.5、k=q=1、v=3、β=0.25，先衰减再更新。答：新状态和输出 1.5；错误顺序得 1.125；指出 sigmoid β 与状态布局是额外接口条件。</p>
<p><strong>题四，20 分。</strong> p=[0.8,0.6,0.5]，总成本 18 ms，基线 8 ms。答：E=2.52，140 对 125 token/s，教学净收益 12%；若第一份拒绝，后续条件接受率未观测，不记失败。</p>
<p><strong>题五，25 分。</strong> 相同 image_pad 和 token 前缀的两个请求能否无条件共享状态？答：不能，还要图片、配置、授权身份；分叉后可变状态独立。给出 A/B 交错、取消与恢复反例各获相应评分。能指出“几何相同不等于权重相同”加分但总分封顶。</p>
<h2 id="guide-7" tabindex="-1">实验档案的统一模板 <a class="header-anchor" href="#guide-7" aria-label="Permalink to “实验档案的统一模板”">&#8203;</a></h2>
<p>每项实验提交：问题与预测；使用的是模拟还是真机；来源 SHA 和读取窗口；变量与固定条件；结果表；最小负例；结论和仍未验证的事情。数学输出应给单位与有效位数。截图仅作佐证，不能取代数据或代码。</p>
<p>基础实验不要求下载大模型。真实 GPU 复现只在学院确认设备、许可、容量和操作权限后进行；不鼓励为了课程盲目租赁大机器。保留 mock 与 reference 路径让助教能快速定位协议 / 数学问题。</p>
<h2 id="guide-8" tabindex="-1">教师备课检查与教材维护 <a class="header-anchor" href="#guide-8" aria-label="Permalink to “教师备课检查与教材维护”">&#8203;</a></h2>
<p>开课前固定本学期 SHA；从源码地图抽查至少几何、GDN、QSA、controller、server 五处；运行本交付测试；试用窄屏与键盘导航；检查本地进度导出恢复；告知学生所有模拟器的假设。</p>
<p>引擎更新后，先列变化：模型几何、分派、状态、量化格式、服务队列与默认配置。只更新受影响章节，并保存旧版本。数字一律随条件存档，不把新卡的带宽覆盖旧实验。建议外部教师分别审阅系统与数值两条线；公开发行时收集勘误，不宣称已经完成同行审定。</p>
</div>
