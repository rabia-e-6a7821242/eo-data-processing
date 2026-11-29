from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
ZARR = DATA / "zarr"
FIGS = ROOT / "figures"
RESULTS = ROOT / "results"

# ---- region and period ----
AREA = [45, 20, 30, 50]

YEAR = "2023"
MONTH = "04"

# ---- variables ----
ERA5_VARIABLES = [
    "2m_temperature",
    "2m_dewpoint_temperature",
    "mean_sea_level_pressure",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "total_precipitation",
    "total_cloud_cover",
    "low_cloud_cover",
    "medium_cloud_cover",
    "high_cloud_cover",
    "total_column_cloud_liquid_water",
    "total_column_cloud_ice_water",
    "total_column_water_vapour",
    "land_sea_mask",
]

CAMS_VARIABLES = [
    "total_aerosol_optical_depth_550nm",
    "dust_aerosol_optical_depth_550nm",
    "particulate_matter_2.5um",
    "particulate_matter_10um",
    "total_column_carbon_monoxide",
]

# ---- files ----
ERA5_MONTH_NC = RAW / f"era5_single_levels_{YEAR}{MONTH}.nc"
CAMS_MONTH_NC = RAW / f"cams_eac4_{YEAR}{MONTH}.nc"
ERA5_T2M_YEAR_NC = RAW / f"era5_t2m_{YEAR}.nc"

CITIES = {
    "Istanbul": (41.0, 29.0),
    "Ankara": (39.9, 32.85),
    "Izmir": (38.4, 27.15),
    "Antalya": (36.9, 30.7),
    "Erzurum": (39.9, 41.27),
}

ARCO_ERA5 = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
