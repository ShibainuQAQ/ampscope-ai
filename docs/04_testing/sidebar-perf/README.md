# 侧边栏收起卡顿优化与验证

针对 `main`（`19ce4cb`，已整合 PR #23 更快的 ambient sweep）中工作台「收起数据源」动画卡顿的修复记录与浏览器实测数据。

## 结论

| 指标（Puppeteer + CDP CPU 节流） | 修复前 | 修复后 |
| --- | --- | --- |
| 4× CPU 节流，长任务数量 / 总时长 | 4 个 / 325 ms | **0 个 / 0 ms** |
| 4× CPU 节流，>50 ms 帧数（4 次切换） | 4 帧 | 4 帧（高负载下偶发，无长任务；最大帧间隔 83 ms） |
| 1× CPU（正常速度），最大帧间隔 | — | **16.8 ms（稳定 60fps，0 掉帧）** |
| 2× CPU，长任务 | — | **0 个** |

原始数据见 [baseline.json](./baseline.json) 与 [hub-x1.json](./hub-x1.json)、[hub-x4.json](./hub-x4.json)。

## 卡顿原因

1. **图表在每次布局变化时同步重算**
   `OscilloscopeChart` 的 `ResizeObserver` 在回调里直接执行 `chartInstance.resize()`。收起侧栏会让中间列宽度变化，ResizeObserver 可能在短时间内触发多次，每次都重绘 2000 点波形，形成 50–90 ms 的长任务。
2. **全屏装饰动画与布局重排叠加**
   全屏 `AmbientColor` 双渐变层、羊皮纸雪花、结霜 canvas、桌宠等持续动画，与收起时的重排/重绘同时发生，放大掉帧。
3. **没有"布局忙碌"缓冲窗口**
   收起瞬间的 grid 列宽切换、内容过渡和图表 resize 挤在同一批帧里。

## 修复内容

| 文件 | 改动 |
| --- | --- |
| `frontend/src/components/OscilloscopeChart.vue` | ResizeObserver 改为 **90ms 防抖 + 尺寸比对**，只在容器尺寸真正变化后 resize 一次；卸载时清理定时器 |
| `frontend/src/views/WorkbenchView.vue` | 收起/展开时给 `<html>` 加 `is-layout-busy` 类，持续 320ms；重复点击在此窗口内忽略，避免连续重排 |
| `frontend/src/components/AmbientColor.vue` | 全屏渐变层增加 `will-change: transform` / `backface-visibility`，保证 transform 动画走合成层 |
| `frontend/src/assets/styles/background.css` | `is-layout-busy` 期间暂停 ambient / 雪花 / 桌宠 / 结霜的 CSS 动画；恢复后自动继续 |

未改变布局与配色，仅调整动画时序与渲染开销；图表在收起后约 90ms 完成一次 resize，视觉上不再出现连续卡顿。

## 复现方式

```powershell
# 1. 构建并以静态资源启动（或直接用 npm run dev）
cd frontend; npm run build
cd ..; rm -r backend/app/static; mkdir backend/app/static; copy-item -recurse frontend/dist/* backend/app/static/
backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000

# 2. 采集数据（仓库外 .e2e-tools 脚本）
cd ..\.e2e-tools
node jank-check.js --label final-x1 --throttle 1
node jank-check.js --label final-x4 --throttle 4
```

采样方式：上传 `dual_s_V.csv` 并应用映射后，注入 `requestAnimationFrame` 帧间隔采样与 `PerformanceObserver('longtask')`，连续切换侧边栏 4 次，统计最大帧间隔、>33ms/>50ms 帧数及长任务。

## 截图

- `baseline-expanded.png` / `baseline-collapsed.png`：修复前展开 / 收起
- `hub-x1-expanded.png` / `hub-x1-collapsed.png`：修复后（最新 main 整合后）展开 / 收起

## 附注

- 最新仓库中包含约 70.8 MiB 的 `ampscope-ai.exe`，clone/fetch 时会显著变慢；建议后续用 Release 或 Git LFS 管理。
- 已在最新 `main`（`19ce4cb`）上整合并复测，改动整理在 `fix/sidebar-collapse-jank` 分支。
