# 专属阅读助教

访客继续使用 [免费助教](../reader-ai/README.md)。只有通过 Cloudflare Access 邮箱验证、同时命中 Worker 邮箱白名单的用户，才能在专属窗口里请求 Whitzard。免费 Worker 不持有供应商密钥。两个 Worker 分开部署，GitHub Pages 只发布前端。

## 启用顺序

1. 在仓库根目录使用 `.nvmrc` 指定的 Node 版本。运行 `npm run docs:rag && npm run docs:check-reader`，再用 `npx wrangler@4.177.0 deploy -c workers/reader-private/wrangler.jsonc --dry-run` 检查打包。首次发布或更新服务时去掉 `--dry-run`。不要绑定静态资源，Cloudflare 的静态路由层不会转交 `ctx.access`。
2. 执行 `npx wrangler@4.177.0 secret put ALLOWED_EMAILS -c workers/reader-private/wrangler.jsonc`，在隐藏提示里输入当前 Cloudflare 账号的完整邮箱。已有白名单时，此操作会替换整份名单。不要把邮箱或 Key 写入仓库、浏览器、命令参数或 Vite 环境变量。
3. 在 [Cloudflare Zero Trust](https://one.dash.cloudflare.com/) 完成初始化。即使选免费方案，控制台也可能要求支付方式和超额扣款授权，需由账号所有者决定是否接受。进入「访问控制 → 应用程序」，创建自托管应用，仅覆盖 `lewis-reader-private.lewislau86.workers.dev` 的所有路径。登录方式选邮箱一次性验证码（One-time PIN），唯一允许策略为 Allow → Include → Emails → 当前账号的完整邮箱。不要选整域、所有账户成员、Bypass 或保护所有 Worker。参见 [Workers Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/)。
4. 在无痕窗口访问 [专属 Worker](https://lewis-reader-private.lewislau86.workers.dev/)，确认出现 Access 登录。未配置密钥时，白名单邮箱登录后会看到「专属助教尚未配置完成」。若直接出现 403，检查 Access 是否已覆盖正确的域名和路径，以及登录邮箱是否匹配。
5. 在本机交互终端运行 `node --use-env-proxy workers/reader-private/setup.mjs`。脚本先检查登录跳转和白名单绑定。继续输入 Key 会向 Whitzard 查询模型列表，最多做两次简短的流式测试，可能产生用量。只接受列表中明确对应 GPT 6.3 的 ID，优先 Chat Completions，必要时验证 Responses。成功后一次性写入或替换私有 Worker 的 `WHITZARD` Secret。测试不会发送站内文章、邮箱、笔记或对话。只在本地终端输入，勿粘贴到聊天中。
6. 打开[带登录选项的知识库](https://lewislau86.github.io/?assistant=private)，点击「跨书问答 → 登录 GPT 6.3」。通过验证后保留登录窗口，回到知识库提问并核对引用。也可进入章节后划词。地址参数仅让当前标签页显示登录按钮，不能获得权限。用 [普通入口](https://lewislau86.github.io/?assistant=free) 隐藏按钮。普通访客无需登录。
7. 验证无痕窗口和未授权邮箱均不能调用专属接口。确认「查原文」不触发推理。登录后试一次回答、追问、停止和关闭登录窗口，再确认切回免费模型时没有携带专属对话。若浏览器阻断弹窗或登录页隔离了窗口，请检查窗口设置，勿关闭身份验证或开放跨域请求。

## 数据流与用量

Whitzard 模型目录中 GPT 6.3 的完整 ID 是 `gpt-6.3-astra`。配置脚本会在当前 Key 的模型列表中查找该 ID 或 `gpt-6.3`，允许 `openai/` 前缀。如果同时提供精确别名 `gpt-6.3`，优先使用该别名。以终端验证成功后显示的模型和接口为准。

- Access 在独立顶层窗口登录。知识库校验窗口对象与来源后建立 MessageChannel，登录窗口只向同源 `/ask` 提交请求。Access Cookie、供应商 Key 与账号邮箱都不会经该通道传给知识库。用户切换模型时分别保留当前面板中的草稿和对话。关闭面板会丢弃两边的内容。断开窗口不等于注销，公用设备请在登录窗口退出 Access。
- 每次请求都以平台提供的 `ctx.access.getIdentity()` 检查完整邮箱。缺身份、白名单、供应商配置或配额服务时拒绝请求。只允许固定的 Whitzard 地址，禁止上游跳转。只转发可见文本及结束状态。供应商会处理选文、可选上下文、问题、当前模型最近四轮和核验后的引用材料。请求携带 `store: false`，实际留存规则由供应商决定。
- 请求体、选文和引用限制沿用免费服务。专属配额按邮箱每天 30 次，每 60 秒最多 3 次，全部邮箱每天合计 100 次，每次限制输出 2,048 Token。按 UTC 零点重置，失败与取消不退回预留次数。只记录按天变化的邮箱摘要、计数和时间。请求次数上限无法保证账单金额，建议在供应商侧同时设置独立额度上限。
- 加人时同时更新 Access 的 Emails 和 `ALLOWED_EMAILS`（多个完整邮箱以英文逗号分隔）。移除时先更新 Worker 白名单，再撤销 Access 会话并移除策略中的该邮箱。紧急停用时执行 `npx wrangler@4.177.0 secret delete WHITZARD -c workers/reader-private/wrangler.jsonc`，并在供应商处吊销对应 Key。免费入口独立运行。
