import re
from threading import Lock

import numpy as np

from app.services.signal_metrics import compute_signal_metrics


def decode(pre, data):
    fmt, mode, n, _, dx, x0, xr, dy, y0, yr = map(float, pre.split(","))
    if fmt or mode or len(data) != n or n < 2 or dx <= 0 or dy <= 0:
        raise ValueError("波形截断或格式异常，请检查通道显示及采集模式")
    return x0 + (np.arange(len(data)) - xr) * dx, (np.array(data, float) - yr - y0) * dy


def simulate(kind, index, scale):
    t = np.arange(1200) * scale / 100
    phase = 2 * np.pi * 1000 * t
    x = np.sin(phase)
    y = 2 * np.sin(phase + 0.3)
    if kind == "方波":
        y = np.where(x >= 0, 2.0, -2.0)
    elif kind == "三角波":
        y = np.arcsin(x)
    elif kind == "削顶":
        y = y.clip(-1, 1)
    elif kind == "交越":
        y = np.sign(y) * np.maximum(abs(y) - 0.6, 0)
    elif kind == "噪声":
        y += np.random.default_rng(index).normal(0, 0.15, len(t))
    elif kind == "丢失":
        y *= 0
    return t, y, x


class Scope:
    def __init__(self):
        self.lock = Lock()
        self.rm = self.dev = self.model = None
        self.resources = []
        self.index = 0

    def close(self):
        self.model = None
        dev, self.dev = self.dev, None
        if dev:
            dev.close()

    def call(self, action, args):
        with self.lock:
            try:
                return self.perform(action, args)
            except ValueError as exc:
                return {"error": str(exc)}
            except Exception as exc:
                self.close()
                reason = str(exc).upper()
                if "TMO" in reason or "TIMEOUT" in reason:
                    return {"error": "USB 通信超时，请重新连接", "lost": True}
                if "BUSY" in reason or "LOCK" in reason:
                    return {"error": "设备被占用，请关闭其他仪器软件", "lost": True}
                return {"error": "无法通信，请检查 USB 连接和 VISA 驱动", "lost": True}

    def perform(self, action, a):
        if action == "close":
            self.close()
            if self.rm:
                self.rm.close()
                self.rm = None
            return {}
        if action == "scan" and not self.model:
            import pyvisa

            if not self.rm:
                try:
                    self.rm = pyvisa.ResourceManager("@ivi")
                except (ValueError, OSError):
                    raise ValueError("未找到系统 VISA 运行库，请安装含 USB 支持的 VISA") from None
            self.resources = [
                r
                for r in self.rm.list_resources("USB?*::INSTR")
                if r.split("::")[1].lower() in ("0x1ab1", "6833")
            ]
            return {
                "devices": [
                    f"RIGOL USB {i + 1} · …{r.split('::')[3][-4:]}"
                    for i, r in enumerate(self.resources)
                ]
            }
        if action == "connect" and not self.model:
            self.index = 0
            i = int(a["id"])
            if i == -1:
                self.model = "模拟"
            elif 0 <= i < len(self.resources):
                self.dev = self.rm.open_resource(self.resources[i], open_timeout=2500)
                self.dev.timeout = 2500
                vendor, model, serial, firmware = self.dev.query("*IDN?").strip().split(",")[:4]
                if "RIGOL" not in vendor.upper() or not re.fullmatch(
                    r"(DS|MSO)1\d{2}[24]Z(?:-S| Plus| Plus-S|E)?", model
                ):
                    self.close()
                    raise ValueError(f"暂不支持 {model}")
                self.model = f"{model} · …{serial[-4:]} · {firmware}"
            else:
                raise ValueError("请重新扫描")
            return {"model": self.model}
        if not self.model:
            raise ValueError("请先连接")
        d = self.dev
        if action == "control" and d:
            key, v = a["key"], a["value"]
            if key in ("RUN", "STOP", "SING"):
                d.write(":" + key)
                return {"actual": d.query(":TRIG:STAT?").strip()}
            if key == "source" and v in ("CHAN1", "CHAN2"):
                path = ":TRIG:EDGE:SOUR"
            else:
                path, lo, hi = {
                    "time": (":TIM:MAIN:SCAL", 5e-9, 50),
                    "CH1": (":CHAN1:SCAL", 0.001, 10),
                    "CH2": (":CHAN2:SCAL", 0.001, 10),
                    "level": (":TRIG:EDGE:LEV", -10, 10),
                }[key]
                v = float(v)
                if not lo <= v <= hi:
                    raise ValueError(f"允许范围 {lo} 到 {hi}")
            d.write(f"{path} {v}")
            return {"actual": d.query(path + "?").strip()}
        if action != "read":
            raise ValueError("无效操作")
        dual = a["dual"]
        if d:
            stopped = d.query(":TRIG:STAT?").strip() == "STOP"
            if dual and not stopped:
                raise ValueError("双通道同步读取需先停止仪器，或取消双通道")
            t, y = self.channel(1)
            x = None
            if dual:
                t2, x = self.channel(2)
                if not np.array_equal(t, t2) or d.query(":TRIG:STAT?").strip() != "STOP":
                    raise ValueError("双通道时间轴或状态不一致")
        else:
            t, y, x = simulate(a["kind"], self.index, float(a["scale"]))
            if not dual:
                x = None
        self.index += 1
        m = compute_signal_metrics(t, y, x)
        return dict(
            t=t.tolist(),
            y=y.tolist(),
            x=x.tolist() if dual else [],
            vpp=m.vpp,
            gain=m.gain_db,
            thd=m.thd_percent,
            flat=max(
                m.distortion.ch1.upper_flatness_percent or 0,
                m.distortion.ch1.lower_flatness_percent or 0,
            ),
            hz=m.freq_fundamental,
            orders=len(m.harmonics),
            index=self.index,
        )

    def channel(self, ch):
        d = self.dev
        if not int(d.query(f":CHAN{ch}:DISP?")):
            raise ValueError(f"请先在仪器上开启 CH{ch}")
        d.write(f":WAV:SOUR CHAN{ch}")
        d.write(":WAV:MODE NORM")
        d.write(":WAV:FORM BYTE")
        d.write(":WAV:STAR 1")
        d.write(":WAV:STOP 1200")
        pre = d.query(":WAV:PRE?").strip()
        return decode(pre, d.query_binary_values(":WAV:DATA?", datatype="B"))


scope = Scope()
