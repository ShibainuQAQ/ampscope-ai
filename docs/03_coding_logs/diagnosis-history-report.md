# 03 前端诊断、历史与报告 · 人机协作开发记录

- **负责事项**：AmpScope AI · 04 前端诊断、历史与报告（三项：完善诊断面板、完善历史列表与详情、报告入口/内容/导出）
- **协作分支**：`feat/diagnosis-history-report`（协作仓库 `ShibainuQAQ/ampscope-ai`，本地未推送）
- **协作方式**：任务说明拆解 → 现有接口/状态梳理 → 后端报告接口与前端交互分阶段实现 → 构建/单测 → 浏览器端到端验收 → 文档与证据归档

## 一、需求拆解

围绕任务说明，将改动收敛为三条主线，并明确与其余任务的接口边界：

1. **诊断面板状态闭环**：仅在「当前文件 + 已生效映射 + 有效实测指标」就绪时开放诊断；覆盖加载、失败、重试、占位结果、真实结果与记录编号；切换文件/映射/选区后，旧结论必须明确标注归属，不能与当前上下文混淆；模型输出必须安全展示。
2. **历史列表与详情**：列表展示文件名、时间、模型、指标、结论摘要；按记录 ID 打开详情；空列表、请求失败、记录不存在、旧记录字段缺失均要有明确状态而不是白屏或异常。
3. **报告入口、内容与导出**：复用历史详情生成可下载的 Markdown 报告，内容至少包含文件名、实测指标、诊断结论、可追溯的列映射与模型；预览与下载内容必须一致；与第 2/3 项确认后，历史库缺失的选区、波形快照与 `is_mock` 字段不虚构。

接口兼容边界：保留 `runDiagnosis`、`fetchHistory`、`fetchHistoryDetail` 的现有签名与 `analysis.py` / `client.ts` 的请求响应结构；仅新增 `fetchReportMarkdown`、`downloadReport` 与报告请求 Schema，避免影响其他分支。

## 二、关键设计决策

1. **报告统一由后端生成（单一事实源）**
   - 新增 `backend/app/services/report_builder.py`，从 SQLite 记录构建 Markdown；新增 `ReportRequest`（`record_id`），实现 `POST /api/report` 与 `GET /api/report/{id}`，返回 `text/markdown; charset=utf-8` + `Content-Disposition` 附件。
   - 前端只负责预览（`Accept: text/markdown`）、下载（`responseType: blob`）与复制，确保“预览 = 下载”；中文、单位、THD 阶次范围、增益 dB 全部与记录同源。
   - 旧记录兼容：`mapping` 为空、指标缺键、谐波/失真缺失时逐项降级为“不可用/未保存”，不抛异常；占位状态按 `model == "mock-local"` 推断并在报告中声明“结果类型”。
2. **诊断结果上下文快照（解决旧结果归属）**
   - 在 `session.ts` 记录诊断发起时的 `{fileId, filename, mapping, selection}` 快照 `diagnosisContext`，通过指纹比较得出 `diagnosisIsStale`。
   - 相比“切换上下文就清空旧结论”，保留旧结果 + 醒目“该结论属于旧上下文 / 结果归属：…”警示，能同时满足“看到历史结果”和“不误把旧结论当成新上下文结论”两个需求；重新诊断后覆盖。
3. **诊断状态机与并发控制**
   - `canDiagnose = metrics != null && !diagnosing`；`triggerDiagnosis()` 在请求中提前返回，按钮同时禁用，保证重复点击只产生一次请求（浏览器实测 `requests=1`）。
   - 诊断失败写入独立的 `diagnosisError`（不污染历史列表的 `errorMessage`），面板提供“重试”；占位结果以“占位模式（未调用真实模型）”徽标 + `is_mock` 明确标识。
4. **安全 Markdown 渲染（无第三方依赖）**
   - `frontend/src/utils/markdown.ts`：先对全部原文做 HTML 转义，再按白名单生成标题/列表/表格/引用/代码/链接标签；链接仅允许 `http(s)://` 与站内路径，杜绝模型输出注入 `v-html`。
   - `MarkdownBlock.vue` 同时用于诊断结论、历史详情与报告预览，保证三处渲染策略一致。
5. **旧记录防御式归一化**
   - `frontend/src/utils/metrics.ts` 提供 `normalizeMetrics`、`describeMapping`、`formatMetricsThd` 等纯函数：对缺键、`null`、字符串数字、缺失谐波/失真结构统一降级，历史详情与列表复用同一套格式化，避免旧记录导致渲染异常。
6. **状态区分**
   - 历史列表：加载中 / 空列表 / 请求失败（可重试）/ 正常列表；详情：加载中 / 404“记录不存在” / 其它失败（重试）/ 正常详情；报告页：加载中 / 404 / 生成失败 / 正常预览。
   - 错误文案经 `errors.ts` 统一翻译，新增“历史记录不存在”“AI 诊断服务调用失败”“后端服务暂时不可用（502/503/504）”规则，并支持解析字符串/数组/JSON 字符串形式的 `detail`。
7. **静态托管深链兼容**
   - `main.py` 增加 SPA fallback：`/history/:id`、`/report/:id` 等客户端路由在 FastAPI 静态托管（打包 EXE 场景）下回退到 `index.html`，`/api/*` 仍保持 404 JSON 语义。

## 三、落地文件

后端（新增/修改）：

- `backend/app/services/report_builder.py`（新增，Markdown 报告构建）
- `backend/app/api/routes/report.py`（501 占位 → 实际导出接口）
- `backend/app/schemas/analysis.py`（新增 `ReportRequest`）
- `backend/app/main.py`（SPA fallback，静态资源挂载 `/assets`）
- `backend/tests/test_report.py`（新增 6 个测试函数）

前端（新增/修改）：

- `frontend/src/components/DiagnosisPanel.vue`（状态机、占位/过期标记、重试、记录链接、导出）
- `frontend/src/views/HistoryView.vue`（空/错/正常态、旧记录徽标、快捷导出）
- `frontend/src/views/HistoryDetailView.vue`（新增，按 ID 的详情页）
- `frontend/src/views/ReportView.vue`（新增，报告预览/下载/复制）
- `frontend/src/components/MarkdownBlock.vue`、`MetricsDetail.vue`（新增展示组件）
- `frontend/src/utils/markdown.ts`、`utils/metrics.ts`（新增安全渲染与格式化）
- `frontend/src/api/client.ts`（新增报告请求与下载，旧函数签名不变）
- `frontend/src/api/errors.ts`（错误解析增强与新增翻译）
- `frontend/src/stores/session.ts`（诊断上下文快照、过期判定、错误隔离）
- `frontend/src/router/index.ts`（`/history/:id`、`/report/:id`、兜底重定向）
- `frontend/src/views/HistoryView.vue` 等其余改动见测试清单

文档与证据：

- `docs/04_testing/diagnosis-history-report/`（验收清单、演示数据脚本、导出样例、11 张实测截图）
- `docs/architecture.md`、`README.md`（接口与功能状态同步）

## 四、人机协作过程记录

1. **输入与约束**：人（任务负责人）提供「04 前端诊断、历史与报告」任务说明与仓库位置，明确“按 md 要求生成、先不要上传”，并授权本地直接修改。AI 先通读 `DiagnosisPanel.vue`、`HistoryView.vue`、`session.ts`、`client.ts`、`report.py`、`history_store.py`、`llm_client.py` 与现有测试，确认 `report.py` 仍为 501、历史详情接口未被页面使用、诊断面板缺少失败/过期状态。
2. **实现分工**：AI 完成后端报告构建、接口、测试与前端全部代码与文档；人负责需求边界、验收标准与“不推送”的交付约束。AI 未改动 `analysis.py` 的指标计算与 `MetricsPanel.vue` 的实时指标展示，避免与第 1/2 项并行分支冲突。
3. **实证驱动的返工**：
   - 首次 E2E 等待 `CH1 (V)` 文本超时 —— 定位为 ECharts 坐标轴文字绘制在 canvas 上、不属于 DOM 文本，改为等待 `.status-points` 显示点数，属验证脚本问题而非产品缺陷。
   - 重复点击验证脚本在按钮已禁用时按文本查找失败 —— 说明“禁用”确实生效，改为直接对 `.diagnose-btn` 点击并断言请求数，最终得到 `disabledDuring=true / requests=1`。
   - 未配置后端时列表错误原文为 `Request failed with status code 502` —— 补充 502/503/504 中文翻译，重新截图确认文案。
4. **验收方式**：以真实浏览器（headless Chrome）跑通“空/成功/失败/不存在/过期”全状态并逐张核对截图；接口以 `curl` 校验响应头与导出文件；代码以 `npm run build`、`ruff check`、`pytest` 三重检查收口。

## 五、验证与交付

- `frontend`：`npm run build`（`vue-tsc -b && vite build`）通过，721 个模块，仅有 chunk 体积提示。
- `backend`：`ruff check .` 全部通过；`pytest -q` 33 passed。
- 浏览器端到端：诊断成功/失败/重试/重复点击控制、历史空/列表/详情/旧记录/不存在/请求失败、报告预览/导出共 11 张证据截图，详见 `docs/04_testing/diagnosis-history-report/README.md`。
- 导出样例：`docs/04_testing/diagnosis-history-report/exported-report-1.md`，与 `/report/1` 预览一致。
- 本次未执行 `git push`，改动仅保存在本地 `feat/diagnosis-history-report` 分支。
