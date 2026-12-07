"""
LADI time series and statistical detection of active windows.

For every interferogram pair:
    1. LADI is computed for every cell (Eq. 9).
    2. LADI is spatially averaged over the landslide (LS) cells and, separately, over the
       non-landslide (NLS) cells, giving one LS value and one NLS value per pair.
The NLS baseline mean and standard deviation are then taken over time from the NLS series,
and the LS series is converted to a Z-score against them (Eq. 11). Pairs whose Z-score
exceeds n standard deviations are flagged as active.
"""

import numpy as np
import pandas as pd
import rasterio

from ladi.preprocess.metadata import extract_dates_from_path


def ladi(sensitivity, coherence):
    """
    Cell-wise LADI (Eq. 9): 2 s (1 - gamma) / (s + (1 - gamma)).
    LADI is 0 wherever s = 0 (shadow/layover); NaN wherever an input is NaN.
    """
    s = np.asarray(sensitivity, dtype=np.float64)
    d = 1.0 - np.asarray(coherence, dtype=np.float64)
    with np.errstate(invalid='ignore', divide='ignore'):
        return np.where(s == 0, 0.0, 2 * s * d / (s + d))


def _nanmean(a):
    a = a[~np.isnan(a)]
    return a.mean() if a.size else np.nan


def compute_ladi_timeseries(coherence_files, sensitivity_files, landslide_mask_path):
    """
    Spatially averaged LADI over the LS and NLS areas for every interferogram.

    Args:
        coherence_files (list): Paths to processed coherence rasters
        sensitivity_files (list): Paths to sensitivity rasters (band 1 is used)
        landslide_mask_path (str): Mask raster, 1 = LS, 0 = NLS

    Returns:
        pd.DataFrame: One row per pair, sorted by secondary date, with columns
            ref_date, date (secondary), ladi_ls, ladi_nls, n_ls, n_nls
            (ladi_* are the spatial means, n_* the number of valid cells averaged)
    """
    with rasterio.open(landslide_mask_path) as src:
        mask = src.read(1)
    ls, nls = mask == 1, mask == 0

    rows = []
    for coh_path, sens_path in zip(coherence_files, sensitivity_files):
        with rasterio.open(coh_path) as src:
            coherence = src.read(1)
        with rasterio.open(sens_path) as src:
            sensitivity = src.read(1)

        values = ladi(sensitivity, coherence)
        ref_date, sec_date = extract_dates_from_path(coh_path)
        rows.append({
            'ref_date': ref_date,
            'date': sec_date,
            'ladi_ls': _nanmean(values[ls]),
            'ladi_nls': _nanmean(values[nls]),
            'n_ls': int(np.sum(~np.isnan(values[ls]))),
            'n_nls': int(np.sum(~np.isnan(values[nls]))),
        })

    return pd.DataFrame(rows).sort_values('date').reset_index(drop=True)


def detect_active_windows(ts, n_sigma=2.0):
    """
    Normalize the LS LADI series against the NLS baseline (Eq. 11) and flag active windows.

    The baseline mean and standard deviation are those of the spatially averaged NLS LADI
    series over time (one value per pair).

    Args:
        ts (pd.DataFrame): Output of compute_ladi_timeseries
        n_sigma (float): Detection threshold in NLS standard deviations (paper: 2)

    Returns:
        tuple: (ts with added columns z and active, dict with mu, sigma, threshold and the
                1/2/3-sigma levels in LADI units)
    """
    mu, sigma = ts['ladi_nls'].mean(), ts['ladi_nls'].std()

    out = ts.copy()
    out['z'] = (out['ladi_ls'] - mu) / sigma
    out['active'] = out['z'] > n_sigma

    baseline = {
        'mu': mu,
        'sigma': sigma,
        'n_sigma': n_sigma,
        'threshold': mu + n_sigma * sigma,
        'levels': {k: mu + k * sigma for k in (1, 2, 3)},
    }
    return out, baseline
