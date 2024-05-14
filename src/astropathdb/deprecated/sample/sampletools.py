"""
sample level classes
"""

import pandas

from .imgannos import ImgAnnoBase
from ...shared.utils.image import ImageUtils
from ...shared.sqlutils import CellTypeFilter
from ...spatialobject.astropath.celltools import CellBase


class SampleObj(ImgAnnoBase, CellBase):
    """
    a sample object class from the database that
    can do stuff
    """

    def get_ptype_regions(self, *args, **kwargs):
        """
        gets the heatamps for the regions of interest and creates a mask based
        on thresholds and image noise reduction operations specified.

        Args:
            sc: scale for the histogram (default 64)
            anno: the annotation region to filter on
            param: a ImageOperationParams() data class
            ptype_filter: a CellTypeFilter() data class
            expr_filter: a CellTypeFilter() data class
            threshold: a threshold for the image (default at .2)
            threshold_method: the method for thresholding
                ('median', 'max', 'image')
        """
        #
        num, sc = self.cell_2d_mesh(*args, **kwargs)
        #
        mask = ImageUtils().threshold_mask(num, **kwargs)
        #
        anno = self.mask_to_annotation(mask, **kwargs)
        #
        return num, mask, anno, sc

    def mask_to_annotation(self, mask, **kwargs):
        """
        convert a mask image into an annotation for the image,
        performing some basic image noise reduction techniques.

        Args:
            mask: an image mask to turn into an annotation
            **kwargs: will pass a ImageOperationParams() data class to
                do the thing
        """
        #
        final_mask = ImageUtils().im_grouped_noise_reduction(mask, **kwargs)
        #
        return self.mask_to_geom(final_mask)

    def get_regions_all_ptypes(self, *args, db_writer=None, **kwargs):
        """
        get the regions for all phenotypes
        """
        #
        if self.phenotype_i is None:
            return None
        #
        annos = []
        cn = 1
        #
        for ptype in self.phenotype_i.index:
            _, _, anno, sc = self.get_ptype_regions(
                *args,
                ptype_filter=CellTypeFilter(phenotype=ptype),
                **kwargs,
            )
            annos.append(
                {
                    "Phenotype": ptype,
                    "sampleid": self.sampleid,
                    "maskid": f"{self.sampleid}0{cn}",
                    "anno": anno,
                }
            )
            cn += 1
        #
        geoms = pandas.DataFrame(
            columns=["Phenotype", "sampleid", "maskid", "anno"]
        )
        df = pandas.concat([geoms, annos]).reset_index(drop=True)
        df.geometry = df.affine_transform([sc, 0, 0, sc, 0, 0])
        df = df.rename(columns={"geometry": "pmask"})
        #
        if db_writer is not None:
            db_writer.write_to_database(df, "test_annos_ben")
        #
        return df
