"""Checks of the validation statistics on synthetic matrices."""
import sys, time; import numpy as np
sys.path.insert(0, "../qc")
from sw_val import cscv_pbo, block_bootstrap_p_fast, eff_trials, moments
rng = np.random.default_rng(0)
# 1. pure noise configs: PBO should be ~0.5 (or above)
R = rng.normal(0, 0.01, (50, 4000))
t0 = time.time(); print("noise PBO", cscv_pbo(R), round(time.time() - t0, 1), "s")
# 2. one genuinely good config among noise: PBO should be low
R2 = R.copy(); R2[7] += 0.0012
print("signal PBO", cscv_pbo(R2))
# 3. bootstrap p: noise ~U(0,1); mean 0.0008 with sd 0.01 over 2500 days (t~4) -> tiny p
print("boot p noise", [round(block_bootstrap_p_fast(rng.normal(0, .01, 2500), seed=i), 3) for i in range(5)])
print("boot p signal", block_bootstrap_p_fast(rng.normal(0.0008, .01, 2500)))
# 4. effective trials: 30 configs = 3 latent factors + small noise -> ~3
F = rng.normal(0, 0.01, (3, 3000)); R4 = np.repeat(F, 10, axis=0) + rng.normal(0, 0.002, (30, 3000))
print("eff trials (expect 3)", eff_trials(R4), "| noise 50 (expect 50)", eff_trials(R))
print("moments normal", moments(rng.normal(size=100000)))
