"""
Plotting of the LADI time series with the detection threshold (Fig. 3 of the paper).
"""

import matplotlib.pyplot as plt


def plot_ladi_timeseries(ts, baseline, figsize=(14, 4.5)):
    """
    Plot the spatially averaged LS LADI, the NLS baseline, the 1/2/3-sigma levels and the
    detected active windows.

    Args:
        ts (pd.DataFrame): Output of detect_active_windows
        baseline (dict): Baseline statistics from detect_active_windows

    Returns:
        matplotlib.figure.Figure
    """
    fig, ax = plt.subplots(figsize=figsize)

    for _, row in ts[ts['active']].iterrows():
        ax.axvspan(row['ref_date'], row['date'], color='0.8', alpha=0.8, lw=0)

    ax.plot(ts['date'], ts['ladi_ls'], 'o-', ms=3, lw=1, color='blue', label='LS LADI')
    ax.axhline(baseline['mu'], ls='--', color='blue', lw=1, label='NLS baseline')
    for k, style in ((1, ':'), (3, ':')):
        ax.axhline(baseline['levels'][k], ls=style, color='orange', lw=1, label=f'{k}σ')
    n = baseline['n_sigma']
    ax.axhline(baseline['threshold'], color='red', lw=1.5,
               label=f"Threshold ({n:g}σ = {baseline['threshold']:.2f})")

    ax.set_xlabel('Date')
    ax.set_ylabel('LADI (LS, spatially averaged)')
    ax.legend(ncol=5, fontsize=8, loc='upper center', bbox_to_anchor=(0.5, 1.15))
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig
