# 03 前端示波器与交互 · 人机协作开发记录

- **负责成员**：Lyn（协作仓库 `ShibainuQAQ/ampscope-ai`，分支 `feat/oscilloscope-interactions`）
- **协作方式**：需求拆解 → 边界确认 → 代码实现 → 浏览器端到端联调验收

## 一、需求拆解

围绕「AmpScope AI · 03 前端示波器与交互」任务说明，将改动收敛为三条主线：

1. **上传预览与单位映射**：支持点击与拖拽上传 `.csv`，依据列名自动推断时间列与 `s/ms/µs/ns`、`V/mV/µV` 缩放倍率；提供“预设单位 + 自定义倍率”及首行换算实时预览，并在前端与接口层对缺列、同列重复、非数值列与时间倒序提供明确的中文报错。
2. **示波器交互与选区联动**：在 ECharts 中支持单/双通道（双 Y 轴自适应不同幅值量级）、`dataZoom` 缩放平移、独立「缩放/平移」与「框选」模式切换，以及「清除选区」恢复全量指标。
3. **会话一致性与防竞态**：重新上传或更改映射时立即使旧波形、选区、指标与诊断结论失效；快速连续框选或异步返回乱序时，仅采纳最新请求结果。

## 二、关键设计决策

1. **有效映射与草稿分离（`mapping` vs `draftMapping`）**：
   - 编辑框绑定 `draftMapping`，点击“应用映射并渲染波形”且校验通过后才写入 `mapping` 并置 `mappingApplied = true`。
   - 这样保证第 4 项在调用 `triggerDiagnosis()` 读取 `store.mapping` 时，拿到的始终是与当前 `waveform` / `metrics` 一致的已生效映射。
2. **双序号竞态防护（`contextVersion` + `metricsSeq`）**：
   - `invalidateResults()` 递增 `contextVersion` 与 `metricsSeq`，使上一文件或上一映射的在途请求返回后自动丢弃。
   - `updateSelection()` 每次递增 `metricsSeq`，快速连续框选时只有最后一次请求能写入 `metrics`。
3. **跨组零冲突边界**：
   - 不修改 `frontend/src/api/client.ts`、`MetricsPanel.vue`、`HistoryView.vue` 及任何 `backend/` 文件，避免与第 1 项 `feat/signal-algorithms` 的 `MetricsResult` 类型扩展产生冲突。
   - 保留 `session.ts` 中第 4 项的诊断/历史状态与方法（`diagnosis`、`circuitContext`、`historyList`、`diagnosing`、`loading`、`errorMessage`、`triggerDiagnosis`、`loadHistory`），并在 `WorkbenchView.vue` 仅补充向 `OscilloscopeChart` 传递选区及加载态 Props。
4. **ECharts 容器挂载稳定性**：
   - 不使用 `display: none` 隐藏图表 DOM（避免初始化宽高为 0），改用固定高度舞台配合绝对定位遮罩与 `ResizeObserver`，组件卸载时断开监听并 `dispose()`。

## 三、验证与交付

- 构建验证：`frontend` 执行 `npm run build`（`vue-tsc -b && vite build`）。
- 端到端验证：使用 `docs/04_testing/oscilloscope/generate_samples.py` 生成 4 份覆盖单/双通道、单位换算、缺列与文本列场景的测试样本，在前后端联调环境中逐项验证并保存关键操作截图至 `docs/04_testing/oscilloscope/screenshots/`。

## 四、视觉升级：移植 Antigravity 冰晶结霜特效与三档开关

- **技术移植**：参考本机 Antigravity 的 `holiday-frost-overlay` 光学绘制算法，在 `frontend/src/utils/frost.ts` 中以零外部依赖 TypeScript 实现 4 层冰晶绘制（柔和径向冰雾 + 8 桶量化碎晶微粒 + 递归蕨叶枝晶 + 1px 冰晶边弧），并通过 `FrostOverlay.vue` 接入工作台与历史页。
- **零开销与可读性保护**：
  - 仅在初次挂载时播放约 0.7s 生长动画，达到终态后立即停止 `requestAnimationFrame`（静止 `0fps`，尊重 `prefers-reduced-motion`）。
  - 示波器 `.osc-panel` 采用更温和的透明度系数（`0.68`），`.panel-card > *:not(.ampscope-frost-layer)` 保持 `z-index: 2`，绝不在 `.osc-stage` 内挂载冰霜，确保波形曲线、网格与框选交互完全清晰无遮挡。
- **三档切换**：顶栏新增「`❄ 结霜：全界面` / `仅外框` / `关闭`」胶囊按钮并持久化至 `localStorage`（`ampscope_frost_mode`）；已通过 `npm run build` 及浏览器实机验证（截图：`docs/04_testing/oscilloscope/screenshots/07_frost_theme_effect.png`）。

## 五、Claude 暖曜主题与独立实现的双像素桌宠交互

- **Claude 暖黑视觉体系**：
  - 新增共享主题状态模块 `frontend/src/utils/theme.ts`，并在 `frontend/src/style.css` 中建立基于 CSS 变量的 `claude`（默认：`#141413` 暖黑底、`#1B1A18` 暖曜卡片、`#D97757` 陶土橙主色、`#F2EFE9` 暖白文字）与 `ocean`（深海蓝）双主题切换体系。
  - `frost.ts` 新增暖白香槟与微陶土光泽结霜色板，`OscilloscopeChart.vue` 适配暖珊瑚橙（CH1）与暖琥珀金（CH2）双通道曲线。
- **独立编写的轻量双像素桌宠（`frontend/src/utils/mascots.ts` + `MascotStage.vue`）**：
  - 零第三方依赖纯 TypeScript 实现 `Claude Clawd`（陶土橙 `#D97757`）与 `Lavender Cat`（薰衣草紫 `#947FD6`）双角色像素画布渲染与物理引擎，支持自由漫步、眨眼/耳尖微动、点击跳跃冒像素气泡（`♥` / `✦`）、拖拽抛掷、叠罗汉、20 秒无操作自动打盹冒 `zZ` 气泡，以及随上传/测量/诊断/异常状态触发对应互动动作。
  - 舞台仅宠物本体响应指针事件，其余区域保持 `pointer-events: none` 不阻挡工作台交互；顶栏提供 `✻ 风格：Claude / 深海蓝`、`🐾 桌宠：开启 / 关闭` 与 `❄ 结霜` 三枚持久化开关。
  - 已通过 `npm run build` 与浏览器实机验证（截图：`docs/04_testing/oscilloscope/screenshots/08_claude_theme_and_mascots.png`）。
