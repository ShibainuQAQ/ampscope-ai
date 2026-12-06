# AmpScope AI 架构设计文档

## 系统定位

AmpScope AI 是面向模拟电路与放大器实验场景的波形交互式诊断工作台，通过将传统物理指标测量（FFT / THD / 增益）与大模型的“事实锚定”推理相结合，避免 AI 脱离实测波形瞎猜故障。

## 模块总览

```mermaid
flowchart LR
    EXE["Windows EXE / PyInstaller"] -->|"启动独立窗口"| U["pywebview / WebView2 · Vue 3 + ECharts"]
    EXE -->|"启动并检测本机服务"| API["FastAPI / Uvicorn · 127.0.0.1"]
    U -->|"1. 上传 CSV /api/upload"| API
    U -->|"2. 列映射与选区 /api/analysis/*"| API
    API --> CSV["csv_parser (Pandas)"]
    API --> SIG["signal_metrics (NumPy FFT/THD)"]
    SIG -->|"实测物理指标 JSON"| API
    U -->|"3. 发起 AI 诊断 /api/diagnosis"| API
    U -->|"保存、清除密钥或测试连接"| BRIDGE["桌面桥接"]
    BRIDGE --> VAULT["Windows 凭据管理器"]
    API -->|"实测指标 + 背景"| LLM["HTTPX · OpenAI 兼容接口或 Anthropic Messages"]
    VAULT -->|"读取所选通道的凭据"| LLM
    LLM --> CLOUD["所选模型供应商"]
    API -->|"记录归档"| DB["history_store (SQLite)"]
```

## 核心数据流

1. **上传与预览**：用户上传示波器或仿真导出的 CSV，后端保存至 `DATA_DIR/uploads` 并返回 `file_id`、列名列表及前 10 行预览。
2. **自定义列映射**：用户在左侧面板指定时间列、CH1 列、可选 CH2 列以及时间/电压倍率（如 `ms -> s`、`mV -> V`）。
3. **示波器交互与框选**：前端调用 `/api/analysis/waveform` 获取降采样波形并用 ECharts 渲染双通道曲线；用户使用 `brush` 框选局部时间窗口。
4. **物理指标实测**：前端将选区 `[t_start, t_end]` 发送至 `/api/analysis/metrics`，后端加汉宁窗执行 `rfft` 计算基频、$V_{pp}$、$V_{rms}$、前 $N$ 次谐波幅值、THD 与双通道增益（dB）。
5. **“事实锚定” AI 归因**：前端将实测 `MetricsResult` 与可选电路背景发送至 `/api/diagnosis`。系统提示词强制模型只能引用传入指标 JSON 中的具体数值，不得虚构未测参数，并将本次会话自动持久化到 `DATA_DIR/history.db`。

## API 契约

| 方法 | 路径 | 用途 | 请求核心字段 | 响应核心字段 |
| --- | --- | --- | --- | --- |
| `GET` | `/api/health` | 健康检查 | - | `status` |
| `POST` | `/api/upload` | 上传 CSV 并预览 | `file` (multipart) | `file_id`, `columns`, `preview_rows`, `total_rows` |
| `POST` | `/api/analysis/waveform` | 获取降采样双通道波形 | `file_id`, `mapping`, `selection`, `max_points` | `time`, `ch1`, `ch2`, `total_points`, `returned_points` |
| `POST` | `/api/analysis/metrics` | 计算选区物理指标 | `file_id`, `mapping`, `selection` | `freq_fundamental`, `vpp`, `vrms`, `thd_percent`, `harmonics`, `gain_db`, `sample_count`, `distortion`, `spectrum_unavailable_reason` |
| `POST` | `/api/diagnosis` | 事实锚定 AI 诊断 | 必填 `metrics`，可附 `file_id`, `filename`, `mapping`, `selection`, `circuit_context` | `summary`, `model`, `is_mock`, `history_id` |
| `GET` | `/api/ai/catalog` | 查询供应商、套餐、地区及模型预设 | — | 接入通道列表 |
| `GET` | `/api/ai/status` | 查询所选通道的配置状态 | `profile`（可选） | 通道、模型、凭据来源等状态字段 |
| `GET` | `/api/history` | 获取诊断历史列表 | `limit` (query) | `HistoryRecord[]` |
| `GET` | `/api/history/{id}` | 获取单条诊断详情 | `record_id` (path) | `HistoryRecord` |
| `POST` | `/api/report` | 导出诊断报告 | `record_id` | `text/markdown` 附件（`ampscope-report-{id}.md`） |
| `GET` | `/api/report/{id}` | 直接下载诊断报告 | `record_id` (path) | 同上（浏览器直接下载） |

> 静态托管（含 PyInstaller EXE）时，`/history/:id`、`/report/:id` 等前端路由由 SPA fallback 回退到 `index.html`；`/api/*` 未命中时仍返回 404 JSON。

## 前端路由

| 路径 | 页面 | 说明 |
| --- | --- | --- |
| `/` | 诊断工作台 | 上传、列映射、示波器交互、指标与 AI 诊断 |
| `/history` | 诊断历史列表 | 空/加载/失败状态，点击进入详情 |
| `/history/:id` | 诊断记录详情 | 列映射、完整实测指标、AI 结论；缺失字段降级展示 |
| `/report/:id` | 诊断报告预览与导出 | 后端 Markdown 报告预览、下载与复制 |

## 事实锚定（Fact-Grounding）原则

- **输入强约束**：诊断接口必须携带后端实测的 `MetricsResult`，而非仅传原始描述。
- **证据引用**：提示词要求模型在归因时显式引用基频、THD、谐波阶次与幅值、增益 dB 等实测数字。
- **无密钥降级**：当前通道没有可用凭据时，返回本地模拟诊断，响应中的 `is_mock` 为 `true`。

## 桌面配置与数据存放

- 发布版通过 pywebview 使用 Edge WebView2 渲染前端。源码开发时仍可用 Vite 在浏览器预览。
- AI 配置按供应商、套餐及地区选择接入通道，每个通道独立保存密钥和模型设置。Kimi 开放平台与 Kimi Code 使用不同端点和凭据。模型支持预设和手动输入。
- 密钥写入 Windows 凭据管理器，目录和状态接口只返回配置元数据。原有 `MOONSHOT_API_KEY` 环境配置用于国内 Kimi 开放平台的兼容回退。
- 独立分发默认将 CSV 和 SQLite 历史保存在 `%LOCALAPPDATA%\AmpScope AI\data`，仓库内运行默认使用仓库根目录的 `data/`。可用 `DATA_DIR` 覆盖。

## 后续路线图

1. **完善列映射与单位预设**：支持常见示波器（Rigol / Tektronix / Keysight / Multisim）导出格式一键识别。
2. **增强信号指标**：补充直流偏置、上升/下降时间、削波对称度与相位差测量。
3. **诊断报告增强**：Markdown 导出（`/api/report`）已实现；后续可扩展波形截图与 PDF（需在历史表补充选区与波形快照字段）。
