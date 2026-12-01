"""Part eleven (governed external actions and resident runs, X01–X06) diagrams for chapters on ADK-Rust 3.0,
generated from verified evidence (scripts/data/learn-agent-rust/<lesson>-results.json)."""
import hashlib
import json

SLUGS = {"X01": "sandboxed-execution", "X02": "browser-automation", "X03": "computer-use", "X04": "agent-protocols", "X05": "resident-agents", "X06": "coding-harness"}


def evidence(root, lesson):
    data = json.loads((root / f"scripts/data/learn-agent-rust/{lesson.lower()}-results.json").read_text())
    package = root / "docs/public/learn-agent-rust/code" / SLUGS[lesson]
    for filename, expected in data["source_sha256"].items():
        source = package / filename if (package / filename).exists() else root / "scripts" / filename
        if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Stale {lesson} evidence; run verify-agent-frontier-adk.py --lesson {lesson}")
    return {r["name"]: r for r in data["scenarios"]}


def x01(root, text, panel, arrow, save):
    rows = evidence(root, "X01")
    left = [
        ("ProcessBackend", ["管：清空环境、超时杀整个进程组、输出截到 1 MB", "不管：文件和网络"], "#2563eb"),
        ("加上操作系统强制", ["bubblewrap / Seatbelt：网络、写入、读取", "策略按平台写；Linux 上读限制随网络模式变"], "#0f766e"),
        ("WasmBackend", ["进程内执行：内存上限、epoch 超时", "没有 WASI 文件与网络"], "#7c3aed"),
    ]
    body = text(240, 72, "后端决定代码碰得到什么", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "plain-process：密钥 " + rows["plain-process"]["secret"] + "，回环 " + rows["plain-process"]["loopback"], 15, "#475569")
    body += text(240, 512, "enforced-files：写外面 " + rows["enforced-files"]["outside"] + "，密钥 " + rows["enforced-files"]["secret"], 15, "#475569")
    right = [
        ("按文字审查代码", ["出现 curl 就拒绝", "把名字拆开就看不出来，只能靠隔离"], "#b45309"),
        ("失败也是普通结果", ["超时、内存超限都以 Ok(JSON) 返回", "调用算成功，要读结果里的 status"], "#b91c1c"),
        ("急停与运行预算", ["冻结时中途结束，后台子进程可能留下", "超时裁到预算剩余的墙钟时间"], "#0f766e"),
    ]
    body += text(720, 72, "宿主仍要自己把关", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "text-policy：第一次 " + rows["text-policy"]["first"] + "，改写后回环 " + rows["text-policy"]["loopback"], 15, "#475569")
    body += text(720, 512, "timeout-kills-group：工具状态 " + rows["timeout-kills-group"]["tool_status"] + "，后台文件 " + rows["timeout-kills-group"]["leaked"], 15, "#475569")
    save("x01-sandbox-layers.svg", "后端决定代码碰得到什么，宿主仍要自己把关",
         "左边是三种执行后端各自强制的边界：ProcessBackend 只清空环境、超时时杀掉整个进程组、把输出截到 1 MB，不限制文件和网络；加上操作系统强制（Linux 上是 bubblewrap，macOS 上是 Seatbelt）以后才限制网络、写入和读取，策略要按平台写，Linux 上的读限制还随网络模式改变；WasmBackend 在进程内执行模块，有内存上限和 epoch 超时，没有文件和网络。右边是宿主仍要自己把关的部分：按代码文字审查挡不住改写过的命令，只能靠隔离；超时和内存超限都以普通结果返回，调用算成功，要读结果里的 status 字段；急停会中途结束执行，但只用进程后端时后台子进程会留下，超时会被裁到运行预算剩余的墙钟时间。", 540, body)


def x02(root, text, panel, arrow, save):
    rows = evidence(root, "X02")
    left = [
        ("工具集（档位）", ["Scraping 14 / Minimal 20 / Full 45", "执行脚本、上传文件默认不给"], "#2563eb"),
        ("网址策略", ["导航前：协议、私有地址、解析不到的主机", "导航后：落点是私有地址就换成空白页"], "#0f766e"),
        ("网址来源限制", ["只打开对话里出现过的网址", "排除浏览器工具结果，页面里的网址也不行"], "#7c3aed"),
    ]
    body = text(240, 72, "工具层守住的边界", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "private：浏览器去过 " + rows["private"]["visits"] + " 个网址", 15, "#475569")
    body += text(240, 512, "provenance：订单号送出 = " + rows["provenance"]["order_sent"], 15, "#475569")
    right = [
        ("跳转", ["落点检查在浏览器跳过去之后", "请求已经发出，只挡住内容"], "#b45309"),
        ("网页里的指令", ["正文原样进入工具结果", "模型把订单号拼进公网网址"], "#b91c1c"),
        ("应用代码与会话", ["自己调用会话不经过检查", "崩溃后悄悄重建，页面状态丢失"], "#0f766e"),
    ]
    body += text(720, 72, "工具层管不到的地方", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "injection：订单号送出 = " + rows["injection"]["order_sent"] + "；redirect：浏览器去过 " + rows["redirect"]["visits"] + " 个网址", 15, "#475569")
    body += text(720, 512, "browser-crash：会话数 " + rows["browser-crash"]["sessions"] + "，之后停在 " + rows["browser-crash"]["page_after"], 15, "#475569")
    save("x02-browser-boundaries.svg", "工具层守住的边界，和它管不到的地方",
         "左边是浏览器工具的三个部件：工具集按档位决定交给模型哪些动作，执行 JavaScript 和上传文件都要显式打开；网址策略在导航前拒绝非 http 协议、私有地址和解析不到的主机，导航后再查落点，落点是私有地址就换成空白页；网址来源限制只打开对话里出现过的网址，把浏览器工具自己的结果排除后，页面里写的网址也不能打开。右边是框架管不到的地方：跳转在检查之前已经发出了请求；页面里的指令会被模型照做；应用自己调用浏览器会话不经过检查；浏览器崩溃后会话被悄悄重建，页面状态丢失。", 540, body)


def x03(root, text, panel, arrow, save):
    rows = evidence(root, "X03")
    left = [
        ("观察与预览", ["能力、截图、无障碍树并行观察", "预览给出信封、摘要与策略：执行 / 批准 / 拒绝"], "#2563eb"),
        ("批准", ["图在批准处中断，交出预览", "回填的批准必须带回动作与策略摘要"], "#7c3aed"),
        ("租约、执行、核对", ["唯一的执行节点动手前再查有效期、租约、权限", "执行后重新观察，核对预期状态"], "#0f766e"),
    ]
    body = text(240, 72, "一条固定的流程", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "approval-resume：执行 " + rows["approval-resume"]["executions"] + " 次；approval-wrong-digest：执行 " + rows["approval-wrong-digest"]["executions"] + " 次", 15, "#475569")
    body += text(240, 512, "approval-expired：" + rows["approval-expired"]["ending"], 15, "#475569")
    right = [
        ("三种结局", ["预期状态对上：已核对", "没有声明：已提交未核对；对不上：核对失败"], "#b45309"),
        ("执行前被拒", ["摘要不符、预览被换、过期", "租约不属于自己、缺少权限范围"], "#0f766e"),
        ("执行后才发现", ["回执说的是另一个动作", "图报错，但动作已经发生"], "#b91c1c"),
    ]
    body += text(720, 72, "结局与核对", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "effect-missing：" + rows["effect-missing"]["status"] + "，执行 " + rows["effect-missing"]["executions"] + " 次", 15, "#475569")
    body += text(720, 512, "receipt-mismatch：" + rows["receipt-mismatch"]["ending"] + "，执行 " + rows["receipt-mismatch"]["executions"] + " 次", 15, "#475569")
    save("x03-governed-desktop.svg", "受控桌面动作：一条固定的流程与几种结局",
         "左边是参考图的固定流程：能力、截图、无障碍树三路并行观察，汇合后预览，按策略分成直接执行、要批准、拒绝三条路；批准处中断并交出预览，批准人回填动作摘要与策略摘要；之后取控制租约，唯一的执行节点在动手前再核对有效期、租约、批准与权限范围，最后重新观察核对预期状态。右边是几种结局：预期状态对得上是已核对，没有声明是已提交未核对，对不上是核对失败；摘要不符、预览被换、过期、租约不属于自己、缺少权限都在执行前被拒；回执对不上在执行之后才发现，动作已经发生。", 540, body)


def x04(root, text, panel, arrow, save):
    rows = evidence(root, "X04")
    left = [
        ("发布：A2A 服务", ["回环地址上的名片与 JSON-RPC 端点", "名片公开了指令和工具清单"], "#2563eb"),
        ("调用：RemoteA2aAgent", ["读名片、端点必须同源", "只发请求文字，历史留在本进程"], "#0f766e"),
        ("边界", ["预算、身份不跨进程", "远端失败经 AgentTool 成了成功的文字"], "#b91c1c"),
    ]
    body = text(240, 72, "A2A：跨进程调用 Agent", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "budget-boundary：调用方 " + rows["budget-boundary"]["caller_model_calls"] + " 次，远端 " + rows["budget-boundary"]["remote_model_calls"] + " 次", 15, "#475569")
    body += text(240, 512, "server-down：工具结果 " + rows["server-down"]["tool_result"], 15, "#475569")
    right = [
        ("ACP：编辑器驱动 Agent", ["stdio 上的 JSON-RPC，协商协议 v1", "Agent 的工具确认变成权限请求"], "#7c3aed"),
        ("权限策略", ["默认 DenyAll：一律拒绝", "自定义策略按请求放行"], "#0f766e"),
        ("谁写的描述", ["请求的标题与参数由 Agent 一方填写", "客户端要按自己掌握的事实判断"], "#b45309"),
    ]
    body += text(720, 72, "ACP：权限交回客户端", 18, "#7c3aed", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "acp-deny-default：笔记 " + rows["acp-deny-default"]["notes_lines"] + " 行；acp-allow：笔记 " + rows["acp-allow"]["notes_lines"] + " 行", 15, "#475569")
    body += text(720, 512, "host-refused：别的主机名 " + rows["host-refused"]["other_host"], 15, "#475569")
    save("x04-protocol-boundaries.svg", "跨进程以后，边界上只剩消息",
         "左边是 A2A：服务进程在回环地址上发布 Agent Card 与 JSON-RPC 端点，名片公开了指令和工具清单；协调者用 RemoteA2aAgent 读名片、检查端点同源，再把请求文字发过去；能过边界的只有请求文字，历史、预算与身份留在本进程，远端的失败到了协调者那里变成状态为成功的一段文字。右边是 ACP：编辑器一方起 Agent 进程，Agent 要确认的工具调用变成发给客户端的权限请求，默认拒绝，自定义策略按请求的标题放行；请求的描述由 Agent 一方填写。", 540, body)


def x05(root, text, panel, arrow, save):
    rows = evidence(root, "X05")
    left = [
        ("睡着：spawn 带唤醒集合", ["没有租约，不调用模型", "等时刻、cron、队列、webhook、文件……"], "#2563eb"),
        ("唤醒：按事件键去重", ["同一个键只路由一次", "唤醒原因作为用户消息，内容框成数据"], "#0f766e"),
        ("生命周期", ["kill：变成 cancelled，不再唤醒", "resume：不等事件跑一轮"], "#7c3aed"),
    ]
    body = text(240, 72, "常驻进程", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "duplicate-delivery：模型调用 " + rows["duplicate-delivery"]["model_calls"] + " 次", 15, "#475569")
    body += text(240, 512, "other-source：进程 " + rows["other-source"]["state"], 15, "#475569")
    right = [
        ("急停", ["冻结期间到达的事件不执行", "解冻后照常处理"], "#b91c1c"),
        ("跳过的整点", ["只把最近一个交给策略", "Skip：晚过 60 秒不触发；FireOnce：触发一次"], "#b45309"),
        ("插话", ["送进进行中的一轮", "下一次模型调用时出现，不打断工具"], "#0f766e"),
    ]
    body += text(720, 72, "运维的把手", 18, "#b91c1c", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "cron-skip：调用 " + rows["cron-skip"]["model_calls"] + " 次；cron-fire-once：调用 " + rows["cron-fire-once"]["model_calls"] + " 次", 15, "#475569")
    body += text(720, 512, "steer-mid-turn：插话出现在第 " + rows["steer-mid-turn"]["steering_seen_at_call"] + " 次模型调用", 15, "#475569")
    save("x05-kernel-processes.svg", "常驻进程与运维的把手",
         "左边是常驻进程的生命周期：spawn 时带唤醒集合的进程睡着，没有租约、不调用模型；事件经唤醒路由按事件键去重后唤醒匹配的进程，唤醒原因作为用户消息、事件内容框在数据分隔符里交给模型；kill 让它变成 cancelled，resume 让它不等事件跑一轮。右边是运维的把手：急停期间到达的事件不执行，解冻后照常处理；运行中跳过的整点只把最近一个交给策略，Skip 晚过 60 秒宽限就不触发，FireOnce 触发一次；正在进行的一轮可以被插话，插话在下一次模型调用时作为用户消息出现。", 540, body)


def x06(root, text, panel, arrow, save):
    rows = evidence(root, "X06")
    left = [
        ("工具类别", ["读、编辑、宿主命令、受保护路径……", "来自 harness 自己的登记"], "#2563eb"),
        ("会话的模式", ["只读 / 计划 / 询问 / 自动", "同一份模式表决定放行、询问、拒绝"], "#0f766e"),
        ("常设规则，然后问人", ["规则只能把询问变成放行", "受保护路径、组合命令不能豁免"], "#7c3aed"),
    ]
    body = text(240, 72, "一次工具调用经过的检查点", 18, "#2563eb", True)
    for index, (title, lines, color) in enumerate(left):
        y = 90 + index * 128
        body += panel(30, y, 420, 108, title, lines, color)
        if index:
            body += arrow("M240 {} V{}".format(y - 18, y - 2))
    body += text(240, 488, "read-only：询问 " + rows["read-only"]["prompts"] + " 次；auto-protected：询问 " + rows["auto-protected"]["prompts"] + " 次", 15, "#475569")
    body += text(240, 512, "standing-rule：3 次调用，询问 " + rows["standing-rule"]["prompts"] + " 次", 15, "#475569")
    right = [
        ("模型读过的文件", ["记着读到时的摘要", "文件变了：编辑以过期拒绝"], "#b45309"),
        ("工作区信任", ["绑定在说明文件的内容上", "构建时读一次；改过重新构建就不加载"], "#b91c1c"),
        ("人记住的决定", ["绑定在人、工具、工具声明上", "声明变了，规则作废"], "#0f766e"),
    ]
    body += text(720, 72, "harness 记住的东西", 18, "#b45309", True)
    for index, (title, lines, color) in enumerate(right):
        y = 90 + index * 128
        body += panel(510, y, 420, 108, title, lines, color)
    body += text(720, 488, "stale-edit：改动生效 = " + rows["stale-edit"]["changed"], 15, "#475569")
    body += text(720, 512, "untrusted-instructions：重新构建后加载 = " + rows["untrusted-instructions"]["rebuilt_after_edit"], 15, "#475569")
    save("x06-harness-checkpoint.svg", "一个检查点，和它记住的东西",
         "左边是一个工具调用经过的检查点：harness 先看工具的类别（读、编辑、宿主命令、受保护路径），再看会话的模式，模式要问的再看有没有覆盖它的常设规则，最后才问人；受保护路径与组合命令不能被规则豁免。右边是 harness 记住的几样东西：模型读过的文件摘要，文件变了就拒绝编辑；工作区信任绑定在说明文件的内容上，构建时读一次，改过以后重新构建就不再加载；常设规则绑定在人、工具和工具的声明上。", 540, body)


def generate(root, text, panel, arrow, save, lesson=None):
    for name, draw in {"X01": x01, "X02": x02, "X03": x03, "X04": x04, "X05": x05, "X06": x06}.items():
        if lesson in (None, name):
            draw(root, text, panel, arrow, save)
