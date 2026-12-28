#!/usr/bin/env python3
"""Phase II example: power analysis, meta-analysis, causal DiD.

Run from the repository root:  python3 examples/phase2_meta_causal_power.py
Synthetic data are labeled synthetic; seeds are fixed.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "src"))
from sia import SiaLab  # noqa: E402


def main():
    lab = SiaLab()

    power = lab.invoke("sia.stats.power_analysis",
                       {"effect_size": 0.5, "n_per_group": 64})["result"]
    print(f"power(d=0.5, n=64/group) = {power['power']:.4f} "
          f"({power['method']}; reference 0.8015)")

    pooled = lab.invoke("sia.meta.pool",
                        {"effects": [0.2, 0.5, 0.8],
                         "standard_errors": [0.1, 0.2, 0.3]})["result"]
    fe, re_ = pooled["fixed_effect"], pooled["random_effects_dl"]
    print(f"meta-analysis fixed-effect = {fe['estimate']:.4f} CI {fe['ci']}; "
          f"random-effects (DL) = {re_['estimate']:.4f} CI {re_['ci']}; "
          f"I2 = {pooled['heterogeneity']['I2_pct']:.1f}%")

    rng = random.Random(20261228)   # SYNTHETIC panel, true ATT = 2.5
    records = []
    for unit in range(400):
        group, base = unit % 2, rng.gauss(0, 1)
        for period in (0, 1):
            records.append({"outcome": base + period
                            + group * period * 2.5 + rng.gauss(0, 0.5),
                            "group": group, "period": period, "unit": unit})
    did = lab.invoke("sia.causal.difference_in_differences",
                     {"records": records})["result"]
    print(f"DiD (synthetic, true 2.5) = {did['estimate']:.4f} "
          f"CI {did['ci']} ({did['se_type']})")


if __name__ == "__main__":
    main()
