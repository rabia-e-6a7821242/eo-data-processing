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
# # 02 – Cloud properties in ERA5

# %%
import sys
sys.path.append("../scripts")

import matplotlib.pyplot as plt
import numpy as np

from helpers import COLORS, GREY, PLATE, map_axes, open_era5, plot_field, save

ds = open_era5()
lsm = ds.lsm.isel(time=0)
ds = ds.drop_vars("lsm")
ds[["tcc", "lcc", "mcc", "hcc", "tclw", "tciw", "tcwv"]].mean().compute()

# %% [markdown]
# ## 1. Cloud cover at three levels

# %%
fig, axes = map_axes(2, 2, figsize=(13, 7.5))
for ax, var, title in zip(axes.flat, ["tcc", "lcc", "mcc", "hcc"],
                          ["Total", "Low", "Medium", "High"]):
    plot_field(ds[var].mean("time") * 100, ax, cmap="Greys_r", label="%", vmin=0, vmax=80)
    ax.set_title(f"{title} cloud cover, April 2023 mean")
save(fig, "02_cloud_cover_levels.png")

# %% [markdown]
# ## 2. Liquid vs. ice in the clouds

# %%
fig, axes = map_axes(1, 3, figsize=(17, 3.8))
plot_field(ds.tclw.mean("time"), axes[0], cmap="Blues", label="kg m⁻²", vmin=0, vmax=0.08)
axes[0].set_title("Cloud liquid water path")
plot_field(ds.tciw.mean("time"), axes[1], cmap="Purples", label="kg m⁻²", vmin=0, vmax=0.08)
axes[1].set_title("Cloud ice water path")
ice_frac = ds.tciw.mean("time") / (ds.tclw.mean("time") + ds.tciw.mean("time"))
plot_field(ice_frac, axes[2], cmap="RdBu", label="ice / (ice + liquid)", vmin=0, vmax=1)
axes[2].set_title("Ice fraction of cloud condensate")
save(fig, "02_liquid_ice_water_path.png")

# %% [markdown]
# ## 3. Diurnal cycle of clouds: land vs. sea

# %%
land = ds.tcc.where(lsm > 0.5).mean(["latitude", "longitude"]).groupby("time.hour").mean()
sea = ds.tcc.where(lsm < 0.5).mean(["latitude", "longitude"]).groupby("time.hour").mean()
land_l = ds.lcc.where(lsm > 0.5).mean(["latitude", "longitude"]).groupby("time.hour").mean()

fig, ax = plt.subplots(figsize=(7.5, 3.8))
ax.plot(land.hour, land * 100, color=COLORS[1], marker="o", ms=3, label="Land, total")
ax.plot(sea.hour, sea * 100, color=COLORS[0], marker="o", ms=3, label="Sea, total")
ax.plot(land_l.hour, land_l * 100, color=COLORS[1], ls="--", label="Land, low clouds")
ax.set_xlabel("Hour [UTC]  (local time in Turkey = UTC + 3)")
ax.set_ylabel("Cloud cover [%]")
ax.set_title("Mean diurnal cycle of cloud cover, April 2023")
ax.legend(fontsize=8)
save(fig, "02_cloud_diurnal_cycle.png")
print("land maximum at", int(land.idxmax()), "UTC;  sea maximum at", int(sea.idxmax()), "UTC")

# %% [markdown]
# ## 4. Do more clouds mean more rain?

# %%
cwp = (ds.tclw + ds.tciw).values.ravel()
rain = (ds.tp * 1000).values.ravel()
bins = np.array([0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 5.0])
idx = np.digitize(cwp, bins) - 1
centers, prob, mean_rain = [], [], []
for i in range(len(bins) - 1):
    sel = idx == i
    if sel.sum() < 100:
        continue
    centers.append(f"{bins[i]:g}–{bins[i + 1]:g}")
    prob.append(100 * np.mean(rain[sel] > 0.1))
    mean_rain.append(rain[sel].mean())

fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
axes[0].bar(centers, prob, color=COLORS[0])
axes[0].set_ylabel("% of hours with rain > 0.1 mm")
axes[0].set_title("a) Probability of precipitation")
axes[1].bar(centers, mean_rain, color=COLORS[2])
axes[1].set_ylabel("mm per hour")
axes[1].set_title("b) Mean precipitation rate")
for ax in axes:
    ax.set_xlabel("Cloud water + ice path [kg m⁻²]")
    ax.tick_params(axis="x", labelsize=8, rotation=30)
    ax.grid(axis="x", visible=False)
fig.tight_layout()
save(fig, "02_cloud_water_vs_rain.png")

# %% [markdown]
# ## 5. Case study: the wettest day

# %%
daily = ds.resample(time="1D").mean()
tp_daily = (ds.tp * 1000).resample(time="1D").sum()
wettest = tp_daily.mean(["latitude", "longitude"]).idxmax("time").dt.strftime("%Y-%m-%d").item()

fig, axes = map_axes(1, 3, figsize=(17, 3.8))
plot_field(daily.lcc.sel(time=wettest) * 100, axes[0], cmap="Greys_r", label="%", vmin=0, vmax=100)
axes[0].set_title(f"Low cloud cover, {wettest}")
plot_field(daily.hcc.sel(time=wettest) * 100, axes[1], cmap="Greys_r", label="%", vmin=0, vmax=100)
axes[1].set_title(f"High cloud cover, {wettest}")
plot_field(tp_daily.sel(time=wettest), axes[2], cmap="Blues", label="mm/day", vmax=40)
axes[2].set_title(f"Precipitation, {wettest}")
save(fig, "02_case_study_clouds.png")
