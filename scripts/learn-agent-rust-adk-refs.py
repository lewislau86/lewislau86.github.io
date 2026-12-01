"""Generate the “在 ADK-Rust 源码里” section of Learn Agent by Rust chapters (ADK-Rust 3.0).

每个已迁移到 ADK-Rust 3.0 的章节有一小节，把本章用到的框架行为对应到固定提交的源码行，
让读者看到 Runner、受控工具路径等“框架替你做的事”具体写在哪里。
正文里 `<!-- adk-refs:start -->` 与 `<!-- adk-refs:end -->` 之间的内容由本脚本整段重写，不要手改；
标记不存在时插在“## 本章结论”之前。只处理 lessons.json 里 stack 为 adk3 的章节。

用法：
    python3 scripts/fetch-adk-rust.py .cache/adk-rust          # 先取固定提交的源码（只需一次）
    python3 scripts/learn-agent-rust-adk-refs.py --check       # 只检查每个名字找不找得到、正文是否过期
    python3 scripts/learn-agent-rust-adk-refs.py               # 生成
源码目录用环境变量 ADK_RUST_SRC 或 --src 指定，默认 .cache/adk-rust。

SPEC 每章：导语，以及若干行 (本章内容, 文件, 定位, 对照要点)。定位写法：
    "fn 名字" / "struct 名字" / "enum 名字" / "trait 名字" / "const 名字"   顶层或任意缩进的第一个定义
    "类型::方法"                                                           impl 类型 之后的第一个 fn 方法
    ("grep", 正则)                                                         第一处匹配的行
找不到的名字不会中断：其余照常生成，结束时列出问题并以状态码 1 退出；有问题的章节保留原来的一节。
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import learn_agent_rust_adk as adk  # noqa: E402

DOCS = adk.ROOT / "docs/learn-agent-rust"
LESSONS = adk.ROOT / "scripts/learn-agent-rust-lessons.json"
START, END = "<!-- adk-refs:start -->", "<!-- adk-refs:end -->"
BLOB = f"{adk.BASELINE['repository']}/blob/{adk.BASELINE['rev']}/"

SPEC = {
    "tools-and-graph": ("本章用到的工具注册、调用 ID 配对和循环上限，在 ADK-Rust 里分布在这几处：", [
        ("把普通异步函数注册成工具", "adk-tool/src/function_tool.rs", "FunctionTool::new",
         "名字、描述和处理函数组成一个 `Tool`；参数 schema 由 `with_parameters_schema` 另行声明"),
        ("工具的副作用声明", "adk-core/src/tool.rs", "enum ToolEffect",
         "只有 `ReadOnly` / `Idempotent` 会被重试；未声明的工具按 `NonIdempotent` 只执行一次"),
        ("同一轮多个调用怎样执行", "adk-core/src/tool.rs", "enum ToolExecutionStrategy",
         "默认 `Sequential` 按模型给出的顺序逐个执行；`Auto` 只重叠相邻的只读且可并发的调用"),
        ("模型往返的次数上限", "adk-agent/src/llm_agent.rs", "LlmAgentBuilder::max_iterations",
         "对应本章循环的停止条件；默认 100"),
        ("每次工具调用都经过的一条受控路径", "adk-core/src/governance.rs", "fn authorize_tool_call",
         "策略、审批、预算都在这里依次检查，第 3、4 章展开"),
        ("从用户输入开始一次运行", "adk-runner/src/runner.rs", "Runner::run",
         "运行入口（再交给 `run_with_config`）：加载会话、运行 Agent、逐条保存事件；本章的轨迹就是它产出的事件流"),
        ("工具失败时交给模型多少细节", "adk-core/src/tool_response.rs", "fn tool_error_response",
         "参数错误和拒绝类错误带消息；其余默认只给类别和错误码，`expose_message` 为真时才带原文"),
        ("把 Agent 变成图节点", "adk-graph/src/node.rs", "AgentNode::new",
         "默认从 `messages` / `input` 取输入；本章用 `with_output_mapper` 把回答写进图状态"),
    ]),
    "architecture-and-setup": ("本章接线用到的几个部件，在 ADK-Rust 里的位置：", [
        ("脚本模型", "adk-model/src/scripted.rs", ("grep", r"^    async fn generate_content\("),
         "每次调用模型时先记下收到的请求，再取出下一条预先写好的回复；脚本用完就报错"),
        ("工具", "adk-tool/src/function_tool.rs", "FunctionTool::new",
         "名字、说明和处理函数组成一个工具"),
        ("Agent", "adk-agent/src/llm_agent.rs", "LlmAgentBuilder::build",
         "把模型、指令和工具组装成 `LlmAgent`"),
        ("应用策略", "adk-core/src/policy.rs", "struct DeclarativePolicy",
         "规则按顺序匹配，第一条命中的规则决定允许、拒绝还是等待审批；都不命中就拒绝（见结构体上方的说明）"),
        ("内存会话", "adk-session/src/inmemory.rs", "struct InMemorySessionService",
         "会话事件只放在进程内存里"),
        ("运行入口", "adk-runner/src/runner.rs", "Runner::run_with_config",
         "加载会话、运行 Agent、逐条保存事件"),
    ]),
    "hooks": ("本章观察到的回调顺序与失败后果，在 ADK-Rust 里分布在这几处：", [
        ("工具前回调的签名", "adk-core/src/callbacks.rs", ("grep", r"pub type BeforeToolCallback"),
         "返回 `None` 继续，返回内容表示拦下并用它代替结果，返回错误表示回调自己失败"),
        ("Agent 结束回调的签名", "adk-core/src/callbacks.rs", ("grep", r"pub type AfterAgentCallback"),
         "返回内容会追加一条最终回答；返回错误会让运行以错误结束"),
        ("注册工具前回调", "adk-agent/src/llm_agent.rs", "LlmAgentBuilder::before_tool_callback",
         "可以注册多个，按注册顺序运行；有一个给出内容，后面的同类回调就不再运行"),
        ("回调 panic 的处理", "adk-core/src/callbacks.rs", "fn guard_callback",
         "把 panic 变成 `callback.panicked` 错误；只有工具前回调经过它，其他回调里的 panic 框架不接"),
        ("执行后流水线失败时交给模型的结果", "adk-core/src/tool_response.rs", ("grep", r"ran, but its after-tool pipeline failed"),
         "结果被扣下（withheld），并告诉模型不要再调用这个工具"),
        ("工具调用的受控路径", "adk-core/src/governance.rs", "fn authorize_tool_call",
         "策略、护栏、审批在这里依次检查；它在工具前回调之后运行"),
    ]),
    "permissions": ("本章的策略、挂起与审批，在 ADK-Rust 里分布在这几处：", [
        ("应用的策略接口", "adk-core/src/policy.rs", "trait ToolPolicy",
         "只需实现 `evaluate`：给一个请求，回答允许、拒绝或需要批准；受控路径调用的 `evaluate_call` 默认转给它"),
        ("三种决定", "adk-core/src/policy.rs", "enum PolicyDecision",
         "`Allow` / `Deny` / `RequireApproval`，后两种带理由"),
        ("每次工具调用都经过的受控路径", "adk-core/src/governance.rs", "fn authorize_tool_call",
         "熔断器在它之前；它内部依次检查总开关、同意、恢复绑定、出口、策略、护栏、确认（审批），没通过就不执行"),
        ("请求的指纹", "adk-core/src/context.rs", "ToolConfirmationRequest::fingerprint",
         "由执行的 Agent、工具来源与声明、工具名和规范化参数合成；参数变了，指纹就变"),
        ("审批记录的接口", "adk-core/src/governance.rs", "trait ApprovalStore",
         "记下等待的请求、按指纹记录决定、取走决定（取走即用掉）"),
        ("找出等待中的调用", "adk-core/src/governance.rs", "fn held_tool_calls",
         "每次运行开始时，从会话事件里找出挂起的调用，有决定的就恢复"),
        ("需要批准时先查审批记录", "adk-core/src/governance.rs", "fn resolve_confirmation",
         "调用第一次需要批准时就先取审批记录里的决定，所以预先写入的决定会直接生效"),
    ]),
    "agent-loop": ("本章观察到的循环，在 ADK-Rust 里分布在这几处（按一次运行的先后）：", [
        ("运行入口", "adk-runner/src/runner.rs", "Runner::run_with_config",
         "加载会话、交给 Agent 运行，并把 Agent 产生的每个事件逐条写进会话"),
        ("从会话取出历史", "adk-agent/src/llm_agent.rs", "fn prepare_conversation",
         "运行开始时把会话事件整理成本次运行在内存里维护的对话历史"),
        ("循环本身", "adk-agent/src/llm_agent.rs", ("grep", r"'model_calls: loop \{"),
         "每一轮：检查上限与预算 → 组装请求 → 调用模型 → 执行工具 → 结果写回历史"),
        ("循环上限", "adk-agent/src/llm_agent.rs", ("grep", r"if iteration > max_iterations"),
         "每次调用模型前先加一，超过 `max_iterations` 就以错误结束（`agent.legacy`）"),
        ("组装一次请求", "adk-agent/src/llm_agent.rs", ("grep", r"let mut request = LlmRequest \{"),
         "把对话历史和工具声明放进 `LlmRequest`；本章记录的 `request` 行就是它"),
        ("模型的回复写进历史", "adk-agent/src/llm_agent.rs", ("grep", r"conversation_history\.push\(Self::augment_content_for_history"),
         "带调用的回复先写进历史，下一次请求里的 `model` 角色就是它"),
        ("执行这一批调用", "adk-agent/src/llm_agent.rs", ("grep", r"let dispatch = executor\.dispatch\(strategy, fc_parts\)"),
         "按策略执行同一条回复里的全部调用"),
        ("工具结果写回历史", "adk-agent/src/llm_agent.rs", ("grep", r"conversation_history\.push\(result\.content\)"),
         "结果带原调用 ID 写回历史，下一次请求里的 `function` 角色就是它"),
        ("模型的边界", "adk-core/src/model.rs", ("grep", r"async fn generate_content\(&self, req: LlmRequest"),
         "必需的只有 `name` 和这个 `generate_content`；本章的 RuleLlm 就实现它"),
        ("模型调用预算", "adk-core/src/budget.rs", "BudgetTracker::begin_model_call",
         "在请求模型之前计数；用完就返回 `budget.model_calls`"),
        ("整批申请工具额度", "adk-core/src/budget.rs", "BudgetTracker::begin_tool_calls",
         "一条回复里的全部调用一起申请：要么全部计入，要么一个都不计入，不够时每个调用得到 `not_run`"),
    ]),
    "side-effect-reliability": ("本章用到的动作账本与恢复，在 ADK-Rust 里分布在这几处：", [
        ("工具的副作用声明", "adk-core/src/tool.rs", "enum ToolEffect",
         "没有声明的工具按 `NonIdempotent` 对待：只执行一次，不自动重试"),
        ("每次调用的幂等键", "adk-agent/src/llm_agent.rs", "fn idempotency_key",
         "普通调用为应用 / 用户 / 会话 / 本次运行 / 调用 ID，换一轮运行就是新键（`call-key-retry` 出现第二张工单的原因）；等待批准后恢复的调用沿用第一次的键"),
        ("动作账本的接口", "adk-core/src/action_ledger.rs", "trait ActionLedger",
         "调用前记开始、调用后记结果；恢复时按键查询"),
        ("SQLite 上的账本", "adk-session/src/sqlite_action_ledger.rs", "struct SqliteActionLedger",
         "本章把它和会话放在同一个 SQLite 文件；`InMemoryActionLedger` 进程退出即丢"),
        ("恢复没有结果的调用", "adk-runner/src/runner.rs", "Runner::recover_unanswered_calls",
         "按账本回答 `already_succeeded` / `already_failed` / `outcome_unknown`，不执行任何工具"),
        ("结果未知时交给模型的答案", "adk-core/src/action_ledger.rs", "fn outcome_unknown_response",
         "提醒“可能已经生效，再调用前先核对”；判断用 `is_outcome_unknown`"),
    ]),
    "plan-execute-replan": ("本章的规划—执行循环与计划模式，在 ADK-Rust 里分布在这几处：", [
        ("轮流运行的循环", "adk-agent/src/workflow/loop_agent.rs", ("grep", r"for iteration in first_iteration\.\.max_iterations"),
         "每轮按顺序运行子 Agent；上报就提前结束，轮数用完就安静地结束，不报错"),
        ("收工的工具", "adk-tool/src/builtin/exit_loop.rs", "struct ExitLoopTool",
         "把事件标成 escalate，`LoopAgent` 在这个子 Agent 之后结束"),
        ("提交计划", "adk-harness/src/tools/plan.rs", "struct ExitPlanModeTool",
         "只在计划模式下有效；批准后写入新模式、把计划与指纹镜像进 `harness:plan`，并结束这一轮"),
        ("计划步骤的检查", "adk-harness/src/tools/plan.rs", ("grep", r"depends on an unknown step"),
         "步骤 id 要唯一、依赖要存在；不合格就拒绝，模式不变"),
        ("从下一轮起生效", "adk-harness/src/tools/plan.rs", ("grep", r"The approved mode applies from the next invocation"),
         "批准计划的这一轮仍在计划模式，所以就此结束"),
        ("计划模式的规则", "adk-harness/src/policy.rs", ("grep", r"\], // PlanExit"),
         "这一行与下一行：提交计划只在计划模式下放行且每次问人；改文件在计划模式下拒绝、询问模式问人、自动模式放行"),
    ]),
    "agent-teams": ("本章的委派边策略、写回限制、团队预算、生命周期钩子与黑板团队，在 ADK-Rust 里分布在这几处：", [
        ("委派边的策略", "adk-agent/src/team.rs", "struct RelationshipPolicy",
         "上下文、历史、可读的状态键、可写回的状态键、合并策略、失败处理、超时、审批都写在一条边上"),
        ("策略落到 AgentTool", "adk-agent/src/team.rs", ("grep", r"let snapshot = match \(context, history\)"),
         "隔离且不带历史时给空会话，否则复制 lead 的会话；`history` 截取条数；隔离时不给状态；转发事件 `forward_events(true)`"),
        ("写回检查", "adk-tool/src/agent_tool.rs", ("grep", r"attempted unauthorized state write to"),
         "委派结束时合并：有不许写的键就整个委派失败；`RejectConflicts` 比较 lead 当前的值和委派开始时的值"),
        ("转发事件", "adk-tool/src/agent_tool.rs", ("grep", r"if self.runtime.forward_events \{"),
         "转发前去掉了交接和审批标记，状态改动原样保留，所以会被写进 lead 的会话"),
        ("团队预算", "adk-agent/src/team.rs", "struct TeamBudget",
         "模型调用、工具调用、令牌、费用、委派与交接次数、墙钟，由所有成员共用一个计数器"),
        ("生命周期钩子", "adk-agent/src/team/lifecycle.rs", "trait TeamLifecycleHook",
         "团队、成员、关系三种边界前后各调用一次；`before` 返回 `Terminate` 就拦下这次操作"),
        ("黑板团队", "adk-agent/src/team/blackboard.rs", "struct BlackboardSpec",
         "成员按顺序轮流发言，每个发言者看到共享记录里最近的若干条；结束标记、预算与回合数决定何时停"),
    ]),
    "team-protocols": ("本章用到的委派审批、重试与备用、超时、熔断，以及工具拿到的调用者身份，在 ADK-Rust 里分布在这几处：", [
        ("委派边的审批", "adk-agent/src/team.rs", ("grep", r"fn requires_tool_confirmation\(&self, tool_name: &str\) -> bool \{"),
         "`approval: required` 的委派边把目标成员的工具名加进“需要确认”的名单，走和普通工具一样的确认流程"),
        ("恢复时核对是谁", "adk-core/src/governance.rs", ("grep", r"is resuming it"),
         "等待审批的调用记在挂起那一轮的执行身份下；恢复时执行身份、工具来源或声明对不上，就拒绝执行，要重新调用、重新审批"),
        ("下一轮从谁开始", "adk-runner/src/runner.rs", "Runner::find_agent_to_run",
         "下一轮交给上一轮最后发言、且一路都允许转交的 Agent；团队的成员会被直接选中，跳过团队的根"),
        ("重试、备用与熔断", "adk-agent/src/team.rs", ("grep", r"let \(max_attempts, backoff_ms\) = match self.relationship.policy.failure"),
         "失败的尝试按策略重试，再交给备用成员；连续失败到阈值就熔断，熔断期间直接按失败处理"),
        ("委派的超时", "adk-tool/src/agent_tool.rs", ("grep", r"A delegation that runs out of time is a failed call"),
         "调用方（LlmAgent）先按 `timeoutMs` 截断整次委派并答成结果未知，所以重试与备用不会接手超时"),
        ("调用者身份", "adk-core/src/context.rs", ("grep", r"fn agent_name\(&self\) -> &str;"),
         "工具从上下文拿到“谁在调用”，本章的协议用它判断回复人对不对，模型改不了"),
    ]),
    "model-evaluation": ("本章的模型客户端、重试与超时、运行预算和评估工具，在 ADK-Rust 里分布在这几处：", [
        ("DeepSeek 客户端", "adk-model/src/deepseek/client.rs", "struct DeepSeekClient",
         "拼 Chat Completions 请求、发送、重试、解析；不跟随重定向"),
        ("非流式回答整个读进内存", "adk-model/src/deepseek/client.rs", ("grep", r"let response_text = response\.text\(\)\.await"),
         "没有正文大小上限；读正文时的空闲超时不在重试范围里"),
        ("回答里的模型名被丢掉", "adk-model/src/deepseek/convert.rs", ("grep", r"pub _model: String"),
         "解析了但不用，`LlmResponse` 里看不到，应用也查不了"),
        ("默认重试", "adk-model/src/retry.rs", ("grep", r"^impl Default for RetryConfig"),
         "启用，最多 3 次，退避从 250 毫秒起翻倍、最多 5 秒"),
        ("两个超时", "adk-model/src/http_timeouts.rs", "struct HttpTimeouts",
         "连接超时和空闲超时（每段数据之间）；没有整个请求的总期限"),
        ("截断不算错误", "adk-agent/src/llm_agent.rs", ("grep", r"truncation is reported through `finish_reason`"),
         "`finish_reason=length` 记成 `MaxTokens`，这一轮照常结束"),
        ("费用未知时停下", "adk-core/src/budget.rs", "fn flag_unpriced",
         "有成本上限且没有放行未定价模型时，没报用量或算不出费用的调用让运行停下"),
        ("评估一个用例", "adk-eval/src/evaluator.rs", "fn extract_from_events",
         "从事件里取出模型请求过的工具调用和所有文字，再和期望比较"),
        ("默认的相似度", "adk-eval/src/criteria.rs", "enum SimilarityAlgorithm",
         "默认 Jaccard；分词按空白（中日韩文字按单字）"),
        ("A/B 比较", "adk-eval/src/ab_comparator.rs", "fn compare",
         "两边各跑一遍；任一边出错的用例整对跳过，`total_cases` 仍按全部用例计"),
        ("没报的用量记 0", "adk-eval/src/cost_tracker.rs", "fn extract_metrics",
         "只累加有用量的事件，负数当 0；`cost_usd` 不在这里算"),
    ]),
    "agent-rsi": ("本章用到的判分、基线、优化器与 A/B 工具，在 ADK-Rust 里分布在这几处：", [
        ("自定义 Agent", "adk-agent/src/custom_agent.rs", "struct CustomAgent",
         "用一个处理函数产生事件；本章每种候选策略是一个"),
        ("逐题判分", "adk-eval/src/evaluator.rs", "fn evaluate_test_file",
         "每个用例新建会话跑一遍 Agent，按判分标准逐题打分"),
        ("逐题基线", "adk-eval/src/baseline.rs", "fn check_regressions",
         "当前分数比基线低超过容差、或缺了基线里的用例，都算回归；没有基线文件时报错"),
        ("指令优化器", "adk-eval/src/optimizer.rs", "fn optimize_candidates",
         "在一个评估集上让优化模型改写指令，分数更高就保留，到目标分数就停"),
        ("A/B 检验", "adk-eval/src/ab_comparator.rs", "fn wilcoxon_signed_rank",
         "Wilcoxon 符号秩检验的正态近似；去掉平局后样本太少时 p 下不去"),
    ]),
    "postgres-checkpoints": ("本章用到的 PostgreSQL 存储与恢复，在 ADK-Rust 里分布在这几处：", [
        ("会话事件", "adk-session/src/postgres.rs", "struct PostgresSessionService",
         "会话与事件的表；`migrate()` 先取会话级咨询锁，几个进程同时建表也安全"),
        ("动作账本", "adk-session/src/postgres_action_ledger.rs", "struct PostgresActionLedger",
         "非幂等工具调用的开始与结果，按调用的幂等键记录"),
        ("补上没有结果的调用", "adk-runner/src/runner.rs", "fn recovered_call_response",
         "有完成记录回答 already_succeeded（只带摘要），失败回答 already_failed，其余一律 outcome_unknown"),
        ("检查点的保存", "adk-graph/src/checkpointers/postgres.rs", "struct PostgresCheckpointer",
         "一条带条件的 INSERT：同一线程已有相同或更高版本就不插入，唯一约束兜底"),
        ("队列认领", "adk-session/src/run_store.rs", ("grep", r'lock = " FOR UPDATE OF r SKIP LOCKED"'),
         "锁住被认领的那一行，别的事务跳过它，不排队等锁"),
        ("一致性测试", "adk-core/src/conformance/mod.rs", ("grep", r"macro_rules! run_store_conformance_tests"),
         "每次打开都是新连接池，检查记录跨重启留下、两个句柄不会重复认领"),
    ]),
    "production-readiness": ("本章用到的急停、审计与迁移，在 ADK-Rust 里分布在这几处：", [
        ("急停开关", "adk-core/src/governance.rs", "struct GovernanceControl",
         "进程内或镜像共享状态；`check` 在每次模型与工具调用前执行"),
        ("镜像的读取与过期", "adk-core/src/governance.rs", "struct GovernanceMirrorConfig",
         "默认每 2 秒读一次、30 秒读不到就失败即关闭；`fail_open` 改成照常运行"),
        ("跨进程冻结", "adk-core/src/governance.rs", "fn freeze_replicated",
         "比较并交换写入共享状态，再在本地生效"),
        ("审计失败时怎么办", "adk-core/src/audit_log.rs", "enum AuditFailureMode",
         "`Block`（默认）：记录写不进去的动作不发生；`Warn`：记警告后继续"),
        ("受控路径上的决定记录", "adk-core/src/governance.rs", ("grep", r"audited\.decision\(&args, AuditDecision::Allowed, policy_ref\.as_deref\(\), None\)\.await\?"),
         "允许执行之前先写一条记录，写不进去（Block）就返回错误"),
        ("签名审计日志", "adk-auth/src/signed_audit/log.rs", "struct AuditLog",
         "哈希链接的记录、Merkle 树、Ed25519 签名检查点"),
        ("离线验证", "adk-auth/src/signed_audit/verify.rs", "fn verify",
         "核对顺序、叶子哈希、哈希链和签名检查点；最后一个检查点之后的记录不受签名保护"),
        ("版本更新的数据库", "adk-session/src/migration.rs", ("grep", r"schema version mismatch: database is at"),
         "注册表里的版本比这一版知道的新，`migrate()` 拒绝"),
    ]),
    "integrated-agent": ("本章组装的部件，在 ADK-Rust 里分布在这几处：", [
        ("运行队列", "adk-session/src/run_store.rs", ("grep", r"^    SqliteRunStore, sqlx::SqlitePool, sqlx::Sqlite,"),
         "幂等入队、认领时纪元加一、心跳与终态都要带纪元"),
        ("子 Agent 当工具", "adk-tool/src/agent_tool.rs", ("grep", r"^pub struct AgentTool \{"),
         "子 Agent 在新会话里运行，只回传最终回答；运行配置（含预算计数器）一起带进去"),
        ("MCP 工具集", "adk-tool/src/mcp/toolset.rs", "struct McpToolset",
         "把 MCP 服务器的工具变成 Agent 的工具；把 readOnlyHint 等注解映射成工具效果，重试由 Agent 的重试预算决定"),
        ("写后失败扣下结果", "adk-core/src/tool_response.rs", ("grep", r"ran, but its after-tool pipeline failed"),
         "工具已经执行，结果被扣下，并提醒模型不要为这个请求再调用它"),
        ("恢复只找没有结果的调用", "adk-runner/src/runner.rs", ("grep", r"^    fn observe\(&mut self, event: &Event\)"),
         "任何一条配对的回答（包括等待批准的占位）都算已回答"),
    ]),
    "sandboxed-execution": ("本章用到的沙盒后端与执行工具，在 ADK-Rust 里分布在这几处：", [
        ("执行代码的工具", "adk-sandbox/src/tool.rs", "struct SandboxTool",
         "工具名 `sandbox_exec`，需要 `code:execute` scope；没有声明效果，按 NonIdempotent 对待"),
        ("失败也是普通结果", "adk-sandbox/src/tool.rs", "fn sandbox_error_to_json",
         "超时、内存超限、强制失败都变成 `{\"status\": ...}` 的 JSON 返回，不是工具错误"),
        ("急停与运行预算", "adk-sandbox/src/tool.rs", ("grep", r"budget_left = tracker\.remaining\(\)\.max_wall_time"),
         "执行前先查急停与预算，超时裁到剩余墙钟时间；执行中冻结会直接结束这次调用"),
        ("清空环境、独立进程组", "adk-sandbox/src/process.rs", ("grep", r"cmd\.env_clear\(\);"),
         "子进程只拿到请求里给的环境；每次执行一个进程组，超时与结束时整组杀掉"),
        ("bubblewrap 的参数", "adk-sandbox/src/sandbox/linux.rs", ("grep", r'args\.push\("--unshare-net"'),
         "网络不是 Open 时进新的网络命名空间；只挂载策略列出的路径，没有 `--dev`"),
        ("被 tmpfs 盖住的目录", "adk-sandbox/src/sandbox/linux.rs", "const SOCKET_DIRECTORIES",
         "允许了更上层的路径（如 `/`）且网络受限时，`/run`、`/tmp`、`/var/tmp`、`/dev/shm` 换成空的只读 tmpfs"),
        ("Seatbelt 的规则", "adk-sandbox/src/sandbox/macos.rs", "MacOsEnforcer::generate_profile",
         "从 `(deny default)` 开始，放行系统运行时、策略路径和 `/dev/null`"),
        ("WebAssembly 的超时与内存", "adk-sandbox/src/wasm.rs", ("grep", r"store\.set_epoch_deadline\(1\)"),
         "每次执行一个新引擎，到时间就让 epoch 前进、触发中断；内存上限由 `StoreLimits` 管"),
    ]),
    "browser-automation": ("本章用到的浏览器工具与网址策略，在 ADK-Rust 里分布在这几处：", [
        ("工具集与档位", "adk-browser/src/toolset.rs", "struct BrowserToolset",
         "按档位和开关决定交给模型哪些浏览器工具；网址策略挂在工具集上，传给每个导航类工具"),
        ("导航前的检查", "adk-browser/src/tools/navigate.rs", "UrlPolicy::check",
         "协议白名单；主机名先解析，私有地址或解析不到都拒绝"),
        ("导航后的落点", "adk-browser/src/tools/navigate.rs", "UrlPolicy::check_landing",
         "浏览器停下后再查当前网址，是私有地址就换成 about:blank 并报错"),
        ("网址来源", "adk-core/src/egress/provenance.rs", "ContextUrls::from_tool_context",
         "从会话历史与本轮用户输入里收集出现过的网址；工具结果是否算来源由 `UrlSources` 决定"),
        ("页面正文进入结果", "adk-browser/src/session.rs", "BrowserSession::page_context",
         "导航与交互工具都附上当前页的网址、标题和最多 2000 字的正文"),
        ("会话失效时重建", "adk-browser/src/session.rs", "BrowserSession::ensure_started",
         "会话不可用就新建一个；设了 `require_explicit_start` 才改成报错"),
        ("错误交给模型多少", "adk-core/src/tool_response.rs", "fn tool_error_response",
         "内部类错误默认只给类别与错误码；拒绝类错误与 `expose_tool_error_messages` 才带原文"),
    ]),
    "computer-use": ("本章用到的受控桌面流程，在 ADK-Rust 里分布在这几处（adk-computer-use 为 Beta）：", [
        ("参考图", "adk-computer-use/src/graph.rs", "fn build_reference_graph_with_checkpointer",
         "观察、预览、分路、批准、租约、执行、核对的固定流程；只有执行节点改变桌面"),
        ("批准绑定摘要", "adk-computer-use/src/graph.rs", "fn validate_execution_approval",
         "执行前再核对：分路没变、批准带回的动作与策略摘要和预览一致、授权 ID 没变"),
        ("预览只能追加", "adk-computer-use/src/graph.rs", "fn validate_preview_history",
         "恢复时多出一份预览就拒绝继续"),
        ("有效期", "adk-computer-use/src/runtime/binding.rs", "fn validate_envelope_freshness",
         "信封过期就拒绝；预览和执行时各查一次"),
        ("租约与回执", "adk-computer-use/src/runtime/binding.rs", "fn validate_lease",
         "租约必须属于同一会话与主体、处于活动状态、还有动作额度、没有过期"),
        ("权限范围", "adk-computer-use/src/auth.rs", "ScopeAuthorizer::authorize",
         "按执行模式要求 `computer:plan` / `computer:execute:background` / `computer:execute:foreground`"),
        ("运行时接口", "adk-computer-use/src/runtime/mod.rs", "trait ComputerUseRuntime",
         "观察、预览、预约、租约、执行、核对；`verify` 区分已核对、已提交未核对、失败"),
    ]),
    "agent-protocols": ("本章用到的 A2A 与 ACP，在 ADK-Rust 里分布在这几处（adk-acp 为 Beta）：", [
        ("远端 Agent", "adk-server/src/a2a/remote_agent.rs", "struct RemoteA2aAgent",
         "读名片、核对端点、只发本轮用户内容的第一段文字；错误写成只有错误信息的事件"),
        ("名片的端点检查", "adk-server/src/a2a/client.rs", "fn check_card_endpoint",
         "端点必须和名片同源，除非显式放行"),
        ("名片的技能", "adk-server/src/a2a/agent_card.rs", "fn build_agent_skills",
         "LLM Agent 的描述加指令，以及每个工具的名字和描述"),
        ("没有认证时的会话", "adk-server/src/a2a/metadata.rs", "fn to_invocation_meta",
         "会话 ID 取请求的上下文 ID，用户记成 `A2A_USER_<上下文 ID>`"),
        ("ACP 工具", "adk-acp/src/tool.rs", "struct AcpAgentTool",
         "每次调用起一个 ACP Agent 进程，发一次提示，把回答当工具结果；权限策略默认 `DenyAll`"),
        ("权限策略", "adk-acp/src/permissions.rs", "enum PermissionPolicy",
         "AutoApprove、DenyAll（默认）、自定义同步与异步策略"),
    ]),
    "resident-agents": ("本章用到的常驻进程、唤醒与引导，在 ADK-Rust 里分布在这几处（adk-kernel 为 Beta）：", [
        ("进程表", "adk-kernel/src/process.rs", "ProcessTable::spawn",
         "把运行放进队列并记一行进程；带唤醒集合的进程一开始就睡着"),
        ("唤醒的种类", "adk-kernel/src/wake.rs", "enum Wake",
         "时刻、cron、文件变化、webhook、消息队列、审批、另一个进程结束等"),
        ("事件只路由一次", "adk-kernel/src/wake.rs", "WakeRouter::submit",
         "事件变成以事件键为幂等键的唤醒运行；重复的键不会到达路由器"),
        ("唤醒睡着的进程", "adk-kernel/src/wake.rs", "WakeRouter::route",
         "匹配唤醒集合的进程被唤醒；没有进程被唤醒时才触发常设触发器"),
        ("急停", "adk-kernel/src/kernel.rs", "Kernel::freeze",
         "冻结所有共享存储的副本上的进程；解冻时恢复被冻结停下的那些"),
        ("插话", "adk-kernel/src/kernel.rs", "Kernel::steer",
         "送进本副本上这个会话进行中的一轮；没有就返回空，由调用方当成下一条消息"),
    ]),
    "coding-harness": ("本章用到的编码 Agent 检查点，在 ADK-Rust 里分布在这几处（adk-harness 为 Beta）：", [
        ("组装", "adk-harness/src/builder.rs", "HarnessAgentBuilder::build",
         "工作区、工具、模式、批准者与策略组装成一个 harness；策略与运行配置里的策略取更严的"),
        ("检查点", "adk-harness/src/policy.rs", "struct HarnessPolicy",
         "按工具类别与会话模式决定放行、询问还是拒绝；常设规则只能把询问变成放行"),
        ("询问的人", "adk-harness/src/approvals/prompt.rs", "trait ApprovalPrompter",
         "收到调用、类别、模式与规则建议，回答批准一次、批准并记住、拒绝等"),
        ("规则建议", "adk-harness/src/approvals/rule.rs", "struct RuleSuggestion",
         "绑定到工具与参数谓词；受保护路径与组合命令不给建议"),
        ("过期编辑", "adk-devtools/src/error.rs", ("grep", r"devtools\.stale"),
         "文件的摘要和模型读到时不同，编辑以冲突类错误拒绝"),
        ("工作区信任", "adk-harness/src/agent.rs", "InstructionState::trusted",
         "信任要覆盖当前说明文件的摘要；文件变了就不再加载"),
    ]),
    "workflow-and-goal-control": ("本章的执行循环、运行预算与目标引擎，在 ADK-Rust 里分布在这几处（adk-harness 为 Beta）：", [
        ("执行循环", "adk-agent/src/workflow/loop_agent.rs", "struct LoopAgent",
         "依次运行子 Agent，直到有人上报（escalate）或轮数用完；轮数用完时安静地结束，不报错"),
        ("运行预算", "adk-core/src/budget.rs", "struct RunBudget",
         "一次运行里模型调用、工具调用、费用、墙钟的上限；每次运行新建计数器"),
        ("目标与检查命令", "adk-harness/src/goal.rs", "struct GoalSpec",
         "目标文字、`until` 命令（退出码 0 算完成）、评分标准、最多几轮"),
        ("每轮的检查", "adk-harness/src/goal.rs", "UntilCheckAgent::finish_check",
         "先跑 `until` 命令，通过了再让评分模型打分；都通过算完成，轮数用完算耗尽"),
        ("评分模型", "adk-eval/src/outcome.rs", "OutcomeGrader::grade",
         "把任务、标准和交付物交给模型，读回每条标准是否通过；读不懂回复时全部算失败"),
    ]),
    "mcp-tools": ("本章的 MCP 客户端、握手模式、发现上限、副作用映射与关闭，在 ADK-Rust 里分布在这几处：", [
        ("MCP 工具集", "adk-tool/src/mcp/toolset.rs", "struct McpToolset",
         "包住一个 rmcp 客户端连接：发现工具、把每个 MCP 工具变成 Agent 的工具、调用、关闭"),
        ("三种握手模式", "adk-tool/src/mcp/mod.rs", ("grep", r"\| `Auto` \| `server/discover` \|"),
         "默认 `initialize`；`Discover` 不回退；`Auto` 先试 `server/discover`（这里的文档与 rmcp 3.10 的实际回退条件不一致，见正文）"),
        ("注解决定副作用", "adk-tool/src/mcp/toolset.rs", "fn mcp_tool_effect",
         "`readOnlyHint` → 只读，`idempotentHint` → 幂等，其余一律非幂等；只读与幂等的工具才会被重试、才能并发"),
        ("发现的上限", "adk-tool/src/mcp/discovery.rs", "struct McpDiscoveryLimits",
         "最多翻 64 页、30 秒；同一个游标出现两次就判定为循环，整个列表失败"),
        ("跳过坏工具", "adk-tool/src/mcp/toolset.rs", ("grep", r"skipping MCP tool whose name no model provider can call"),
         "名字没法调用、同一目录里重名、schema 超过上限的工具被跳过，其余照常注册"),
        ("同名加前缀", "adk-tool/src/toolset/compose.rs", "struct PrefixedToolset",
         "给一个工具集的所有工具名加前缀，两台服务器的同名工具就能同时交给模型"),
        ("关闭以后", "adk-tool/src/mcp/toolset.rs", ("grep", r"is closed, so it sends nothing to its server"),
         "`Runner::close` 关闭工具集并回收子进程；之后解析工具集就失败，不会自己重连"),
    ]),
    "worktree-isolation": ("本章用到的工作区沙箱、开发工具集与租约，在 ADK-Rust 里分布在这几处（adk-devtools 为 Beta）：", [
        ("工作区", "adk-devtools/src/workspace.rs", "struct Workspace",
         "根目录、能不能写、能不能用 bash、bash 超时、排除的机密文件；所有路径都相对根目录解析"),
        ("路径不能越界", "adk-devtools/src/workspace.rs", "Workspace::resolve_target",
         "先按字面检查有没有跑出根目录，再沿符号链接找到真实目标，仍须在根目录里"),
        ("工具集按权限裁剪", "adk-devtools/src/toolset.rs", "struct DevToolset",
         "只读工作区不提供写文件、编辑、打补丁；bash 关闭时不提供 bash；模型看到的工具和工作区允许的一致"),
        ("读过以后又变了", "adk-devtools/src/tools/edit.rs", ("grep", r"DevToolError::NotRead\(display\)"),
         "编辑要求同一会话、同一 Agent 读过这个文件，且文件和读到时一样；否则是 `devtools.not_read` 或 `devtools.stale`"),
        ("目录的租约", "adk-core/src/lease.rs", "trait LeaseStore",
         "每次授予纪元加一；本章在工具策略里核对调用者手里的纪元仍是当前的"),
    ]),
    "autonomous-workers": ("本章的认领、心跳续租、接管、卡住的执行者被挡住，以及应用资源的租约，在 ADK-Rust 里分布在这几处：", [
        ("认领一次、执行到底", "adk-server/src/background/worker.rs", "DurableWorker::run_next",
         "认领一个运行并执行完这次尝试；没得认领、或者中途丢了租约，都返回 `None`"),
        ("卡住的执行者", "adk-server/src/background/worker.rs", ("grep", r"^//! # Fencing a stalled worker"),
         "运行队列的每次写入都带纪元；Agent 运行还在每次模型调用、工具调用前后检查租约，过期就不再往下走"),
        ("租约栅栏", "adk-server/src/background/worker.rs", "LeaseState::fence",
         "最后一次成功发出的心跳离现在超过租约时长，就把租约标成丢失并永远不返回，工作者丢下这次尝试"),
        ("接管时回答没结果的调用", "adk-server/src/background/worker.rs", ("grep", r"recover_unanswered_calls_with_config\(user_id, &session_id"),
         "接管的工作者按动作账本把上一个进程没有结果的非幂等调用答成 `outcome_unknown`，再接着原来的会话"),
        ("应用资源的租约", "adk-core/src/lease.rs", "trait LeaseStore",
         "获取、续租、释放与当前持有者；每次授予纪元加一，同一个所有者再获取也加一"),
        ("SQLite 里的获取", "adk-session/src/lease.rs", "const ACQUIRE",
         "一条 `INSERT ... ON CONFLICT DO UPDATE ... WHERE` 语句：空闲、过期、已释放或者本来就是自己，才授予"),
    ]),
    "scheduling": ("本章的调度定义、错过触发的策略、夏令时、触发身份与修订号推进，在 ADK-Rust 里分布在这几处：", [
        ("调度的定义", "adk-core/src/schedule.rs", "struct Schedule",
         "规则（cron 加时区、`At`、`Every`）、要入队的运行模板、错过触发的策略、暂停标记、下一次触发时刻和修订号"),
        ("错过了补几次", "adk-core/src/schedule.rs", "fn plan_fires",
         "从到期时刻到现在之间按策略挑：`Skip` 只在宽限内补最近一次，`FireOnce` 补最近一次，`CatchUp(n)` 补最近的 n 次"),
        ("夏令时重复的时刻", "adk-core/src/schedule.rs", "fn is_repeat",
         "回拨那天重复的当地时刻只取第一次；跳过的当地时刻在 cron 里本来就不存在，当天不触发"),
        ("每次触发的身份", "adk-core/src/schedule.rs", "fn firing_idempotency_key",
         "`schedule:{id}:{触发时刻（UTC）}`：重新规划、多个副本算出的同一时刻得到同一个幂等键"),
        ("相同定义不改修订号", "adk-core/src/schedule.rs", ("grep", r"Upserting a definition identical to the stored one"),
         "规则、模板、策略、暂停标记、下一次触发时刻都相同的 upsert 什么都不改；cron 语法不在这里校验，要先调 `next_after`"),
        ("按修订号推进", "adk-core/src/schedule.rs", ("grep", r"async fn advance\("),
         "存着的修订号等于读到的才写下一次触发时刻，否则返回 `false`"),
        ("一次 tick", "adk-server/src/background/scheduler.rs", "DurableScheduler::tick",
         "取到期的调度，规划、逐个入队（已存在、被并发键拒绝都计数），最后推进；入队后推进前崩溃，下次 tick 重算出同样的时刻"),
        ("SQLite 里的推进", "adk-session/src/schedule.rs", "const ADVANCE",
         "一条带修订号条件的 `UPDATE`，改到一行才算推进成功"),
    ]),
    "background-tasks": ("本章的后台工作者、心跳与取消、关闭与崩溃接管，在 ADK-Rust 里分布在这几处：", [
        ("后台工作者", "adk-server/src/background/worker.rs", "struct DurableWorker",
         "认领运行、按目标找到 Runner 执行、写回结果；文件开头的文档列出一次认领的完整生命周期"),
        ("心跳与取消", "adk-server/src/background/worker.rs", "DurableWorker::heartbeat",
         "每 `租约/3` 心跳一次；心跳报告有人请求取消，就取消这次尝试；租约丢了就丢下尝试、什么都不写"),
        ("平稳关闭", "adk-server/src/background/worker.rs", "WorkerHandle::shutdown",
         "不再认领，等正在执行的尝试做完、写好结果"),
        ("崩溃一样地停", "adk-server/src/background/worker.rs", "WorkerHandle::abort",
         "丢掉正在执行的尝试、不写任何东西；租约过期后别的工作者接管"),
        ("接管时接着做", "adk-server/src/background/worker.rs", ("grep", r"recover_unanswered_calls_with_config\(user_id, &session_id"),
         "接管的工作者先按动作账本回答上一个工作者没有结果的调用，再用空的用户这一轮接着原来的会话"),
    ]),
    "task-system": ("本章的运行队列、幂等入队、并发键、认领与纪元，在 ADK-Rust 里分布在这几处：", [
        ("运行的生命周期", "adk-core/src/run_store.rs", "trait DurableRunStore",
         "入队、认领、心跳、等待、唤醒、结束、取消；文件开头的表格列出每一步状态、尝试次数和纪元怎样变化"),
        ("要入队的运行", "adk-core/src/run_store.rs", "struct NewRun",
         "幂等键在同一队列里唯一，清理前重复入队返回已有运行；并发键让同一资源一次一个；`max_attempts` 默认 3"),
        ("并发键冲突时", "adk-core/src/run_store.rs", "enum OnConflict",
         "`Reject` 拒绝、`Enqueue` 排队（默认）、`Interrupt` 取消前面的再排队"),
        ("认领与接管", "adk-core/src/run_store.rs", ("grep", r"Claims the oldest claimable run in `queue`"),
         "认领最早可认领的运行：排队中且到期、等待已结束、或租约过期的运行中（接管）；每次认领纪元加一"),
        ("旧纪元被拒", "adk-session/src/run_store.rs", ("grep", r"Fenced worker writes"),
         "工作者的写入都带纪元条件，没有行被改动就是 `run_store.stale_epoch`；SQLite 用 `BEGIN IMMEDIATE` 保证只有一个认领者"),
        ("重试的退避", "adk-core/src/run_store.rs", "struct RetryBackoff",
         "按尝试次数指数退避并带抖动，至少等够错误里带的 `Retry-After`"),
    ]),
    "error-recovery": ("本章的错误分类、工具重试、超时、熔断与模型失败，在 ADK-Rust 里分布在这几处：", [
        ("默认可重试的类别", "adk-core/src/error.rs", "RetryHint::for_category",
         "`RateLimited`、`Unavailable`、`Timeout` 默认可重试，其余默认不重试；工具也可以在错误上自己给出提示"),
        ("重试预算与退避", "adk-core/src/tool.rs", "RetryBudget::backoff_delay",
         "第 k 次重试的上限是 `delay × 2^(k-1)`（不超过 `max_delay`），实际等待在上限的后一半里随机取"),
        ("只重试没有副作用的调用", "adk-agent/src/llm_agent.rs", ("grep", r"Only a call that cannot repeat a side effect is retried"),
         "只读或幂等的工具才套用重试预算；之后逐次执行，可重试的错误或超时才再试，只看退避不看 `Retry-After`"),
        ("超时后的“结果未知”", "adk-agent/src/llm_agent.rs", ("grep", r"let outcome_unknown = interrupted && effect == ToolEffect::NonIdempotent;"),
         "执行中途被打断（超时或 panic）的非幂等调用报告 `outcome_unknown`，提醒先核对再调用"),
        ("熔断", "adk-agent/src/llm_agent.rs", "struct CircuitBreakerState",
         "按工具名计连续失败的调用，到阈值后短路；每次运行重新创建，熔断前的一次成功会清零"),
        ("模型回退", "adk-model/src/fallback.rs", "struct FallbackLlm",
         "主模型在可重试的失败、模型不存在、额度用完时交给下一个模型；每次尝试都计入运行预算"),
        ("拒答结束运行", "adk-agent/src/llm_agent.rs", ("grep", r'"model\.refusal",'),
         "拒答和格式错误的工具调用都不算回答，运行以错误结束；空回答是 `model.empty_response`"),
    ]),
    "pattern-composition": ("本章的组合、接缝与真实服务接线，在 ADK-Rust 里分布在这几处：", [
        ("顺序流程就是只跑一轮的循环", "adk-agent/src/workflow/sequential_agent.rs", ("grep", r"loop_agent: LoopAgent::new\(name, sub_agents\)\.with_max_iterations\(1\)"),
         "所以它对 escalate 的处理和 `LoopAgent` 一样：看到就在当前子 Agent 之后结束"),
        ("escalate 一路向外传", "adk-agent/src/workflow/loop_agent.rs", ("grep", r"should_exit = true;"),
         "子 Agent 的事件原样交给外层；内层循环“通过收工”的 escalate，外层同样看得见、同样会停"),
        ("整次运行一个预算", "adk-core/src/context.rs", ("grep", r"Resource limits for the run\. `Runner` creates a fresh"),
         "每次运行开始时按 `RunBudget` 建一个计数器，所有子 Agent 的模型调用都从这里扣；恢复运行重新计数"),
        ("OpenAI 兼容服务", "adk-model/src/openai/client.rs", ("grep", r"Create a client for an OpenAI-compatible API"),
         "`OpenAIClient::compatible(密钥, 地址, 模型)`，实现同一个 `Llm` 接口，换掉替身不用改流程"),
        ("请求走 Chat Completions", "adk-model/src/openai/client.rs", ("grep", r"Requests go to Chat Completions"),
         "发往 `/chat/completions`；本章的本地 fixture 只实现了非流式的这一个端点"),
    ]),
    "human-in-the-loop": ("本章的挂起、审批、恢复与工作流的恢复位置，在 ADK-Rust 里分布在这几处：", [
        ("挂起后这一轮的回答", "adk-agent/src/llm_agent.rs", ("grep", r"Provide approve/deny decision to continue"),
         "调用被挂起时框架写下的固定回答；运行到此结束，调用记在审批记录里"),
        ("审批记录", "adk-core/src/governance.rs", ("grep", r"Taking consumes it, so one approval authorizes one execution"),
         "决定按调用指纹（Agent、工具、参数）记下；下一次同样的调用取走它，一次批准只放行一次"),
        ("改参数批准", "adk-core/src/governance.rs", ("grep", r"An approval with edited arguments executes the call with them"),
         "批准人改过的参数会再过一遍应用策略和工具检查，然后用它执行"),
        ("SQLite 审批记录", "adk-session/src/approval.rs", ("grep", r"SQLite-backed \[`ApprovalStore`\]"),
         "和会话放在同一个 SQLite 文件里，进程退出后等待中的请求与决定都还在"),
        ("工作流停在挂起处", "adk-agent/src/workflow/loop_agent.rs", ("grep", r"A held call pauses the workflow: no later sub-agent runs"),
         "挂起的调用让工作流停下，后面的子 Agent 不运行"),
        ("从挂起处恢复", "adk-core/src/governance.rs", "fn workflow_resume_positions",
         "调用还挂着、挂起它的子 Agent 之后没再运行过，下一次运行就从它开始，不管用户这次说了什么；前面已完成的子 Agent 不再运行"),
    ]),
    "evaluator-reflection": ("本章的修复循环与工具失败的反思提示，在 ADK-Rust 里分布在这几处：", [
        ("轮数上限", "adk-agent/src/workflow/loop_agent.rs", ("grep", r"pub const DEFAULT_LOOP_MAX_ITERATIONS"),
         "不设 `with_max_iterations` 时最多 1000 轮；用完就安静地结束，不报错"),
        ("每轮重新渲染指令", "adk-agent/src/llm_agent.rs", ("grep", r"let instruction = adk_core::inject_session_state\(ctx\.as_ref\(\), template\)"),
         "写作者每次运行开始时按会话状态渲染 `{draft?}`、`{feedback?}`，所以总能读到上一轮的稿子和反馈"),
        ("反思插件", "adk-retry-reflect/src/plugin.rs", "fn after_tool_call",
         "工具结果是失败（带 `error` 键、`isError: true` 或以 `Error:` 开头）时换成一段反思提示；授权拒绝、非幂等工具超时原样放过"),
        ("按参数计数", "adk-retry-reflect/src/plugin.rs", ("grep", r"Use a synthetic call_id based on args hash"),
         "次数按“工具 + 参数”分别计；换个参数就重新计数，所以还要 `global_limit`"),
        ("次数用完", "adk-retry-reflect/src/plugin.rs", ("grep", r"Retry limit exceeded"),
         "超过上限就不再给提示，原始错误交给模型"),
        ("提示替换了结果", "adk-agent/src/llm_agent.rs", ("grep", r"A result the plugins passed through stays the answer, with its status"),
         "插件改过的结果按新结果交给模型，失败状态和错误码不再保留"),
    ]),
    "orchestrator-workers-handoffs": ("本章的团队定义、委派、交接与执行回执，在 ADK-Rust 里分布在这几处：", [
        ("团队定义", "adk-agent/src/team.rs", "struct TeamSpec",
         "成员、协调者、关系与策略都是数据，可以从 JSON 反序列化；编译时按名字绑定到现成的 Agent"),
        ("两种关系", "adk-agent/src/team.rs", ("grep", r"Transfer active control to the target; the caller does not resume"),
         "这一行与上面两行：委派把对方当工具调用、拿回结果接着说话；交接把控制权交出去，调用者不再接着说话"),
        ("团队不许有环", "adk-agent/src/team.rs", ("grep", r"return Err\(TeamError::CyclicTopology"),
         "关系图从协调者出发必须无环、每个成员都可达；“交回”协调者的边会让编译失败"),
        ("委派降为 AgentTool", "adk-agent/src/team.rs", ("grep", r"let mut tool = AgentTool::new\(target\)"),
         "按上下文策略决定是否复制协调者的会话状态与历史；`returnError` 把失败作为结果交回"),
        ("同时进行的委派", "adk-agent/src/team.rs", ("grep", r"tokio::sync::Semaphore::new\(self\.policy\.max_concurrent_delegations\)"),
         "一个成员同时进行的委派不超过 `maxConcurrentDelegations`，其余的排队"),
        ("交接只走声明过的边", "adk-agent/src/team.rs", ("grep", r"the exact handoff edge is not declared by TeamSpec"),
         "模型能选的交接目标只有声明过的 Handoff 边；只有委派边的成员不能被交接过去"),
        ("接手者看到什么", "adk-agent/src/llm_agent.rs", ("grep", r"An agent that received control by transfer sees only the user's turns and its own"),
         "经交接拿到控制权的 Agent 只看用户的话和自己的回答，看不到协调者的工具调用和工作者的结果"),
        ("回执先记边、再查预算", "adk-agent/src/team/runtime.rs", "fn start_edge",
         "超出 `maxDelegations` 的那次委派先被记进回执再报错，状态停在 running"),
        ("恢复计划", "adk-agent/src/team.rs", "CompiledTeam::resume_plan",
         "有未完成的委派就给出 `UnsafeDelegate`，不会自动重放"),
        ("下一轮由谁回答", "adk-runner/src/runner.rs", "fn find_agent_to_run",
         "新一轮用户消息交给会话里最后一个回答的 Agent；交接以后就是接手者"),
    ]),
    "parallel-decomposition": ("本章的同时运行、出错与上报的收场，在 ADK-Rust 里分布在这几处：", [
        ("同时运行的工作流", "adk-agent/src/workflow/parallel_agent.rs", "struct ParallelAgent",
         "全部子 Agent 一起运行，没有并发上限；可选的共享状态只在本次运行内有效"),
        ("每个分支一个分支标识", "adk-agent/src/workflow/parallel_agent.rs", ("grep", r"let branch = derive_sub_branch\("),
         "按分支读历史时看不到兄弟分支的产出，只看得到分叉前的对话"),
        ("分支上报，立刻停下", "adk-agent/src/workflow/parallel_agent.rs", ("grep", r"let escalates = event\.actions\.escalate;"),
         "收到上报就不再推进其他分支，外层工作流随之结束"),
        ("分支出错，最后报错", "adk-agent/src/workflow/parallel_agent.rs", ("grep", r"Errors are collected with their sub-agent index"),
         "出错的分支被丢下，其他分支照常做完；最后报出排在最前的那个子 Agent 的错误"),
        ("上报的工具", "adk-tool/src/builtin/exit_loop.rs", "struct ExitLoopTool",
         "把这次调用的事件标成 escalate，并跳过工具结果之后的总结"),
    ]),
    "prompt-chaining-routing": ("本章的三种路由、schema 约束与链的停止，在 ADK-Rust 里分布在这几处：", [
        ("模型给标签的路由", "adk-agent/src/workflow/llm_conditional_agent.rs", ("grep", r"counts against the run budget"),
         "单独调用一次模型分类，计入运行预算；只看这一轮用户输入，不带历史"),
        ("标签怎样匹配分支", "adk-agent/src/workflow/llm_conditional_agent.rs", "fn resolve_route",
         "先找完全相同的标签，找不到就按标签长度从长到短看回复里包含哪一个"),
        ("没有分支可去", "adk-agent/src/workflow/llm_conditional_agent.rs", ("grep", r"No route found for classification"),
         "没匹配到又没设默认分支时，只产出一条说明文字，不报错"),
        ("代码判断的路由", "adk-agent/src/workflow/conditional_agent.rs", "struct ConditionalAgent",
         "同步的判断函数决定走 if 分支还是 else 分支，不调用模型"),
        ("类型化决定", "adk-agent/src/workflow/decision_agent.rs", ("grep", r'"followed": followed'),
         "模型只能在列出的选项里选，并给理由和置信度；低于门槛走兜底，决定写进 `output_key`"),
        ("决定的请求与校验", "adk-core/src/decision.rs", "Decider::decide_among",
         "请求带 JSON schema，选项以外的回答是错误，不会猜一个"),
        ("output_schema 校验与重试", "adk-agent/src/llm_agent.rs", ("grep", r"Your output did not match the required schema"),
         "不合格就追加纠正提示重写，`output_max_retries` 次后以错误结束"),
        ("通过后才写 output_key", "adk-agent/src/llm_agent.rs", ("grep", r"Persist the final output only once it has passed schema validation"),
         "校验通过的回复才写进状态；纠正提示只加在这次运行的请求里，不写进会话"),
    ]),
    "pattern-selection": ("本章的三种结构，在 ADK-Rust 里分布在这几处：", [
        ("固定工作流", "adk-agent/src/workflow/sequential_agent.rs", "struct SequentialAgent",
         "内部就是 `max_iterations(1)` 的 `LoopAgent`：按顺序把每个子 Agent 运行一次"),
        ("子 Agent 依次运行与提前结束", "adk-agent/src/workflow/loop_agent.rs", ("grep", r"if event\.actions\.escalate \{"),
         "事件标了 escalate 就在这个子 Agent 之后结束；子 Agent 返回错误则整个工作流以错误结束"),
        ("由代码写的一步", "adk-agent/src/custom_agent.rs", "struct CustomAgent",
         "不经过模型，自己产出事件；事件上的 `state_delta` 写进会话状态，`escalate` 让外层停下"),
        ("后一步读前一步的结果", "adk-core/src/instruction_template.rs", "fn inject_session_state",
         "`{键}` 模板在子 Agent 开始运行时读会话状态"),
        ("自主循环的调用上限", "adk-agent/src/llm_agent.rs", "LlmAgentBuilder::max_iterations",
         "限制一次运行里模型调用的次数"),
        ("超过上限", "adk-agent/src/llm_agent.rs", ("grep", r"Max iterations \(\{max_iterations\}\) exceeded"),
         "每次请求模型之前检查次数，超过就以错误结束，不再调用模型"),
    ]),
    "web-search": ("本章的受管搜索、模式表、筛查、网址来源检查与服务商搜索，在 ADK-Rust 里分布在这几处：", [
        ("受管的 web_search", "adk-harness/src/tools/web.rs", "struct WebSearchTool",
         "依次：检查检索词长度、拒绝带密钥的检索词、检查 `site`、调用后端；再逐条丢掉内网地址、按域名过滤、筛查，最后包进不可信内容块"),
        ("搜索后端接口", "adk-harness/src/web/mod.rs", "trait SearchProvider",
         "`name` 与 `search(query, limit, site)`；harness 只筛查和包装后端返回的内容，不替后端抓网页"),
        ("网络调用的模式表", "adk-harness/src/policy.rs", ("grep", r"// Web, allowlisted host"),
         "这一行与下一行：允许清单里的站点四种模式都放行；其他站点只读与规划拒绝，询问与自动都要问人"),
        ("搜索按 site 判断允许清单", "adk-harness/src/policy.rs", "fn web_allowlisted",
         "`web_search` 看调用里的 `site`，没给就不算在清单里；`web_fetch` 看网址"),
        ("筛查", "adk-harness/src/web/screen.rs", "fn screen",
         "按英文短语、角色标签语法标出整行，按密钥格式遮住；筛查本身不删除内容（丢内网地址、按域名过滤是搜索工具做的）"),
        ("注入短语表", "adk-harness/src/web/screen.rs", "const INJECTION_PHRASES",
         "全是英文短语，例如 `ignore previous instructions`、`you are now`"),
        ("不可信内容块", "adk-harness/src/web/mod.rs", "fn untrusted_block",
         "加上来源属性，把内容里的结束标签改写成 `<\\/untrusted-content`"),
        ("网址来源检查", "adk-harness/src/tools/web.rs", ("grep", r"The exfiltration rule comes before any parsing"),
         "在解析和查域名之前：网址没在用户消息或工具结果里原样出现过，就不抓取"),
        ("网址来源的默认值", "adk-harness/src/web/mod.rs", "enum UrlProvenance",
         "默认 `Unattended`：只在自动模式下检查；允许清单里的站点在其他模式下既不问人也不查来源，`Always` 才堵上"),
        ("服务商内部的搜索", "adk-harness/src/web/provider.rs", "struct ProviderWebToolset",
         "只在运行开始于询问或自动模式时声明服务商的搜索工具，转交支持的域名过滤，回答后记下服务商报告搜了什么；结果不经过筛查"),
        ("Anthropic 的服务商搜索工具", "adk-tool/src/builtin/web_search.rs", "struct WebSearchTool",
         "由 Anthropic 在模型内部执行，可带允许或屏蔽的域名列表"),
        ("引用来源的记录", "adk-core/src/grounding.rs", "fn record_grounding_sources",
         "`RagTool` 用它把结果记成本轮来源，`CitationRequired` 据此核对；受管 `web_search` 没有调用它"),
    ]),
    "system-prompts": ("本章的消息组装顺序、模板、技能注入、工具声明与请求前回调，在 ADK-Rust 里分布在这几处：", [
        ("组装一次运行的消息", "adk-agent/src/llm_agent.rs", "fn prepare_conversation",
         "依次放 `static_instruction`、全局说明、`instruction`、输出格式说明，都是 `system`；再接历史，把选中的技能拼进用户这一轮"),
        ("原样发送的说明", "adk-agent/src/llm_agent.rs", "LlmAgentBuilder::static_instruction",
         "不做模板替换、每次请求都一样，适合可缓存的固定说明"),
        ("模板说明", "adk-agent/src/llm_agent.rs", "LlmAgentBuilder::instruction",
         "`{key}` 读会话状态，缺了报错；`{key?}` 缺了替换成空；`{app:key}`、`{user:key}` 读带前缀的状态"),
        ("模板替换", "adk-core/src/instruction_template.rs", "fn inject_session_state",
         "按模板语法把占位符换成会话状态的值；它本身不管什么时候被调用"),
        ("每次运行只组装一次", "adk-agent/src/llm_agent.rs", ("grep", r"\.prepare_conversation\(&ctx, &agent_name\)"),
         "运行开始、进入模型循环之前调用；之后的请求在这份消息列表上追加模型回复和工具结果"),
        ("缺键时的错误", "adk-core/src/instruction_template.rs", ("grep", r"State variable '\{var_name\}' not found"),
         "提示四种改法：设好状态、改成 `{key?}`、移到 `static_instruction`，或把花括号写两遍、前面加反斜杠（这两种连同双写的括号或反斜杠原样到达模型）"),
        ("技能放进用户这一轮", "adk-agent/src/llm_agent.rs", "LlmAgentBuilder::with_skills",
         "注释写明：放在用户这一轮，稳定的说明和历史才能留给前缀缓存"),
        ("拼接技能块", "adk-skill/src/injector.rs", "fn apply_skill_injection",
         "只处理用户消息；把 `[skill:名称] 正文 [/skill]` 放在原话前面"),
        ("选哪一份技能", "adk-skill/src/select.rs", "fn select_skills",
         "按名称、描述、标签、正文的字词重合打分，按正文长度归一；默认只取最高的一份、最低 1 分"),
        ("约定文件也进索引", "adk-skill/src/parser.rs", ("grep", r'"AGENTS\.MD" \| "AGENT\.MD" =>'),
         "AGENTS.md 成为名叫 `agents`、带 `convention` 标签的技能，和别的技能一起排名"),
        ("技能 ID", "adk-skill/src/index.rs", "fn build_document",
         "名称加整份文件 SHA-256 的前 12 位：内容一变 ID 就变"),
        ("工具声明的顺序", "adk-core/src/model.rs", "struct ToolDeclarations",
         "按声明顺序保存；本章请求里的工具顺序就是注册顺序"),
        ("请求前回调", "adk-core/src/callbacks.rs", "enum BeforeModelResult",
         "`Continue` 交出（可能改过的）请求；`Skip` 不调用模型，用给定的回答代替"),
        ("策略规则", "adk-core/src/policy.rs", "DeclarativePolicyBuilder::deny",
         "按顺序匹配规则；没有任何规则匹配的工具默认拒绝"),
        ("执行前拒绝", "adk-core/src/governance.rs", ("grep", r"denied by policy: \{reason\}"),
         "工具不执行，模型收到带原因的结果，状态为 `refused`"),
    ]),
    "memory": ("本章的记忆服务、全文检索、项目范围、删除与两种现成的记忆工具，在 ADK-Rust 里分布在这几处：", [
        ("记忆服务接口", "adk-memory/src/service.rs", "trait MemoryService",
         "`add_session`、`search` 必须实现；其余方法的默认实现直接报错：不支持的后端会报告出来，不会悄悄写成全局或返回空"),
        ("SQLite 后端", "adk-memory/src/sqlite.rs", "struct SqliteMemoryService",
         "一张表加一个 FTS5 全文索引，不需要向量模型；文件不存在时创建"),
        ("检索词怎样变成 FTS5 查询", "adk-memory/src/sqlite.rs", "fn fts5_match_query",
         "按空白切词、每个词加引号、全部 AND：记录里要有查询的每一个词。一串连续的汉字是一个词"),
        ("项目范围", "adk-memory/src/sqlite.rs", ("grep", r"AND \(m\.project_id IS NULL OR m\.project_id = \?\)"),
         "带项目检索：这个项目的记忆加全局记忆；不带项目只返回全局记忆。用户和应用名总是精确匹配"),
        ("检索结果的顺序", "adk-memory/src/sqlite.rs", ("grep", r"ORDER BY f\.rank"),
         "按全文相关度排序，不按时间；同一个键的新旧版本都会返回"),
        ("表结构版本", "adk-memory/src/migration.rs", ("grep", r"schema version mismatch: database is at"),
         "文件里的版本比代码新就拒绝，不降级、不改文件"),
        ("删除一个用户", "adk-memory/src/sqlite.rs", "fn delete_user",
         "删掉行；SQLite 的空闲页和全文索引里仍留着原文，要 `optimize` 加 `VACUUM` 才从文件里消失"),
        ("删除一条", "adk-memory/src/sqlite.rs", "fn delete_memory",
         "按条目 id 删除，同一个 id 的全部条目一起删；别的用户的同名 id 不受影响"),
        ("模型自己检索", "adk-tool/src/memory/load_memory.rs", "struct LoadMemoryTool",
         "检索词由模型写，默认最多返回 5 条（`max_results`）的 `content`、`author`、`timestamp`；选哪一条由模型决定"),
        ("请求前预加载", "adk-tool/src/memory/preload_memory.rs", "PreloadMemoryTool::into_before_model_callback",
         "用最近一条用户消息的原话检索，把结果追加进系统消息；检索不到就原样放行"),
        ("Runner 与记忆", "adk-runner/src/runner.rs", ("grep", r"invocation_ctx = invocation_ctx\.with_memory\(memory\);"),
         "Runner 只把记忆服务挂到上下文上供检索；它从不自动把会话写进记忆，写什么由应用决定"),
        ("挂到 Runner 的适配器", "adk-memory/src/adapter.rs", "struct MemoryServiceAdapter",
         "构造时绑定一个应用名和一个用户：多用户服务要为每个用户各建一个"),
        ("另一种后端：知识图谱", "adk-memory/src/graph.rs", "struct GraphMemoryService",
         "事实带 `valid_from` / `valid_to`，更新时旧事实标上结束时间而不删除；本章没有使用"),
    ]),
    "context-compaction": ("本章的两种压缩、切口、摘要器与失败回退，在 ADK-Rust 里分布在这几处：", [
        ("运行之间的压缩设置", "adk-core/src/callbacks.rs", "struct EventsCompactionConfig",
         "每完成 `compaction_interval` 次运行压缩一次；`overlap_size` 次最近的运行不压"),
        ("摘要器接口", "adk-core/src/callbacks.rs", "trait BaseEventsSummarizer",
         "给一段事件，返回一条带摘要的压缩事件；返回 `None` 表示不压缩"),
        ("框架自带的摘要器", "adk-core/src/event_summarizer.rs", "struct LlmEventSummarizer",
         "通用提示“简洁地总结对话”；摘要不完整报错，不比原文短就不用"),
        ("运行之内的压缩默认开启", "adk-core/src/intra_compaction.rs", ("grep", r"^impl Default for IntraCompactionConfig"),
         "阈值为模型窗口的 80%，窗口未知时 10 万估算 token；默认保留最近 10 条"),
        ("运行结束后的压缩", "adk-runner/src/runner.rs", ("grep", r"// ===== CONTEXT COMPACTION ====="),
         "按运行次数触发；切口不分开调用与结果，不越过等待审批的调用；压缩事件写进会话"),
        ("运行之间压缩失败", "adk-runner/src/runner.rs", ("grep", r"// Compaction failure is non-fatal"),
         "摘要器出错只记警告，会话保持原样"),
        ("运行之内压缩失败", "adk-runner/src/intra_compaction.rs", ("grep", r"history compaction failed; continuing with the history as it is"),
         "摘要器出错或返回空，保留这次请求的历史"),
        ("不比原文短的摘要", "adk-runner/src/intra_compaction.rs", ("grep", r"history summary is not smaller than the history it replaces"),
         "框架按估算 token 比较，摘要不更短就不替换"),
        ("运行之内压缩的切口", "adk-runner/src/intra_compaction.rs", "fn session_cut",
         "为了把压缩记进会话，切口要能在会话事件里精确定位：不分开调用与结果，前后时间戳在毫秒上分得开；找不到就整段压缩、不记录"),
        ("失败后暂缓重试", "adk-runner/src/intra_compaction.rs", ("grep", r"retry_from: Mutex<HashMap<String, usize>>"),
         "一次没压成之后，历史长到一定程度前不再尝试"),
        ("只装入最近的事件", "adk-core/src/context.rs", ("grep", r"pub history_max_events: Option<usize>"),
         "每次运行开始时只取最近 N 条事件，不调用摘要器"),
    ]),
    "skill-loading": ("本章的技能索引、三层加载、allowed-tools 与自动注入，在 ADK-Rust 里分布在这几处：", [
        ("建索引", "adk-skill/src/index.rs", "fn load_skill_index",
         "扫描 `.skills/`、`.claude/skills/` 与约定文件；解析失败的文件只记警告并跳过"),
        ("内容摘要与技能 ID", "adk-skill/src/index.rs", "fn build_document",
         "整份文件的 SHA-256；ID 是名称加摘要前 12 位。索引在内存里保存正文，之后不再读文件"),
        ("三个技能工具", "adk-skill/src/progressive.rs", "SkillToolset::core_tools",
         "`list_skills`、`load_skill`、`load_skill_resource`；工具表解析出错时，整个工具集连同它们在那一轮都会消失"),
        ("加载正文", "adk-skill/src/progressive.rs", ("grep", r"\"instructions\": SkillToolset::truncate\("),
         "正文超过 `max_instruction_chars` 时截断并加 `[... truncated]`；每次加载都返回完整正文"),
        ("激活记录", "adk-skill/src/progressive.rs", "SkillToolset::activate",
         "从 `ctx.state()` 读出已有激活再追加，写进 `state_delta`；工具上下文里 `state()` 为空，所以每次都从空列表开始"),
        ("资源路径检查", "adk-skill/src/progressive.rs", "SkillToolset::validate_resource_path",
         "只接受 `references/`、`assets/`、`scripts/` 下的相对路径；解析后不能跑出技能目录"),
        ("allowed-tools 变成可见工具", "adk-skill/src/progressive.rs", "SkillToolset::resolve_business_tools",
         "按激活记录从宿主的 `ToolRegistry` 取工具，加进下一次请求的工具列表；执行仍经过策略"),
        ("工具上下文的 state()", "adk-agent/src/llm_agent.rs", ("grep", r"^impl ReadonlyContext for AgentToolContext"),
         "这个实现没有提供 `state()`，取默认的 `None`：`resource` 场景里激活检查失败的原因"),
        ("自动注入", "adk-skill/src/injector.rs", "fn apply_skill_injection",
         "按问题文字打分选出最相关的技能，把正文放到用户消息前面"),
    ]),
    "subagents": ("本章的委派、上下文隔离、共用预算、取消与交接，在 ADK-Rust 里分布在这几处：", [
        ("把 Agent 当成工具", "adk-tool/src/agent_tool.rs", "struct AgentTool",
         "结构体上方的说明：子 Agent 与调用者共用预算、治理、工具策略、审批、账本与审计，但不继承交接目标"),
        ("子会话从哪里开始", "adk-tool/src/agent_tool.rs", "enum AgentToolSessionSnapshot",
         "默认 `Isolated`：每次委派从空的历史和状态开始；`Parent` 复制父会话"),
        ("父模型给的任务成为子 Agent 的用户消息", "adk-tool/src/agent_tool.rs", ("grep", r"let user_content = Content::new\(\"user\"\)\.with_text\(&request_text\)"),
         "`request` 参数的文字就是子模型看到的全部任务"),
        ("子 Agent 的取消状态", "adk-tool/src/agent_tool.rs", ("grep", r"^        self\.parent_ctx\.is_cancelled\(\)"),
         "子 Agent 上下文的取消状态直接取自父 Agent；运行开始前已取消时，委派还会在执行前直接失败"),
        ("只回传最终回答", "adk-tool/src/agent_tool.rs", ("grep", r"return json!\(\{ \"response\": text \}\);"),
         "子 Agent 的最终文字包成 `{\"response\": ...}`，作为工具结果交回"),
        ("哪些运行设置传给子 Agent", "adk-tool/src/agent_tool.rs", "fn delegated_run_config",
         "逐个字段决定共享还是不共享；`budget` / `budget_tracker` 原样共享，所以父子共用一份预算"),
        ("转发子事件", "adk-tool/src/agent_tool.rs", "AgentTool::forward_events",
         "转发的事件带着自己的分支，父模型的历史不包含它们"),
        ("运行中断时的进行中调用", "adk-runner/src/runner.rs", ("grep", r"fn answer_interrupted\(&mut self\)"),
         "取消时，每个还在进行的调用都得到 `outcome_unknown` 结果（`cancel` 场景里的 reader）"),
        ("交接工具的声明", "adk-agent/src/llm_agent.rs", ("grep", r"\"transfer_to_agent\"\.to_string\(\),"),
         "有子 Agent 或可交接目标时，模型的工具列表里多一个 `transfer_to_agent`"),
        ("接手者看到的历史", "adk-agent/src/llm_agent.rs", ("grep", r"An agent that received control by transfer sees only"),
         "交接来的 Agent 只看到用户的话和它自己的轮次"),
    ]),
    "todo-planning": ("本章的会话状态、清单可见性与运行上限，在 ADK-Rust 里分布在这几处：", [
        ("事件上的状态变更", "adk-core/src/event.rs", "struct EventActions",
         "`state_delta` 随事件一起保存；工具通过 `ctx.actions()` / `ctx.set_actions()` 修改自己这次调用的动作"),
        ("追加事件时合并状态", "adk-session/src/inmemory.rs", ("grep", r"fn append_to\(&self, identity"),
         "`temp:` 开头的键丢弃；`app:` / `user:` 开头的写到应用级、用户级状态；其余写进这个会话"),
        ("工具读会话", "adk-core/src/tool.rs", ("grep", r"fn session\(&self\) -> Option<&dyn Session>"),
         "`todo_write` 从这里读出当前清单；默认返回 `None`，Runner 提供的工具上下文会给出会话"),
        ("instruction 模板", "adk-core/src/instruction_template.rs", "fn inject_session_state",
         "`{键}` 按会话状态替换，`{键?}` 缺失时留空"),
        ("模板在哪里渲染", "adk-agent/src/llm_agent.rs", ("grep", r"\.prepare_conversation\(&ctx, &agent_name\)"),
         "每次运行开始时调用一次，之后的循环不再重新渲染（`template-only` 场景）"),
        ("每次请求前的回调", "adk-agent/src/llm_agent.rs", ("grep", r"hook_callbacks\.before_model\.iter\(\)\.chain\(before_model_callbacks\.iter\(\)\)"),
         "在循环里、每次请求模型之前运行，可以修改请求；本章在这里插入最新清单"),
        ("harness 的清单工具", "adk-harness/src/tools/todos.rs", "struct WriteTodosTool",
         "Beta 层：整份替换、版本每次加一，不检查状态迁移和版本；清单存在 `harness:todos`"),
    ]),
    "retrieval-augmented-generation": ("本章的切块入库、向量检索、范围隔离与引用检查，在 ADK-Rust 里分布在这几处：", [
        ("切块器接口", "adk-rag/src/chunking.rs", "trait Chunker",
         "只负责把一份文档切成块；编码和存储由管线接着做"),
        ("embedding 接口", "adk-rag/src/embedding.rs", "trait EmbeddingProvider",
         "实现 `embed` 与 `dimensions` 即可接入；批量编码默认逐条调用 `embed`"),
        ("入库：切块 → 编码 → 写入", "adk-rag/src/pipeline.rs", "ScopedRag::ingest",
         "先写入新块，再删除这份文档新版本里已经没有的块；空文档等于删除"),
        ("查询：编码 → 检索 → 重排 → 下限", "adk-rag/src/pipeline.rs", "ScopedRag::query_with",
         "相似度下限在 top-k 截取和重排之后才过滤，保留 `score >= 下限` 的结果"),
        ("默认相似度下限", "adk-rag/src/config.rs", ("grep", r"similarity_threshold: 0\.0"),
         "默认 0.0，零分结果也会返回（`zero-score` 场景）"),
        ("内存向量库的相似度", "adk-rag/src/inmemory.rs", "fn cosine_similarity",
         "余弦相似度；任何一方是零向量时记 0"),
        ("内存向量库的检索", "adk-rag/src/inmemory.rs", ("grep", r"Map order changes from one process"),
         "只取本范围的块打分，同分按块 ID 排序，所以每次运行顺序相同"),
        ("检索工具记录来源", "adk-rag/src/tool.rs", ("grep", r"adk_core::record_grounding_sources\("),
         "每个带来源 URI 的结果写进事件的 `grounding_sources`；范围由 `with_scope` 固定，模型不能指定"),
        ("把回答里的链接绑定为引用", "adk-core/src/grounding.rs", "fn bind_markdown_citations",
         "只认 `[标题](URI)` 形式，URI 必须与本轮来源逐字相同"),
        ("引用检查", "adk-guardrail/src/citation.rs", "struct CitationRequired",
         "最终回答至少引用 1 个本轮检索到的来源，否则拦下；不检查结论是否被来源支持"),
    ]),
    "graph-state-routing": ("本章观察到的状态通道、路由和步数上限，在 adk-graph 里分布在这几处：", [
        ("通道的三种归并规则", "adk-graph/src/state.rs", "StateSchema::apply_update",
         "覆盖、追加、求和；求和按浮点数算，写 1 读回来是 `1.0`（`counter_channel n=2.0` 的来历）"),
        ("条件边", "adk-graph/src/graph.rs", "StateGraph::add_conditional_edges",
         "路由函数返回一个键，按映射表找到目标节点"),
        ("建图检查", "adk-graph/src/graph.rs", "StateGraph::compile",
         "悬空的边、缺少起点在这里被拒绝；路由函数返回什么要到运行时才知道"),
        ("运行时选出下一批节点", "adk-graph/src/graph.rs", "CompiledGraph::get_next_nodes",
         "映射表里没有的键报 `UnknownRouteTarget`；没有出边的节点只结束自己这一支"),
        ("节点自己指定后继", "adk-graph/src/node.rs", "NodeOutput::with_goto",
         "替换这个节点声明的边；目标不存在同样报 `UnknownRouteTarget`"),
        ("超步上限", "adk-graph/src/graph.rs", "CompiledGraph::with_recursion_limit",
         "默认 100；超出时报 `RecursionLimitExceeded`，检查点保留已经走到的状态"),
        ("每个超步开始前检查上限", "adk-graph/src/executor.rs", ("grep", r"return Err\(GraphError::RecursionLimitExceeded\(steps_taken\)\)"),
         "数的是这次运行从头开始的步数：暂停或失败后恢复，之前走过的步也算在内"),
        ("只允许写声明过的通道", "adk-graph/src/graph.rs", "CompiledGraph::with_strict_channels",
         "不打开时，拼错名字的通道会被当成新通道直接覆盖写入"),
    ]),
    "graph-pause-resume": ("本章的暂停、检查点与严格恢复，在 adk-graph 里分布在这几处：", [
        ("节点请求暂停", "adk-graph/src/node.rs", "NodeOutput::interrupt_with_data",
         "带上给审批人看的数据；`with_response_schema` 再声明答案格式"),
        ("暂停 ID 怎样算出", "adk-graph/src/interrupt.rs", "fn interrupt_id",
         "线程、步号、节点、问题、数据、答案格式一起取哈希：同一个问题 ID 不变，问题变了 ID 就变"),
        ("严格恢复", "adk-graph/src/node.rs", "ExecutionConfig::strict_resume",
         "只接受按暂停 ID 给出的回答，不接受按节点名回答"),
        ("恢复前核对回答", "adk-graph/src/executor.rs", "fn check_resume_answers",
         "ID 对不上或答案不符合格式，报 `ResumeRejected`，任何节点都不运行"),
        ("节点读到回答", "adk-graph/src/node.rs", "NodeContext::resume_value",
         "只在恢复的那一步有值；暂停的节点在这一步重新运行"),
        ("检查点版本只增不减", "adk-graph/src/checkpoint.rs", "fn ensure_newer",
         "同一线程已有不低于本次的版本时报 `CheckpointConflict`；两个写入者只有一个成功"),
        ("SQLite 检查点", "adk-graph/src/checkpoint.rs", "struct SqliteCheckpointer",
         "需要 `sqlite` 特性；表名 `graph_checkpoints`。框架不核对图的版本，这一步由宿主做"),
    ]),
    "graph-parallel-subgraphs": ("本章的并行、归并、失败恢复、超时与子图，在 adk-graph 里分布在这几处：", [
        ("多条入边的节点自动等待", "adk-graph/src/graph.rs", "StateGraph::defer_unconditional_fan_in",
         "编译时把有多条无条件入边的节点标成汇合节点：上游都到齐才运行，而且只运行一次"),
        ("同一步的更新按什么顺序应用", "adk-graph/src/executor.rs", ("grep", r"all_updates\.sort_by\("),
         "按节点名、通道名排序后逐个经过归并规则，与谁先完成无关"),
        ("失败的一步里已完成的节点", "adk-graph/src/executor.rs", ("grep", r"applying pending write instead of re-running node"),
         "重试这一步时直接应用保存下来的结果，只重跑失败的节点"),
        ("超时策略", "adk-graph/src/timeout.rs", "struct TimeoutPolicy",
         "运行时长与空闲时长两种上限，超时后按 `OnTimeout` 失败、重试或跳过"),
        ("超时后的三种处理", "adk-graph/src/timeout.rs", "enum OnTimeout",
         "`Skip` 让节点以空输出继续，缺失要由下游归并规则识别"),
        ("子图节点只交换声明的通道", "adk-graph/src/subgraph.rs", "SubgraphNode::isolated",
         "不加时，两边同名的通道自动互通；加上后只交换 `with_input` / `with_output` 声明的通道，子图的草稿通道不会带回父图"),
        ("通道映射在父图编译时检查", "adk-graph/src/subgraph.rs", ("grep", r"^    fn validate_against\("),
         "映射到对方没有声明的通道时报 `SubgraphChannelMismatch`，不会等到运行"),
    ]),
}

ITEM = r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:unsafe\s+)?(?:const\s+)?{kind}\s+{name}\b"


def find(lines, locator):
    """Return (start, end) 1-based line numbers, or None."""
    if isinstance(locator, tuple):
        pattern = re.compile(locator[1])
        start = next((i for i, line in enumerate(lines) if pattern.search(line)), None)
        return None if start is None else (start + 1, start + 1)
    if "::" in locator:
        owner, method = locator.split("::", 1)
        impl = re.compile(rf"^\s*impl\b[^{{;]*\b{re.escape(owner)}\b(?:<[^{{]*>)?\s*(?:where[^{{]*)?\{{")
        fn = re.compile(ITEM.format(kind="fn", name=re.escape(method)))
        for i, line in enumerate(lines):
            if impl.search(line) and " for " not in line.split(owner)[0]:
                for j in range(i + 1, len(lines)):
                    if fn.search(lines[j]):
                        return j + 1, block_end(lines, j) + 1
        return None
    kind, name = locator.split(" ", 1)
    pattern = re.compile(ITEM.format(kind=kind, name=re.escape(name)))
    start = next((i for i, line in enumerate(lines) if pattern.search(line)), None)
    return None if start is None else (start + 1, block_end(lines, start) + 1)


def block_end(lines, start):
    """Line index where the item starting at `start` closes its braces (rough, ignores strings)."""
    depth, opened = 0, False
    for i in range(start, len(lines)):
        code = lines[i].split("//", 1)[0]
        depth += code.count("{") - code.count("}")
        opened = opened or "{" in code
        if opened and depth <= 0:
            return i
        if not opened and code.rstrip().endswith(";"):
            return i
    return start


def render(slug, source):
    intro, rows = SPEC[slug]
    out, problems = [START, "", "## 在 ADK-Rust 源码里", "", intro, "",
                     "| 本章内容 | 源码位置 | 对照要点 |", "| --- | --- | --- |"], []
    for label, file, locator, note in rows:
        path = source / file
        if not path.exists():
            problems.append(f"{slug}: 文件不存在 {file}")
            continue
        span = find(path.read_text(encoding="utf-8").splitlines(), locator)
        if span is None:
            problems.append(f"{slug}: {file} 里找不到 {locator}")
            continue
        name = locator[1] if isinstance(locator, tuple) else locator.split(" ", 1)[-1]
        anchor = f"#L{span[0]}" if span[0] == span[1] else f"#L{span[0]}-L{span[1]}"
        shown = f"`{file}` · `{name}`" if not isinstance(locator, tuple) else f"`{file}` 第 {span[0]} 行"
        out.append(f"| {label} | [{shown}]({BLOB}{file}{anchor}) | {note} |")
    out += ["", f"源码固定在 ADK-Rust `{adk.BASELINE['rev'][:12]}`（{adk.BASELINE['version']}，"
            f"{adk.BASELINE['rev_date']}，尚未发布到 crates.io）。本节由 `scripts/learn-agent-rust-adk-refs.py` 生成。",
            "", END]
    return "\n".join(out), problems


def apply(text, section):
    if START in text and END in text:
        before, rest = text.split(START, 1)
        return before + section + rest.split(END, 1)[1]
    marker = "\n## 本章结论"
    if marker not in text:
        raise adk.VerifyError("找不到“## 本章结论”，无法插入")
    before, after = text.split(marker, 1)
    return before.rstrip("\n") + "\n\n" + section + "\n" + marker + after


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--src", type=Path)
    args = parser.parse_args()
    source = args.src.resolve() if args.src else adk.adk_source()
    lessons = json.loads(LESSONS.read_text(encoding="utf-8"))["lessons"]
    stacks = {row["slug"]: row["stack"] for row in lessons}
    problems, changed = [], []
    for slug in SPEC:
        if slug not in stacks:
            problems.append(f"{slug}: SPEC 里的章节不在 lessons.json")
            continue
        section, found = render(slug, source)
        problems += found
        if stacks[slug] != "adk3":
            print(f"{slug}: 仍是 v1，只检查 SPEC，不写正文")
            continue
        if found:
            continue
        page = DOCS / f"{slug}.md"
        text = page.read_text(encoding="utf-8")
        new = apply(text, section)
        if new != text:
            changed.append(page)
            if not args.check:
                page.write_text(new, encoding="utf-8")
    for problem in problems:
        print(problem)
    verb = "过期" if args.check else "已更新"
    print(f"{len(SPEC)} 章 SPEC，{len(changed)} 个页面{verb}，{len(problems)} 个问题")
    sys.exit(1 if problems or (args.check and changed) else 0)


if __name__ == "__main__":
    main()
