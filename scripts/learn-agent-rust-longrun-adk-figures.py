"""Parts six and seven (long-running work and teams) diagrams for chapters migrated to ADK-Rust 3.0,
generated from verified evidence (scripts/data/learn-agent-rust/r1x-results.json)."""
import hashlib
import json

SLUGS = {"R11": "error-recovery", "R12": "task-system", "R13": "background-tasks", "R14": "scheduling", "R15": "agent-teams", "R16": "team-protocols", "R17": "autonomous-workers", "R18": "worktree-isolation"}


def evidence(root, lesson):
    data = json.loads((root / f"scripts/data/learn-agent-rust/{lesson.lower()}-results.json").read_text())
    package = root / "docs/public/learn-agent-rust/code" / SLUGS[lesson]
    for filename, expected in data["source_sha256"].items():
        source = package / filename if (package / filename).exists() else root / "scripts" / filename
        if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Stale {lesson} evidence; run verify-agent-longrun-adk.py --lesson {lesson}")
    return {r["name"]: r for r in data["scenarios"]}


def r11(root, text, panel, arrow, save):
    rows = evidence(root, "R11")
    left = [
        ("工具调用失败", ["看错误类别：会不会自己消失", "看工具副作用：能不能再做一次"], "#2563eb"),
        ("都成立：按退避重试", ["一次调用内最多再试 2 次", "模型只看到一个结果"], "#0f766e"),
        ("非幂等调用超时：结果未知", ["outcome_unknown：可能已经生效", "先核对，不重做"], "#b45309"),
    ]
    body = text(240, 72, "一次调用的恢复路径", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "transient：执行 " + rows["transient"]["executions"] + " 次，结果 1 个", 15, "#475569")
    body += text(240, 512, "timeout-unknown：日志 " + rows["timeout-unknown"]["log_lines"] + " 行，不再追加", 15, "#475569")
    right = [
        ("框架让重试停下", ["重试次数、熔断（一次运行内）", "RunBudget 数逻辑调用，不数重试"], "#0f766e"),
        ("模型自己失败", ["FallbackLlm 换备用模型", "拒答、空回答以错误结束运行"], "#7c3aed"),
        ("仍归应用", ["工具的 Retry-After、截止时间", "跨运行的账本、结果未知的对账"], "#b91c1c"),
    ]
    body += text(720, 72, "停下的限制与应用的责任", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "budget：限 1 次调用，执行 " + rows["budget"]["executions"] + " 次照常完成", 15, "#475569")
    waited = "是" if rows["retry-after"]["waited_retry_after"] == "yes" else "否"
    body += text(720, 512, "retry-after：等够 5 秒了吗？" + waited, 15, "#475569")
    save("r11-recovery-flow.svg", "一次调用的恢复路径与让重试停下的限制",
         "左边是一次工具调用的恢复路径：先看错误类别和工具副作用，可以重试的按退避再试，非幂等调用超时报告结果未知；右边是让重试停下的几道限制（重试次数、熔断、运行预算）、模型自己失败时的回退与报错，以及仍归应用处理的工具 Retry-After、截止时间与对账。", 540, body)


def r12(root, text, panel, arrow, save):
    rows = evidence(root, "R12")
    left = [
        ("业务任务板（应用）", ["任务、依赖；拒绝环", "tasks.json，写临时文件再改名"], "#2563eb"),
        ("推进：先同步，再入队", ["从运行队列同步结束的运行", "依赖都完成的任务才入队"], "#0f766e"),
    ]
    body = text(240, 72, "应用：要做什么、谁依赖谁", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += arrow("M450 270 H508")
    body += text(240, 360, "chain：" + rows["chain"]["board"].strip("[]"), 15, "#475569")
    body += text(240, 384, "advance-crash：任务板少存一次，从队列同步回来", 15, "#475569")
    right = [
        ("运行队列（SqliteRunStore）", ["幂等键：同一件事一个运行", "并发键：同一资源一次一个"], "#b45309"),
        ("认领、租约、纪元", ["租约过期才接管，旧纪元被拒", "可重试失败、max_attempts、取消"], "#7c3aed"),
    ]
    body += text(720, 72, "框架：由谁做、做到第几次", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M720 {} V{}".format(y - 18, y - 2))
    body += text(720, 360, "crash-recovery：" + rows["crash-recovery"]["runs"].strip("[]") + "，旧纪元 " + rows["crash-recovery"]["late_finish"], 15, "#475569")
    body += text(720, 384, "duplicate-submit：" + rows["duplicate-submit"]["runs"].strip("[]"), 15, "#475569")
    save("r12-two-layers.svg", "业务任务板与运行队列",
         "左边是业务任务板：任务、依赖与环检查，推进时先从运行队列同步再入队；右边是运行队列：幂等键、并发键、认领与租约、可重试失败、取消，以及租约过期后的接管与旧纪元被拒。", 420, body)


def r13(root, text, panel, arrow, save):
    rows = evidence(root, "R13")
    left = [
        ("提交：入队立即返回", ["客户端拿到运行 ID", "状态 queued，还没人做"], "#2563eb"),
        ("工作者认领，交给 Agent", ["每 10 秒心跳续租", "回答写进运行结果"], "#0f766e"),
        ("取消是一个请求", ["排队中：直接取消", "执行中：下一次心跳才中断"], "#b45309"),
    ]
    body = text(240, 72, "一次后台运行", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "cancel-running：" + rows["cancel-running"]["runs"].strip("[]") + "，扫描没做完", 15, "#475569")
    body += text(240, 512, "capacity：同时最多 " + rows["capacity"]["peak"] + " 个", 15, "#475569")
    right = [
        ("平稳关闭（shutdown）", ["不再认领，等正在做的做完", "之后提交的留在队列里"], "#0f766e"),
        ("崩溃（abort）", ["尝试被丢掉，什么都不写", "租约过期前别人认领不到"], "#b91c1c"),
        ("另一个工作者接管", ["接着原来的会话做", "没结果的写操作答成结果未知"], "#7c3aed"),
    ]
    body += text(720, 72, "工作者的边界", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
        if index == 2:
            body += arrow("M720 {} V{}".format(y - 18, y - 2))
    body += text(720, 488, "crash-resume：" + rows["crash-resume"]["runs"].strip("[]"), 15, "#475569")
    body += text(720, 512, "扫描开始 " + rows["crash-resume"]["scans_started"] + " 次，没有重做", 15, "#475569")
    save("r13-worker-lifecycle.svg", "一次后台运行与工作者的边界",
         "左边是一次后台运行的生命周期：入队立即返回、工作者认领并交给 Agent、心跳续租、完成或取消；右边是工作者的边界：平稳关闭、崩溃，以及租约过期后由另一个工作者接管，没有结果的写操作答成结果未知。", 540, body)


def r14(root, text, panel, arrow, save):
    rows = evidence(root, "R14")
    left = [
        ("规划：错过了补几次", ["从到期时刻到现在，按策略挑", "Skip 宽限内 / FireOnce / CatchUp(n)"], "#2563eb"),
        ("入队：每个时刻一个运行", ["幂等键 schedule:{id}:{时刻}", "已存在、被并发键拒绝都只计数"], "#0f766e"),
        ("推进：比较修订号", ["读到的修订号还在才写下一次时刻", "否则这个副本放弃"], "#b45309"),
    ]
    body = text(240, 72, "DurableScheduler 的一次 tick", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "missed-catch-up：" + rows["missed-catch-up"]["fired"].strip("[]"), 15, "#475569")
    body += text(240, 512, "missed-skip：没有入队，下一次 " + rows["missed-skip"]["next"], 15, "#475569")
    right = [
        ("入队后、推进前崩溃", ["下次 tick 算出同一时刻", "入队拿到已有的运行，只推进"], "#0f766e"),
        ("两个副本、重启时再注册", ["慢的副本推进失败", "相同定义的 upsert 什么都不改"], "#7c3aed"),
        ("夏令时", ["跳过的 2:30 当天不触发", "重复的 1:30 只触发第一次"], "#b91c1c"),
    ]
    body += text(720, 72, "为什么不会多入队、也不漏", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "crash-before-advance：" + rows["crash-before-advance"]["fired"].strip("[]"), 15, "#475569")
    body += text(720, 512, "dst-fold：" + rows["dst-fold"]["fired"].strip("[]"), 15, "#475569")
    save("r14-scheduler-tick.svg", "一次调度 tick 与不会多入队的几种情形",
         "左边是 DurableScheduler 的一次 tick：按错过触发的策略规划要触发的时刻，每个时刻用“调度 + 时刻”的幂等键入队一个运行，再按修订号推进调度；右边是入队后推进前崩溃、两个副本争着推进、重启时再注册、夏令时缺失与重复的时刻这几种情形下，为什么不会多入队、也不会漏掉。", 540, body)


def r17(root, text, panel, arrow, save):
    rows = evidence(root, "R17")
    left = [
        ("认领：一次只给一个进程", ["同一个 SQLite 运行队列", "认领时纪元加一"], "#2563eb"),
        ("心跳续租", ["每 租约/3 续一次", "活着的执行者别人认领不走"], "#0f766e"),
        ("被杀或卡住：租约过期", ["别的进程接管，纪元 +1", "没结果的调用答成结果未知"], "#b45309"),
    ]
    body = text(240, 72, "框架管的：认领、续租、接管", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "race：" + rows["race"]["runs"].strip("[]") + "，四个进程只有一个认领到", 15, "#475569")
    body += text(240, 512, "kill-takeover：" + rows["kill-takeover"]["runs"].strip("[]"), 15, "#475569")
    right = [
        ("卡住的旧执行者醒来", ["会话事件、运行队列：框架挡住", "工具里已经发出的写：照样落地"], "#b91c1c"),
        ("应用资源用 LeaseStore", ["每次授予纪元加一", "旧持有者续租被拒"], "#7c3aed"),
        ("写入端认纪元", ["记下见过的最大纪元", "比它小的写入一律拒绝"], "#0f766e"),
    ]
    body += text(720, 72, "旧执行者醒来：谁来挡它的写", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M720 {} V{}".format(y - 18, y - 2))
    body += text(720, 488, "stall-fenced：旧执行者的文件写入落地 = " + rows["stall-fenced"]["late_write"], 15, "#475569")
    body += text(720, 512, "lease-takeover：报告停在 " + rows["lease-takeover"]["report"], 15, "#475569")
    save("r17-fenced-ownership.svg", "认领与接管，以及旧执行者醒来以后的写",
         "左边是多个工作者进程共用一个运行队列：一次只有一个进程认领到，心跳续租，被杀或卡住后租约过期由别的进程接管，没有结果的调用答成结果未知；右边是卡住的旧执行者醒来以后，会话事件和运行队列的写被框架挡住，但工具里已经发出的文件写入照样落地，所以应用资源用 LeaseStore 的纪元，由写入端拒绝旧纪元。", 540, body)


def r15(root, text, panel, arrow, save):
    rows = evidence(root, "R15")
    left = [
        ("隔离（本章团队设的）", ["只收到委派请求", "不给状态"], "#2563eb"),
        ("隔离 + 最近 n 条历史", ["复制 lead 已完成的对话，截最后 n 条", "委派请求顶替用户这一轮的话"], "#0f766e"),
        ("共享 + 只给 repo 状态", ["状态键挡住了令牌", "历史里那句话照样带过去"], "#b91c1c"),
    ]
    body = text(240, 72, "队友看得到什么（委派边的读）", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
    body += text(240, 488, "isolated：" + rows["isolated"]["saw"].strip("[]") + "，last-two：" + rows["last-two"]["saw"].strip("[]"), 15, "#475569")
    body += text(240, 512, "shared-scoped：" + rows["shared-scoped"]["saw"].strip("[]"), 15, "#475569")
    right = [
        ("委派结束时合并", ["只许写回 finding_自己", "多写一个键：整个委派失败"], "#0f766e"),
        ("转发事件（另一条路）", ["队友写的状态跟着事件过去", "Runner 直接写进 lead 的会话"], "#b91c1c"),
        ("应用补的插件", ["去掉转发事件上的状态", "写回只剩合并这一条路"], "#7c3aed"),
    ]
    body += text(720, 72, "队友能改什么（委派边的写）", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "write-scope：写进 " + rows["write-scope"]["written"], 15, "#475569")
    body += text(720, 512, "write-scope-guarded：写进 " + rows["write-scope-guarded"]["written"], 15, "#475569")
    save("r15-edge-boundaries.svg", "委派边的读与写",
         "左边是一条委派边决定队友看得到什么：隔离时只有请求，带最近几条历史时复制 lead 已完成的对话，共享且只给 repo 状态时令牌状态被挡住但历史里那句话照样带过去；右边是队友能改什么：委派结束时合并只许写回自己的键，但转发事件带着队友写的状态被直接写进 lead 的会话，应用用插件去掉转发事件上的状态。", 540, body)


def r16(root, text, panel, arrow, save):
    rows = evidence(root, "R16")
    left = [
        ("委派要人批准", ["调用先挂起，审批人按指纹决定", "要由同一个起点的那一轮恢复"], "#2563eb"),
        ("失败：重试，再换备用", ["retryThenFallback", "连续失败到阈值就熔断"], "#0f766e"),
        ("超时：结果未知", ["调用方截断整次委派", "不重试，也不换人"], "#b45309"),
    ]
    body = text(240, 72, "框架这一层：写在委派边上", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
    body += text(240, 488, "approval-required：core 执行 " + rows["approval-required"]["core_runs"] + " 次；从 lead 恢复：被拒", 15, "#475569")
    body += text(240, 512, "retry-fallback：core 失败 " + rows["retry-fallback"]["core_runs"] + " 次后由 core_backup 回答", 15, "#475569")
    right = [
        ("带编号的请求", ["core 提交计划 → req-1", "有界邮箱，满了整件事不算数"], "#7c3aed"),
        ("回复要对上", ["编号存在、还在等回复", "回复人是请求指定的人（框架给的身份）"], "#0f766e"),
        ("写入点再核对一次", ["有批准、批准的是现在的计划", "没过期、没用过"], "#b91c1c"),
    ]
    body += text(720, 72, "应用这一层：本章自己的协议", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M720 {} V{}".format(y - 18, y - 2))
    body += text(720, 488, "protocol：写入 " + rows["protocol"]["written"] + "；changed-plan：写入 " + rows["changed-plan"]["written"], 15, "#475569")
    body += text(720, 512, "expired：写入 " + rows["expired"]["written"] + "；wrong-responder：写入 " + rows["wrong-responder"]["written"], 15, "#475569")
    save("r16-two-layers.svg", "框架的委派边策略与应用的协作协议",
         "左边是框架这一层，写在委派边上：委派要人批准（要由同一个起点的那一轮恢复）、失败时重试再换备用成员并在连续失败后熔断、超时的委派答成结果未知而不重试；右边是本章自己写的协作协议：core 提交带编号的计划请求进入有界邮箱，回复要对上编号和请求指定的人，写入时再核对一次批准、计划、期限，并用掉这份批准。", 540, body)


def r18(root, text, panel, arrow, save):
    rows = evidence(root, "R18")
    left = [
        ("应用：开 worktree 并绑定", ["任务 → 目录 → 分支 → 租约", "目录已存在就拒绝，不覆盖"], "#2563eb"),
        ("Agent：只拿到自己的 DevToolset", ["路径、符号链接越界都拒绝", "只读时没有写工具，bash 关闭"], "#0f766e"),
        ("写之前核对租约", ["工具策略比对纪元", "被接管以后旧执行者写不进"], "#b45309"),
    ]
    body = text(240, 72, "隔离执行（adk-devtools 为 Beta）", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "path-escape：" + rows["path-escape"]["calls"].strip("[]").replace("write_file:", ""), 15, "#475569")
    body += text(240, 512, "stale-lease：" + rows["stale-lease"]["calls"].strip("[]"), 15, "#475569")
    right = [
        ("有没提交的改动", ["保留目录"], "#b91c1c"),
        ("提交了、还没合入", ["保留目录"], "#b45309"),
        ("已经在 main 里", ["删目录，分支保留", "合入时照样可能冲突"], "#0f766e"),
    ]
    body += text(720, 72, "谨慎回收", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M720 {} V{}".format(y - 18, y - 2))
    body += text(720, 488, "dirty：" + rows["dirty"]["retire"] + "，unmerged：" + rows["unmerged"]["retire"], 15, "#475569")
    body += text(720, 512, "accepted：" + rows["accepted"]["retire"] + "，剩下 " + rows["accepted"]["worktrees"].strip("[]"), 15, "#475569")
    save("r18-isolate-and-retire.svg", "隔离执行与谨慎回收",
         "左边是隔离执行：应用为每项任务开一个 git worktree 并绑定目录、分支与租约，已存在的目录拒绝；Agent 只拿到限定在自己目录里的开发工具集，越界、符号链接、只读与 bash 都被挡住；写之前工具策略核对租约纪元。右边是回收检查：有没提交的改动或提交了还没合入都保留目录，已经在 main 里才删目录、保留分支，合入时仍可能冲突。", 540, body)


def generate(root, text, panel, arrow, save, lesson=None):
    for name, draw in {"R11": r11, "R12": r12, "R13": r13, "R14": r14, "R15": r15, "R16": r16, "R17": r17, "R18": r18}.items():
        if lesson in (None, name):
            draw(root, text, panel, arrow, save)
