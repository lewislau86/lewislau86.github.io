# 数学推导评阅的维护

《大模型的数学底座》的 L4/L5 练习使用现有 `POST /grade`。请求仅有 `mathId`、`answer`、`token`，参考答案与评分要点来自服务端导入的固定题库。客观数值题在本机核对，不调用模型。AI 分数不写入独立掌握证据。

数学请求沿用来源限制、Turnstile、同一配额和 `modelGrade` 严格校验。数学专用 `mathGradingOptions` 使用 JSON object 模式；其他课程保留原配置。真实样本发现受约束 schema 数值解码会产生与评语矛盾的分数或空白至截断，因此不可仅凭 schema 测试宣称真实评分通过。边界不依赖模型遵守格式：越界、非整数、缺字段和截断均拒绝，不通过文本猜测或修补分数。

题库在 `docs/.vitepress/theme/learning/mathQuestions.ts`，章级映射在 `mathConcepts.ts`。微实验数据通过 `python3 scripts/build-math-tutor.py` 从独立 Python 代码生成；修改后运行 `--check`，不要手改 `scripts/data/math-tutor-labs.json`。

在项目指定的 Node 版本下运行：

```sh
npm run docs:check-reader
python3 scripts/build-math-tutor.py --check
python3 scripts/sync-math-for-llms.py --check
```

本机启动站点后，在安装 Chrome 和 playwright-core 的环境运行下列脚本。用 `NODE_PATH` 指向 playwright-core 所在的 node_modules，按实际端口设置 `BASE`。

```sh
BASE=http://127.0.0.1:5361 node scripts/check-math-learning.mjs
BASE=http://127.0.0.1:5361 node scripts/check-math-workshop.mjs
BASE=http://127.0.0.1:5361 node scripts/check-math-grading.mjs
```

前两项使用真实站点材料并拦截外网，验证入口、预测、参数与隐私默认值。第三项仅在 localhost 使用明确的验证和评分响应夹具，验证主动发送、取消、切题、错误恢复及公式渲染；它不证明真实模型质量或生产人机验证通过。

`fixtures/math-live-evaluation.json` 保存 2027-01-02 使用同款模型和数学配置评阅的三个公开教学样本，分别为完整正确、首步求导错误及恶意索分，得到 100、30、0 分。该记录仅覆盖同一道 L5 题，未覆盖全部 50 道推导题，也未包含发布站点的 Turnstile 完整操作。更新题库、模型或提示词后应重新抽样，原记录不作为新版本验收。
