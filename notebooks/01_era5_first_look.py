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
# # 01 – A first look at ERA5 with Xarray

# %%
import sys
sys.path.append("../scripts")

import matplotlib.pyplot as plt
import numpy as np

import config as cfg
from helpers import COLORS, PLATE, map_axes, open_era5, plot_field, relative_humidity, save

ds = open_era5()
ds

# %% [markdown]
# ## 1. Structure of a Dataset

# %%
print("dimensions :", dict(ds.sizes))
print("time range :", ds.time.values[0], "→", ds.time.values[-1])
print("grid step  :", float(ds.latitude[0] - ds.latitude[1]), "degrees")
print()
for name, var in ds.data_vars.items():
    print(f"{name:5s} {var.attrs.get('long_name', ''):40s} [{var.attrs.get('units', '')}]")

# %% [markdown]
# ## 2. Unit conversions

# %%
ds["t2m_c"] = ds.t2m - 273.15
ds["msl_hpa"] = ds.msl / 100
ds["tp_mm"] = ds.tp * 1000
ds["wspd"] = np.hypot(ds.u10, ds.v10)
ds["rh"] = relative_humidity(ds.t2m, ds.d2m)
ds[["t2m_c", "msl_hpa", "tp_mm", "wspd", "rh"]].mean().compute()

# %% [markdown]
# ## 3. Monthly maps

# %%
fig, axes = map_axes(1, 2, figsize=(13, 4))
plot_field(ds.t2m_c.mean("time"), axes[0], cmap="RdYlBu_r", label="°C")
axes[0].set_title("Mean 2 m temperature, April 2023")
plot_field(ds.tp_mm.sum("time"), axes[1], cmap="Blues", label="mm", vmax=250)
axes[1].set_title("Total precipitation, April 2023")
save(fig, "01_t2m_precip_maps.png")

# %% [markdown]
# ## 4. Selecting a single time: the wettest day

# %%
daily_tp = ds.tp_mm.resample(time="1D").sum()
region_tp = daily_tp.mean(["latitude", "longitude"])
wettest = region_tp.idxmax("time").dt.strftime("%Y-%m-%d").item()
print("wettest day:", wettest, f"({float(region_tp.max()):.1f} mm region mean)")

day = ds.sel(time=wettest).mean("time")
fig, ax = map_axes(figsize=(9, 5))
plot_field(daily_tp.sel(time=wettest), ax, cmap="Blues", label="mm/day", vmax=40)
cs = ax.contour(day.longitude, day.latitude, day.msl_hpa, levels=range(990, 1030, 2),
                colors="#333333", linewidths=0.7, transform=PLATE)
ax.clabel(cs, fontsize=7, fmt="%d")
s = 6
ax.quiver(day.longitude[::s], day.latitude[::s], day.u10[::s, ::s], day.v10[::s, ::s],
          transform=PLATE, scale=200, width=0.0025, color=COLORS[1])
ax.set_title(f"Daily precipitation, mean MSLP [hPa] and 10 m wind, {wettest}")
save(fig, "01_wettest_day.png")

# %% [markdown]
# ## 5. Time series at cities

# %%
fig, ax = plt.subplots(figsize=(10, 3.5))
for i, (city, (lat, lon)) in enumerate(cfg.CITIES.items()):
    ds.t2m_c.sel(latitude=lat, longitude=lon, method="nearest") \
        .resample(time="1D").mean().plot(ax=ax, color=COLORS[i], label=city)
ax.set_ylabel("°C")
ax.set_xlabel("")
ax.set_title("Daily mean 2 m temperature (nearest ERA5 grid point)")
ax.legend(ncol=5, fontsize=8)
save(fig, "01_city_timeseries.png")

# %% [markdown]
# ## 6. Diurnal cycle with `groupby`

# %%
fig, ax = plt.subplots(figsize=(7, 3.8))
for i, (city, (lat, lon)) in enumerate(cfg.CITIES.items()):
    cycle = ds.t2m_c.sel(latitude=lat, longitude=lon, method="nearest").groupby("time.hour").mean()
    ax.plot(cycle.hour, cycle - cycle.mean(), color=COLORS[i], label=city)
ax.set_xlabel("Hour [UTC]")
ax.set_ylabel("Deviation from daily mean [°C]")
ax.set_title("Mean diurnal temperature cycle, April 2023")
ax.legend(fontsize=8)
save(fig, "01_diurnal_cycle.png")

# %%
for city, (lat, lon) in cfg.CITIES.items():
    c = ds.t2m_c.sel(latitude=lat, longitude=lon, method="nearest").groupby("time.hour").mean()
    print(f"{city:9s} diurnal range {float(c.max() - c.min()):4.1f} °C")
