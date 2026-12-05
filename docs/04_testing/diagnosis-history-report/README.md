# 前端诊断、历史与报告测试验收（04）

本目录保存「04 前端诊断、历史与报告」任务的演示数据生成脚本、验收清单与浏览器实测截图。

## 测试环境

- Windows 11；Chrome（headless，1440 × 1100 视口）；Node.js 22 / npm 10。
- 后端：Python 3.14 + 项目 `backend/.venv`，`uvicorn app.main:app --app-dir backend --port 8000`，`DATA_DIR=./data`，未配置 `MOONSHOT_API_KEY`（诊断返回占位结果）。
- 前端：`npm run build` 产物复制到 `backend/app/static`，由 FastAPI 静态托管后浏览器访问 `http://127.0.0.1:8000`（与打包后 EXE 的静态路由一致）；“请求失败”状态改用 `npm run dev`（5173 代理到已停止的 8000）复现。

## 演示数据

在仓库根目录启动后端后执行：

```powershell
backend\.venv\Scripts\python docs/04_testing/diagnosis-history-report/seed_demo_data.py
```

脚本通过公开 API 写入两条真实诊断（未配置密钥时为占位结果），并直接向 SQLite 补写一条旧版本记录：

| 记录 | 数据文件 | 特征 | 验证用途 |
| --- | --- | --- | --- |
| #1 | `dual_s_V.csv` | 双通道，增益 `26.02 dB`，THD `0.000%（第 2–5 阶）`，2000 采样点 | 历史详情、报告指标/单位/谐波表 |
| #2 | `single_ms_mV.csv` | `ms → s`、`mV → V` 换算后基频 `1000.00 Hz`、Vpp `1.0000 V` | 历史列表指标单位 |
| #3 | `legacy_2025.csv` | `mapping = NULL`，指标仅存 `vpp`/`vrms`，`model = mock-local` | 旧记录字段缺失兼容展示 |

## 验收清单（2026-12-05 浏览器联调实测）

### 诊断面板

- [x] **有效指标才开放诊断**：未完成映射时按钮禁用并提示“请先完成列映射并得到实测指标”；应用映射后按钮可用，并显示当前实测摘要（基频/Vpp/THD）（截图：`screenshots/06_workbench_diagnosis_success.png`）。
- [x] **重复点击控制**：拦截 `/api/diagnosis` 延迟 1.5 s 后连续点击按钮，实测 `disabledDuring=true`、诊断请求数 `requests=1`，即请求期间重复点击被完全抑制。
- [x] **模型失败可重试**：模拟上游返回 `502`，面板显示“AI 诊断服务调用失败，请检查网络或 API Key 后重试（原文：LLM diagnosis failed: simulated upstream timeout）”及“重试”按钮（截图：`screenshots/10_workbench_diagnosis_error.png`）；恢复后点击“重试”成功得到结果（截图：`screenshots/11_workbench_diagnosis_retry_success.png`）。
- [x] **占位结果与记录编号**：占位模式显示“占位模式（未调用真实模型）”徽标、记录 `#4` 链接与生成时间，结果以清理后的 Markdown 渲染（截图：`screenshots/06_workbench_diagnosis_success.png`）。
- [x] **旧结果归属清晰**：诊断完成后框选新区间，旧结论保留但顶部出现“该结论属于旧上下文 / 结果归属：dual_s_V.csv · 全量数据 · CH1=vout_V / 当前文件 / 映射 / 选区已变化”警示条，并按新选区更新指标（截图：`screenshots/07_workbench_diagnosis_stale.png`）。

### 历史列表与详情

- [x] **列表展示**：按记录 ID 倒序显示文件名、时间、模型、指标与结论摘要、占位/旧记录徽标；“查看详情 / 报告预览 / 导出 Markdown”入口可用（截图：`screenshots/02_history_list.png`）。
- [x] **详情按 ID 打开**：`/history/1` 显示记录编号、文件名、创建时间、模型、结果类型、列映射、完整实测指标（含谐波与失真证据）和 AI 结论（截图：`screenshots/03_history_detail.png`）。
- [x] **旧记录字段缺失**：`/history/3` 的映射区显示“该记录未保存列映射信息（可能由旧版本写入）”，缺失指标统一显示“不可用”，谐波区提示“该记录未保存谐波数据”，页面不报错（截图：`screenshots/04_history_detail_legacy.png`）。
- [x] **空列表**：全新历史库访问 `/history` 显示“暂无诊断历史”与工作台引导（截图：`screenshots/01_history_empty.png`）。
- [x] **请求失败**：后端不可用时列表显示“后端服务暂时不可用，请确认 uvicorn 已在 8000 端口启动（原文：Request failed with status code 502）”及“重新加载”（截图：`screenshots/09_history_error.png`）。
- [x] **记录不存在**：`/history/99999` 显示“记录不存在”与返回列表入口（截图：`screenshots/08_history_not_found.png`）。

### 报告预览与导出

- [x] **报告页面入口**：历史列表/详情、诊断结果面板、`/report/:id` 均可进入报告预览并导出（截图：`screenshots/05_report_preview.png`）。
- [x] **内容组织**：报告含基本信息（记录编号、创建时间、文件、模型、结果类型）、列映射、实测指标（基频、Vpp、Vrms、THD 含阶次范围、增益、采样点）、谐波表、失真证据、AI 结论与可追溯性说明。
- [x] **导出文件可打开且一致**：`POST /api/report` 返回 `text/markdown; charset=utf-8` 与 `Content-Disposition: attachment; filename="ampscope-report-1.md"`；导出文件见 [exported-report-1.md](./exported-report-1.md)，与 `screenshots/05_report_preview.png` 预览内容一致，中文、单位（Hz/V/dB/%）与记录 #1 指标一致。
- [x] **旧记录报告**：`legacy_2025.csv` 记录可导出，缺失项渲染为“不可用”，并在“结果类型”标注占位结果。

### 构建、接口与静态路由

- [x] `frontend` 执行 `npm run build`（`vue-tsc -b && vite build`）通过：`721 modules transformed`，产物 `dist/assets/index-*.js` 约 1.33 MB（gzip 448 kB），仅有 chunk 体积提示，无类型错误。
- [x] 后端 `ruff check .`：`All checks passed!`；`pytest -q`：`33 passed`（含新增 `tests/test_report.py`：Markdown 附件、POST/GET 一致性、404、非法 ID、旧记录兼容等 6 个测试函数）。
- [x] 报告接口实测响应头：`content-type: text/markdown; charset=utf-8`、`content-disposition: attachment; filename="ampscope-report-1.md"`、`x-report-record-id: 1`。
- [x] 静态托管深链：`GET /`、`/history/1`、`/report/1` 均返回 `200`（SPA fallback），`GET /api/nope` 返回 `404`，未影响 API 语义。
- [x] 最终产物浏览器冒烟：历史列表、详情、报告预览、记录不存在、工作台 5 项检查全部 `PASS`。

## 截图清单

| 文件 | 内容 |
| --- | --- |
| `01_history_empty.png` | 历史空状态 |
| `02_history_list.png` | 历史列表（含旧记录徽标） |
| `03_history_detail.png` | 记录 #1 详情（映射/指标/结论） |
| `04_history_detail_legacy.png` | 旧记录 #3 字段缺失兼容 |
| `05_report_preview.png` | `/report/1` 报告预览 |
| `06_workbench_diagnosis_success.png` | 诊断成功（占位结果 + 记录 #4 + 导出入口） |
| `07_workbench_diagnosis_stale.png` | 选区变化后旧结论归属标记 |
| `08_history_not_found.png` | 记录不存在 |
| `09_history_error.png` | 历史请求失败 |
| `10_workbench_diagnosis_error.png` | 诊断失败 + 重试入口 |
| `11_workbench_diagnosis_retry_success.png` | 重试成功 |

## 已知边界

- 历史库当前不保存选区范围、波形快照与 `is_mock` 字段：详情与报告不展示选区；占位状态按模型名 `mock-local` 推断，并以“结果类型”显式标注。
- 报告格式为 Markdown；PDF 与波形截图未实现（避免虚构历史库中不存在的数据），后续如需可在历史表补充选区/快照字段后扩展。
- 本项未重新执行 PyInstaller 打包（由第 5 项负责）；以 `frontend/dist` + FastAPI 静态托管验证了打包后等价的静态路由与深链行为。
