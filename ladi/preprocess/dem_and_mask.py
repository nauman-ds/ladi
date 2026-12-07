"""
Geometry processing utilities for clipping and masking operations.
"""

import geopandas as gpd
import rasterio
from rasterio.mask import mask
from rasterio.features import geometry_mask
from shapely.wkt import loads
from datetime import datetime


def clip_dem_to_geometry(dem_path, wkt_geometry, output_path="dem_clipped.tif"):
    """
    Clip a DEM raster to a specified WKT geometry.
    
    Args:
        dem_path (str): Path to the DEM file
        wkt_geometry (str): WKT string defining the clip geometry
        output_path (str): Path to save the clipped DEM
        
    Returns:
        str: Path to the clipped DEM file
    """
    geometry = loads(wkt_geometry)
    
    with rasterio.open(dem_path) as src:
        out_image, out_transform = mask(src, [geometry], crop=True)
        out_meta = src.meta.copy()
        out_meta.update({
            "driver": "GTiff",
            "height": out_image.shape[1],
            "width": out_image.shape[2],
            "transform": out_transform
        })
        with rasterio.open(output_path, "w", **out_meta) as dest:
            dest.write(out_image)
    
    print(f"DEM clipped successfully. Saved to: {output_path}")
    return output_path


def create_landslide_mask(shapefile_path, dem_path, output_path="landslide_mask.tif"):
    """
    Create a binary mask for landslide areas based on shapefile and DEM.

    Args:
        shapefile_path (str): Path to landslide shapefile
        dem_path (str): Path to reference DEM for resolution/transform
        output_path (str): Output path for mask
        
    Returns:
        str: Path to the created mask file
    """
    # Get resolution and transform from DEM
    with rasterio.open(dem_path) as dem:
        transform = dem.transform
        crs = dem.crs
        height = dem.height
        width = dem.width
    
    landslides = gpd.read_file(shapefile_path, engine='pyogrio').to_crs(crs)

    # Create mask
    mask_array = geometry_mask(
        landslides.geometry,
        out_shape=(height, width),
        transform=transform,
        invert=True
    ).astype('uint8')
    
    # Save mask
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=1,
        dtype='uint8',
        crs=crs,
        transform=transform,
        nodata=255
    ) as dst:
        dst.write(mask_array, 1)
        dst.update_tags(
            AREA_OR_POINT='Area',
            TIFFTAG_DATETIME=datetime.now().strftime("%Y:%m:%d %H:%M:%S"),
            TIFFTAG_DOCUMENTNAME='Landslide Binary Mask',
            TIFFTAG_IMAGEDESCRIPTION='Binary mask: 1=landslide, 0=non-landslide'
        )
    
    return output_path