# 前端视觉改版验证（editorial dark · 去 AI 味）

本目录记录「去掉 AI 仪表盘感、向成熟产品 UI 靠拢」这一轮改版的改动与浏览器验证证据。

## 设计方向

参考对象：Anthropic / Claude 官网的暖炭底色与衬线标题、Linear 的克制层级与细描边、Vercel 的中性留白与单色强调。核心原则：

- **哑光表面 + 发丝描边**，不再使用玻璃拟态、浮动光斑与装饰性阴影。
- **单一强调色**（陶土橙 `#C96442`）只用于主操作与关键状态，其余全部为暖灰阶。
- **衬线标题 + 无衬线正文 + 等宽数字**的三层排版（沿用仓库既有的 Source Serif 4 / Noto Serif SC / Inter / JetBrains Mono）。
- **克制动效**：150–300ms 的淡入、位移 ≤ 8px、悬停只改变背景/描边；不做无限循环装饰动画。
- 删除了初版的极光背景、玻璃模糊、渐变扫光按钮、霓虹曲线、扫描线、旋转轨道、呼吸灯、指针光晕等元素。

## 主要改动

| 范围 | 改动 |
| --- | --- |
| 默认主题 | 默认改为「暖炭」深色主题；主题循环：暖炭 / 羊皮纸 / 石墨 / 冷灰；标签去掉品牌化与科幻化措辞 |
| 背景 | 极接近纯色的暖炭底（顶部一层极弱径向提亮），无动画、无网格、无光斑 |
| 导航 | 实色吸顶、发丝下划线、短距离下划线生长；移除玻璃模糊与在线呼吸灯 |
| 面板 | 12px 圆角、1px 发丝描边、哑光底色；悬停只提亮描边，无位移/发光 |
| 按钮 | 主按钮为实色陶土橙，取消渐变、扫光、按下缩放；次按钮为透明描边 |
| 数据源 / 映射 | 虚线拖拽区、聚焦细光环；删除旋转渐变光环与上浮图标 |
| 示波器 | 曲线改为陶土橙 + 灰蓝细线（1.4px），坐标轴弱化为中性灰；删除霓虹光晕、渐变面积、扫描线与空态动画；空态仅保留静态波形符号与提示；缩放滑条关闭数据阴影 |
| 指标面板 | 规格表式分隔行（去掉盒中盒）、数字滚动动画保留但缩短至约 0.6s、删除「● 实测」徽标与旋转图标 |
| AI 诊断 | 推理中改为简单环形加载 + 骨架行；结果卡片淡入；删除旋转轨道、扫光、渐变高光线、徽标脉冲 |
| 历史 | 记录卡改为发丝边框 + 极轻背景提亮；删除悬浮位移、发光与旋转空态；占位/旧记录徽标统一为中性描边 |
| 详情 / 报告 | 章节级联淡入缩短至 300ms 内；报告纸张去装饰高光线，保留打印白底样式 |
| 通用 | 中性细滚动条、自定义中性下拉箭头、`prefers-reduced-motion` 全面降级；移除指针光晕组件调用 |

## 验证结果

```text
npm run build（vue-tsc -b && vite build）  ✅ 通过，无类型错误
浏览器自动化 theme-verify.js               ✅ 27 checks，0 failed
后端 ruff check . / pytest -q              ✅ All checks passed / 51 passed（本轮未改后端）
```

覆盖检查包括：默认暖炭主题、哑光面板与圆角、无 backdrop blur、衬线标题、非纯黑背景层次、实色主按钮（无渐变）、无极光装饰层、实色导航、工作台/历史/诊断/报告入场动画、数字滚动落定、四主题循环、打印白底、960px 无横向溢出、reduce-motion 动画归零、无 JS 报错等。

复跑方式：

```powershell
cd frontend; npm run build
cd ..; rm -r backend/app/static; mkdir backend/app/static; copy-item -recurse frontend/dist/* backend/app/static/
# 启动后端后
node ..\.e2e-tools\theme-verify.js --base http://127.0.0.1:8000
```

> `theme-verify.js` 位于仓库外的工作区 `.e2e-tools/`，仅用于本地验证，不随仓库提交。

## 截图

| 文件 | 内容 |
| --- | --- |
| `01_workbench_empty.png` | 暖炭主题工作台空态 |
| `02_workbench_loaded.png` | 双通道波形（陶土橙 / 灰蓝细线）与规格表指标 |
| `03a_workbench_diagnosis_pending.png` | 诊断推理中（简单环形加载 + 骨架行） |
| `03_workbench_diagnosis.png` | 占位诊断结果与记录链接 |
| `04_history_list.png` | 历史记录列表 |
| `05_history_detail.png` | 历史详情 |
| `06_report_preview.png` | 报告预览（衬线标题、中性引用块） |
| `07_theme_parchment.png` | 羊皮纸浅色主题 |
| `08_theme_graphite.png` | 石墨主题 |
| `09_theme_cool_grey.png` | 冷灰主题 |
| `10_report_print.png` | 打印模式白底报告 |
| `11_workbench_narrow.png` | 960px 窄视口 |

## 注意

- 默认主题为「暖炭」，桌宠与结霜装饰默认关闭，可在「外观」菜单中重新开启；指针光晕已移除。
- 主题偏好使用新的 `localStorage` 键（`ampscope_ui_theme_v3` 等），旧缓存不会覆盖新的默认主题。
- 全部改动仍停留在工作区，**尚未提交**（分支 `style/premium-dark-motion`）。
