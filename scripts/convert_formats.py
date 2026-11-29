import shutil

import xarray as xr

import config as cfg

OUT = {
    "netcdf_cds": cfg.ERA5_T2M_YEAR_NC,
    "netcdf_contiguous": cfg.ZARR.parent / "converted" / "t2m_contiguous.nc",
    "zarr_map_chunks": cfg.ZARR / "t2m_map_chunks.zarr",
    "zarr_series_chunks": cfg.ZARR / "t2m_series_chunks.zarr",
}


def time_name(ds):
    return "valid_time" if "valid_time" in ds.dims else "time"


def main():
    ds = xr.open_dataset(cfg.ERA5_T2M_YEAR_NC)
    t = time_name(ds)
    ds = ds.drop_vars([v for v in ("number", "expver") if v in ds.variables])
    ds = ds.load()
    print(ds)

    path = OUT["netcdf_contiguous"]
    path.parent.mkdir(parents=True, exist_ok=True)
    enc = {v: {"contiguous": True, "zlib": False, "chunksizes": None} for v in ds.data_vars}
    ds.to_netcdf(path, encoding=enc)
    print("wrote", path)

    chunkings = {
        "zarr_map_chunks": {t: 24, "latitude": -1, "longitude": -1},
        "zarr_series_chunks": {t: -1, "latitude": 10, "longitude": 10},
    }
    for name, chunks in chunkings.items():
        path = OUT[name]
        if path.exists():
            shutil.rmtree(path)
        ds_c = ds.chunk(chunks)
        for v in ds_c.variables:
            ds_c[v].encoding = {}
        ds_c.to_zarr(path, mode="w", zarr_format=3, consolidated=False)
        print("wrote", path)


if __name__ == "__main__":
    main()
