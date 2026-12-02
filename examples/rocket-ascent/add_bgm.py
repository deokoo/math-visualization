#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""火箭发射动力学成片配乐 ——「TSIOLKOV-JetHammond-EMaj」

三要素与库内旧片均不同：
  - 调性：E 自然大调（E F# G# A B C# D#，E3=164.81）；
          旧片只有 E 小调五声 / E 弗里几亚 / Eb 混合利底亚 / Eb 多利亚
  - 音色：① 火箭喷流噪声（带通粉噪 + 带通中心随 a(t) 上扫，呼应恒定推力
               但越来越亮的加速）② Hammond 拉杆风琴（分音 1/2/3/4/5/6/8
               + Leslie 旋转多普勒）③ 电吉他过载拨弦（硬削波 + 音箱饱和）
               三者库内均未用过
  - 结构：等 Δv 事件流 —— 由 v(t)=ve*ln(m0/m)-gt 的等速度增量分点求 T_i，
           再映射回视频时间；间隔随加速度增大自然变密（本片物理本身），
           101/8 弱分组重音；全程持续演进、不循环；seed=1208

用法：python add_bgm.py [input.mp4] [output.mp4]
"""
import hashlib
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
ROOT = 164.81                # E3
SCALE = [0, 2, 4, 5, 7, 9, 11]   # E 自然大调
SEED = 1208
BEAT = 0.205
GROUP = 101.0 / 8.0 * BEAT   # 101/8 弱分组

# 物理常量（与 precheck.py 一致）
F_THRUST = 7.60e6
M0 = 550e3
MDOT = 2.50e3
G_ACC = 9.81
VE = F_THRUST / MDOT
T_CUT = 160.0
VID_T0, VID_T1 = 2.0, 17.5   # 视频内燃烧段时间窗


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12.0)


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


def events_of(duration):
    """等 Δv 事件流：每累积相同速度增量触发一次，间隔随加速度变密。"""
    vmax = speed(T_CUT)
    n_ev = 46
    out = []
    for i in range(1, n_ev + 1):
        vt = vmax * i / n_ev
        T = T_from_v(vt)
        pos = VID_T0 + (VID_T1 - VID_T0) * T / T_CUT
        if pos > duration - 0.35:
            break
        # 音级持续上行（呼应加速度增长），叠加轻微非周期扰动
        deg = i + int(2.0 * np.sin(i * 0.73))
        accent = abs(pos / GROUP - round(pos / GROUP)) < 0.06
        out.append((pos, deg, accent, T))
    # 熄火后的稀疏余韵（不循环，持续演进）
    tail = VID_T1 + 0.25
    while tail < duration - 0.5:
        out.append((tail, 3 + int(1.5 * np.sin(tail * 1.7)), False, T_CUT))
        tail += 0.62 + 0.19 * np.sin(tail * 2.3)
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
    """一阶低通 − 更低低通 = 带通。"""
    return one_pole_lp(x, hi) - one_pole_lp(x, lo)


def video_T(t):
    if t < VID_T0:
        return 0.0
    if t < VID_T1:
        return T_CUT * (t - VID_T0) / (VID_T1 - VID_T0)
    return T_CUT


def jet_roar(audio, rng):
    """火箭喷流：粉噪经带通，中心频率随 a(t) 从 260Hz 上扫到 2100Hz。"""
    n = len(audio)
    t = np.arange(n) / SR
    T = np.clip(np.where(t < VID_T1,
                         T_CUT * (t - VID_T0) / (VID_T1 - VID_T0), T_CUT),
                0.0, T_CUT)
    a = F_THRUST / (M0 - MDOT * T) - G_ACC
    u = np.clip((a - accel(0)) / (accel(T_CUT) - accel(0)), 0.0, 1.0)
    centre = 260.0 * (2100.0 / 260.0) ** u
    white = rng.normal(size=n)
    pink = one_pole_lp(white, 900.0)
    # 用两段低通之差近似带通，中心与宽度随 u 变化
    bpl = one_pole_lp(pink, centre * 1.65)
    bph = one_pole_lp(pink, centre * 0.42)
    roar = bpl - bph
    # 恒定推力 -> 幅度基本恒定，只让亮度（高频占比）缓慢上升
    env = 0.020 * (0.78 + 0.22 * u) * (0.55 + 0.45 * np.sin(
        2 * np.pi * 0.037 * t + 0.4) ** 2)
    if VID_T1 < t[-1]:
        cut = int(VID_T1 * SR)
        fade = np.clip(1.0 - (t - VID_T1) / 0.9, 0.0, 1.0)
        env = env * np.where(t > VID_T1, fade, 1.0)
    audio += env * roar / 0.55


def hammond_note(audio, start, f0, dur, amp):
    """Hammond 拉杆风琴：分音 1/2/3/4/5/6/8 + Leslie 旋转多普勒。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    env = (1.0 - np.exp(-loc / 0.045)) * np.exp(-1.15 * loc / dur)
    # Leslie：转速 ~0.9Hz 与 6.1Hz 双不可公度，产生幅度+相位多普勒
    leslie = 0.72 + 0.28 * np.sin(2 * np.pi * 0.91 * (start + loc))
    trem = 0.86 + 0.14 * np.sin(2 * np.pi * 6.1 * (start + loc) + 0.7)
    dop = 1.0 + 0.0016 * np.sin(2 * np.pi * 0.91 * (start + loc))
    ph = 2 * np.pi * np.cumsum(f0 * dop) / SR
    draw = [1.0, 0.62, 0.41, 0.30, 0.22, 0.16, 0.10]
    harm = [1, 2, 3, 4, 5, 6, 8]
    tone = sum(w * np.sin(h * ph + 0.2 * h) for w, h in zip(draw, harm))
    audio[s0:s1] += amp * env * leslie * trem * tone / 3.0


def overdrive_pluck(audio, start, f0, dur, amp, rng):
    """电吉他过载拨弦：波形硬削波 + 音箱饱和 + 快衰减。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.004)) * np.exp(-5.2 * u)
    ph = 2 * np.pi * np.cumsum(f0 * (1.0 - 0.004 * np.exp(-loc * 30))) / SR
    raw = 1.65 * (np.sin(ph) + 0.34 * np.sin(2 * ph) + 0.14 * np.sin(3 * ph))
    # 硬削波 + 功率放大软饱和
    shaped = np.clip(raw, -0.62, 0.62)
    driven = np.tanh(2.7 * shaped)
    pick = rng.normal(size=len(loc)) * np.exp(-loc * 260.0) * 0.05
    audio[s0:s1] += amp * env * (driven + pick) / 1.4


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    ev = events_of(duration)
    log(f"等 Δv 事件数: {len(ev)}（燃烧段 46 + 熄火余韵）")

    # 底床：E 大调主/属持续低音，无理比漂移，无循环
    t = np.arange(n) / SR
    audio += 0.0048 * (0.62 + 0.38 * np.sin(2 * np.pi * 0.029 * t + 0.5) ** 2) \
        * np.sin(2 * np.pi * ROOT / 2 * t)
    audio += 0.0026 * np.sin(2 * np.pi * ROOT * 1.4983
                             * (1 + 0.0006 * np.sin(2 * np.pi * 0.017 * t)) * t)

    # 喷流层（全程持续，亮度随加速度上升）
    jet_roar(audio, rng)

    # 事件：Hammond 长音 + 过载拨弦；分组重音上八度
    for i, (pos, deg, accent, T) in enumerate(ev):
        f0 = pitch(deg) * (2.0 if accent and i % 4 == 0 else 1.0)
        hammond_note(audio, pos, f0,
                     1.05 + 0.55 * np.sin(i * 0.41) ** 2,
                     0.070 if accent else 0.050)
        overdrive_pluck(audio, pos + 0.012, pitch(deg + 7) / 2.0,
                        0.44 + 0.22 * np.sin(i * 0.83) ** 2,
                        0.052 if accent else 0.034, rng)

    # 收尾与软限幅
    fade = np.ones(n)
    fi, fo = int(0.45 * SR), int(1.1 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.55 * audio * fade) / 1.55
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    log(f"配乐生成: {path}  ({duration:.2f}s, E major, equal-delta-v events)")


_BASE = Path("C:/Users/admin/WorkBuddy")


def discover_old_bgms():
    """列出库内旧片 BGM。

    必须排除「本片 BGM 的任意副本」：README/仓库整理时会把 bgm.wav 复制进
    examples/<主题>/，那些副本内容完全相同，若参与检验会产生 cos=1.0 自匹配
    误判。用文件内容哈希排除，比按目录名排除更稳妥。
    """
    self_hash = hashlib.sha256(BGM.read_bytes()).hexdigest()
    found = set()
    for d in _BASE.glob("**/*bgm*.wav"):
        found.add(d)
    for d in _BASE.glob("**/bgm.wav"):
        found.add(d)
    out = []
    for p in found:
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
    log("\n[配乐差异检验]")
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
    assert worst < 0.1 and peak < 0.8, "配乐差异或无循环检验未通过"
    cmd = [str(FFMPEG), "-y", "-loglevel", "error",
           "-i", str(src), "-i", str(BGM),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst)]
    subprocess.run(cmd, check=True)
    log(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.1f} MB)")
    flush_log()


if __name__ == "__main__":
    main()
