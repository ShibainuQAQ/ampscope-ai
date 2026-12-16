# AmpScope AI 云服务器评委展示版

这套部署面向**短期、受控的小范围展示**：FastAPI 提供页面和 API，SQLite 保存历史，Caddy 自动申请 HTTPS 证书，并用统一密码保护整个站点。不需要为评委开发一套用户系统，也不改变原 Windows 桌面版的使用方式。

## 架构

```text
评委浏览器 → HTTPS → Caddy（统一密码、20 MB 请求限制）
                         │ 仅容器内网访问
                         └→ FastAPI（单进程）
                               ├─ Vue 前端静态文件
                               ├─ /data/history.db
                               └─ /data/uploads/
```

应用容器没有公网端口，只有 Caddy 对外提供 `80/443`。模型密钥仅注入应用容器，不会通过 `/api/ai/status` 返回。

## 云端波形库与现场上传

- 在展示页点击“上传 CSV”，或将文件拖入左侧数据源区域，即可通过普通 HTTPS 上传；电脑、手机浏览器和手机流量均可使用，无需 SSH。
- 上传成功的原始 CSV 会持久化到 `ampscope_data` 数据卷的 `/data/uploads/`，容器重建或服务器重启后仍可加载。
- 左侧“云端波形库”支持刷新列表、跨设备重新加载。评委直接点击文件名即可恢复波形与默认通道映射，不必重复上传。
- 所有持展示密码的人共享同一个波形库和诊断历史，访客无法删除共享文件；不要把敏感或涉密实验数据上传到此展示实例。
- 单文件上限由 `MAX_UPLOAD_MB` 控制，默认 20 MB。现场展示前应实际测试一次手机上传，并预留数据备份。

模型 API Key 只写在服务器 `deploy/.env`，文件权限应设为 `600`。它不是浏览器配置，也不应提交到 GitHub；更换密钥只需更新该文件并重建 `app` 容器。

## 准备条件

- 云服务器：建议 2 核 2 GiB 内存、40 GiB 硬盘，Ubuntu 22.04。
- Docker Engine 与 Docker Compose 插件。
- 一个域名，A 记录指向服务器公网 IPv4；如配置 AAAA，也必须指向正确地址。
- 云安全组仅开放：
  - `22/TCP`：仅你们自己的管理 IP；
  - `80/TCP`、`443/TCP`、`443/UDP`：展示期间开放。
- 不要对公网开放 `8000` 或 `5173`。

先检查 Docker：

```bash
docker --version
docker compose version
```

### 2 GiB 服务器建议增加 Swap

先运行 `swapon --show`。如果已有可用 Swap，不要重复添加。

```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## 部署

### 1. 获取项目并创建本地配置

```bash
git clone https://github.com/ShibainuQAQ/ampscope-ai.git
cd ampscope-ai/deploy
cp env.example .env
chmod 600 .env
```

编辑 `.env`：

```dotenv
DOMAIN=demo.example.com
CORS_ORIGINS=https://demo.example.com
DEMO_AUTH_USER=judge
DEMO_AUTH_HASH=这里填写下一步生成的密码哈希

AI_PROFILE=kimi-cn
AI_API_KEY=你的模型密钥
AI_BASE_URL=https://api.moonshot.cn/v1
AI_MODEL=你实际有权限的模型
AI_PROTOCOL=openai
MAX_UPLOAD_MB=20
```

`AI_PROFILE` 也支持仓库 `backend/app/services/ai_providers.py` 中的其他通道。`AI_PROTOCOL` 可填 `openai`、`openai-responses` 或 `anthropic`。留空 `AI_PROFILE` 时，仍兼容旧的 `MOONSHOT_API_KEY`、`KIMI_BASE_URL` 和 `KIMI_MODEL`。

### 2. 生成评委访问密码哈希

```bash
docker run --rm caddy:2 caddy hash-password
```

命令会要求输入两次密码，然后输出 bcrypt 哈希。把完整哈希填入 `DEMO_AUTH_HASH`。

**Compose 的 `.env` 中，哈希里的每个 `$` 都要写成 `$$`。** 例如 `$2a$14$...` 应写成 `$$2a$$14$$...`。这是评委入口密码，不能和模型密钥相同。

### 3. 构建并启动

```bash
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 app caddy
```

应用健康检查：

```bash
docker compose exec app python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/health').read().decode())"
```

预期返回：

```json
{"status":"ok"}
```

然后访问 `https://你的域名`，输入 `.env` 中设置的展示用户名和密码。首次申请证书时，确认域名解析已生效，并且安全组与系统防火墙均允许 `80/443`。

## 展示前检查

1. 用内置样本完整走一次“上传 → 列映射 → 框选 → 指标 → AI 诊断 → 报告导出”。
2. 确认诊断响应中的 `is_mock` 不是 `true`；否则检查 `AI_API_KEY`、模型权限和服务器出网。
3. 确认上传超过 `MAX_UPLOAD_MB` 的 CSV 会被拒绝。
4. 另开浏览器隐私窗口，确认未输入密码时不能访问页面或 API。
5. 准备一份已导出的报告和演示录屏，避免现场网络或模型服务异常影响展示。
6. 不要把 `.env`、模型密钥、Caddy 日志或 `docker compose config` 的完整输出发给评委。

## 数据备份

历史数据库与上传文件都在 `ampscope_data` 卷中。备份前先让 SQLite 生成一致性副本，再打包数据卷：

```bash
mkdir -p backups
docker compose exec -T app python -c "import sqlite3; source=sqlite3.connect('/data/history.db'); target=sqlite3.connect('/data/history-backup.db'); source.backup(target); target.close(); source.close()"
docker compose exec -T app tar czf - -C /data . > "backups/ampscope-$(date +%F-%H%M%S).tar.gz"
```

## 展示结束与更新

临时停止网站，但保留数据：

```bash
docker compose stop
```

恢复展示：

```bash
docker compose start
```

更新代码：

```bash
git pull
cd deploy
docker compose up -d --build
```

`docker compose down` 会删除容器但保留数据卷。**不要在需要保留历史时执行 `docker compose down -v`，后者会删除数据。**

## 适用范围

这是受控展示方案，不是多租户公网 SaaS：

- 所有持密码者共享上传文件、诊断历史和服务器端模型额度；
- Basic Auth 只负责入口隔离，不提供用户级权限或审计；
- 若要长期公开给不特定用户，仍需增加登录、用户数据隔离、个人限流、个人配额和管理后台。

## 共享演示限制

Compose 强制启用 CLOUD_DEMO。仅用于受邀人员和公开样本，所有访客都能查看文件与诊断历史。服务端禁止访客删除，运维人员负责清理数据卷及备份。桌面版使用本机波形库，可删除本机 CSV。

- 单进程部署，勿增加 worker 或副本。默认单文件 20 MiB，REQUEST_LIMIT_MB 为整个请求预留 21 MiB，调整时需大于 MAX_UPLOAD_MB。DEMO_STORAGE_MB 默认限制已上传 CSV 合计 512 MiB，不含数据库、备份和临时文件。
- 新部署的 env.example 设置 DEMO_RETENTION_HOURS=24。启动时及每五分钟，按文件修改时间和历史创建时间分别清理到期记录。仅在专用演示卷上启用，此规则也会清理已有过期数据。旧配置未设置时或值为 0 时不自动删除。内置样本源文件和外部备份不受影响。
- DEMO_AI_DAILY 默认为每日 100 次，按 UTC 零点重置，计数写入数据卷。设为 0 暂停诊断。DEMO_AI_PER_MINUTE 默认每分钟 6 次，DEMO_AI_CONCURRENCY 默认同时 2 次。所有访客共享，失败和模拟诊断也计数。次数限制不能保证费用上限，请另设供应商预算。波形与指标分析不占用额度。
- 修改 deploy/.env 后重建容器使配置生效。上线前验证共享删除返回 403、超限返回 429、暂停诊断返回 503。请勿将应用端口直接公开。
