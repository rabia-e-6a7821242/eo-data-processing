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
# # 03 – Aerosols and air quality from CAMS

# %%
import sys
sys.path.append("../scripts")

import matplotlib.pyplot as plt
import xarray as xr

import config as cfg
from helpers import COLORS, GREY, PLATE, map_axes, open_cams, open_era5, plot_field, save

cams = open_cams()
cams

# %%
for v in ("pm2p5", "pm10"):
    cams[v] = cams[v] * 1e9
    cams[v].attrs["units"] = "µg m-3"

cams["dust_fraction"] = cams.duaod550 / cams.aod550
print(cams[["aod550", "duaod550", "pm10"]].mean().compute())

# %% [markdown]
# ## Monthly mean maps

# %%
fig, axes = map_axes(1, 2, figsize=(12, 3.8))
plot_field(cams.aod550.mean("time"), axes[0], cmap="YlOrBr", label="AOD 550 nm",
           vmin=0, vmax=0.5)
axes[0].set_title("Total AOD, April 2023 mean")
plot_field(cams.dust_fraction.mean("time"), axes[1], cmap="copper_r",
           label="dust AOD / total AOD", vmin=0, vmax=1)
axes[1].set_title("Fraction of AOD caused by dust")
save(fig, "03_aod_monthly_mean.png")

# %% [markdown]
# ## Finding dust events

# %%
daily = cams.resample(time="1D").mean()
dust_region = daily.duaod550.mean(["latitude", "longitude"])

fig, ax = plt.subplots(figsize=(9, 3.2))
dust_region.plot(ax=ax, color=COLORS[1], marker="o", markersize=3)
ax.set_ylabel("Region-mean dust AOD")
ax.set_xlabel("")
ax.set_title("Daily mean dust AOD over 30–45°N, 20–50°E")
top = dust_region.to_series().nlargest(3)
for day, val in top.items():
    ax.annotate(day.strftime("%d %b"), (day, val), xytext=(4, 4),
                textcoords="offset points", fontsize=8)
save(fig, "03_dust_timeseries.png")
top

# %% [markdown]
# ## Dust event and the wind field (combining CAMS with ERA5)

# %%
era5 = open_era5()
day = str(top.index[0].date())

wind = era5[["u10", "v10"]].sel(time=day).mean("time")
wind_c = wind.interp_like(cams.isel(time=0))

fig, ax = map_axes(figsize=(8, 4.5))
plot_field(daily.duaod550.sel(time=day), ax, cmap="YlOrBr", label="dust AOD",
           vmin=0, vmax=1)
step = 2
ax.quiver(wind_c.longitude[::step], wind_c.latitude[::step],
          wind_c.u10[::step, ::step], wind_c.v10[::step, ::step],
          transform=PLATE, scale=150, width=0.003, color="#333333")
ax.set_title(f"Dust AOD and ERA5 10 m wind, {day} (daily mean)")
save(fig, "03_dust_event_map.png")

# %% [markdown]
# ## PM10 and PM2.5 at Turkish cities

# %%
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
for i, (city, (lat, lon)) in enumerate(cfg.CITIES.items()):
    point = daily.sel(latitude=lat, longitude=lon, method="nearest")
    point.pm10.plot(ax=axes[0], color=COLORS[i], label=city)
    point.pm2p5.plot(ax=axes[1], color=COLORS[i], label=city)
axes[0].axhline(45, color=GREY, ls="--", lw=1)
axes[1].axhline(15, color=GREY, ls="--", lw=1)
axes[0].set_title("Daily mean PM10 (CAMS EAC4)")
axes[1].set_title("Daily mean PM2.5 (CAMS EAC4)")
axes[0].set_ylabel("µg m⁻³")
axes[1].set_ylabel("µg m⁻³")
axes[1].set_xlabel("")
axes[0].set_xlabel("")
axes[0].legend(ncol=5, fontsize=8, loc="upper right")
save(fig, "03_pm_cities.png")

# %%
exceed = (daily.pm10 > 45).sum("time")
print("Days with PM10 above the WHO guideline (nearest grid point):")
for city, (lat, lon) in cfg.CITIES.items():
    n = int(exceed.sel(latitude=lat, longitude=lon, method="nearest"))
    print(f"  {city:9s} {n:2d} days")

# %% [markdown]
# ## Is high PM10 explained by dust?

# %%
corr = xr.corr(cams.pm10, cams.duaod550, dim="time")

fig, ax = map_axes(figsize=(8, 4.5))
plot_field(corr, ax, cmap="RdBu_r", label="correlation", vmin=-1, vmax=1)
ax.set_title("Correlation of PM10 with dust AOD, April 2023")
save(fig, "03_pm10_dust_correlation.png")
