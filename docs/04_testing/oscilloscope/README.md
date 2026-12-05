# 前端示波器与交互测试样本与验收清单（03）

## 样本说明

使用同目录下 [generate_samples.py](./generate_samples.py) 生成至 `samples/`：

| 文件名 | 列名 | 参数与特征 | 期望验证结果 |
| --- | --- | --- | --- |
| `single_ms_mV.csv` | `Time(ms),CH1(mV)` | 1 kHz 正弦波，幅值 500 mV，$f_s = 100\text{ kHz}$，时长 20 ms（2000 行） | 自动识别 `ms`（×1e-3）与 `mV`（×1e-3）；单条曲线；全量基频 ≈ 1000 Hz、Vpp ≈ 1.0 V、Vrms ≈ 0.354 V |
| `dual_s_V.csv` | `time_s,vout_V,vin_V` | 1 kHz 正弦波，`vin` 0.1 V、`vout` -2.0 V（反相 20 倍），2000 行 | 双通道显示两条曲线（左/右 Y 轴）；`CH1=vout_V, CH2=vin_V` 增益 ≈ 26.02 dB |
| `invalid_text_column.csv` | `time_s,note,ch1_V` | `note` 列全为文本，200 行 | 将 CH1 映射到 `note` 后点击应用，显示中文报错提示且指标保持为空 |
| `single_column.csv` | `value` | 仅 1 列，50 行 | 上传后提示「至少需要时间列和一个通道列」，应用按钮禁用 |

## 验收清单（2026-12-05 浏览器联调实测）

- [x] **a) 单通道与单位换算**：上传 `single_ms_mV.csv`，自动推断 `Time(ms)` 为 `毫秒 (ms · ×1e-3)`、`CH1(mV)` 为 `毫伏 (mV · ×1e-3)`；应用后显示单条曲线，全量实测基频 `1000.00 Hz`、Vpp `1.0000 V`、Vrms `0.3536 V`、THD `0.000 %`（截图：`screenshots/01_single_ms_mv.png`）。
- [x] **b) 缩放、框选、清除与竞态**：切换「框选」框选 `4.166 ms ~ 13.076 ms`，指标同步更新（样本数 `891`，基频 `1002.46 Hz`）；点击「清除选区」恢复全量（样本数 `2000`，基频 `1000.00 Hz`）；快速连续两次框选后最终停留在第二次选区 `14.380 ms ~ 20.212 ms`（样本数 `561`，基频 `1008.05 Hz`），无竞态回退（截图：`screenshots/02_brush_selection.png`）。
- [x] **c) 切换双通道文件与旧态失效**：上传 `dual_s_V.csv` 后旧选区与旧指标立即清空；应用映射 `CH1=vout_V, CH2=vin_V` 后显示双通道曲线及左右双 Y 轴，实测增益 `26.02 dB`（截图：`screenshots/03_dual_channel_gain.png`）。
- [x] **d) 无效非数值列反馈**：上传 `invalid_text_column.csv` 并映射 `CH1=note`，首行预览提示 `首行 "invalid_text_0" 非有效数值`，应用后显示「映射列中没有可用数值，请检查是否选错列（原文：No valid numeric samples remain after column mapping）」，指标保持为空（截图：`screenshots/04_invalid_text_col.png`）。
- [x] **e) 缺列上传反馈**：上传 `single_column.csv`，显示「至少需要时间列和一个通道列」及「CSV 至少需要时间列和一个通道列」，应用按钮禁用（截图：`screenshots/05_single_column_error.png`）。
- [x] **f) 重复列映射校验**：将时间列与 CH1 同选为 `Time(ms)`，显示红字校验错误「时间列与 CH1 不能选择同一列」并禁用应用按钮（截图：`screenshots/06_duplicate_col_validation.png`）。
- [x] **g) 构建检查**：`frontend` 目录执行 `npm run build`（`vue-tsc -b && vite build`）通过。
