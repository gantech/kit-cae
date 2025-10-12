# SPDX-FileCopyrightText: Copyright (c) 2025 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: LicenseRef-NvidiaProprietary
#
# NVIDIA CORPORATION, its affiliates and licensors retain all intellectual
# property and proprietary rights in and to this material, related
# documentation and any modifications thereto. Any use, reproduction,
# disclosure or distribution of this material and related documentation
# without an express license agreement from NVIDIA CORPORATION or
#  its affiliates is strictly prohibited.

__all__ = ["ExodusSurfDataDelegate"]

from logging import getLogger

import numpy as np
import netCDF4 as nc
from omni.cae.data.delegates import DataDelegateBase
from omni.cae.schema import cae
from omni.client import get_local_file
from pxr import Usd

logger = getLogger(__name__)


class ExodusSurfDataDelegate(DataDelegateBase):

    def __init__(self, extId: str):
        super().__init__(extId)

    def get_field_array(self, prim: Usd.Prim, time: Usd.TimeCode) -> np.ndarray:
        primT = cae.ExodusSurfFieldArray(prim)
        arrayName = primT.GetArrayNameAttr().Get(time)
        fileNames = primT.GetFileNamesAttr().Get(time)
        assert (len(fileNames) == 1), "Checking that only 1 file is given for ExodusSurfDatadelegate"
        fileName = fileNames[0]

        dataset =  nc.Dataset(get_local_file(fileName.resolvedPath)[1], 'r')

        if arrayName == "faceVertexCounts":
            #This is a hack to get the array for CaeMeshAPI
            fvc = [dataset.dimensions[f'num_nod_per_el{i+1}'].size *
                   np.ones(dataset.dimensions[f'num_el_in_blk{i+1}'].size)
                   for i in range(dataset.dimensions['num_el_blk'].size)]
            return np.r_[ *fvc ]

        elif arrayName == "faceVertexIndices":
            # This is a hack to get the element connectivity for CaeMeshAPI
            # that seems to be zero-based indexing
            fvi = [ dataset[f'connect{i+1}'][:].flatten().filled() - 1 for i in range(dataset.dimensions['num_el_blk'].size) ]
            return np.r_[ *fvi ]

        elif arrayName == "points":
            return np.c_[dataset['coordx'][:].flatten().filled(),
                         dataset['coordy'][:].flatten().filled(),
                         dataset['coordz'][:].flatten().filled()]
        else:
            return None

    def can_provide(self, prim: Usd.Prim) -> bool:
        return prim and prim.IsValid() and prim.IsA(cae.ExodusSurfFieldArray)
