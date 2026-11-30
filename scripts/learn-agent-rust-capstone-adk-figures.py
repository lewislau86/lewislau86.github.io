"""Parts eight to ten (external tools, capstone and topics) diagrams for chapters migrated to ADK-Rust 3.0,
generated from verified evidence (scripts/data/learn-agent-rust/<lesson>-results.json)."""
import hashlib
import json

SLUGS = {"R19": "mcp-tools", "R20": "integrated-agent", "P01": "postgres-checkpoints", "P02": "side-effect-reliability", "P03": "model-evaluation", "P04": "production-readiness", "P05": "workflow-and-goal-control", "P06": "agent-rsi"}


def evidence(root, lesson):
    data = json.loads((root / f"scripts/data/learn-agent-rust/{lesson.lower()}-results.json").read_text())
    package = root / "docs/public/learn-agent-rust/code" / SLUGS[lesson]
    for filename, expected in data["source_sha256"].items():
        source = package / filename if (package / filename).exists() else root / "scripts" / filename
        if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Stale {lesson} evidence; run verify-agent-capstone-adk.py --lesson {lesson}")
    return {r["name"]: r for r in data["scenarios"]}


def r19(root, text, panel, arrow, save):
    rows = evidence(root, "R19")
    left = [
        ("握手：三种生命周期模式", ["默认 initialize（新旧服务器都认）", "Discover 不回退；Auto 遇到“版本不支持”不回退"], "#2563eb"),
        ("发现：目录有上限", ["循环游标、重名、名字不可调用、schema 过大", "坏工具跳过，循环游标整张目录失败"], "#0f766e"),
        ("关闭：回收子进程", ["Runner::close 关掉工具集", "之后的调用直接失败，不重连"], "#7c3aed"),
    ]
    body = text(240, 72, "McpToolset 管连接与目录", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "discover：" + rows["discover"]["handshake"] + "；auto-legacy：" + rows["auto-legacy"]["handshake"], 15, "#475569")
    body += text(240, 512, "close：子进程回收 = " + rows["close"]["reaped"], 15, "#475569")
    right = [
        ("注解决定框架怎样对待", ["readOnlyHint → 只读，可以重试、并发", "没有注解 → 非幂等，不重试"], "#b45309"),
        ("服务器说的话不是授权", ["写操作按宿主的名单要人批准", "同名工具要加前缀"], "#0f766e"),
        ("自称只读的写", ["批准一次，超时后被重试两次", "三次写入全部落地"], "#b91c1c"),
    ]
    body += text(720, 72, "宿主决定信不信", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "write-timeout：写入 " + rows["write-timeout"]["lines"] + " 行（结果未知，不重试）", 15, "#475569")
    body += text(720, 512, "lying-hint：写入 " + rows["lying-hint"]["lines"] + " 行（自称只读，被重试）", 15, "#475569")
    save("r19-mcp-trust.svg", "McpToolset 管连接与目录，宿主决定信不信",
         "左边是 McpToolset 负责的部分：三种握手模式及其回退规则、带上限的工具目录发现与坏工具的跳过、关闭时回收子进程；右边是宿主要自己把关的部分：注解决定副作用和能不能重试，写操作按宿主自己的名单要人批准，同名工具要加前缀，自称只读的写工具批准一次却在超时后被重试、三次写入全部落地。", 540, body)


def p04(root, text, panel, arrow, save):
    rows = evidence(root, "P04")
    left = [
        ("急停（GovernanceControl）", ["状态在控制面，每 100 毫秒镜像一次", "下一次调用前生效，正在跑的工具做完"], "#2563eb"),
        ("控制面失联", ["超过 500 毫秒读不到状态", "失败即关闭：governance.stale"], "#b91c1c"),
        ("审计（AuditTrail + 签名日志）", ["写不进去：Block 拒绝动作", "改一条记录：离线验证失败"], "#7c3aed"),
    ]
    body = text(240, 72, "运行时：能停下，能留痕", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
    body += text(240, 488, "freeze-mid-run：工具读了 " + rows["freeze-mid-run"]["reads"] + " 次，下一次模型调用被拒", 15, "#475569")
    body += text(240, 512, "audit-verify：改过以后 valid=" + rows["audit-verify"]["tampered_valid"], 15, "#475569")
    right = [
        ("旧程序遇到新表结构", ["启动时 migrate() 拒绝", "回退要另写反向迁移"], "#b45309"),
        ("应用迁移", ["提交前失败：连同 ALTER TABLE 回滚", "重跑一次升级，再跑不重复"], "#0f766e"),
        ("备份恢复到另一个集群", ["备份之后的提交缺失", "截断的备份恢复失败，目标库为空"], "#b91c1c"),
    ]
    body += text(720, 72, "数据库：能升级，能恢复", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "backup-restore：s1 " + rows["backup-restore"]["s1"].replace("_events", " 个事件") + "，s2 " + rows["backup-restore"]["s2"].replace("missing", "不存在"), 15, "#475569")
    body += text(720, 512, "corrupt-backup：目标库 " + rows["corrupt-backup"]["tables_in_target"] + " 张表", 15, "#475569")
    save("p04-stop-trace-recover.svg", "能停下、能留痕、能升级、能恢复",
         "左边是运行时的止损与留痕：急停开关的状态在控制面数据库里，每个进程每 100 毫秒镜像一次，冻结在下一次模型调用前生效，正在跑的工具会做完，控制面失联超过 500 毫秒失败即关闭；审计写不进去时 Block 模式拒绝动作，签名审计日志被改一条，离线验证就失败。右边是数据库演练：旧程序遇到更新的表结构拒绝启动，应用迁移在提交前失败整体回滚，备份恢复到另一个集群后备份之后的提交缺失，截断的备份恢复失败、目标库为空。", 540, body)


def p05(root, text, panel, arrow, save):
    rows = evidence(root, "P05")
    left = [
        ("准备：冻结合同", ["读输入，记下期望的三个字段", "输入缺失或不能解析就交给人"], "#2563eb"),
        ("执行循环（LoopAgent）", ["执行者写，验收者重读真实文件", "满足 / 受阻 / 停滞就停，轮数有上限"], "#0f766e"),
        ("外层再验收一次", ["不管循环怎样结束", "满足才算完成，否则写交接记录"], "#b45309"),
    ]
    body = text(240, 72, "应用的固定步骤，框架的循环", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "false-final：执行者两次说完成，" + rows["false-final"]["outcome"].replace("satisfied", "第二次才满足"), 15, "#475569")
    body += text(240, 512, "continue-budget：累计模型调用 " + rows["continue-budget"]["model_calls"] + " 次后交接", 15, "#475569")
    right = [
        ("预算默认按运行算", ["RunBudget 默认每次运行从零开始", "继续时应用另记累计额度"], "#7c3aed"),
        ("目标引擎（Beta）", ["until 命令退出码 0 就算完成", "评分模型说通过也算完成"], "#0f766e"),
        ("完成只和检查一样可靠", ["宽松的评分模型放过了错的总计", "独立验收仍然需要"], "#b91c1c"),
    ]
    body += text(720, 72, "继续与完成由谁说了算", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "goal-until-pass：" + rows["goal-until-pass"]["outcome"] + "，独立验收 " + rows["goal-until-pass"]["accepted"], 15, "#475569")
    body += text(720, 512, "goal-rubric-fooled：" + rows["goal-rubric-fooled"]["outcome"] + "，独立验收 " + rows["goal-rubric-fooled"]["accepted"], 15, "#475569")
    save("p05-outer-steps.svg", "应用的固定步骤与框架的执行循环",
         "左边是应用的固定步骤：准备时冻结合同，中间的执行循环交给 LoopAgent（执行者写、验收者重读真实文件，满足、受阻或停滞就停，轮数有上限），循环结束后外层再独立验收一次，满足才算完成，否则写交接记录；右边是继续与完成由谁说了算：运行预算默认每次运行从零开始，继续时应用另记累计额度；目标引擎按 until 命令或评分模型判断完成，宽松的评分模型会放过错的报告，独立验收仍然需要。", 540, body)


def r20(root, text, panel, arrow, save):
    rows = evidence(root, "R20")
    left = [
        ("入队与认领（SqliteRunStore）", ["同一触发器提交两次，只入队一次", "worker-a 认领：租约与纪元"], "#2563eb"),
        ("Runner 组装的父 Agent", ["MCP 读 README → 审查者独立核对", "写报告：要批准、写前查纪元"], "#0f766e"),
        ("应用验收与终态", ["看报告字节、审查结论、写入回执", "通过才在运行队列里提交完成"], "#b45309"),
    ]
    body = text(240, 72, "一个任务走完整条路", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "normal：" + rows["normal"]["state"] + "；mcp-retry：MCP 收到 " + rows["mcp-retry"]["mcp_calls"] + " 次", 15, "#475569")
    body += text(240, 512, "tampered-source：审查拦下，报告 " + rows["tampered-source"]["report"].replace("no", "没写"), 15, "#475569")
    right = [
        ("共用预算", ["审查者的模型调用记在父 Agent 的账上", "model-budget：审查者被拦，整轮停下"], "#7c3aed"),
        ("写了，却不算完成", ["post-write-failure：文件在，验收不过", "terminal-save-failed：验收过，终态没提交"], "#b91c1c"),
        ("接缝上的空档", ["丢了租约的工作者：不写、不能提交", "批准后的写中途退出：恢复看不到它"], "#0f766e"),
    ]
    body += text(720, 72, "接缝处的故障", 18, "#b91c1c", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "stale-owner：运行仍是 " + rows["stale-owner"]["state"] + "（worker-b 持有）", 15, "#475569")
    body += text(720, 512, "crash-in-write：恢复补了 " + rows["crash-in-write"]["recovered"] + " 个调用，靠对账完成", 15, "#475569")
    save("r20-integration.svg", "一个任务走完整条路，故障出在接缝",
         "左边是一个任务走完整条路：触发器提交两次只入队一次，工作者认领后在 git worktree 里运行；Runner 组装的父 Agent 用 MCP 读 README，交给审查子 Agent 独立核对，写报告要批准、写前检查纪元；应用看报告字节、审查结论和写入回执，通过才在运行队列里提交完成。右边是接缝处的故障：审查者的模型调用记在父 Agent 的预算上，预算用完整轮停下；写后检查失败时文件在但验收不过，终态提交失败时验收通过但运行没完成；丢了租约的工作者不写也不能提交；批准后恢复执行的写在中途退出，恢复时看不到这次调用，只能靠对账。", 540, body)


def p01(root, text, panel, arrow, save):
    rows = evidence(root, "P01")
    left = [
        ("会话事件（PostgresSessionService）", ["每个事件一产生就写进去", "新进程按事件重建对话"], "#2563eb"),
        ("动作账本（PostgresActionLedger）", ["非幂等工具执行前后各记一笔", "恢复时按它回答没有结果的调用"], "#b45309"),
        ("检查点与队列", ["图每一步一个检查点，按版本拒绝旧写", "队列认领用 SKIP LOCKED"], "#0f766e"),
    ]
    body = text(240, 72, "一次运行写进 PostgreSQL 的东西", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
    body += text(240, 488, "turn-resume：事件 " + rows["turn-resume"]["events"] + "，新进程的请求带着 " + rows["turn-resume"]["second_turn_saw_results"] + " 个旧结果", 15, "#475569")
    body += text(240, 512, "db-restart：immediate stop 前后事件 " + rows["db-restart"]["events_before"] + " → " + rows["db-restart"]["events_after"], 15, "#475569")
    right = [
        ("工具前 / 工具中退出", ["都只留下没有结果的调用", "恢复回答 " + rows["crash-in-tool"]["recovered"] + "，分不出做没做"], "#b91c1c"),
        ("工具后退出", ["账本已有完成记录", "恢复回答 " + rows["crash-after-tool"]["recovered"] + "，只带摘要"], "#7c3aed"),
        ("并发", ["两个进程恢复同一暂停：保存时一个被拒", "三个工作者认领一个任务：" + rows["claim-race"]["claimed"] + " 个拿到"], "#0f766e"),
    ]
    body += text(720, 72, "退出与并发的窗口", 18, "#b91c1c", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "restart-mid-turn：数据库停在工具之后，结果写不进会话", 15, "#475569")
    body += text(720, 512, "migrate-race：4 个进程同时建表，" + rows["migrate-race"]["migrated"] + " 个成功", 15, "#475569")
    save("p01-state-and-windows.svg", "写进数据库的东西，与退出、并发的窗口",
         "左边是一次 Agent 运行写进 PostgreSQL 的东西：每个事件一产生就写进会话，非幂等工具执行前后写进动作账本，图每一步写一个检查点；右边是几个退出与并发窗口：工具前和工具中退出都只留下没有结果的调用，恢复时回答 outcome_unknown，工具后退出账本已有完成记录，回答 already_succeeded；两个进程同时恢复同一个暂停，保存时一个被拒；三个工作者认领一个任务，只有一个拿到；immediate stop 之后，已提交的事件和检查点都在。", 540, body)


def p02(root, text, panel, arrow, save):
    rows = evidence(root, "P02")
    left = [
        ("agent.sqlite（框架）", ["会话事件：调用与结果", "动作账本：同一次调用最多执行一次"], "#2563eb"),
        ("agent.sqlite（应用的 Outbox）", ["意图与稳定的操作身份", "发送前 unknown → 核对回执 → 完成"], "#b45309"),
        ("provider.sqlite（工单服务）", ["一个事务里查键、建工单、存回执", "键保留 100 个时刻"], "#0f766e"),
    ]
    body = text(240, 72, "两个持久化世界，没有共同的事务", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
    body += text(240, 488, "concurrent-provider：4 个进程同时创建，工单 " + rows["concurrent-provider"]["tickets"] + " 张", 15, "#475569")
    body += text(240, 512, "reconcile：服务已提交、回执丢了，对账查回，工单 " + rows["reconcile"]["tickets"] + " 张", 15, "#475569")
    right = [
        ("重发用哪个身份", ["框架的幂等键每轮都变：工单 " + rows["call-key-retry"]["tickets"] + " 张", "Outbox 里的业务身份：工单 " + rows["business-key-retry"]["tickets"] + " 张"], "#7c3aed"),
        ("可以重发", ["查不到，服务按键去重，还在期限内", "before-send：用原身份重发，工单 " + rows["before-send"]["tickets"] + " 张"], "#0f766e"),
        ("必须停下", ["键过期再发：工单 " + rows["expired-key-unsafe"]["tickets"] + " 张", "服务不去重、查到多张：保持 unknown"], "#b91c1c"),
    ]
    body += text(720, 72, "什么时候能重发", 18, "#7c3aed", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "after-tool：框架答 " + rows["after-tool"]["recovered"] + "，回执在 Outbox", 15, "#475569")
    body += text(720, 512, "retry-budget：发了 3 次以后不再发，外部 " + rows["retry-budget"]["tickets"] + " 张", 15, "#475569")
    save("p02-two-worlds.svg", "两个持久化世界与重发的判断",
         "左边是两个持久化世界：agent.sqlite 里有框架的会话事件和动作账本、应用的 Outbox，provider.sqlite 里是工单服务的工单、键和调用记录，两边没有一个事务能同时覆盖；右边是重发的判断：框架的幂等键每轮运行都变，重发建了第二张工单，业务身份跨重试稳定，服务认出同一件事；对账查到唯一结果就完成，查不到且服务按键去重、在期限内才重发，键过期、服务不去重、查到多张都要停下。", 540, body)


def p03(root, text, panel, arrow, save):
    rows = evidence(root, "P03")
    left = [
        ("DeepSeekClient（框架）", ["重试 429、5xx 与响应头超时，默认 3 次", "截断、坏用量、超大正文、模型名照收"], "#2563eb"),
        ("应用的检查（包在客户端外）", ["整次调用有期限；截断、过滤算失败", "对不上的用量记为未知；预算限工具与成本"], "#b45309"),
        ("宿主执行工具", ["坏参数不执行，未知工具回报错误", "路径越界由工具自己拒绝"], "#0f766e"),
    ]
    body = text(240, 72, "协议：一次调用经过的三层", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "http429：" + rows["http429"]["http"] + " 次 HTTP 才报错", 15, "#475569")
    body += text(240, 512, "truncated：结束于 " + rows["truncated"]["stop"] + "，回答是半截 JSON", 15, "#475569")
    right = [
        ("Evaluator（adk-eval）", ["工具轨迹与回答逐字比较", "好策略 " + rows["eval-good"]["passed"] + "，坏策略 " + rows["eval-bad"]["passed"]], "#7c3aed"),
        ("文本相似度不懂结构", ["换个排版的正确答案 " + rows["eval-similarity"]["exact_pretty"], "差一点的错答案 Jaccard " + rows["eval-similarity"]["jaccard_near"]], "#b91c1c"),
        ("A/B 只有 4 个用例", ["全胜也 p=" + rows["eval-ab"]["p"] + "，不显著", "出错的用例从配对里消失"], "#0f766e"),
    ]
    body += text(720, 72, "质量：答对了吗，比得出高下吗", 18, "#7c3aed", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "eval-runs：injection 在三遍里错了一遍", 15, "#475569")
    body += text(720, 512, "eval-usage：没报用量，CostTracker 记 " + rows["eval-usage"]["tokens"] + " 个 token", 15, "#475569")
    save("p03-protocol-and-eval.svg", "框架接住了什么、应用补什么，评估能说明什么",
         "左边是一次模型调用经过的三层：DeepSeekClient 重试 429、5xx 和响应头超时，截断、坏用量、超大正文和不同的模型名照收；应用在客户端外补上整次调用的期限，把截断和过滤算作失败，把对不上的用量记为未知，用运行预算限制工具调用和成本；宿主执行工具时，坏参数不执行，未知工具和越界路径回报错误。右边是质量评估：Evaluator 按工具轨迹和逐字回答判分，好策略全部通过、坏策略只通过一项；文本相似度不懂结构，换个排版的正确答案全部不通过，差一点的错答案在 Jaccard 下全部通过；四个用例的 A/B 即使全胜也不显著，出错的用例会从配对里消失。", 540, body)


def p06(root, text, panel, arrow, save):
    rows = evidence(root, "P06")
    body = panel(45, 90, 870, 120, '外层：修改产生改进的方法（研究概念）', ['候选如何生成 · 失败如何诊断 · 搜索额度如何分配'], '#b45309')
    body += arrow('M480 210 V257')
    body += panel(95, 265, 770, 150, '内层：选择更好的任务策略（本章已运行）', ['有限候选 → 开发 / 验证评分 → 接受或拒绝', '固定门控、固定预算，保留版本谱系'], '#0f766e')
    body += arrow('M865 340 H910 V470 H480 V490')
    body += panel(95, 500, 770, 110, '宿主边界：独立验收与发布', ['评分合同与权限不由本轮候选改写'])
    body += text(480, 655, '图为概念分层；本实验没有运行外层元改进。', 19, '#475569')
    save('p06-improvement-levels.svg', '任务变好，与更会寻找改进，是两个层次', '外层修改改进方法，内层修改任务策略，宿主维护独立验收与发布。', 695, body)

    left = [
        ("提案先过结构检查", ["父修订一致 · 评分器未变", "权限不扩大 · 额度还有"], "#2563eb"),
        ("Evaluator 判分（扣一次额度）", ["开发集不退步，验证集严格提高", "逐题对照发布基线：原来对的不能错"], "#0f766e"),
        ("发布与回滚", ["新修订写成不可覆盖的文件", "CURRENT 指向它；告警时指回修订 0"], "#b45309"),
    ]
    body = text(240, 72, "应用的晋升门（框架只给判分工具）", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "normal：发布 " + rows["normal"]["deployed"] + "，测试集 " + rows["normal"]["test"], 15, "#475569")
    body += text(240, 512, "rollback：回到 " + rows["rollback"]["deployed"] + "，测试集 " + rows["rollback"]["test"], 15, "#475569")
    right = [
        ("开发集满分的 Memorize", ["验证集 1/4，被拒", "PromptOptimizer 只看开发集，选中了它"], "#b91c1c"),
        ("总分更好的 NoNegative", ["开发 3/4、验证 3/4，总分过门", "BaselineStore 发现两道旧题变错，被拒"], "#7c3aed"),
        ("显著性当发布门", ["验证集只有 4 题", "Robust 三胜一平，p=" + rows["ab-gate"]["p"] + "，永远不显著"], "#0f766e"),
    ]
    body += text(720, 72, "分数会骗人的三个地方", 18, "#b91c1c", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "evaluator-tamper / permission / budget：判分 0 次", 15, "#475569")
    body += text(720, 512, "optimizer-overfit：选中 " + rows["optimizer-overfit"]["chosen"] + "，验证集 " + rows["optimizer-overfit"]["val"], 15, "#475569")
    save("p06-gate-and-release.svg", "晋升门、发布与分数的陷阱",
         "左边是应用的晋升门：提案先过结构检查（父修订一致、评分器未变、权限不扩大、额度还有），再由 Evaluator 判分并扣一次额度，要求开发集不退步、验证集严格提高，并逐题对照发布基线；通过后写成不可覆盖的新修订，CURRENT 指向它，告警时指回修订 0。右边是分数会骗人的三个地方：开发集满分的 Memorize 在验证集只有 1/4，只看开发集的 PromptOptimizer 却选中了它；总分更好的 NoNegative 弄坏了两道原来对的题，被基线检查拒绝；验证集只有 4 题时，用显著性当发布门永远不会通过。", 540, body)


def generate(root, text, panel, arrow, save, lesson=None):
    for name, draw in {"R19": r19, "R20": r20, "P01": p01, "P02": p02, "P03": p03, "P04": p04, "P05": p05, "P06": p06}.items():
        if lesson in (None, name):
            draw(root, text, panel, arrow, save)
