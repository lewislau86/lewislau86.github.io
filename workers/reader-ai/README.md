# 知识库划词助教

VitePress 的 `docs/.vitepress/theme/reader/ReaderHighlighter.vue` 负责取选区。点击「问 AI」只打开面板。点击快捷问题或发送自定义问题，才加载 Turnstile 并请求 Worker 的 `POST /ask`。会话仅存在于当前面板，明确保存后回答才会追加到本章笔记。

## 部署与验证

在仓库根目录使用项目指定的 Node 版本。Worker 与 GitHub Pages 独立部署，提交网站代码不会自动更新 Worker。

1. 运行 `node --test workers/reader-ai/service.test.mjs`。测试使用模拟的验证结果、配额存储与 AI 响应，不访问外部服务。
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
