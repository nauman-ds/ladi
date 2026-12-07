"""
Paths and parameters for the LADI pipeline. Edit this file to use your own data.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"

# Inputs
INTERFEROGRAM_DIR = DATA_DIR / "interferograms"   # one folder per interferogram pair
DEM_PATH = DATA_DIR / "cop30_dem.tif"             # COP-30 DEM covering the AOI
INVENTORY_SHP = DATA_DIR / "inventory" / "lohar_gali_new_shapefile.shp"  # landslide (LS) polygons

# Generated
DEM_CLIPPED = DATA_DIR / "dem_clipped.tif"
LANDSLIDE_MASK = DATA_DIR / "landslide_mask.tif"  # 1 = LS, 0 = non-LS (NLS)

# Area of interest used to clip all rasters (lon/lat, WGS84).
# Every pixel inside the AOI that is not inside an LS polygon is used as the NLS reference.
# Choose the AOI (and hence the NLS region) from site knowledge: it should be close to the
# landslide and have comparable terrain, land cover and decorrelation drivers.
# For Lohar Gali it was chosen from field visits and drone imagery.
AOI_WKT = "POLYGON((73.43593238 34.33549280, 73.44968599 34.33549280, 73.44968599 34.34788572, 73.43593238 34.34788572, 73.43593238 34.33549280))"
# Sensitivity (van Natijne et al., 2022): pixels flatter than this are excluded [rad, ~10 deg]
MIN_SLOPE = 0.17

# Detection threshold in standard deviations of the NLS baseline (paper: 2 sigma)
THRESHOLD_SIGMA = 2.0
