# SPDX-FileCopyrightText: Copyright (c) 2025 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: LicenseRef-NvidiaProprietary
#
# NVIDIA CORPORATION, its affiliates and licensors retain all intellectual
# property and proprietary rights in and to this material, related
# documentation and any modifications thereto. Any use, reproduction,
# disclosure or distribution of this material and related documentation
# without an express license agreement from NVIDIA CORPORATION or
#  its affiliates is strictly prohibited.

__all__ = ["NetCDF4DataDelegate"]

from logging import getLogger

import numpy as np
import netCDF4 as nc
from omni.cae.data.delegates import DataDelegateBase
from omni.cae.schema import cae
from omni.client import get_local_file
from pxr import Usd

logger = getLogger(__name__)


# TODO:
# * use OmniCAEFile to avoid re-reading netcdf4 file for each array.


class NetCDF4DataDelegate(DataDelegateBase):

    def __init__(self, extId: str):
        super().__init__(extId)

    def get_field_array(self, prim: Usd.Prim, time: Usd.TimeCode) -> np.ndarray:
        primT = cae.NetCDF4FieldArray(prim)
        arrayName = primT.GetArrayNameAttr().Get(time)
        fileNames = primT.GetFileNamesAttr().Get(time)
        for f in fileNames:
            dataset =  nc.Dataset(get_local_file(f.resolvedPath)[1], 'r')
            if arrayName == "faceVertexCounts":
                #This is a hack to get the array for CaeMeshAPI
                return dataset.dimensions['num_nod_per_el1'].size  * np.ones(dataset.dimensions['num_el_in_blk1'].size)
            elif arrayName == "connect1":
                #This is a hack to get the element connectivity for CaeMeshAPI
                return dataset['connect1'][:].flatten().filled() - 1
            elif arrayName in dataset.variables.keys():
                arrays = []
                array = dataset[arrayName][:].flatten().filled()
                # this seems funny, but for pickled files, the np array type
                # checks in DataDelegateBindingsPython.cpp fail so we do this explicit conversion
                # here to avoid that issue.
                if array.dtype == np.int32:
                    array = array.astype(np.int32)
                elif array.dtype == np.int64:
                    array = array.astype(np.int64)
                elif array.dtype == np.uint32:
                    array = array.astype(np.uint32)
                elif array.dtype == np.uint64:
                    array = array.astype(np.uint64)
                elif array.dtype == np.float32:
                    array = array.astype(np.float32)
                elif array.dtype == np.float64:
                    array = array.astype(np.float64)
                arrays.append(array)
                return np.concatenate(arrays) if arrays else None

    def can_provide(self, prim: Usd.Prim) -> bool:
        return prim and prim.IsValid() and prim.IsA(cae.NetCDF4FieldArray)
