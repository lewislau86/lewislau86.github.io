# 文档构建 OOM 排查与修复（2026-12-28）

## 失败提交与阶段

| 提交 | GitHub Actions run | 结果 |
| --- | --- | --- |
| `6c66c1e` 加图 | `52080394453` | 成功，518.01 秒 |
| `5fb5df6` qwenguard加图 | `52098627371` | JavaScript heap OOM，exit 134 |
| `60555bb` rsi | `52231757022` | 同类 OOM，exit 134 |

两次失败均发生在 `building client + server bundles`，尚未进入页面渲染。
`500 kB` 是产物体积警告，终止进程的是后续的 V8 堆内存溢出。
失败时已经使用 `--max-old-space-size=12288`，不能按默认堆上限不足处理。

`5fb5df6` 没有修改构建配置、依赖或部署工作流。它新增 14 张 SVG；
当时全套 Qwen3Guard SVG 约 416 KiB。日志与本地采样支持全站打包内存不足，
不能据提交标题把根因归到图片文件本身。

## 本地对照

正文与资源以 `60555bb` 为基线，macOS arm64，同一份依赖锁文件起步。
使用 `process.memoryUsage()` 每 15 秒采样；以下是最大采样值，**不是真实峰值**。

| 构建组合 | old-space 上限 | 最大堆内存采样 | 结果 |
| --- | --- | --- | --- |
| Node 24.24.0 / Vite 6.4.4 / Rollup 4.64.3 | 12 GiB | 10,944 MiB | OOM，exit 134 |
| Node 26.13.0 / 同一旧构建链路 | 12 GiB | 11,614 MiB | 成功，246.18 秒；内存余量不足 |
| Node 24.24.0 / Vite 8.4.6 / Rolldown 1.6.0（兼容层加入前） | 8 GiB | 4,743 MiB | 命令成功，181.10 秒；浏览器随后检出缺少 lean 脚本，不能部署 |
| 同上，干净 `npm ci` 后 | 8 GiB | 5,208 MiB | 命令成功，178.91 秒；同样尚未包含 lean 兼容层，RSS 最大采样 8,205 MiB |
| Node 24.24.0 / 新链路，含 lean 兼容层与产物检查 | 8 GiB | 5,173 MiB | 构建与产物检查成功，177.66 秒；RSS 最大采样 7,631 MiB |

旧链路的堆采样中，主要保留分配来自 Rollup 的语法树、字符串、对象依赖分析，
并非仅来自 Vue SFC 缓存。上游 `vuejs/vitepress#4833` 的维护者回复也记录了
数学页面构建 OOM 在 Rolldown 方案下改善的案例；本站结论以本地对照为准。

## 最终构建配置

- VitePress 继续固定 1.6.4；覆盖 Vite 为 8.4.6、Vue 插件为 6.1.2，启用 Rolldown。
- 显式安装 esbuild 0.28.2，满足 VitePress 的 `transformWithEsbuild` 调用。
- 构建堆上限降为 8 GiB；保留已有 SFC AST 与写盘后模块缓存释放逻辑。
- 保留 Vite 6 的浏览器编译目标；配置导入补齐扩展名和 JSON import attributes。
- `.nvmrc` 与 CI 统一到 Node 24.24.0，保留全部正文、图片、搜索和交互组件。
- CI 用 `/usr/bin/time -v` 记录资源使用，禁用 core dump，保留构建失败退出码。
- `lean-chunks.ts` 适配 VitePress 1.6.4：保留上游静态节点剥离与页面 hash 逻辑，
  将额外 `.lean.js` 的生成改由 `emitFile` 发出。Rolldown 不支持上游直接新增 bundle 项的写法；
  省略兼容层会导致 HTML 渲染成功，但初始加载的 lean 脚本返回 404。
- `postdocs:build` 自动检查所有 VitePress HTML 引用的本地脚本、模块预加载和样式文件，
  缺失即失败，防止“构建命令成功、浏览器依赖缺失”。

当前复验命令：

```sh
nvm use
npm ci
npm run docs:build
python3 scripts/check-qwen3guard-book.py --dist
python3 scripts/generate-qg-mechanism-figures.py --check
```

## 最终产物验证

- 自动资源检查：1,424 个 VitePress HTML 页面，1,480 个不同的本地脚本、模块预加载和样式目标全部存在。
- Qwen3Guard：69 个渲染页面、1,005 个本地链接目标与下载包通过现有检查。
- 14 张新增机制图与生成脚本一致，保存的实验输出未改。
- 原有大包体积提示和插件耗时提示仍保留；兼容层修复后不再出现不支持 bundle 赋值的报错。
- 负向检查：临时移走一个 lean 脚本，产物检查确实以 exit 1 失败；恢复后再次通过。
- Chrome 正式产物预览：逐页验收上述 14 张图的加载、放大、适应窗口、关闭与答案展开；
  另外检查 TinyLLM、数学底座、OpenCode、TinyZero，数学滑杆可操作，全文搜索与结果跳转、
  下一章的客户端跳转、390px 手机深色模式均通过。页面异常、console error 与站内 4xx 均为零。
- Node 24 开发预览：正文、Notebook 预览、按需加载编辑器、Notebook 下载、Pyodide 路由及
  Markdown 修改后的热更新通过。临时检查页面已删除，未启动 Python 计算或调用真实模型。

## 验证边界

这是本站对 VitePress 1.6.4 与新构建链路的集成验证，不代表上游默认依赖已经升级。
VitePress 仍使用已弃用但可用的 `transformWithEsbuild`，因此保留显式依赖；
后续升级 VitePress 时应重新评估覆盖版本、lean 兼容层与缓存释放插件。
VitePress v1 的开发 CLI 仍输出 Rolldown 兼容性提示，本站的 override 与兼容层
不是上游默认支持组合；上述浏览器验收只覆盖已列场景，不据此声称所有插件均兼容。
开发模式下浏览器自动请求 `/favicon.ico` 返回 404，已单独记录；正式产物使用
配置中的 `/favicon.svg`，正式预览验收无此错误。

本地结果来自 macOS。锁文件已核对包含 Linux x64 的 Rolldown 与 esbuild 原生包，
本次修复尚未在 GitHub Actions 上执行；Linux 实际峰值应以提交后的 CI 统计为准。
