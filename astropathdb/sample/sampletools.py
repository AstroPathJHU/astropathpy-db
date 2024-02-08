"""
sample level classes
"""

import pandas as pd
from .imgannos import ImgAnnoBase
from ..geoms import CellBase
from ..dbutils import DBUtils


class SampleObj(ImgAnnoBase, CellBase, DBUtils):
    """
    a sample object class from the database that
    can do stuff
    """

    def get_ptype_regions(self, *args, **kwargs):
        """
        gets the heatamps for the regions of interest and creates a mask based
        on thresholds and image noise reduction operations specified.

        Args:
            phenotype: the phenotype to capture
            sc: scale for the histogram (default 64)
            expr: the expression marker bit integer to capture
            anno: the annotation region to filter on
            unique: only positive for the specified expression
                status vs positive for all combinations with that status
            include: true for phenotype and expr or false
            threshold: the threshold to use
            threshold_method: should the threshold be relative to
                the 'max', 'median', or the 'image'
            dilate_size: the size of the mask dilation
            erode_size: the size of the mask erosion (after dilation)
            open_size: the size of the open operation (dilation/erosion same
                size)
            close_size: the size of the close operation (erosion/dilation same
                size)
            filter_before: filter before the mask operations
        """
        #
        num, sc = self.cell_2d_mesh(*args, **kwargs)
        #
        mask = self.threshold_mask(num, **kwargs)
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
            **kwargs: arguments to im_grouped_noise_reduction
        """
        #
        final_mask = self.im_grouped_noise_reduction(mask, **kwargs)
        #
        return self.mask_to_geom(final_mask)

    def get_regions_all_ptypes(self, write_to_db=False):
        """
        get the regions for all phenotypes
        """
        #
        p = self.phenotype
        #
        if p is None:
            return None
        #
        hmap = []
        hmap_thr = []
        annos = []
        cn = 1
        #
        for ind in p.index:
            a, b, c, sc = self.get_ptype_regions(
                p["Phenotype"][ind],  # pylint: disable=unsubscriptable-object
                threshold=0.25,
            )
            c = c.assign(
                phenotype=p[  # pylint: disable=unsubscriptable-object
                    "Phenotype"
                ][ind],
                sampleid=self.sampleid,
                maskid=f"{self.sampleid}0{cn}",
            )
            hmap.append(a)
            hmap_thr.append(b)
            annos.append(c)
            cn += 1
        #
        df = pd.concat(annos)
        df = df.reset_index(drop=True)
        df.geometry = df.affine_transform([sc, 0, 0, sc, 0, 0])
        df = df.rename(columns={"geometry": "pmask"})
        #
        if write_to_db:
            self.write_to_database(df, "test_annos_ben")
        #
        return df
