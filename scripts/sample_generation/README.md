# 生成波形样本

从仓库根目录运行 `python scripts/sample_generation/generate_samples.py`。脚本只依赖 Python 标准库，将四组可重复生成的 CSV 写到 `backend/seed_data/`。使用 `--output <目录>` 可写到其他目录。加 `--include-single` 会同时生成 `single_channel.csv`，供无 CH2 的回归测试使用。同名样本会被覆盖。

四组双通道样本均使用 64 kHz 采样率、1 kHz 正弦输入、1024 个采样点。导入时将 `time_s`、`ch1_v` 和 `ch2_v` 分别映射到时间、CH1 和 CH2，倍率均为 1。单通道样本只映射前两列。

正常样本的 CH1 峰峰值为 2 V，交流有效值约为 0.7071 V，CH2 振幅是 CH1 的两倍。现有 `gain_db` 采用 CH1/CH2 的交流有效值比，因此返回约 −6.02 dB。三组异常样本只改变 CH2，便于与正常样本及 CH1 输入对照。样本为合成数据，真实示波器 CSV 的联调留待获取实测文件后进行。
