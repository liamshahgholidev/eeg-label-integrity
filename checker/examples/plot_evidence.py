"""Reproduce a figure comparing PSD evidence for the two real baseline files."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np
from scipy.signal import welch

BASE = Path(__file__).parent


def main():
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), sharey=True)
    plotted_bounds = []
    for ax, run, title in zip(axes, (1, 2), ("Eyes open (R01)", "Eyes closed (R02)")):
        raw = mne.io.read_raw_edf(BASE / "data" / f"S001R{run:02d}.edf", verbose=False)
        fs = raw.info["sfreq"]
        f, p = welch(raw.get_data(picks="eeg")*1e6, fs=fs,
                     nperseg=round(4*fs), noverlap=round(2*fs), axis=-1)
        p = 10*np.log10(np.maximum(p, np.finfo(float).tiny))
        med = np.median(p, axis=0)
        low, high = np.quantile(p, [0.1, 0.9], axis=0)
        band = (f >= 45) & (f <= 65)
        plotted_bounds.extend([low[band].min(), high[band].max()])
        ax.fill_between(f, low, high, color="#168a8a", alpha=0.15, label="10–90% channels")
        ax.plot(f, med, color="#087a79", linewidth=2, label="Channel median")
        ax.axvline(50, linestyle="--", color="#ba4e3c", label="50 Hz")
        ax.axvline(60, linestyle="--", color="#4a67a2", label="60 Hz")
        ax.set(title=title, xlim=(45, 65), xlabel="Frequency (Hz)")
        ax.grid(alpha=0.18)
        ax.spines[["top","right"]].set_visible(False)
    axes[0].set_ylim(min(plotted_bounds)-2, max(plotted_bounds)+3)
    axes[0].set_ylabel("PSD (dB re 1 µV²/Hz)")
    axes[1].legend(fontsize=8, loc="upper left", frameon=False)
    fig.suptitle("A metadata claim meets the raw signal", fontsize=15, fontweight="bold")
    fig.text(0.5, 0.015, "PhysioNet EEGMMIDB v1.0.0 · S001 · 64 channels · Welch PSD, 4 s windows", ha="center", fontsize=9)
    fig.tight_layout(rect=(0,0.05,1,0.92))
    fig.savefig(BASE/"line-frequency-evidence.png", dpi=180, facecolor="white")


if __name__ == "__main__":
    main()
