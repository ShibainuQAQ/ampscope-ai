# AmpScope AI

基于 **FastAPI + Vue 3 + ECharts** 与 **Kimi 大模型** 的放大电路波形交互式诊断工作台。

## 核心功能

- **自定义 CSV 列映射**：支持各类示波器/仿真导出的 CSV 数据，灵活映射时间列、CH1（输入/输出）及可选 CH2 通道与单位缩放。
- **虚拟示波器双通道框选**：基于 ECharts 实现双通道波形联动展示、缩放（`dataZoom`）与时间区间框选（`brush`）。
- **FFT / THD 物理指标实测**：基于选区信号自动计算基频、峰峰值 $V_{pp}$、有效值 $V_{rms}$、前 $N$ 次谐波幅值、总谐波失真（THD）及双通道增益（dB）。
- **“事实锚定” AI 故障归因**：调用 Kimi 大模型（兼容 OpenAI 接口），严格依据实测物理指标 JSON 进行放大电路故障推理，禁止脱离实测数据编造结论。
- **历史回溯**：本地 SQLite 记录每次诊断的波形元信息、映射配置、实测指标与 AI 结论。
- **报告导出与打包（规划中）**：后续支持诊断报告导出（`/api/report`）与桌面端一键打包 `.exe`（`scripts/build_exe.ps1`）。

## 技术栈

- **后端**：Python 3.12+、FastAPI、Uvicorn、Pydantic v2、NumPy、SciPy、Pandas、OpenAI Python SDK
- **前端**：Vue 3、TypeScript、Vite、Pinia、Vue Router、ECharts、Axios
- **存储**：SQLite（标准库 `sqlite3`）

## 目录结构

```text
ampscope-ai/
├── .github/
│   └── pull_request_template.md
├── backend/
│   ├── app/
│   │   ├── api/routes/      # health, upload, analysis, diagnosis, history, report
│   │   ├── core/            # config.py
│   │   ├── schemas/         # Pydantic 数据模型
│   │   ├── services/        # csv_parser, signal_metrics, llm_client, history_store
│   │   └── main.py
│   ├── tests/               # pytest 单元测试与接口测试
│   ├── pyproject.toml       # ruff & pytest 配置
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   │   ├── api/             # Axios API 客户端
│   │   ├── components/      # 上传、列映射、示波器、指标、AI 诊断面板
│   │   ├── router/
│   │   ├── stores/          # Pinia 会话状态
│   │   └── views/           # 工作台与历史页面
│   └── vite.config.ts
├── docs/
│   ├── architecture.md      # 架构与 API 契约文档
│   └── ci-workflow.yml.example
├── scripts/
│   └── build_exe.ps1        # 一键打包骨架脚本
├── .editorconfig
├── .env.example
├── .gitattributes
└── .gitignore
```

## 快速开始

### 1. 环境变量配置

复制 `.env.example` 为 `.env`，按需填写 Kimi API Key（未配置时 AI 诊断会自动返回模拟提示文本，不影响本地波形与指标分析）：

```bash
cp .env.example .env
```

### 2. 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

健康检查：`GET http://127.0.0.1:8000/api/health` 返回 `{"status": "ok"}`。

### 3. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

浏览器访问 `http://localhost:5173`，开发服务器已配置 `/api` 代理至 `http://127.0.0.1:8000`。

### 4. 运行测试与检查

```powershell
# 后端测试与代码检查
cd backend
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .

# 前端类型检查与构建
cd ..\frontend
npm run build
```

## 环境变量说明

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `MOONSHOT_API_KEY` | 空 | Kimi（Moonshot）API Key，请勿提交真实密钥 |
| `KIMI_BASE_URL` | `https://api.moonshot.cn/v1` | Kimi OpenAI 兼容接口地址 |
| `KIMI_MODEL` | `kimi-k2-turbo-preview` | 使用的模型名称 |
| `DATA_DIR` | `./data` | 上传 CSV 与 SQLite 历史库存放目录 |
| `CORS_ORIGINS` | `http://localhost:5173` | 允许跨域来源，多个可用逗号分隔 |

## 协作规范

- **分支策略**：请勿直接向 `main` 推送业务代码。新功能请从 `main` 切出 `feat/<功能名>`（或修复切出 `fix/<问题名>`），完成后提交 Pull Request 经 CI 检查与 Review 后合入。
- **提交规范**：遵循 Conventional Commits（如 `feat: ...`、`fix: ...`、`docs: ...`、`chore: ...`、`test: ...`）。
- **密钥安全**：严禁将 `.env`、API Key 或测试数据中的敏感内容提交到仓库。

### 启用 CI

由于部分 GitHub OAuth Token 默认不含 `workflow` 权限，初始化仓库时已将 CI 配置模板保存至 [docs/ci-workflow.yml.example](docs/ci-workflow.yml.example)。需要启用 GitHub Actions 时，由拥有 `workflow` 权限的成员执行以下操作（或由仓库管理员直接在网页端添加）：

```bash
gh auth refresh -h github.com -s workflow
cp docs/ci-workflow.yml.example .github/workflows/ci.yml
```

随后提交并推送 `.github/workflows/ci.yml` 即可激活自动检查。
