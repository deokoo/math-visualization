#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""函数性质 配乐 ——「PERM-FHarmMartenot」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：F 和声小调（F G Ab Bb C Db E，含特征增二度 Db->E）/ 主旋律 F4=349.23
          库内 F 调已用八声音阶、对称增音阶、弗里几亚、大调五声、利底亚、多利亚，首次用和声小调。
  - 音色：马特诺琴 Ondes Martenot 歌唱连奏（正弦主音 + 柔和二/三次泛音 + 5.0Hz 相位积分颤音
          + diffuseur 金属弱共振 + 乐句首 portamento）
          + 噪声激励三共振峰「呜」元音暖垫（时变带通共振，无触发点、连续演进）
          + 极轻拨弦低音
  - 结构：置换的循环分解长度序列（n 分拆为循环长度，呼应「双射=置换」）驱动音符时值与
          乐句加花，417/8 分组重音；全程不循环。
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
ROOT = 349.23                       # F4
SCALE = [0, 2, 3, 5, 7, 8, 11]      # F 和声小调
SEED = 41707
BEAT = 0.25
GROUP = 417.0 / 8.0 * BEAT


def cycle_type_sequence(nmax=7):
    """整数分拆（对应置换循环分解的循环长度多重集），单遍展开不循环."""
    parts = []
    def gen(rem, maxv, cur):
        if rem == 0:
            parts.append(list(cur))
            return
        for v in range(min(rem, maxv), 0, -1):
            cur.append(v)
            gen(rem - v, v, cur)
            cur.pop()
    for n in range(1, nmax + 1):
        gen(n, n, [])
    return [sum(c) for c in parts]


CT = cycle_type_sequence(7)
DUR_MAP = {k: 0.30 + 0.055 * ((k * 7) % 11) for k in range(1, 8)}

# 手写 4 乐句歌唱性旋律（F 和声小调音级，连贯级进 + 特征增二度 5->6）
PHRASES = [
    [0, 1, 2, 3, 4, 3, 2, 1],
    [2, 3, 4, 5, 6, 5, 4, 2],
    [4, 5, 6, 7, 6, 5, 4, 3],
    [3, 2, 1, 2, 0, 1, 2, 0],
]
PAD_ROOTS = [174.61, 207.65, 261.63]      # F3 / Ab3 / C4
BASS_ROOTS = [87.31, 116.54, 130.81, 87.31]  # F2 / Bb2 / C3 / F2


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.2
    e[-r:] = np.linspace(1, 0, r) ** 1.3
    return e


def ondes_martenot(audio, start, freq, dur, amp, rng):
    """马特诺琴连奏：纯净主音 + 柔和泛音 + 相位积分颤音 + diffuseur 金属弱共振."""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    vib = 0.0042 * np.sin(2 * np.pi * 5.0 * t + 0.4)
    phase = 2 * np.pi * np.cumsum(freq * (1.0 + vib)) / SR
    sig = np.sin(phase) + 0.17 * np.sin(2 * phase + 0.3) + 0.06 * np.sin(3 * phase)
    # diffuseur：极轻非谐波金属共振，给音色空间感而不刺耳
    sig += 0.035 * np.sin(2 * np.pi * freq * 2.41 * t) * np.exp(-t / 0.7)
    env = _env(n, 0.045, 0.26) * (0.85 + 0.15 * np.exp(-t / 1.2))
    audio[i0:i0 + n] += amp * env * sig


def formant_breath_pad(audio, duration, rng):
    """噪声激励三共振峰「呜」元音暖垫：分块 FFT 带通滤波，无触发点、无周期."""
    n = len(audio)
    blk = 8192
    hop = blk // 2
    win = np.hanning(blk)
    freqs = np.fft.rfftfreq(blk, 1.0 / SR)
    # 噪声源固定，频谱重心随 0.017/0.029Hz 不可公度慢漂移
    noise = rng.standard_normal(n)
    acc_w = np.zeros(n)
    for s in range(0, n - blk, hop):
        t = (s + blk / 2) / SR
        seg = noise[s:s + blk] * win
        spec = np.fft.rfft(seg)
        base = 174.61 * (1.0 + 0.012 * np.sin(2 * np.pi * 0.017 * t))
        f1 = 300.0 + 38.0 * np.sin(2 * np.pi * 0.031 * t)
        f2 = 850.0 + 90.0 * np.sin(2 * np.pi * 0.023 * t + 1.1)
        f3 = 2180.0 + 150.0 * np.sin(2 * np.pi * 0.019 * t + 2.3)
        H = (np.exp(-0.5 * ((freqs - f1) / 75.0) ** 2)
             + 0.52 * np.exp(-0.5 * ((freqs - f2) / 160.0) ** 2)
             + 0.20 * np.exp(-0.5 * ((freqs - f3) / 300.0) ** 2)
             + 0.55 * np.exp(-0.5 * ((freqs - base) / 26.0) ** 2))
        out = np.fft.irfft(spec * H, n=blk) * win
        audio[s:s + blk] += 0.055 * out / (np.std(out) + 1e-9) * 0.14
        acc_w[s:s + blk] += win ** 2
    # 归一化包络（避免分块重叠增益波动）+ 12s 缓慢渐入，避免片头纯垫撞车
    t_all = np.arange(n) / SR
    audio[:] *= np.minimum(1.0, np.maximum(0.4, acc_w / 1.5)) * np.minimum(1.0, 0.30 + 0.70 * t_all / 12.0)


def pluck_bass(audio, start, freq, amp):
    i0 = int(start * SR)
    n = min(int(1.4 * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    sig = (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * freq * t))
    sig += 0.12 * np.sin(4 * np.pi * freq * t + 0.3)
    env = np.exp(-t / 0.55) * np.minimum(1.0, t / 0.016)
    audio[i0:i0 + n] += amp * env * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    formant_breath_pad(audio, duration, rng)

    flat = [d for ph in PHRASES for d in ph]
    raw = [DUR_MAP[CT[(i + (i // 8) * 2) % len(CT)]] for i in range(len(flat))]
    scale_t = (duration - 0.75) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.35
    k = 0
    for pi, ph in enumerate(PHRASES):
        pluck_bass(audio, t, BASS_ROOTS[pi], 0.062)
        for j, deg in enumerate(ph):
            c = CT[(k + pi * 4) % len(CT)]
            micro = 0 if c in (1, 3, 5) else (1 if c in (2, 4, 6) else -1)
            d_use = max(0, min(7, deg + micro))
            f = pitch(d_use)
            dur = durs[k]
            accent = 1.0 + (0.08 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.165 + 0.015 * (pi % 2)) * accent
            ondes_martenot(audio, t, f, dur * 1.30, amp, rng)
            t += dur
            k += 1
        t += 0.22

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
    print(f"配乐已生成: {path} ({duration:.1f}s, F 和声小调, 马特诺琴抒情版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "fn_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "function_properties_final.mp4"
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
    print("输出成片:", dst, dst.stat().st_size)


if __name__ == "__main__":
    main()
