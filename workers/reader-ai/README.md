# 知识库划词助教

VitePress 的 `docs/.vitepress/theme/reader/ReaderHighlighter.vue` 负责取选区。点击「问 AI」只打开面板。点击快捷问题或发送自定义问题，才加载 Turnstile 并请求 Worker 的 `POST /ask`。会话仅存在于当前面板，明确保存后回答才会追加到本章笔记。

## 部署与验证

在仓库根目录使用项目指定的 Node 版本。Worker 与 GitHub Pages 独立部署，提交网站代码不会自动更新 Worker。

1. 运行 `node --test workers/reader-ai/*.test.mjs`。测试使用模拟的验证结果、配额存储与 AI 响应，不访问外部服务。
2. 运行 `npx wrangler@4.177.0 login` 授权有权管理该 Worker 的账户。已登录时通过 `npx wrangler@4.177.0 whoami` 核对。
3. 站点来源在 `wrangler.jsonc` 的 `SITE_ORIGIN`。对应 Turnstile 组件的域名必须与该来源的主机名一致，动作名为 `reader_ask`。公钥和 Worker 地址在 `docs/.vitepress/theme/reader/readerAi.ts`。
4. 运行 `npx wrangler@4.177.0 deploy -c workers/reader-ai/wrangler.jsonc --dry-run` 检查打包。确认目标后去掉 `--dry-run` 发布。现有 Worker 保留原有 secret。新建或轮换时通过 `npx wrangler@4.177.0 secret put TURNSTILE_SECRET -c workers/reader-ai/wrangler.jsonc` 在交互式提示中输入密钥，缺少密钥时服务拒绝回答。不要把密钥写入 Vite 环境变量、仓库或日志。
5. 在站点来源上选取普通正文，验证首次回答、追问、保存、刷新后本章笔记、原有高亮与批注。未授权来源应收到 403。生产组件拒绝 localhost，预览测试请模拟网络响应，不要为调试放开生产域名。
6. 需要回退时，使用 Cloudflare 的版本记录回滚到与当前 Durable Object 绑定兼容的上一版本，网站前端单独回退。紧急停用可在控制台禁用 Worker 的公开入口。

## 数据和用量

- 只接收 JSON，最多 36 KiB。选文最多 2,000 个 UTF-16 单元，附近正文可关闭，前后各最多 280。单次问题最多 600，最近四轮的每条旧回答最多 1,200。系统提示和模型固定在服务端。
- 检查 Origin、Turnstile 验证结果、域名与动作。有效请求进入 SQLite Durable Object，同一 IP 在同一 UTC 日期内 60 秒最多 3 次，每日最多 10 次。共享出口的读者会共用额度。北京时间 08:00 后的新请求使用新计数。
- Worker 自己只持久化按日变化的网络标识摘要、计数、时间与预算。下一个 UTC 日首次通过验证的请求会覆盖前一日数据。不写入选文或聊天，验证与推理由 Cloudflare 处理。
- 通过 AI Binding 调用 Gemma 4 26B A4B，最多输出 768 Token。按输入 UTF-8 字节量与最大输出保守预留，站点每天最多预留 8,500 Neurons。验证成功并占用配额后，失败与取消不返还。此数是应用内估算，实际用量以 [Workers AI 计量](https://developers.cloudflare.com/workers-ai/platform/pricing/)为准，账户内其他项目会共享免费额度。变更模型时同时复核价格、输出格式及预算。

## 跨书问答

首页和阅读工具条都有「跨书问答」。在正文选字后点「问 AI」也可以切换到跨书模式。点击「查原文」只在本机检索，页面按需向本站获取索引和候选章节，不向模型提交问题。模型不可用、验证失败或额度耗尽时，仍可展开原文和打开出处。点击「问 AI」、选文快捷提示或按回车才请求验证和推理。

- 在项目指定的 Node 24 下，`npm run docs:dev` 和 `npm run docs:build` 都会先运行 `npm run docs:rag`。修改文章后，开发服务器运行期间可以手动重跑此命令并重新打开面板。生成物在 `docs/public/reader-rag/`，随 Pages 部署，由 Git 忽略。搜索按需下载 `manifest.json`，学习中心按需加载 `learning.json`，新旧站点切换时可回退到原有 `study.json`。
- `scripts/build-reader-rag.mjs` 按 `books.ts` 登记的课程处理站内公开 Markdown，跳过目录、跳转、规划页、关闭搜索的页面与 Notebook 镜像。用 VitePress 的解析器提取标题、静态段落、行内代码和 TeX。两个嵌入 HTML 的课程单独提取静态正文。不会执行示例或抓取远程 PDF。代码块、复杂表格、交互图和超长段落不作为回答依据。
- 引用展示的是正文摘录，保留公式，省去排版、链接目标和插图。转载课程显示原有署名和许可。《理解深度学习》只索引小节标题、定位原文，服务端拒绝用这本书的片段做检索增强。
- 浏览器在 Web Worker 里按术语别名、中文字组、标题、选文和跨章链接粗排，读取至多九个词法候选章节、当前章及预设导学关联的教材，按小节去重后返回至多三段。当前采用词法检索。模糊提问可以加上书名、概念或选文再试。
- 跨书请求可以没有选文，必须有 1–3 个唯一的 `sourceIds`，格式为章节内容摘要和片段序号。Worker 在验证通过后只从配置的站点读取对应 JSON，拒绝跳转，校验内容摘要、索引范围和长度。拼入本轮材料后再计算额度。模型只能引用本轮编号，客户端按原文地址生成链接，标出缺失或错误的编号。编号正确不能证明论述得到原文支持，仍需对照原文。
- 更新请求协议时先部署兼容原始划词请求的 Worker，再推送站点。新旧缓存不一致时先刷新页面。找不到相同版本原文时停止生成，不用模型猜出处。

## 学习中心

- 在[课程总览](https://lewislau86.github.io/tinyllm/)打开学习中心，按本书目录查看阅读进度、搜索章节或直接自测。推荐、错题和到期复习也按书筛选。「后训练」总览汇集其下三门课程。知识库首页保留跨书检索和复习，Attention 专题仅在首页和相关章节展示。
- 无需登录，可以直接自测。开启记录后，本机 `lewis-study-v1` 单独保存手动标记已读的章节、题目标识、自评或判分、复习时间和次数。原有笔记和最近阅读位置继续独立存储。关闭并清除学习记录不会删除笔记。导出和合并导入仅操作本机 JSON，同一道题保留最近一次结果。
- 题目来自章节已有折叠答案、Burn 行内自测和 Strata 选择题。缺少题目时，部分章节提供标明「回忆」的原文对照练习。章节顺序来自侧栏，前置关系只取正文明确标出的链接。改写后的题目使用新题号，本机保留的旧题号不再参加复习。已读记录不受影响。
- 客观题按选项判分，开放题按自评安排复习。当天重练、隔天复习或依次间隔 3、7、14、30 天。已读标记不计入掌握度。「请 AI 讲解」仅打开公开题面和参考材料，使用者再次点击发送才调用 AI，草稿、学习记录和笔记不参与讲解请求。

### 章节自测评分

在 [TinyLLM 快速体验](https://lewislau86.github.io/tinyllm/quickstart.html)打开「学习中心」，进入「本章自测」。写下回答后可直接点「AI 评分」，也可以先查看教材答案、自评，再请求评分。修改作答会清除旧分数，重新点击才会再次提交。章节回忆题按原文摘录核对，客观题仍在本地判分。

- 只有点「AI 评分」才会向免费 Worker 的 `POST /grade` 发送章节摘要标识、题号、本题作答和一次性验证令牌。作答上限为 1,600 个 UTF-16 单元。请求与问答共用 Turnstile、调用次数和预算，不携带学习摘要、笔记、聊天历史或其他答案。
- Worker 校验章节文件的内容摘要，从对应题号取出题目与参考答案或回忆题原文。仅提供链接的课程、找不到的题号和客观题均不交给模型。模型按语义给出核心判断（60 分）和依据与完整性（40 分），Worker 校验两项整数和评语后相加。结果缺失、截断或越界时保留本地自评。
- 分数和评语仅供参考，不修改复习计划或掌握度。取消、修改或切题会丢弃未返回的结果，已经发出的请求可能仍消耗额度。作答和反馈不写入学习记录或 Worker 存储。

## 在线课程

### 阅读与练习

- 已收录的章节在上方工具栏提供「本章导学」。可以查看前置、下一章、整本书的路线和进度，选择自测、原文回忆或手动复述。原有章节和阅读导航不依赖 AI。
- 首页、数学底座的[注意力机制](https://lewislau86.github.io/math-for-llms/attention.html)和 TinyLLM 的[自注意力](https://lewislau86.github.io/tinyllm/self-attention.html)提供「Attention 专题」。进入后可先做十题测评，也可点图谱中的任一知识点，按需打开两本教材、练习与实验。知识点按前置关系排序，到期和上次做错的题优先复习。
- [深入理解 NautilusTrader](https://lewislau86.github.io/nautilus-trader/) 有独立的「订单回放专题」，包括十个知识点和十个实验，结课题可用 `python3 docs/public/learning/order_replay.py` 自测。两个专题的掌握度与结课状态分别保存。
- [量化实验室](https://lewislau86.github.io/nautilus-trader/lab.html) 在浏览器用教学模拟器回测，用本地 Skill 的 NautilusTrader 1.231.0 报告逐笔核对。原生执行任务只导出日线、设置与信号，不向本机服务发送代码。没有交易账户接入。内置行情用 `python3 skills/nautilus-lab/scripts/quant_lab.py --write scripts/data/nautilus-quotes.json` 生成。导入 CSV 后，导师只预填教材中的公开问题，不会附带文件名、行情或回测结果。选择内置历史或合成行情时可预览实验摘要，确认发送后才调用免费模型。
- L1、L2 用客观题检查概念，L3 本地核对数值，L4、L5 给出实现任务和迁移问题的自评标准。错题可降级、换题或回到前置知识。每个知识点的实验都能调整参数、核对结果并挑战变式。缩放实验里的熵用自然对数，梯度是 Softmax 对输入分数的对角导数均值。小实验使用合成输入，无法推断实际模型的训练收益或硬件速度。
- 结课项目只用 Python 标准库，复用现有 Pyodide Worker，点击运行才载入，单次上限 90 秒。只运行可信代码。Attention 的六组样例和参考实现均在 `docs/public/learning/attention.py`，本地可执行 `python3 docs/public/learning/attention.py`。样例用于自检，无法证明任意输入都正确。
- 普通阅读不加载题库、图谱或 Python。单次专题练习默认在面板内暂存，启用「本机记录」后，浏览器将保留当前学习结果。每个知识点最多记录最近 200 次题号、等级、时间、对错、提示和自评标志，以及实验和项目通过时间。合并导入时专题按记录去重，项目保留较新的通过时间。已读、提示和自评均不能产生独立答题证据。掌握需独立通过 L1–L3、完成实验挑战且独立证据至少相隔 24 小时。使用提示后 24 小时内同级重答不计独立证据。
- 导师支持讲解、导学、引导、考官、实验五种模式，使用原免费 Worker。预设问题只填入草稿，原文搜索不调用 AI，模式切换后对话相互隔离。教学入口不提供付费登录。学习摘要要另行勾选，随本次提问提交。Notebook 的代码与输出各自默认关闭，可单独选择最后一次运行的文本摘录，每项最多 240 字。预览后仍需主动发送。发出的问题和答案可作为本模式最近四轮上下文，关闭后清除会话。

### 接入课程

1. 继续在站内课程目录写 Markdown，按侧栏指定顺序登记。新课程同时更新 `theme/reader/books.ts` 中的路径与书名。不要手改生成的 JSON。
2. 每道自测写清已知条件，只问一个判断、原因、计算或操作。没有现成自测的章节，可在 `scripts/recall/<课程>.json` 中以章节路径为键，编写 1 至 3 条回忆题。每条包含题干 `question` 与能唯一定位到一个原文段落的短语 `match`。构建时自动提取段落和跳转锚点。匹配缺失或不唯一会报错。未编题的页面保留导学和阅读，不从标题拼题。
   `npm run docs:rag` 在生成原文索引后调用 `scripts/build-learning-data.mjs`。通用导学保留指向同书较早章节的明确前置，其余链接仍可从原文和检索访问。VitePress 只向收录的页面写入入口标记，课程索引按需获取。仅提供链接的教材继续遵守原有约束。
3. 深度专题另行编写 `theme/learning/concepts.ts` 的依赖与真实锚点，以及 `questions.ts`、`mastery.ts` 和 `experiments.ts` 中对应的题目、记录和可核算实验。预设导学优先使用这些教材小节，修改问题后恢复自由检索。服务端仍通过摘要验证章节和片段。自动接入章节不会自动生成已审校的知识点或题目。
4. 使用 `.nvmrc` 指定的 Node 和 Python 3 执行 `npm run docs:build`。构建后会验证索引一致性、所有课程页、专题锚点、题目与实验、旧记录兼容、Worker 权限和配额。新增锚点或 Notebook 后要重新执行。

## 回归

`npm run docs:rag && npm run docs:check-reader` 在本地运行检索样例、题库、学习记录、引用校验和模拟 Worker 测试。全站构建还会逐条核实章节内容摘要和 HTML 锚点。测试不访问外部模型，不证明线上推理或 Turnstile 成功。线上检查时从 TinyLLM 自注意力一章提问「根号 d 是干嘛的」，核对数学底座的缩放原文，随后由真实读者完成人机验证、追问、保存和自测。

可选的浏览器验收使用独立的 Chrome 临时环境。在仓库根目录执行以下命令，另一个终端依次运行浏览器脚本。脚本逐门检查课程入口，实际运行 Python 和 Notebook，核对手机暗色布局与导入、撤销授权。浏览器只允许访问本站资源，断言没有尝试调用验证服务或模型。截图放在 `.cache/learning-browser/`。

```sh
npm install --prefix .cache/learning-browser --no-save playwright-core@1.66.1
npm run docs:preview -- --host 127.0.0.1 --port 4173
NODE_PATH="$PWD/.cache/learning-browser/node_modules" node scripts/check-learning-browser.mjs
NODE_PATH="$PWD/.cache/learning-browser/node_modules" node workers/reader-ai/check-grading-browser.mjs
NODE_PATH="$PWD/.cache/learning-browser/node_modules" node scripts/check-course-overview.mjs
NODE_PATH="$PWD/.cache/learning-browser/node_modules" node scripts/check-nautilus-lab.mjs
```

第二个浏览器脚本只接受本机预览地址，用模拟的验证组件与评分响应检查主动发送、改答、取消、切题、额度耗尽及手机暗色布局。它不会向外发送测试答案。真实评分需在发布站点完成访问验证后核对分项、评语和教材原文。

第三个脚本逐个打开总览，对照目录和题目数量，模拟两本书的学习记录，检查课程隔离、章节搜索、继续学习及 TinyLLM 实验环境的四道题。

第四个脚本从 NautilusTrader 总览进入量化实验室，检查策略、A/B 对照、成交定位、导入导出与提问预览，再完成专题练习、十个实验、Python 结课测试和跨专题记录隔离。

### 量化实验室与本地 Skill

源码在 `skills/nautilus-lab/`。`npm run docs:rag` 用 Python 标准库生成站点 ZIP、历史数据、原生参考结果与兼容的 quant_lab.py 下载地址。在线策略和扫描通过 Pyodide 在独立 Worker 中运行包内的同一份 Python。免费 AI 只在读者发送公开需求时编写代码，放入编辑器和执行分开操作。诊断只预填公开样本的指标摘要。模型输出须审核。

维护行情用 `python3 scripts/nautilus-history.py --check` 对照 Binance 的 ETH、BTC 各 36 个月度包，首次执行需联网。显式重建时去掉 `--check`。在安装 `nautilus_trader==1.231.0` 的 Python 3.12 独立环境用 `python scripts/package-nautilus-lab.py --check-native` 重放 15 组对照，更新参考记录用 `--generate`。默认站点构建只比对已保存的记录，不安装原生库。浏览器与本机原生往返测试用 `NATIVE_PYTHON=/path/to/venv/bin/python NODE_PATH="$PWD/.cache/learning-browser/node_modules" node scripts/check-quant-research.mjs`。仅 localhost 下模拟验证组件和模型回答，公开站点只测试预填和检索。样本外验证报告在参数扫描面板内导入，全段报告在原生核对页导入。

研究入口支持 `lab.html?desk=study`、`portfolio`、`paper`、`course`。研究任务 study.json 包含完整行情、网格和参数。Skill 的 study.py 输出报告，网页导入 report.json 后复算数值，附加文字仅用纯文本展示。自定义策略单独提供匹配源码。组合采用共同日期和小数持仓。模拟账户默认回放，只在读者主动连接时访问 Binance 公共成交数据，按 UTC 汇总，导出 paper.json 可用 paper.py 复核。导入文件仅在本机处理，在线提问只预填通用方法。公开样本的体检和每日复盘由读者核阅摘要后发送。课程本地评分，持久化仅在勾选后保存七关最高分。

`npm run docs:check-reader` 含研究、组合、模拟账本与课程回归测试。在装有 Chrome 和 playwright-core 的环境运行 `BASE=http://127.0.0.1:4173 node scripts/check-quant-studio.mjs`，可指定 `TRIAL_REPORT` 导入带评语的公开 ETH 研究报告。加 `LIVE_PRICES=1` 可选测只读实时行情，需要外网。默认不连接市场、不发送模型请求。

专属邮箱登录与 Whitzard 的独立部署见[专属阅读助教](../reader-private/README.md)。

### 量化研究规划与导师论证评阅

`POST /quant` 使用同一个固定 Gemma 模型、来源限制、`reader_ask` Turnstile 验证、IP 日配额与全站预算。非流式 JSON 请求为 `{token, task}`，直接返回教学结果 JSON。服务端不接收客户端系统提示词、工具定义、任意工具参数、源码、行情行或报告附言；所有对象均核对允许字段，额外字段直接拒绝。模型仅提出下一步实验，执行仍由网页既定实验工具承担。

- `research-plan` 的 task 为 `{kind:'research-plan',version:1,focus,strategy,stats,tested}`。focus 只能是 `auto/fee/slip/risk/stability`；strategy 只能是 `ma/hold/breakout/momentum/reversion/bollinger/roc/combined`。stats 恰好包含 `net,worst,benchmark,gapPP,fills,fee,slip,exposure,fast,slow,days,interval`，均为有限数值，days 在 0–100000；不按收益大小推测或改写极值，组合的 fast/slow/interval 可以是 0。收益、回撤和 gapPP 使用百分数数字，费用和滑点使用 bp。tested 只接受不重复的上述四个实验名。返回 `{version:1,action,hypothesis,reason}`，两段说明各 1–180 字且包含中文。action 必须尚未测试，明确 focus 时必须匹配它；无剩余实验或明确 focus 已测时拒绝请求。
- `argument-review` 的 task 恰好包含 `{kind:'argument-review',version:1,student,report,rubric}`。student 为不超过 600 字的 `hypothesis,risk,plan`；report 只包含 `label,strategy,net,walkMean,benchmark,wins,rounds,fee,slip,exposure`。net、walkMean、benchmark 为百分数数字，wins/rounds 为非负整数且 wins 不超过 rounds。rubric 固定为 `{hypothesis:5,evidence:10,validation:5}`。客户端应先让使用者预览这三段作答和摘要，明确授权后点击发送；修改或撤销授权后使旧结果失效。
- 论证模型生成 13 个扁平字段：三个前缀 `hypothesis/evidence/validation` 各带 `Score,Quote,Field,Reason`，再加 `followup`。服务端检查 5/10/5 整数上限，Quote 分别逐字来自 hypothesis/risk/plan，Field 来自报告字段白名单。依据数值直接从本次输入复制，Reason 最多 120 字，followup 最多 100 字且恰有一个问号。随后重建 `{version:1,criteria:[{id,score,max,quote,evidence:[{field,value}],reason}],followup}`，不返回模型原始文本、元数据或额外字段。
- `quantMessages(task)` 与 `quantOptions(task)` 对无效任务返回 null，分别提供固定服务端消息和非流式结构化输出设置。`quantResult(task,providerResult)` 支持 AI Binding 的 choices 或 response 结果，拒绝截断、格式错误、越界分数、伪造引文及不允许的动作，失败返回 null；路由对应返回 502，并保持前端「未评」状态。验证通过只代表结构和证据引用一致，不能证明模型的教学判断正确。

`node --test workers/reader-ai/*.test.mjs` 含两种任务、额外字段拒绝、公开极值、原句/报告匹配、固定提示词、来源/Turnstile/配额与故障回归，均为离线替身测试。真实模型质量与线上访问验证需要单独实测；本地测试不会部署 Worker。

从 `lab.html?desk=advisor` 进入研究室。可选的 chart 只包含当前日序号 bar、回撤百分数 drawdown、是否持仓 holding、开盘事件 event、收盘信号 signal 和末根标记 last。研究规划拒绝私有快照，毕业评阅单独预览上传范围。部署前用 `BASE=http://127.0.0.1:4173 node scripts/check-quant-advisor.mjs` 检查公开案例、复算导入、撤销存储及本机测试模型路径。生产站测试不模拟验证或模型调用。
