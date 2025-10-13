# Notes on learning kit-cae through adding support data in Exodus format

I tried learning more about kit-cae by trying to add support for the [Exodus format](https://sandialabs.github.io/seacas-docs/exodusII-new.pdf). The Exodus format is pretty extensive and since this is just a learning exercise, I decided to create a simple demonstration of reading the surface mesh of the [IEA 10MW turbine blade surface](https://github.com/gantech/blade_surf) I had created using the `CaeSidsUnstructuredAPI` as well as the `CaeMeshAPI`.  This is not meant to be production ready and full Exodus support would likely require a technology specific package like that of vtk or EnSight here.

## Exodus with CaeSidsUnstructuredAPI

I created an DataDelegate very similar to `NPZDataDelegate` as `NetCDF4DataDelegate`. This simply reads a given array from a netcdf file. This DataDelegate needs to be registered in the `omniCae/schema.usda` as 

```
class CaeNetCDF4FieldArray "CaeNetCDF4FieldArray" (
    inherits = </CaeFieldArray>
    doc = "Defines a NetCDF4 data array in NumPy format"
    customData = {
        string className = "NetCDF4FieldArray"
    }
)
{
    string arrayName = "" (
        doc = "Specifies the name for the array in the NetCDF4 file."
        displayName = "Array Name"
    )

}
```
I also had to install the dependencies for this using `omni.cae.netcdf4_libs` extensions similar to `omni.cae.vtk_libs`. Add `cftime` and `netCDF4` to `tools/deps/requirements.txt`. Finally, add `omni.cae.netcdf` to `omni.cae.kit`. I added an example `usda` file at `usdSchema/examples/usda/blade_surf.usda` to open just the first blade of the turbine. However, this only allowed me to create a bounding box and little else. I realized I had to create a `CaeMeshAPI` to show the external faces of this surface mesh.

## Exodus surface with CaeMeshAPI

I copied the earlier created `NetCDF4DataDelegate` into `ExodusSurfaceDataDelegate`. This time I added `if` conditions inside the `get_field_array` function to hack the arrays needed for `CaeMeshAPI` from the Exodus file. This approach breaks the basic idea to "explicitly decouple the file format from the data model" as written in `usdaSchema/README.md` as this DataDelegate cannot be used with other APIs. But this is meant to be a hack as a learning exercise and not production code.

```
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
```            

After following other steps similar to `NetCDF4DataDelegate`, I created another example `usda` file as 

```
def Xform "Root"
{
    def Xform "BladeSurf_exodus"
    {
        def Scope "BladeSurf_exodus_netcdf"
        {
            class "ExodusFieldArrayClass"
            {
                uniform token fieldAssociation
                asset[] fileNames = [@blade_surf.e@]
            }

            def CaeDataSet "ExodusMesh" (
                apiSchemas = ["CaeMeshAPI"]
            )
            {
                rel cae:mesh:faceVertexIndices = </Root/BladeSurf_exodus/BladeSurf_exodus_netcdf/ExodusSurfArrays/faceVertexIndices>
                rel cae:mesh:points = </Root/BladeSurf_exodus/BladeSurf_exodus_netcdf/ExodusSurfArrays/points>
                rel cae:mesh:faceVertexCounts = </Root/BladeSurf_exodus/BladeSurf_exodus_netcdf/ExodusSurfArrays/faceVertexCounts>
            }

            def Scope "ExodusSurfArrays"
            {
                def CaeExodusSurfFieldArray "points"
                {
                    string arrayName = "points"
                    uniform token fieldAssociation = "vertex"
                    asset[] fileNames = [@blade_surf.e@]
                }

                def CaeExodusSurfFieldArray "faceVertexIndices"
                {
                    string arrayName = "faceVertexIndices"
                    uniform token fieldAssociation
                    asset[] fileNames = [@blade_surf.e@]
                }

                def CaeExodusSurfFieldArray "faceVertexCounts"
                {
                    string arrayName = "faceVertexCounts"
                    uniform token fieldAssociation
                    asset[] fileNames = [@blade_surf.e@]
                }

            }
        }
    }
}
```
I can apply the algorithm "CreateExternalFaces" to this CaeDataSet in Omniverse to render the blade as in the following image

![IEA 10MW Turbine Blade Surface](IEA10MW_blade_surf.png)


## Getting all this working

Considering I've never used any cloud computing services or Nvidia Omniverse before, I thought I'll write about my experience getting this whole thing working. I used the `g5.4xlarge` instance on AWS to get a working development version of the Omniverse. Thankfully Nvidia already provides an Omniverse development workstation [image](https://aws.amazon.com/marketplace/pp/prodview-z4aq5h62z2nv6). Interesting things I learned along the way were

1. The kit-cae repo doesn't compile out of the box on this image. You have to modify the file `kit-cae/_repo/deps/repo_kit_tools/kit-template/premake5-kit.lua` to avoid converting all warnings into errors. For some reason, this is not an issue if you run the latest GPU image on the Lambda cloud provider with A10 GPU instances.

2. Nvidia omniverse uses GPU acceleration and requires a VNC server capable of using server side GPU acceleration. Typically, I've seen this done with Virtual GL for OpenGL applications. But Nvidia Omniverse doesn't use OpenGL. My attempts to use xfvb and others per [this post](https://forums.developer.nvidia.com/t/developing-an-omniverse-kit-based-application-tutorial/336011/5) were unsuccesful. Turns out AWS's NICE DCV supports server side GPU-based rendering for Nvidia Omniverse out of the box. Make sure to enable the `ssh` port on the AWS instance and change the password for the default user "ubuntu". Otherwise you can't login through DCV.

3. AWS requires you to request increasing your quota of `G` instances. This takes a few days and is not guaranteed.