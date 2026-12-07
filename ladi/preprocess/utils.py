"""
Utility functions for preprocessing operations.
"""

import os
import rasterio
import matplotlib.pyplot as plt


def get_interferogram_paths(interferogram_directory):
    """
    Get file paths for all interferogram products.

    Args:
        interferogram_directory (str): Base directory containing one folder per interferogram

    Returns:
        dict: Dictionary containing various file paths organized by type
    """
    interferogram_names = sorted(
        x for x in os.listdir(interferogram_directory)
        if os.path.isdir(os.path.join(interferogram_directory, x))
    )

    def paths_for(suffix):
        return [os.path.join(interferogram_directory, x, f'{x}{suffix}') for x in interferogram_names]

    return {
        'interferogram_names': interferogram_names,
        'heading_filepaths': paths_for('.txt'),
        'correlation_filepaths': paths_for('_corr.tif'),
        'processed_correlation_filepaths': paths_for('_corr_processed.tif'),
        'sensitivity_filepaths': paths_for('_sensitivity.tif'),
    }


def visualize_raster(filepath, title=None, cmap='viridis', figsize=(10, 8)):
    """
    Visualize the first band of a raster file using matplotlib.

    Args:
        filepath (str): Path to the raster file
        title (str): Title for the plot (optional)
        cmap (str): Colormap for visualization
        figsize (tuple): Figure size

    Returns:
        matplotlib.figure.Figure: The figure object
    """
    with rasterio.open(filepath) as src:
        data = src.read(1)
    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(data, cmap=cmap)
    plt.colorbar(im, ax=ax, fraction=0.017)
    ax.set_title(title or os.path.basename(filepath))
    plt.tight_layout()
    plt.show()
    return fig
