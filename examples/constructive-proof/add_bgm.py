#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构造性证明 配乐 ——「WITNESS-EbMajorEuphonium」（抒情旋律版）

三要素与库内 65 部旧片均不同：
  - 调性：E♭ 自然大调（E♭ F G A♭ B♭ C D）/ 主旋律 E♭4=311.13；
          库内 E♭ 调有混合利底亚、利底亚、多利亚、和声小调，首次用纯 E♭ 大调。
  - 音色：上低音号 euphonium 连奏（圆锥铜管谐波 1..8 + 管体共振峰 + 4.0Hz
          相位积分颤音 + 乐句首 portamento，手写 4 乐句歌唱性旋律）
          + 动态谐波重心巡游加法垫（三声部微失谐，谐波权重按高斯窗在 1.2..4.5
          次谐波间以不可公度速率缓慢巡游，软 tanh 饱和，无触发点，全新范式）
          + 低音大号长音踏板（每两乐句一次，非脉冲列车）
  - 结构：Delannoy 三角 D(m,n)=D(m-1,n)+D(m,n-1)+D(m-1,n-1) 递推路径值
          生成时值与音级变化（呼应「显式构造见证」）、461/8 分组重音；全程不循环。
用法：python add_bgm.py [silent.mp4] [final.mp4]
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
_ROOT = Path("C:/Users/admin/WorkBuddy")
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe",
               Path("C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe")]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 311.13                       # E♭4
SCALE = [0, 2, 3, 5, 7, 9, 10]      # E♭ 自然大调（E♭ F G A♭ B♭ C D）
SEED = 46107
BEAT = 0.25
GROUP = 461.0 / 8.0 * BEAT


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def delannoy_seq(size=11):
    D = [[0] * (size + 1) for _ in range(size + 1)]
    D[0][0] = 1
    for m in range(1, size + 1):
        D[m][0] = 1
        D[0][m] = 1
    for m in range(1, size + 1):
        for n in range(1, size + 1):
            D[m][n] = D[m - 1][n] + D[m][n - 1] + D[m - 1][n - 1]
    return [D[m][n] for m in range(1, size + 1) for n in range(0, m + 1)]


DELANNOY = delannoy_seq()
DUR_MAP = {v: 0.30 + 0.30 * (np.log1p(v) / np.log1p(max(DELANNOY))) for v in DELANNOY}

PHRASES = [
    [0, 2, 3, 4, 5, 4, 3, 1],
    [2, 4, 5, 6, 5, 4, 2, 3],
    [4, 5, 6, 5, 4, 3, 2, 0],
    [3, 2, 1, 2, 3, 4, 2, 0],
]
PAD_ROOTS = [155.56, 196.00, 233.08]  # E♭3 / G3 / B♭3
PEDALS = [77.78, 87.31, 116.54, 77.78]  # E♭2 / F2 / B♭2 / E♭2


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.25
    e[-r:] = np.linspace(1, 0, r) ** 1.2
    return e


def euphonium(audio, start, freq, dur, amp, slide_from=None):
    """上低音号连奏：圆锥铜管谐波 + 管体共振峰 + 4.0Hz 颤音 + portamento。"""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    f = np.full(n, float(freq))
    if slide_from:
        f = slide_from + (freq - slide_from) * np.exp(-t / 0.085)
    vib = 1.0 + 0.0038 * np.sin(2 * np.pi * 4.0 * t + 0.4) * np.minimum(1.0, t / 0.40)
    phase = 2 * np.pi * np.cumsum(f * vib) / SR
    # 管体三段共振峰增益（300 / 720 / 1600 Hz 附近谐波略抬升）
    sig = np.zeros(n)
    for k in range(1, 9):
        hz = k * float(freq)
        form = (1.0 + 0.55 * np.exp(-((hz - 300) / 240) ** 2)
                + 0.42 * np.exp(-((hz - 720) / 380) ** 2)
                + 0.30 * np.exp(-((hz - 1600) / 700) ** 2))
        sig += (form / k ** 1.10) * np.sin(k * phase + 0.09 * k)
    sig /= np.max(np.abs(sig)) + 1e-9
    sig = np.tanh(1.08 * sig) * 0.90
    env = _env(n, 0.095, 0.16)
    audio[i0:i0 + n] += amp * env * sig


def centroid_pad(audio, duration):
    """动态谐波重心巡游加法垫：无触发点、三声部不可公度慢漂移。"""
    n = len(audio)
    t = np.arange(n) / SR
    rates = [0.019, 0.027, 0.014]
    amps = [0.052, 0.038, 0.030]
    for voice, (base, rate, amp) in enumerate(zip(PAD_ROOTS, rates, amps)):
        f = base * (1.0 + 0.0011 * np.sin(2 * np.pi * (0.029 + 0.006 * voice) * t + voice))
        phase = 2 * np.pi * np.cumsum(f) / SR
        c = 1.6 + 1.5 * np.sin(2 * np.pi * rate * t + voice * 1.37)
        sig = np.zeros(n)
        for h in range(1, 7):
            w = np.exp(-((h - c) / 1.15) ** 2) / (h ** 0.35)
            sig += w * np.sin(h * phase + 0.41 * h + voice * 0.8)
        sig = np.tanh(0.85 * sig / 1.6)
        breath = 0.72 + 0.28 * np.sin(2 * np.pi * (0.041 + 0.009 * voice) * t + voice)
        audio[:] += amp * breath * sig


def pedal_tuba(audio, start, freq, amp):
    """低音大号长音踏板：慢起音、无冲击。"""
    i0 = int(start * SR)
    n = min(int(2.6 * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    f = freq * (1.0 + 0.0014 * np.sin(2 * np.pi * 0.13 * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    sig = (np.sin(phase) + 0.45 * np.sin(2 * phase + 0.2)
           + 0.22 * np.sin(3 * phase + 0.5) + 0.08 * np.sin(4 * phase))
    sig /= 1.75
    env = _env(n, 0.45, 0.75)
    audio[i0:i0 + n] += amp * env * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    centroid_pad(audio, duration)

    flat = [d for ph in PHRASES for d in ph]
    idx_m = [DELANNOY[(i * 3 + (i // 8)) % len(DELANNOY)] for i in range(len(flat))]
    raw = [DUR_MAP[m] for m in idx_m]
    scale_t = (duration - 0.6) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.30
    k = 0
    for pi, ph in enumerate(PHRASES):
        if pi % 2 == 0:
            pedal_tuba(audio, t, PEDALS[pi // 2], 0.070)
        prev_f = None
        for j, deg in enumerate(ph):
            f = pitch(deg)
            dur = durs[k]
            accent = 1.0 + (0.09 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.175 + 0.014 * (pi % 2)) * accent
            slide = prev_f if j == 0 else None
            euphonium(audio, t, f, dur * 1.14, amp, slide_from=slide)
            prev_f = f
            t += dur
            k += 1
        t += 0.18

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.80
    audio = np.tanh(audio * 1.02) * 0.92
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐已生成: {path} ({duration:.1f}s, E♭ 大调, 上低音号抒情版)")
    print(f"  音符数 {k}，乐句数 {len(PHRASES)}")


def discover_old_bgms():
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
        found.update(_ROOT.glob(pat))
    found.update(_OLD.glob("manim_*/*.wav"))
    kept = set()
    for p in found:
        if not p.exists():
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() == self_sha:
            continue
        kept.add(p)
    return sorted(kept)


def _load_mono(path, seconds=8):
    with wave.open(str(path), "rb") as wf:
        nf = min(wf.getnframes(), int(SR * seconds))
        raw = wf.readframes(nf)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def verify(path):
    step = 8
    x = _load_mono(path)[::step]
    print("\n[配乐差异检验]")
    worst = 0.0
    worst_name = ""
    old = discover_old_bgms()
    for p in old:
        y = _load_mono(p)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        if abs(cos) > worst:
            worst, worst_name = abs(cos), "%s/%s" % (p.parent.name, p.stem)
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    xx = _load_mono(path, seconds=22)
    a = 1 - np.exp(-2 * np.pi * 4000 / SR)
    lp = np.zeros(len(xx)); acc = 0.0
    for i in range(len(xx)):
        acc += a * (float(xx[i]) - acc); lp[i] = acc
    z = lp[::8]
    z = z - z.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / 8), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（低通4k+step8，跳过 <0.4s）: {peak:.3f} "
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "cp_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "constructive_proof_final.mp4"
    if not src.exists():
        raise SystemExit(f"找不到输入视频: {src}")
    dur = get_duration(src)
    print(f"视频时长: {dur:.2f}s")
    make_bgm(dur, BGM)
    worst, peak = verify(BGM)
    assert worst < 0.1 and peak < 0.8, "配乐差异或无循环检验未通过"
    cmd = [str(FFMPEG), "-y", "-loglevel", "error",
           "-i", str(src), "-i", str(BGM),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst)]
    subprocess.run(cmd, check=True)
    print(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
