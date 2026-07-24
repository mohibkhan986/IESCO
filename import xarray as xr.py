import xarray as xr

# Path to your NetCDF file
nc_path = r"C:\Users\OFFICE\Desktop\ICON_CSVs\icon_global_icosahedral_single-level_2025110500_174_Pak_RHO_SNOW.nc"

# Open dataset
ds = xr.open_dataset(nc_path)

# Print all variable names
print("📦 Data variables:")
print(list(ds.data_vars))

# Print coordinate names
print("\n📍 Coordinates:")
print(list(ds.coords))

# Optionally, see a summary of the dataset
print("\n📄 Dataset info:")
print(ds)
