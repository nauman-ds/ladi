"""
Raster processing utilities for incidence angle and coherence files.
"""

import os

import numpy as np
import rasterio
from rasterio.mask import mask
from rasterio.warp import calculate_default_transform, reproject, Resampling, transform_geom
from shapely.wkt import loads
from shapely.geometry import mapping

DST_CRS = 'EPSG:4326'


def _clip_and_resample(src_path, wkt_geometry, dem_clipped_path, convert=None):
    """
    Clip a raster to the AOI, reproject it to WGS84 and resample it onto the DEM grid.

    Args:
        src_path (str): Path to the input raster
        wkt_geometry (str): WKT geometry (lon/lat) for clipping
        dem_clipped_path (str): Path to clipped DEM defining the target grid
        convert (callable): Optional array conversion applied after reprojection

    Returns:
        tuple: (resampled array, output rasterio metadata)
    """
    geometry = loads(wkt_geometry)

    with rasterio.open(src_path) as src:
        # Clip data in source CRS
        transformed_geom = transform_geom('EPSG:4326', src.crs, mapping(geometry))
        clipped, out_transform = mask(src, [transformed_geom], crop=True)

        transform, width, height = calculate_default_transform(
            src.crs, DST_CRS, clipped.shape[2], clipped.shape[1],
            *rasterio.transform.array_bounds(clipped.shape[1], clipped.shape[2], out_transform)
        )
        out_meta = src.meta.copy()

        reprojected = np.zeros((clipped.shape[0], height, width), dtype=clipped.dtype)
        for i in range(clipped.shape[0]):
            reproject(
                source=clipped[i],
                destination=reprojected[i],
                src_transform=out_transform,
                src_crs=src.crs,
                dst_transform=transform,
                dst_crs=DST_CRS,
                resampling=Resampling.bilinear
            )

    if convert is not None:
        reprojected = convert(reprojected)

    # Resample to match DEM
    with rasterio.open(dem_clipped_path) as dem:
        resampled = np.zeros((reprojected.shape[0], dem.height, dem.width), dtype=reprojected.dtype)
        for i in range(reprojected.shape[0]):
            reproject(
                source=reprojected[i],
                destination=resampled[i],
                src_transform=transform,
                src_crs=DST_CRS,
                dst_transform=dem.transform,
                dst_crs=DST_CRS,
                resampling=Resampling.bilinear
            )
        out_meta.update({
            'crs': DST_CRS,
            'transform': dem.transform,
            'width': dem.width,
            'height': dem.height
        })

    return resampled, out_meta


def process_angle_file(interferogram_name, wkt_geometry, dem_clipped_path, input_dir):
    """
    Process the look vector theta file to get the incidence angle (radians) on the DEM grid.

    Args:
        interferogram_name (str): Name of interferogram directory
        wkt_geometry (str): WKT geometry for clipping
        dem_clipped_path (str): Path to clipped DEM for reference
        input_dir (str): Base directory containing interferogram folders

    Returns:
        str: Path to processed angle file
    """
    angle_filepath = os.path.join(input_dir, interferogram_name, f'{interferogram_name}_lv_theta.tif')
    # theta is the look vector elevation angle; the incidence angle is its complement
    resampled, out_meta = _clip_and_resample(
        angle_filepath, wkt_geometry, dem_clipped_path, convert=lambda a: np.pi / 2 - a
    )

    output_path = angle_filepath.split('_lv_theta.tif')[0] + '_angle_processed.tif'
    with rasterio.open(output_path, 'w', **out_meta) as dst:
        dst.write(resampled)
    return output_path


def process_coherence_file(filepath, wkt_geometry, dem_clipped_path):
    """
    Process a coherence file by clipping and resampling it onto the DEM grid.

    Args:
        filepath (str): Path to coherence file
        wkt_geometry (str): WKT geometry for clipping
        dem_clipped_path (str): Path to clipped DEM for reference

    Returns:
        str: Path to processed coherence file
    """
    resampled, out_meta = _clip_and_resample(filepath, wkt_geometry, dem_clipped_path)

    output_path = filepath.split('_corr.tif')[0] + '_corr_processed.tif'
    with rasterio.open(output_path, 'w', **out_meta) as dst:
        dst.write(resampled)
    return output_path


def process_all_angle_files(interferogram_names, wkt_geometry, dem_clipped_path, input_dir):
    """Process angle files for all interferograms in batch."""
    for name in interferogram_names:
        process_angle_file(name, wkt_geometry, dem_clipped_path, input_dir)
        print(f"Processed angle file for {name}")


def process_all_coherence_files(correlation_filepaths, wkt_geometry, dem_clipped_path):
    """Process all coherence files in batch."""
    for i, filepath in enumerate(correlation_filepaths):
        process_coherence_file(filepath, wkt_geometry, dem_clipped_path)
        print(f"Processed coherence file {i + 1}/{len(correlation_filepaths)}")
