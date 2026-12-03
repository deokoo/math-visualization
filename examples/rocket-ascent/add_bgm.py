#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""火箭发射动力学成片音效 ——「ROCKET-RumbleBurn」

按用户要求，把原音乐性配乐（E 大调 + Hammond 拉杆风琴 + 过载吉他 +
等 Δv 音高事件）整体替换为**写实火箭轰鸣**：全曲无调性、无旋律、无和弦、
无音符，只有噪声与低频结构振动。声音随本片物理时间持续演进、不循环。

声层：
  L1 低频发动机轰鸣：棕噪 + 42→58 Hz 谐波堆（1 / 2 / 3 / 4.5 倍频）
  L2 宽带喷流：粉噪带通，中心 260→2100 Hz 随 a(t) 上扫 + 高频啸叫
  L3 燃烧爆震：7.5→13.5 Hz chugging 振幅调制 + 等 Δv 事件分点的低频冲击
               脉冲（间隔随加速度自然变密，即本片物理，但不含任何音高）
  L4 点火冲击 / 熄火闷响 / 熄火后稀薄高空风声
  L5 空气稀薄化：随燃烧进程整体音量渐弱、高频滚降（远去感）

检验：与库内所有旧片波形余弦相似度 < 0.1；自身自相关峰 < 0.8（无循环）。
用法：python add_bgm.py [input.mp4] [output.mp4]
"""
import hashlib
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe"]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"
LOGFILE = HERE / "bgm_run.log"
LOGS = []


def log(msg=""):
    print(msg)
    LOGS.append(str(msg))


def flush_log():
    LOGFILE.write_text("\n".join(LOGS) + "\n", encoding="utf-8")
    log(f"实测日志已写入: {LOGFILE}")


SR = 44100
SEED = 1208

# 物理常量（与 precheck.py 一致）
F_THRUST = 7.60e6
M0 = 550e3
MDOT = 2.50e3
G_ACC = 9.81
VE = F_THRUST / MDOT
T_CUT = 160.0
VID_T0, VID_T1 = 2.0, 17.5   # 视频内燃烧段时间窗


def accel(T):
    return F_THRUST / (M0 - MDOT * T) - G_ACC


def speed(T):
    return VE * np.log(M0 / (M0 - MDOT * T)) - G_ACC * T


def T_from_v(vtarget):
    """二分求 v(T)=vtarget 的 T。"""
    lo, hi = 0.0, T_CUT
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if speed(mid) < vtarget:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def burst_events(duration):
    """等 Δv 爆震分点：每累积相同速度增量触发一次低频冲击。

    间隔随加速度增大自然变密（本片物理本身），不含任何音高/调性。
    """
    vmax = speed(T_CUT)
    n_ev = 30
    out = []
    for i in range(1, n_ev + 1):
        vt = vmax * i / n_ev
        T = T_from_v(vt)
        pos = VID_T0 + (VID_T1 - VID_T0) * T / T_CUT
        if pos > VID_T1 - 0.05 or pos > duration - 0.4:
            break
        u = float(np.clip((accel(T) - accel(0)) /
                          (accel(T_CUT) - accel(0)), 0.0, 1.0))
        out.append((pos, u))
    return out


def one_pole_lp(x, cutoff, dt=1.0 / SR):
    a = 1.0 - np.exp(-2.0 * np.pi * np.asarray(cutoff, dtype=float) * dt)
    y = np.zeros_like(x)
    acc = 0.0
    if a.ndim == 0:
        av = float(a)
        for i in range(len(x)):
            acc += av * (x[i] - acc)
            y[i] = acc
    else:
        for i in range(len(x)):
            acc += float(a[i]) * (x[i] - acc)
            y[i] = acc
    return y


def bandpass(x, lo, hi):
    """一阶低通 − 更低低通 = 带通（标量截止，快路径）。"""
    return one_pole_lp(x, hi) - one_pole_lp(x, lo)


def norm(x):
    return x / (np.std(x) + 1e-9)


def tilt_low(x, corner=1150.0, slope=1.0):
    """零相位频域低通倾斜：压低高频嘶声，突出低频轰鸣（空气吸收/远去感）。

    H(f) = 1/sqrt(1+(f/corner)^(2*slope))，相位为零故不改变时间结构，
    不会引入可听循环或预回声。
    """
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    H = 1.0 / np.sqrt(1.0 + (f / corner) ** (2.0 * slope))
    return np.fft.irfft(X * H, n=n)


def video_T_array(t):
    return np.clip(np.where(t < VID_T1,
                            T_CUT * (t - VID_T0) / (VID_T1 - VID_T0), T_CUT),
                   0.0, T_CUT)


def low_thump(audio, start, amp, rng, down=68.0, tail=34.0, dur=0.17):
    """短促低频冲击：正弦频率下扫 + 噪声爆裂，用于点火/熄火/爆震。"""
    s0 = int(start * SR)
    s1 = min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    env = (1.0 - np.exp(-loc / 0.0035)) * np.exp(-loc * 19.0)
    f = tail + (down - tail) * np.exp(-loc * 15.0)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    burst = rng.normal(size=len(loc)) * np.exp(-loc * 95.0) * 0.32
    audio[s0:s1] += amp * env * (np.sin(ph) * 0.85
                                 + 0.26 * np.sin(2.0 * ph + 0.6) + burst)


def make_bgm(duration, path):
    n = int(SR * duration)
    t = np.arange(n) / SR
    rng = np.random.default_rng(SEED)
    audio = np.zeros(n, dtype=np.float64)

    # ---- 物理进程量 -------------------------------------------------------
    T = video_T_array(t)                       # 燃烧时间 0→160s
    a = F_THRUST / (M0 - MDOT * T) - G_ACC     # 加速度
    u = np.clip((a - accel(0)) / (accel(T_CUT) - accel(0)), 0.0, 1.0)
    h = np.clip(T / T_CUT, 0.0, 1.0)          # 燃烧/高度进程 0→1

    ignite = 1.0 - np.exp(-t / 0.11)           # 点火起振
    air = 1.0 - 0.42 * h                      # 空气稀薄 → 整体渐弱
    cut = np.where(t > VID_T1,
                   np.clip(1.0 - (t - VID_T1) / 0.72, 0.0, 1.0), 1.0)

    # 燃烧不稳定 chugging：频率随加速度 7.5→13.5 Hz，叠不可公度慢抖动
    chug_f = 7.5 + 6.0 * u + 0.75 * np.sin(2 * np.pi * 0.61 * t + 0.4)
    chug = 0.70 + 0.30 * np.sin(2 * np.pi * np.cumsum(chug_f) / SR + 0.3)
    slow = 0.86 + 0.14 * np.sin(2 * np.pi * 0.037 * t + 0.9) \
        + 0.05 * np.sin(2 * np.pi * 0.113 * t + 2.1)

    log(f"物理进程：T 0→{T_CUT:.0f}s，a {accel(0):.2f}→{accel(T_CUT):.2f} m/s2，"
        f"chug {chug_f.min():.1f}→{chug_f.max():.1f} Hz（非循环）")

    # ---- L1 低频发动机轰鸣 -----------------------------------------------
    brown = norm(one_pole_lp(rng.normal(size=n), 26.0))
    f0 = 42.0 + 16.0 * u + 1.6 * np.sin(2 * np.pi * 0.041 * t + 0.2)
    ph0 = 2.0 * np.pi * np.cumsum(f0) / SR
    tone = (0.56 * np.sin(ph0) + 0.29 * np.sin(2 * ph0 + 0.7)
            + 0.15 * np.sin(3 * ph0 + 1.4) + 0.08 * np.sin(4.5 * ph0 + 2.1))
    env_l1 = 0.100 * air * ignite * cut * chug * slow * (0.86 + 0.20 * u)
    audio += env_l1 * (0.66 * brown + 0.60 * tone)

    # ---- L2 宽带喷流（中心频率随 a(t) 上扫） -------------------------------
    pink = one_pole_lp(rng.normal(size=n), 900.0)
    centre = 260.0 * (2100.0 / 260.0) ** u
    roar = norm(one_pole_lp(pink, centre * 1.65)
                - one_pole_lp(pink, centre * 0.42))
    env_l2 = 0.032 * air * ignite * cut * chug * (0.66 + 0.62 * u)
    audio += env_l2 * roar

    # 高频啸叫（窄带，随高度减弱）
    hiss = norm(bandpass(rng.normal(size=n), 1750.0, 4600.0))
    env_hiss = 0.007 * (1.0 - 0.62 * h) * ignite * cut \
        * (0.72 + 0.28 * np.sin(2 * np.pi * 0.29 * t + 1.7) ** 2)
    audio += env_hiss * hiss

    # ---- L3 等 Δv 爆震脉冲 ------------------------------------------------
    ev = burst_events(duration)
    for i, (pos, ui) in enumerate(ev):
        low_thump(audio, pos + 0.008 * (i % 3), 0.055 + 0.075 * ui, rng,
                  down=62.0 + 26.0 * ui, tail=30.0 + 6.0 * ui,
                  dur=0.13 + 0.05 * (1.0 - ui))
    log(f"等 Δv 爆震事件: {len(ev)} 次，间隔随加速度变密（首 "
        f"{ev[0][0]:.2f}s / 末 {ev[-1][0]:.2f}s）")

    # ---- L4 点火冲击 / 熄火闷响 / 高空风声 ---------------------------------
    low_thump(audio, 0.04, 0.30, rng, down=92.0, tail=28.0, dur=0.55)
    low_thump(audio, VID_T1, 0.13, rng, down=58.0, tail=24.0, dur=0.30)
    wind = norm(bandpass(rng.normal(size=n), 700.0, 2900.0))
    coast = np.where(t > VID_T1,
                     np.clip((t - VID_T1) / 0.55, 0.0, 1.0)
                     * np.clip(1.0 - (t - VID_T1) / 4.2, 0.0, 1.0), 0.0)
    audio += 0.0075 * coast * wind

    # ---- 首尾淡入淡出 + 软限幅 --------------------------------------------
    fade = np.ones(n)
    fi, fo = int(0.30 * SR), int(1.05 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = tilt_low(audio, corner=1150.0, slope=1.0)
    audio = np.tanh(1.65 * audio * fade) / 1.65
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    log(f"混音：RMS {np.sqrt(np.mean(audio ** 2)):.4f}，峰值 {peak:.4f} → 归一 0.82")
    seg = audio[: int(4 * SR)]
    S = np.abs(np.fft.rfft(seg))
    fr = np.fft.rfftfreq(len(seg), 1.0 / SR)
    parts = []
    for lo, hi in ((0, 300), (300, 1200), (1200, 5000), (5000, 20000)):
        m = (fr >= lo) & (fr < hi)
        parts.append(f"{lo}-{hi}Hz {100 * S[m].sum() / S.sum():.0f}%")
    log("频带能量: " + " / ".join(parts))

    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    log(f"音效生成: {path}  ({duration:.2f}s, 写实火箭轰鸣 / 无调性)")


_BASE = Path("C:/Users/admin/WorkBuddy")
# 本片所有历史副本（含仓库 examples/）都不参与旧片比对
_SELF_TOKENS = ("rocket_ascent", "rocket-ascent")


_SKIP_DIRS = {"media", ".git", "__pycache__", "node_modules",
              "_ref_frames", ".workbuddy", "site-packages", "venv"}


def discover_old_bgms():
    """列出库内旧片 BGM，排除本片任意副本（哈希 + 路径双重保险）。

    用剪枝 os.walk 而非 Path.glob('**')：manim 的 media/ 缓存含数万帧 PNG，
    全树 glob 会拖到数分钟并被判超时。
    """
    self_hash = hashlib.sha256(BGM.read_bytes()).hexdigest()
    found = set()
    for dirpath, dirnames, filenames in os.walk(_BASE):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        for fn in filenames:
            low = fn.lower()
            if low.endswith(".wav") and "bgm" in low:
                found.add(Path(dirpath) / fn)
    out = []
    for p in found:
        if any(tok in str(p).lower() for tok in _SELF_TOKENS):
            continue
        try:
            if hashlib.sha256(p.read_bytes()).hexdigest() == self_hash:
                continue
        except OSError:
            continue
        out.append(p)
    return sorted(out)


def _load_mono(path):
    with wave.open(str(path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def verify(path):
    step = 8
    x = _load_mono(path)[::step]
    log("\n[音效差异检验]")
    worst = 0.0
    worst_name = ""
    old = discover_old_bgms()
    for p in old:
        try:
            y = _load_mono(p)[::step]
        except Exception as exc:
            log(f"  vs {p.name}: 跳过（{exc}）")
            continue
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        if abs(cos) > worst:
            worst, worst_name = abs(cos), p.name
        log(f"  vs {p.parent.name}/{p.stem:26s}: {cos:+.4f}")
    log(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
        f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    log(f"  自身自相关峰（跳过 <0.4s）: {peak:.4f} "
        f"→ {'无循环' if peak < 0.8 else '需检查'}")
    return worst, peak


def get_duration(video):
    out = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(video)],
                         capture_output=True, text=True, errors="ignore")
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out.stderr)
    if not m:
        raise RuntimeError("无法读取视频时长")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        HERE / "media/videos/rocket_scene/1350p30/Rocket.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "rocket_ascent_final.mp4"
    if not src.exists():
        raise SystemExit(f"找不到输入视频: {src}")
    dur = get_duration(src)
    log(f"视频时长: {dur:.2f}s")
    make_bgm(dur, BGM)
    worst, peak = verify(BGM)
    assert worst < 0.1 and peak < 0.8, "音效差异或无循环检验未通过"
    cmd = [str(FFMPEG), "-y", "-loglevel", "error",
           "-i", str(src), "-i", str(BGM),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst)]
    subprocess.run(cmd, check=True)
    log(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.1f} MB)")
    flush_log()


if __name__ == "__main__":
    main()
