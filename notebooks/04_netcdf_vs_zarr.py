# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # 04 – NetCDF vs. Zarr: file formats, chunks and loading speed

# %%
import sys
sys.path.append("../scripts")

import matplotlib.pyplot as plt
import pandas as pd
import xarray as xr

import config as cfg
from convert_formats import OUT
from helpers import COLORS, GREY, Timer, save

# %% [markdown]
# ## 1. What does the downloaded NetCDF file look like inside?

# %%
ds = xr.open_dataset(cfg.ERA5_T2M_YEAR_NC)
print(ds.t2m.shape)
{k: ds.t2m.encoding.get(k) for k in ("chunksizes", "zlib", "complevel", "dtype", "contiguous")}

# %% [markdown]
# ## 2. Making the copies

# %%
for name, path in OUT.items():
    print(f"{name:20s} exists: {path.exists()}   {path.relative_to(cfg.ROOT)}")

# %%
store = OUT["zarr_map_chunks"]
files = sorted(str(p.relative_to(store)) for p in store.rglob("*") if p.is_file())
data_chunks = [f for f in files if f.startswith("t2m/c/")]
print(len(files), "files in total,", len(data_chunks), "of them are chunks of t2m")
print("metadata files:", [f for f in files if f.endswith("zarr.json")])
print("first chunks  :", data_chunks[:3])

# %% [markdown]
# ## 3. Benchmark

# %%
bench = pd.read_csv(cfg.RESULTS / "benchmark.csv")
bench

# %%
labels = {"netcdf_cds": "NetCDF\nCDS file", "netcdf_contiguous": "NetCDF\nno chunks",
          "zarr_map_chunks": "Zarr\nmap chunks", "zarr_series_chunks": "Zarr\nseries chunks"}
x = [labels[f] for f in bench.format]
colors = [COLORS[0], COLORS[0], COLORS[1], COLORS[1]]

fig, axes = plt.subplots(1, 4, figsize=(17, 4))
for ax, col, title in zip(axes, ["size_MB", "map_s", "series_s", "monthly_s"],
                          ["Size on disk [MB]", "Read one map [s]",
                           "Read 1-year point series [s]", "12 monthly means [s]"]):
    bars = ax.bar(x, bench[col], color=colors, width=0.65)
    ax.bar_label(bars, fmt="%.3g", fontsize=8)
    ax.set_title(title)
    ax.tick_params(axis="x", labelsize=7.5)
    ax.grid(axis="x", visible=False)
fig.suptitle("Same data, four storage layouts (blue = NetCDF, orange = Zarr)",
             x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
save(fig, "04_benchmark.png")

# %% [markdown]
# ## 4. Cloud-native Zarr: ERA5 on Google Cloud (ARCO-ERA5)

# %%
with Timer() as t:
    arco = xr.open_zarr(cfg.ARCO_ERA5, chunks=None, consolidated=True,
                        storage_options={"token": "anon"})
print(f"opened in {t.seconds:.1f} s")
print(f"{len(arco.data_vars)} variables, dimensions {dict(arco.sizes)}")
print(f"total (uncompressed) size: {arco.nbytes / 1e15:.1f} PB")
print("chunk shape of 2m_temperature:", arco["2m_temperature"].encoding["chunks"])

# %%
t2m = arco["2m_temperature"]
lat, lon = cfg.CITIES["Ankara"]
lat_g, lon_g = round(lat * 4) / 4, round(lon * 4) / 4

with Timer() as t_map:
    one_map = t2m.sel(time="2023-04-09T12:00").load()
with Timer() as t_series:
    series = t2m.sel(time=slice("2023-04-09T00:00", "2023-04-10T23:00"),
                     latitude=lat_g, longitude=lon_g).load()
print(f"one global map  (1 chunk):   {t_map.seconds:5.1f} s")
print(f"48-hour series  (48 chunks): {t_series.seconds:5.1f} s")

# %% [markdown]
# ### Is it the same data as our CDS download?

# %%
local = xr.open_dataset(cfg.ERA5_T2M_YEAR_NC)
tname = "valid_time" if "valid_time" in local.dims else "time"
local_series = local.t2m.sel({tname: slice("2023-04-09T00:00", "2023-04-10T23:00")}) \
                        .sel(latitude=lat_g, longitude=lon_g)
diff = abs(local_series.values - series.values).max()
print(f"maximum difference CDS file vs. ARCO-ERA5: {diff:.4f} K")

fig, ax = plt.subplots(figsize=(8, 3))
ax.plot(series.time, series - 273.15, color=COLORS[0], lw=3, label="ARCO-ERA5 (cloud Zarr)")
ax.plot(local_series[tname], local_series - 273.15, color=COLORS[1], ls="--",
        label="CDS download (NetCDF)")
ax.set_ylabel("2 m temperature [°C]")
ax.set_title(f"Ankara grid point ({lat_g}°N, {lon_g}°E), 9–10 April 2023")
ax.legend(fontsize=8)
save(fig, "04_arco_vs_cds.png")
