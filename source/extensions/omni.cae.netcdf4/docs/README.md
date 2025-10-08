# NETCDF4 Data Delegate Extension [omni.cae.netcdf4]

This extension provides data delegate for reading NETCDF4 field arrays from NETCDF4 files.

## Features

- Data delegate for loading field arrays from NETCDF4 files
- Configurable double-to-float conversion
- Direct NETCDF4 file access using NETCDF4 libraries
- Integration with the CAE data delegate registry

## Settings

- `exts."omni.cae.netcdf4".convertDoubleToFloats`: Enable downsampling of double precision arrays to float (default: true).
