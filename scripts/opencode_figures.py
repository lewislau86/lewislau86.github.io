"""Source-derived OpenCode reading diagrams; no benchmark or fabricated data."""
from html import escape

def diagram(title, desc, height, draw):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {height}" role="img" aria-labelledby="title desc" font-family="system-ui, PingFang SC, Microsoft YaHei, sans-serif">',
             f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>',
             '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="context-stroke"/></marker></defs>',
             '<rect width="100%" height="100%" rx="16" fill="#f8fafc"/>']

    def text(x, y, value, size=18, color='#334155', anchor='middle'):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}">{escape(value)}</text>')

    def node(x, y, w, label, sub, color='#2563eb'):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="64" rx="10" fill="white" stroke="{color}" stroke-width="1.5"/>')
        text(x+w/2, y+27, label, 19, color)
        text(x+w/2, y+50, sub, 15)

    def arrow(points, color='#64748b'):
        coords = ' '.join(f'{x},{y}' for x, y in points)
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2" marker-end="url(#arrow)"/>')

    text(30, 40, title, 25, '#0f172a', 'start')
    text(30, 70, desc, 15, '#64748b', 'start')
    draw(text, node, arrow)
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


def figures():
    def architecture(t,n,a):
        rows=[
            (108,'使用与接入',[('CLI / ACP','命令、终端、协议'),('Client / SDK','远程调用、进程内宿主'),('桌面与 UI','独立产品入口')],'#2563eb'),
            (235,'HTTP 边界',[('Protocol','契约与 Schema'),('Server','Handler 与中间件'),('Location','作用域与环境选择')],'#0f766e'),
            (362,'领域核心',[('Session','Inbox / Runner / Step'),('Tool / Permission','能力与副作用控制'),('Config / Plugin','配置贡献与生命周期')],'#b45309'),
            (489,'执行与状态',[('AI / Provider','协议、流与模型路由'),('Environment','文件、进程与目标机器'),('SQLite / Bus','事件日志与状态投影')],'#64748b')]
        for y,label,items,color in rows:
            t(28,y+26,label,16,color,'start')
            for i,(label,sub) in enumerate(items):n(143+i*226,y,208,label,sub,color)
        for y in (178,305,432):a([(474,y),(474,y+49)])
        t(30,598,'职责地图：进程内 SDK 可直接组装服务；Rust 工程是另一条实现入口。',15,'#64748b','start')
    def loop(t,n,a):
        n(32,110,230,'输入准备','Prompt / 附件 / Skill')
        n(305,110,230,'持久 Inbox','接纳输入与控制工作')
        n(578,110,230,'Execution','doorbell / 执行占有')
        a([(268,142),(299,142)]);a([(541,142),(572,142)])
        n(305,242,230,'Runner / Context','按边界取工作，选择历史','#0f766e')
        a([(693,180),(693,215),(420,215),(420,236)])
        n(305,362,230,'Model Request / AI','请求钩子、协议与流','#0f766e')
        a([(420,312),(420,356)])
        n(305,482,230,'Step / Tool','消费事件，受控执行','#b45309')
        a([(420,432),(420,476)])
        n(578,482,230,'执行前权限检查','具体工具检查实际资源','#b45309')
        a([(541,514),(572,514)],'#b45309')
        n(32,482,230,'结束 / 恢复分支','完成、中断、重试或压缩','#64748b')
        a([(299,514),(268,514)])
        n(305,612,230,'Bus / Projector','持久事实更新消息与状态')
        a([(420,552),(420,606)])
        a([(299,644),(284,644),(284,274),(299,274)])
        t(30,720,'左侧回路：更新后的历史供下一步使用；Runner 决定是否继续。',15,'#64748b','start')
        t(30,747,'简化主线，不列全部重启、交互与后台任务分支。',15,'#64748b','start')
    def prompt(t,n,a):
        n(45,112,330,'SessionContext','Agent、模型、历史与工具快照')
        n(465,112,330,'Instructions / 附件','初始指令、局部规则、媒体')
        n(45,242,330,'baseTranscript / replay','system 与模型消息转换','#0f766e')
        n(465,242,330,'Tool definitions','模型可见定义与执行映射','#0f766e')
        a([(210,182),(210,236)]);a([(630,182),(630,216),(240,216),(240,236)])
        n(255,370,330,'Session context hook','深拷贝定义，处理改名与删除','#b45309')
        a([(210,312),(210,342),(365,342),(365,364)])
        a([(630,312),(630,342),(475,342),(475,364)])
        n(255,500,330,'model.request / HTTP','路由、传输钩子与最终请求')
        a([(420,440),(420,494)])
        t(30,614,'基础 system 不是网络最终内容；标题、压缩和生成有各自的请求钩子。',15,'#64748b','start')
    def permission(t,n,a):
        n(42,112,335,'具体操作','action + resources + 调用来源')
        n(463,112,335,'常规 Policy','先检查基线是否已 deny','#0f766e')
        a([(383,144),(457,144)])
        n(463,242,335,'ManagedPolicy','组织拒绝与强制询问约束','#b45309')
        a([(630,182),(630,236)])
        n(42,242,335,'保存授权 / 后备规则','fallback：只结算未决 ask','#0f766e')
        a([(457,274),(383,274)])
        n(255,372,330,'permission.evaluate hook','再结算强制询问和无人值守')
        a([(210,312),(210,345),(420,345),(420,366)])
        n(42,512,220,'allow','可以进入执行','#0f766e')
        n(310,512,220,'ask','等待用户答复','#b45309')
        n(578,512,220,'deny','拒绝操作','#b91c1c')
        a([(350,442),(350,473),(152,473),(152,506)])
        a([(420,442),(420,506)])
        a([(490,442),(490,473),(688,473),(688,506)])
        a([(690,182),(817,182),(817,484),(736,484),(736,506)],'#b91c1c')
        a([(804,274),(817,274)],'#b91c1c')
        t(30,640,'普通基线 deny 不被保存授权放开；多资源按 deny > ask > allow 汇总。',15,'#64748b','start')
        t(30,670,'图省略路径别名与交互取消细节；按 permission.ts 的 evaluateInput 追踪。',15,'#64748b','start')
    def storage(t,n,a):
        n(45,112,330,'领域事件','Session / Tool / Execution')
        n(465,112,330,'Bus 发布事务','序号、projector、可选日志')
        a([(381,144),(459,144)])
        n(465,242,330,'SQLite 投影','Session / Message / Part','#0f766e')
        n(45,242,330,'可选事件日志','开启 persist 时保留载荷','#0f766e')
        a([(630,182),(630,236)]);a([(574,182),(574,212),(210,212),(210,236)])
        n(45,382,330,'重放 / 追赶订阅','按聚合游标恢复事实')
        n(465,382,330,'SessionStore / 查询','面向当前状态的读取')
        a([(210,312),(210,376)]);a([(630,312),(630,376)])
        t(30,505,'durable 不保证载荷留存；日志须由宿主开启，重放不等于重做副作用。',15,'#64748b','start')
    def services(t,n,a):
        n(45,112,330,'Client','Promise / Effect / Solid')
        n(465,112,330,'SDK','组装进程内宿主')
        n(45,242,330,'Protocol → Server','HTTP 契约与 Handler','#0f766e')
        a([(210,182),(210,236)])
        n(255,382,330,'Core 服务与生命周期','Session / Plugin / Database','#b45309')
        a([(210,312),(210,350),(365,350),(365,376)])
        a([(630,182),(630,350),(475,350),(475,376)])
        n(255,512,330,'Provider package / AI','连接模型协议与传输')
        a([(420,452),(420,506)])
        t(30,625,'远程客户端、进程内 SDK、模型 provider 包面向三个不同边界。',15,'#64748b','start')
    def plugins(t,n,a):
        n(45,112,330,'加载插件 generation','Promise setup / Effect effect')
        n(465,112,330,'建立插件 Scope','注册与资源的所有者')
        a([(381,144),(459,144)])
        n(45,252,330,'Transform','同步重建能力注册状态','#0f766e')
        n(465,252,330,'Runtime hook','介入请求、工具与运行','#0f766e')
        a([(574,182),(574,218),(210,218),(210,246)]);a([(630,182),(630,246)])
        n(255,392,330,'替换、卸载或失败清理','移除贡献，等待资源释放','#b45309')
        a([(210,322),(210,356),(365,356),(365,386)])
        a([(630,322),(630,356),(475,356),(475,386)])
        t(30,518,'Scope 清理注册与资源，不自动撤销已经发生的外部副作用。',15,'#64748b','start')
    specs=[('architecture.svg','新版 OpenCode 的包与职责','官方 dev 657986a · TypeScript 阅读主线',626,architecture),
           ('tool-loop.svg','一次输入怎样成为可恢复的会话执行？','Inbox → Execution → Runner → Model Request → Step → 事件与历史',779,loop),
           ('prompt-assembly.svg','模型请求在哪里汇合？','历史、指令与工具不是同一段字符串',642,prompt),
           ('permission-policy.svg','允许一次工具操作，需要经过哪些判断？','组织约束、普通覆盖、保存授权与交互具有不同语义',700,permission),
           ('event-storage.svg','领域事实怎样变成可查询的会话状态？','事件日志保留事实，投影表服务当前状态',535,storage),
           ('service-boundary.svg','Client、SDK 与 Provider package 面向哪一侧？','入口不同，服务契约与资源生命周期也不同',654,services),
           ('plugin-lifecycle.svg','插件贡献怎样加入，又怎样退出？','同步能力变换与运行时拦截共用 Scope 生命周期',548,plugins)]
    from opencode_memory_figures import memory_figures
    return {**{name:diagram(title,desc,height,draw) for name,title,desc,height,draw in specs}, **memory_figures(diagram)}
