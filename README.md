# LADI: Landslide Activity Detection Index Based on InSAR Coherence and Sensitivity

Code for the paper **"LADI: Landslide Activity Detection Index Based on InSAR Coherence and Sensitivity"**, M. N. Arshad, M. A. Siddique, E. Naseer, R. Ahmed, I. Hassan and M. F. Ahmed, *IEEE Geoscience and Remote Sensing Letters*, vol. 23, 2026, Art. no. 4012605.

- IEEE Xplore: <https://ieeexplore.ieee.org/document/11627905>
- DOI: [10.1109/LGRS.2026.3718283](https://doi.org/10.1109/LGRS.2026.3718283)

This repository computes the **LADI time series** of a landslide, together with its statistical detection threshold (Fig. 3 of the paper), from Sentinel-1 interferograms and a DEM. You can use it to verify the paper's results for Lohar Gali, or to run the same analysis on your own site.

Only the LADI analysis is included. The ZNCC validation with PlanetScope imagery and the ERA5 weather overlay in the paper are not part of this repository.

## Contents

1. [Overview of the workflow](#overview-of-the-workflow)
2. [Repository layout](#repository-layout)
3. [Installation](#installation)
4. [Preparing the data](#preparing-the-data)
5. [Running the analysis](#running-the-analysis)
6. [Outputs](#outputs)
7. [How the detection is computed](#how-the-detection-is-computed)
8. [Using your own site](#using-your-own-site)
9. [Code reference](#code-reference)
10. [Troubleshooting](#troubleshooting)
11. [Citation](#citation)

## Overview of the workflow

The code is short. Most of the effort is in the input data, which you must download before anything runs.

```
Sentinel-1 interferograms (Drive / ASF)  ─┐
COP-30 DEM (OpenTopography)              ─┼─> notebook 01 ─> sensitivity maps ─┐
Landslide polygons (included)            ─┘   (clip, mask, resample)           ├─> notebook 02 ─> LADI time series
                                              coherence on DEM grid ───────────┘   (Fig. 3)
```

## Repository layout

```
ladi/
  config.py        paths, AOI, slope cutoff, threshold: edit this for your own data
  preprocess/      DEM clipping, landslide mask, angle/coherence resampling, metadata
  sensitivity.py   per-pair sensitivity, shadow and layover
  detection.py     LADI, per-pair LS/NLS averaging, NLS normalization, active-window detection
  plotting.py      time series plot
notebooks/
  01_preprocess_and_sensitivity.ipynb
  02_ladi_timeseries.ipynb
data/              inputs and intermediate rasters (see below)
results/           generated
```

## Installation

Python 3.10 or newer is required. Python 3.12 is recommended, since the newest releases may not yet have `numba` or `rasterio` packages. If it is not installed, download it from [python.org](https://www.python.org/downloads/) and add it to your `PATH` (on Windows, tick "Add python.exe to PATH" in the installer). Open a new terminal afterwards and check with `python --version`.

```bash
git clone https://github.com/nauman-ds/ladi.git
cd ladi
pip install -e .
pip install jupyter
```

If `pip` is not recognized, or it installs into a different Python from the one you use, run pip through Python instead:

```bash
python -m pip install -e .
python -m pip install jupyter
```

`rasterio` and `geopandas` are easiest to install via conda-forge:

```bash
conda create -n ladi -c conda-forge python=3.12 rasterio geopandas pyogrio numba matplotlib pandas jupyter
conda activate ladi
pip install -e .
```

The notebooks import the `ladi` package, so `pip install -e .` is required.

## Preparing the data

Three inputs are needed. The landslide polygons are already in the repository. The other two you download.

### Final folder layout

Before running anything, `data/` must look like this:

```
data/
├── cop30_dem.tif                      you download (step 2)
├── inventory/                         included in the repository
│   └── lohar_gali_new_shapefile.{shp,shx,dbf,prj}
└── interferograms/                    you download (step 1)
    └── <name>/                        one folder per interferogram pair
        ├── <name>.txt                 metadata, must contain a "Heading: <degrees>" line
        ├── <name>_corr.tif            coherence
        └── <name>_lv_theta.tif        look-vector theta
```

`<name>` must contain the reference and secondary dates as `YYYYMMDD` (optionally followed by `T...`), for example `S1_<burst>_IW2_20230101_20230113_VV_INT80_<id>`. Pairs are sorted by name and every folder directly under `data/interferograms/` is treated as a pair, so keep other folders out of it.

### 1. Sentinel-1 interferograms

**To reproduce the paper (Lohar Gali):** download the archive from [Google Drive](https://drive.google.com/drive/folders/1BrrwPRq_cF2o1L19HylOQ1La7djaulyq?usp=sharing) and place the pair folders in `data/interferograms/`.

The data are 90 Sentinel-1 ascending-track burst interferograms (2023-2025) with a 12-day temporal baseline, processed to about 20 m pixels with 5 range looks and 1 azimuth look. Check that you have all 90 pair folders before running the notebooks.

**For your own site:** see [Using your own site](#using-your-own-site).

### 2. COP-30 DEM

You can find the DEM file in the same drive link in the COP 30 DEM folder. It will need to be saved in the data directory as `data/cop30_dem.tif`. You can Download the Copernicus GLO-30 DEM GeoTIFF from [OpenTopography](https://portal.opentopography.org/raster?opentopoID=OTSDEM.032021.4326.3) (Global DEMs, Copernicus GLO-30; a free account may be required) for any area of your choice.

Requirements:

- **One file.** If you have several tiles, mosaic them first. The OpenTopography bounding-box download already returns a single GeoTIFF.
- **Covers the whole AOI, including the NLS area.** The NLS reference is taken from inside the AOI, so the DEM must extend over all of it, not only over the landslide. Cells outside the DEM cannot be used as NLS. It may be much larger than the AOI. The code clips it to `AOI_WKT` in `ladi/config.py` and writes `data/dem_clipped.tif`. The original is not modified. If the file does not cover the AOI, the clip step fails with `Input shapes do not overlap raster`.
- **Geographic coordinates (lat/lon, WGS84).** The AOI is applied in lon/lat without reprojection and the sensitivity code assumes the DEM grid is in degrees. The OpenTopography download is already in this CRS. Do not reproject it to UTM.

### 3. Landslide inventory

`data/inventory/lohar_gali_new_shapefile.shp` holds the Lohar Gali landslide polygons (the LS area). It is read from `INVENTORY_SHP` in `ladi/config.py`. It must have a `.prj` so it can be reprojected to the DEM CRS.

### How the non-landslide (NLS) region is selected

LADI is normalized against a stable reference area, so the result depends on it. **The NLS region is not a separate input. It is derived automatically from the AOI and the landslide polygons**:

1. `AOI_WKT` in `ladi/config.py` is clipped out of the DEM, the coherence and the incidence angle of every pair. All rasters end up on the same grid, the clipped DEM grid.
2. The landslide polygons (`INVENTORY_SHP`) are rasterized onto that grid by `create_landslide_mask` (`ladi/preprocess/dem_and_mask.py`) and saved as `data/landslide_mask.tif`: **1 inside any landslide polygon, 0 everywhere else.**
3. `compute_ladi_timeseries` (`ladi/detection.py`) takes the landslide (LS) cells as `mask == 1` and the NLS cells as `mask == 0`.

So **the NLS is every cell of the AOI grid that lies outside the landslide polygons.** The only way to choose it is to choose the AOI.

```
 AOI (AOI_WKT) ───────────────────────────┐
 │  NLS = mask 0                          │
 │        ┌──────────────┐                │
 │        │  LS = mask 1 │                │
 │        │  (polygons)  │                │
 │        └──────────────┘                │
 └────────────────────────────────────────┘
```

Details:

- **Default for Lohar Gali:** `AOI_WKT` is the box 73.4359-73.4497°E, 34.3355-34.3479°N (about 1.3 km × 1.4 km) containing the landslide, so the NLS is the ground around it inside that box.
- **Excluded cells:** Cells with NaN sensitivity (slope flatter than `MIN_SLOPE`) or NaN coherence are dropped from both the LS and NLS averages. Shadow and layover cells have sensitivity 0, hence LADI 0, and are included. The number of cells used for every pair is saved in the `n_ls` and `n_nls` columns of `results/ladi_timeseries.csv`.
- **Use a rectangle for the AOI,** as in the default. The clip keeps only cells whose centers are inside the polygon and fills the rest of its bounding window with nodata. With a non-rectangular polygon, those filled cells would be counted as NLS.
- **Edge cells:** The 3×3 slope kernel is not defined on the outermost ring of the clipped grid, so those cells always have NaN sensitivity and never contribute. Make the AOI slightly larger than the area you want to use.
- **Coverage:** The DEM and the interferograms must both cover the full AOI.
- **Check it:** Notebook 01 plots `landslide_mask.tif`. Look at it before running notebook 02.

**Choose the AOI from what you know about your site.** The NLS should be close to the landslide and have comparable topography, land cover and decorrelation drivers. Water, snow, dense vegetation, settlements or other terrain unlike the landslide inside the AOI will end up in the NLS and bias the baseline mean and standard deviation, and so the detection threshold. For Lohar Gali the AOI was chosen from field visits and drone imagery. An arbitrary AOI can change the result.

## Running the analysis

1. Put the data in place as described above.
2. Start Jupyter and open the notebooks in `notebooks/`.
3. Run **`01_preprocess_and_sensitivity.ipynb`** from top to bottom. It:
   - clips the DEM to the AOI (`data/dem_clipped.tif`);
   - rasterizes the landslide polygons onto the DEM grid (`data/landslide_mask.tif`, 1 = LS, 0 = NLS);
   - reads the heading angle of every pair;
   - clips, reprojects and resamples the incidence angle and coherence of every pair onto the DEM grid;
   - computes sensitivity, shadow and layover for every pair.

   Sensitivity follows the method of van Natijne et al. (2022), with the exact per-pair heading and incidence angles. Pixels flatter than 10° (`MIN_SLOPE`) are excluded, and shadow and layover pixels get zero sensitivity. The shadow ray-tracing is compiled by numba on first use and is the slowest step.
4. Run **`02_ladi_timeseries.ipynb`**. It computes LADI, the LS and NLS series, the detection threshold and the active windows, and saves the results.

To verify the paper, compare the printed NLS baseline and detection threshold, and the saved figure, with Fig. 3 of the paper.

**Expected result for Lohar Gali:** an NLS baseline of about 0.46 and a detection threshold (μ + 2σ) of about 0.66.

## Outputs

Notebook 01 adds these files:

```
data/
├── dem_clipped.tif
├── landslide_mask.tif
└── interferograms/<name>/
    ├── <name>_angle_processed.tif     incidence angle (rad) on the DEM grid
    ├── <name>_corr_processed.tif      coherence on the DEM grid
    └── <name>_sensitivity.tif         band 1: sensitivity, band 2: shadow, band 3: layover
```

The processed rasters are written next to the downloaded inputs, inside each pair folder.

Notebook 02 writes to `results/`:

| File | Description |
|---|---|
| `ladi_timeseries.csv` | Per-pair reference and secondary date, LS and NLS LADI, number of cells averaged, Z-score and active flag |
| `ladi_timeseries.png` | LADI time series with the NLS baseline, 1/2/3σ levels and detected active windows (Fig. 3) |

`.gitignore` excludes all generated files and everything in `data/` except `inventory/`.

## How the detection is computed

`ladi/detection.py` follows Eqs. 9-11 of the paper.

For each interferogram pair:

1. LADI is computed for every cell: `LADI = 2·s·(1−γ) / (s + (1−γ))`, with LADI = 0 where s = 0. Here `s` is the sensitivity and `γ` the coherence.
2. LADI is spatially averaged over all NLS cells, giving one NLS value for the pair. The same is done over the LS cells, giving one LS value.

Over all pairs:

3. The NLS baseline mean (μ) and standard deviation (σ) are computed over time from the series of per-pair NLS values.
4. The LS series is converted to a Z-score, `Z = (LADI_LS − μ) / σ`. Pairs with Z above `THRESHOLD_SIGMA` (2) are flagged as active, which corresponds to the threshold `μ + 2σ` in LADI units.

The date of a pair in the time series is its secondary date.

## Using your own site

1. **Interferograms.** Search [ASF Search](https://search.asf.alaska.edu/) for your AOI. The Lohar Gali search with the filters used in the paper is: [Lohar Gali InSAR burst pairs with 12-day baseline](https://search.asf.alaska.edu/#/?searchType=SBAS%20Search&master=S1_212846_IW2_20230110T130532_VV_8358-BURST&listSearchType=Scene&resultsLoaded=true&granule=S1_212846_IW2_20141024T130446_VV_36DF-BURST&dataset=SENTINEL-1%20BURSTS&perp=0to800&temporal=1to12&start=2022-12-31T19:00:00Z&end=2025-12-31T23:59:59Z&selectedPair=S1_212846_IW2_20230110T130532_VV_8358-BURST,S1_212846_IW2_20230122T130532_VV_3C4A-BURST). Use Sentinel-1 burst InSAR products, one track and direction, and a fixed temporal baseline (the paper uses 12 days). The search can also return pairs shorter than 12 days, so keep only the 12-day pairs. Add the selected pairs to the On Demand queue and submit them for InSAR processing with ASF HyP3, using **5×1 looks** (5 range, 1 azimuth) as in the paper. This needs a free NASA Earthdata account. When the jobs have finished, download the products and unzip each one into its own folder under `data/interferograms/`, named as in [Final folder layout](#final-folder-layout). Each folder needs the heading metadata (`.txt`), the coherence (`_corr.tif`) and the look-vector theta (`_lv_theta.tif`). The scene selection is subjective and you should look up the burst pairs with full temporal connectivity using geographic search. Still, the selection of the orbit requires prior knowledge of sensitivity. 
2. **DEM.** Download the Copernicus GLO-30 DEM covering your AOI from OpenTopography as described above.
3. **Landslide polygons.** Provide a shapefile (with `.prj`) of the landslide area and point `INVENTORY_SHP` to it.
4. **Configure.** Edit `ladi/config.py`:

   | Parameter | Meaning | Default |
   |---|---|---|
   | `INTERFEROGRAM_DIR`, `DEM_PATH`, `INVENTORY_SHP` | input paths | `data/...` |
   | `AOI_WKT` | clipping polygon in lon/lat (WGS84); also defines the NLS area | Lohar Gali extent |
   | `MIN_SLOPE` | slopes flatter than this are excluded [rad] | 0.17 (about 10°) |
   | `THRESHOLD_SIGMA` | detection threshold in NLS standard deviations | 2 |

5. Choose the AOI so that the non-landslide part is a suitable reference (see [How the non-landslide (NLS) region is selected](#how-the-non-landslide-nls-region-is-selected)).
6. Run the two notebooks.

## Code reference

| Module | Function | What it does |
|---|---|---|
| `ladi/config.py` | – | All paths and parameters (see [Using your own site](#using-your-own-site)) |
| `ladi/preprocess/dem_and_mask.py` | `clip_dem_to_geometry(dem_path, wkt, output_path)` | Clips the DEM to the AOI |
| | `create_landslide_mask(shapefile, dem_path, output_path)` | Rasterizes the polygons on the DEM grid: 1 = LS, 0 = everything else |
| `ladi/preprocess/rasters.py` | `process_angle_file`, `process_all_angle_files` | Clips the look-vector theta, reprojects it to WGS84, converts it to incidence angle (π/2 − θ) and resamples it bilinearly onto the DEM grid |
| | `process_coherence_file`, `process_all_coherence_files` | Same clipping, reprojection and resampling for the coherence |
| `ladi/preprocess/metadata.py` | `extract_heading_angle`, `get_all_heading_angles` | Reads `Heading:` (degrees) from each `.txt` and returns radians |
| | `extract_dates_from_path` | Reads the reference and secondary dates from a pair name |
| `ladi/preprocess/utils.py` | `get_interferogram_paths` | Lists the pair folders and the file paths of every product |
| | `visualize_raster` | Quick plot of a raster band |
| `ladi/sensitivity.py` | `process_dem_with_angles`, `batch_process_sensitivity` | Horn slopes from the DEM, sensitivity `s = |d·l|` from the slope, heading and incidence angle, shadow and layover by ray tracing, and the 3-band output |
| `ladi/detection.py` | `ladi(s, coherence)` | Cell-wise LADI |
| | `compute_ladi_timeseries` | Per-pair spatial means over the LS and NLS cells |
| | `detect_active_windows` | NLS baseline, Z-score and 2σ detection |
| `ladi/plotting.py` | `plot_ladi_timeseries` | Time series figure |

Equations referred to above are those of the paper: sensitivity in Eqs. 1-7, coherence in Eq. 8, LADI and detection in Eqs. 9-11.

## Troubleshooting

| Problem | Likely cause |
|---|---|
| `Input shapes do not overlap raster` | The DEM does not cover `AOI_WKT`, or the DEM is not in WGS84 lon/lat |
| `No 'Heading:' entry found` | The pair's `.txt` has no `Heading:` line |
| `Could not find two YYYYMMDD dates` | The pair folder or file name does not contain reference and secondary dates |
| Empty or NaN LADI for LS or NLS | The AOI or landslide mask does not overlap the data, or all cells are flatter than `MIN_SLOPE` |
| `ModuleNotFoundError: ladi` in a notebook | Run `pip install -e .` from the repository root in the notebook's environment |
| Slow first sensitivity run | numba compiles the ray-tracing code on first use |

## Citation

```bibtex
@article{arshad2026ladi,
  author  = {Arshad, Muhammad Nauman and Siddique, Muhammad Adnan and Naseer, Ehtasham and Ahmed, Rehan and Hassan, Iqra and Ahmed, Muhammad Farooq},
  title   = {{LADI}: Landslide Activity Detection Index Based on {InSAR} Coherence and Sensitivity},
  journal = {IEEE Geoscience and Remote Sensing Letters},
  volume  = {23},
  year    = {2026},
  pages   = {4012605},
  doi     = {10.1109/LGRS.2026.3718283}
}
```

## Contact

For questions about the code or data, contact Muhammad Nauman Arshad at <naumanmirza96@gmail.com>.

## License

The code is released under the MIT License (see [LICENSE](LICENSE)). If you use it, please cite the paper above.

The data keep their own terms. The interferograms contain modified Copernicus Sentinel data (2023-2025), processed by ASF HyP3. The DEM is the Copernicus GLO-30 DEM.
