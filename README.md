# AmpScope AI

基于 **FastAPI + Vue 3 + ECharts** 的放大电路波形交互式诊断工作台，支持选择多家 AI 模型参与诊断。

## v1.4.0 桌面版下载

[GitHub Release 与 SHA-256 校验文件](https://github.com/ShibainuQAQ/ampscope-ai/releases/tag/v1.4.0) · 克隆后也可以直接使用仓库根目录的文件。本版更新工作台布局和浅色、深色主题。「示波器直连」默认折叠，展开即可连接仪器或启动模拟。

| 平台 | 文件 | 启动方式 |
| --- | --- | --- |
| Windows x64 | [ampscope-ai.exe](./ampscope-ai.exe) | 双击运行 |
| macOS Apple Silicon | [AmpScope-AI-macOS-arm64.zip](./AmpScope-AI-macOS-arm64.zip) | 解压后打开应用 |
| Ubuntu 24.04 x86_64 | [AmpScope-AI-Linux-amd64.deb](./AmpScope-AI-Linux-amd64.deb) | 推荐，安装后从应用菜单启动 |
| Ubuntu 24.04 x86_64 | [AmpScope-AI-Linux-x86_64.AppImage](./AmpScope-AI-Linux-x86_64.AppImage) | 赋予执行权限后运行，需系统图形库 |

## Linux 桌面版

目标环境为 Ubuntu 24.04 x86_64 图形桌面，使用系统 Python 3.12 的 GTK 绑定。其他发行版、ARM 和不同 Python ABI 未验证。下列方式任选其一，在下载文件所在目录执行。

**DEB 安装** 由 apt 解析桌面依赖。

```bash
sudo apt update
sudo apt install ./AmpScope-AI-Linux-amd64.deb
ampscope-ai
```

**AppImage 运行** 首次使用先安装系统依赖。

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1 libfuse2t64
chmod +x AmpScope-AI-Linux-x86_64.AppImage
./AmpScope-AI-Linux-x86_64.AppImage
```

无法使用 FUSE 时可执行 `./AmpScope-AI-Linux-x86_64.AppImage --appimage-extract-and-run`。请使用普通桌面用户启动。首次体验请展开「示波器直连」，点击「启动虚拟示波器」→「连续采集」→「冻结并分析」。虚拟采集无需 VISA 或 API Key。

数据默认保存在 `$XDG_DATA_HOME/ampscope-ai/data`，未设置时为 `~/.local/share/ampscope-ai/data`。密钥优先保存在桌面的 Secret Service 中，启动时不可用则仅在当前会话有效。真实 USB 采集需要另装兼容的系统 VISA 并配置设备访问权限，Linux 真机尚未验证。

重新构建请参考 [Ubuntu 构建和窗口测试](.github/workflows/linux.yml)，用系统 Python 3.12 创建并激活虚拟环境，安装桌面依赖、Node.js 24 和 appimagetool 后运行 `bash scripts/build_linux.sh`。

## Windows 快速启动

克隆主干后，打开仓库根目录，双击 **[ampscope-ai.exe](./ampscope-ai.exe)**。无需安装 Python、Node.js 或编译源码。使用 GitHub 的 Code → Download ZIP 也可以，先解压再启动。

- 打开工作台，展开「示波器直连」，点击 **启动虚拟示波器** → **连续采集** → **冻结并分析**。虚拟模式无需仪器、VISA 或 API Key。
- 如果提示缺少 [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)，请先安装该运行时。连接真实示波器还需要 USBTMC 驱动和系统 VISA。
- 旧版 Release 可能缺少最新功能。更新主干前请关闭程序，重新启动时仍使用根目录的 EXE。

## macOS 桌面版（Apple Silicon）

本次 macOS 包基于 `af579fe`，包含虚拟示波器和 RIGOL USB 接入。虚拟模式无需仪器。真实设备需另配兼容的 VISA 运行库，尚未在 Mac 上实机验证。

克隆主干后，双击根目录的 [AmpScope-AI-macOS-arm64.zip](./AmpScope-AI-macOS-arm64.zip) 解压，将 `AmpScope AI.app` 拖到“应用程序”后双击打开。应用采用临时签名，未经 Apple 公证。更新时请先退出旧版再替换应用。密钥保存在 macOS 钥匙串，历史记录默认位于 `~/Library/Application Support/AmpScope AI/data`。

在已安装 Xcode 命令行工具、Python 3.12 和 Node.js 24 的 Apple Silicon Mac 上，从仓库根目录运行 `bash scripts/build_macos.sh`，应用和 ZIP 均输出到 `dist/`。

前端、后端和内置样本已打包进 EXE。发布包中没有 API Key、用户上传数据或诊断历史。

## 云服务器评委展示版

仓库提供基于 Docker Compose 的受控展示部署：自动构建 Vue 前端，FastAPI 单进程托管页面与 API，Caddy 配置 HTTPS 和统一访问密码，SQLite 与上传文件保存在持久化数据卷中。Linux 服务器可通过 `AI_PROFILE`、`AI_API_KEY`、`AI_BASE_URL`、`AI_MODEL` 和 `AI_PROTOCOL` 配置模型，原有 Kimi 环境变量继续兼容。

详细步骤见 [云服务器展示部署说明](./deploy/README.md)。该方案适合短期评委演示，不是面向不特定用户的多租户系统。现场讲解可参照 [6 分钟评委展示稿](./docs/judge-demo-script.md)。

作品的端云双模式、API 密钥隔离、CSV 生命周期与 SSH 密钥运维设计见 [云端部署与数据安全管理](./docs/cloud-data-security.md)。

## 核心功能

- **自定义 CSV 列映射**：支持各类示波器/仿真导出的 CSV 数据，灵活映射时间列、CH1（输入/输出）及可选 CH2 通道与单位缩放。
- **虚拟示波器双通道框选**：基于 ECharts 实现双通道波形联动展示、缩放（`dataZoom`）与时间区间框选（`brush`）。
- **FFT / THD 物理指标实测**：基于选区信号自动计算基频、峰峰值 Vpp、有效值 Vrms、前 N 次谐波幅值、总谐波失真（THD）及双通道增益（dB）。
- **“事实锚定” AI 故障归因**：使用当前选择的 AI 模型，根据实测物理指标和电路背景进行故障推理。
- **历史回溯**：本地 SQLite 记录每次诊断的波形元信息、映射配置、实测指标与 AI 结论；支持按记录 ID 查看详情，旧记录字段缺失时降级展示。
- **诊断报告导出**：历史详情与诊断结果可直接生成并下载 Markdown 报告（文件名、列映射、实测指标、模型与 AI 结论，`POST /api/report`），支持报告页预览与复制。
- **Windows 桌面启动**：通过 `scripts/build_exe.ps1` 打包前端与后端。启动 `.exe` 后在独立窗口中打开工作台，可载入内置样本、回看历史并导出报告。

## 技术栈

- **后端**：Python 3.12+、FastAPI、Uvicorn、Pydantic v2、NumPy、SciPy、Pandas、HTTPX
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
│   │   ├── services/        # csv_parser, signal_metrics, llm_client, history_store, report_builder
│   │   ├── main.py
│   │   └── static/          # 打包时生成的前端资源
│   ├── seed_data/           # 内置波形样本预留目录
│   ├── tests/               # pytest 单元测试与接口测试
│   ├── launcher.py          # 本地服务与独立窗口启动器
│   ├── build_exe.spec       # PyInstaller 打包配置
│   ├── pyproject.toml       # ruff & pytest 配置
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   │   ├── api/             # Axios API 客户端
│   │   ├── components/      # 上传、列映射、示波器、指标、AI 诊断面板
│   │   ├── router/
│   │   ├── stores/          # Pinia 会话状态
│   │   └── views/           # 工作台、历史列表/详情、报告预览
│   └── vite.config.ts
├── docs/
│   ├── 01_requirements/     # 需求文档与协作记录
│   ├── 02_design/           # 设计文档与协作记录
│   ├── 03_coding_logs/      # 编码协作记录
│   ├── 04_testing/          # 测试文档与协作记录
│   ├── architecture.md      # 架构与 API 契约文档
│   └── ci-workflow.yml.example
├── scripts/
│   └── build_exe.ps1        # Windows 打包脚本
├── .editorconfig
├── .env.example
├── .gitattributes
└── .gitignore
```

## 源码开发

### 1. 环境变量配置

复制 `.env.example` 为 `.env`，按需填写 Kimi API Key（未配置时 AI 诊断会自动返回模拟提示文本，不影响本地波形与指标分析）：

```bash
cp .env.example .env
```

### 2. 启动后端

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
.\backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --reload --port 8000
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

## Windows EXE 打包

从仓库根目录在 PowerShell 中执行：

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python -m pip install -r backend/requirements-desktop.txt
npm.cmd --prefix frontend ci
.\scripts\build_exe.ps1
```

构建成功后脚本校验并更新根目录的 `ampscope-ai.exe`，上一个版本保存在本地 `backend/dist/previous-launcher.exe`。发布时请将根目录 EXE 与对应源码一起提交。若文件被占用，请退出程序后重新构建。

运行桌面版需要 [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。缺少运行时时，启动器会显示安装提示。前端开发仍可用 Vite，在浏览器中预览工作台。

桌面版在仓库内运行时使用仓库根目录的 `data/`。独立分发时默认使用 `%LOCALAPPDATA%\AmpScope AI\data`，已存在的 EXE 同目录旧数据库会在默认位置没有历史时继续使用。改变启动目录不会切换默认历史库。

桌面版按启动目录、应用数据根目录和 EXE 所在目录的顺序查找 `.env`，读取第一个存在的文件。可通过 `DATA_DIR` 明确指定存储位置。`.env` 中的相对路径以该文件所在目录为准。前端静态资源和内置样本目录随 EXE 打包。

## 环境变量说明

桌面版的 **AI 配置** 支持 GPT、Claude、DeepSeek、Kimi 开放平台、Kimi Code、小米 MiMo、Gemini、GLM 和 MiniMax。先选择供应商、套餐及地区，再从预设中选择模型或手动输入模型 ID，点击「保存并启用」。预设是可选示例，模型权限以提供商控制台为准。

Kimi Code 与 Kimi 开放平台、小米 MiMo Token Plan 与按量付费分别使用各自的官方端点。MiniMax 的订阅 Key 与按量 Key 也按通道分开保存。Google 入口使用 AI Studio API Key，Claude 入口使用 Anthropic API Key。智谱提供开放平台通道，GLM Coding Plan 仅供官方指定环境使用。订阅渠道可能限制应用或使用场景，以服务商的套餐条件为准。

桌面版按 API 通道管理密钥，Windows 使用当前用户的凭据管理器。切换通道不会复用上一条通道的密钥。旧版窗口已保存的 Kimi 密钥继续供国内开放平台使用；`MOONSHOT_API_KEY`、`KIMI_MODEL` 和 `KIMI_BASE_URL` 仍可用于该通道的本地配置。「测试模型」会向选定模型发送一条简短消息，可能消耗少量额度，波形和电路背景不参与测试。验证状态在本次运行内有效。

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `MOONSHOT_API_KEY` | 空 | Kimi（Moonshot）API Key，请勿提交真实密钥 |
| `KIMI_BASE_URL` | `https://api.moonshot.cn/v1` | Kimi OpenAI 兼容接口地址 |
| `KIMI_MODEL` | `kimi-k2.6` | 国内 Kimi 开放平台的默认模型 |
| `AI_PROFILE` | 空 | Linux 服务端模型通道；留空使用原有 Kimi 配置 |
| `AI_API_KEY` | 空 | Linux 服务端模型密钥，请勿提交真实密钥 |
| `AI_BASE_URL` | 空 | 可选的模型接口地址覆盖 |
| `AI_MODEL` | 空 | 可选的模型 ID 覆盖 |
| `AI_PROTOCOL` | 空 | 可选的协议覆盖：`openai`、`openai-responses`、`anthropic` |
| `DATA_DIR` | `./data` | 上传 CSV 与 SQLite 历史库存放目录 |
| `CORS_ORIGINS` | `http://localhost:5173` | 允许跨域来源，多个可用逗号分隔 |
| `MAX_UPLOAD_MB` | `20` | 单个 CSV 上传大小上限，单位 MiB |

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

## 桌面示波器采集

在工作台找到「示波器直连」。选择虚拟示波器并连接，可切换七种信号和时基。连续采集时暂停只影响软件。冻结并分析会将当前屏幕帧作为 CSV 送入原分析流程，模拟文件名带 SIM 标记。保存 CSV 后可重新导入。事件按钮可保存最近一次报警及前后各最多两帧的 JSON，切换配置或断开前请保存。

实机功能处于实验阶段。安装支持 USB 的系统 VISA 及 USBTMC 驱动，用 USB Device 口连接。扫描后手动选择仪器，连接仅查询身份。参考 [RIGOL MSO1000Z/DS1000Z Programming Guide 2015-12](https://www.rigol.com/dam/global/downloads/brochures/en/program-guide/oscilloscopes/DS1000Z_ProgrammingGuide_EN.pdf)。仅支持匹配型号的 NORM 屏幕数据，读取会设置波形传输参数，并非深存储采集。打开 CH1，双通道时先停止仪器并打开 CH2。CH1 为输出，CH2 为输入。写入仪器会改变实际设置，请核对回读。云端不开放设备桥接。

报警按连续三帧确认，冷却五秒。增益基准为首次有效值。削顶判据为峰值附近驻留比例，方波也可能触发。刷新率表示软件读取速度。Windows 真机型号、波形误差、控制回读、拔线恢复及 Apple Silicon 实机均待验证。
