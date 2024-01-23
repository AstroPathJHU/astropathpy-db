astropathdb.sample.imgannos.imgAnnoBase
=======================================

.. currentmodule:: astropathdb.sample.imgannos

.. autoclass:: imgAnnoBase

   
   .. automethod:: __init__

   
   .. rubric:: Methods

   .. autosummary::
   
      ~imgAnnoBase.__init__
      ~imgAnnoBase.add_sql_filter
      ~imgAnnoBase.annoBase_sampleid_setter
      ~imgAnnoBase.anno_ref_reset
      ~imgAnnoBase.cells_in_sample
      ~imgAnnoBase.check_authentication
      ~imgAnnoBase.clear_class_attr
      ~imgAnnoBase.color_transformation
      ~imgAnnoBase.construct_query
      ~imgAnnoBase.convert_to_geom
      ~imgAnnoBase.create_2D_mesh
      ~imgAnnoBase.create_tile_grid
      ~imgAnnoBase.cube_hex_to_bytes
      ~imgAnnoBase.dbstring
      ~imgAnnoBase.get_BB_px_offset
      ~imgAnnoBase.get_anno
      ~imgAnnoBase.get_annos
      ~imgAnnoBase.get_auto_mask
      ~imgAnnoBase.get_cell_count
      ~imgAnnoBase.get_cube_img
      ~imgAnnoBase.get_ellipse_kernel
      ~imgAnnoBase.get_fractional_max
      ~imgAnnoBase.get_fractional_min
      ~imgAnnoBase.get_fractional_tile_edges
      ~imgAnnoBase.get_hpf_count
      ~imgAnnoBase.get_img_layer
      ~imgAnnoBase.get_large_image_cube_region
      ~imgAnnoBase.get_params
      ~imgAnnoBase.get_phenotype
      ~imgAnnoBase.get_pixel_BB
      ~imgAnnoBase.get_ptype
      ~imgAnnoBase.get_ptype_count
      ~imgAnnoBase.get_region_pixel_location
      ~imgAnnoBase.get_rt_anno
      ~imgAnnoBase.get_sample_string
      ~imgAnnoBase.get_scaled_anno
      ~imgAnnoBase.get_sql_table
      ~imgAnnoBase.get_tile_BB
      ~imgAnnoBase.gquery
      ~imgAnnoBase.im_grouped_noise_reduction
      ~imgAnnoBase.imclose
      ~imgAnnoBase.imdilate
      ~imgAnnoBase.imerode
      ~imgAnnoBase.imgBase_BB_setter
      ~imgAnnoBase.imgBase_im_cube_setter
      ~imgAnnoBase.imgBase_im_setter
      ~imgAnnoBase.imgBase_sampleid_setter
      ~imgAnnoBase.immask
      ~imgAnnoBase.imopen
      ~imgAnnoBase.imsize_filter
      ~imgAnnoBase.imthreshold_image
      ~imgAnnoBase.imthreshold_max
      ~imgAnnoBase.imthreshold_median
      ~imgAnnoBase.init_table
      ~imgAnnoBase.list_functions
      ~imgAnnoBase.list_procedures
      ~imgAnnoBase.list_tables
      ~imgAnnoBase.mask_to_geom
      ~imgAnnoBase.overlap_stats
      ~imgAnnoBase.pixel_to_tile
      ~imgAnnoBase.queriesBase_database_setter
      ~imgAnnoBase.query
      ~imgAnnoBase.query_img_cube_region
      ~imgAnnoBase.reset_BB
      ~imgAnnoBase.reset_BB_px_offset
      ~imgAnnoBase.sam_mask_to_geom
      ~imgAnnoBase.sampleBase_database_setter
      ~imgAnnoBase.sampleBase_sampleid_setter
      ~imgAnnoBase.scale_geom
      ~imgAnnoBase.sciBase_database_setter
      ~imgAnnoBase.set_color_img_anno
      ~imgAnnoBase.set_color_img_full
      ~imgAnnoBase.set_color_img_good_tissue_anno
      ~imgAnnoBase.set_color_img_region
      ~imgAnnoBase.set_color_img_regression_anno
      ~imgAnnoBase.set_color_img_rt_anno
      ~imgAnnoBase.set_color_img_tissue_outline_anno
      ~imgAnnoBase.set_color_img_tumor_anno
      ~imgAnnoBase.set_cube_img_full
      ~imgAnnoBase.set_cube_img_region
      ~imgAnnoBase.set_table
      ~imgAnnoBase.sql_between_filter
      ~imgAnnoBase.sql_bit_filter
      ~imgAnnoBase.sql_cell_type_filters
      ~imgAnnoBase.sql_expr_filter
      ~imgAnnoBase.sql_filter
      ~imgAnnoBase.sql_location_filter
      ~imgAnnoBase.sql_ptype_filter
      ~imgAnnoBase.sql_table_prefix
      ~imgAnnoBase.structuring_element
      ~imgAnnoBase.subset_table
      ~imgAnnoBase.threshold_mask
      ~imgAnnoBase.tile_to_pixel
      ~imgAnnoBase.wsiMirror_database_setter
   
   

   
   
   .. rubric:: Attributes

   .. autosummary::
   
      ~imgAnnoBase.BB
      ~imgAnnoBase.DB_MIXING_MATRIX
      ~imgAnnoBase.DEFAULT_MIXING_MATRIX
      ~imgAnnoBase.affine
      ~imgAnnoBase.align
      ~imgAnnoBase.all_annos
      ~imgAnnoBase.annotations
      ~imgAnnoBase.batch
      ~imgAnnoBase.calibrations
      ~imgAnnoBase.cellall
      ~imgAnnoBase.cellgeom
      ~imgAnnoBase.cellpos
      ~imgAnnoBase.cellposzindex
      ~imgAnnoBase.celltag
      ~imgAnnoBase.cellzindex
      ~imgAnnoBase.clinical
      ~imgAnnoBase.cohort
      ~imgAnnoBase.constants
      ~imgAnnoBase.cores
      ~imgAnnoBase.ctrlcores
      ~imgAnnoBase.ctrlfluxes
      ~imgAnnoBase.ctrlsamples
      ~imgAnnoBase.database
      ~imgAnnoBase.densitytablecd8
      ~imgAnnoBase.duplicates
      ~imgAnnoBase.exposures
      ~imgAnnoBase.exprmarkers
      ~imgAnnoBase.exprphenotype
      ~imgAnnoBase.extendedclinical
      ~imgAnnoBase.fieldgeometry
      ~imgAnnoBase.fieldoverlaps
      ~imgAnnoBase.good_tissue_anno
      ~imgAnnoBase.hotspotcd8
      ~imgAnnoBase.hpf
      ~imgAnnoBase.hpfall
      ~imgAnnoBase.im
      ~imgAnnoBase.im_cube
      ~imgAnnoBase.level
      ~imgAnnoBase.live_status
      ~imgAnnoBase.markers
      ~imgAnnoBase.mergconfig
      ~imgAnnoBase.mixing_matrix
      ~imgAnnoBase.neighbors
      ~imgAnnoBase.neighborsdr
      ~imgAnnoBase.neighborsrr
      ~imgAnnoBase.phenotype
      ~imgAnnoBase.phenotype_i
      ~imgAnnoBase.ptype_i
      ~imgAnnoBase.randomcell
      ~imgAnnoBase.regression_anno
      ~imgAnnoBase.responders
      ~imgAnnoBase.response
      ~imgAnnoBase.rt_anno
      ~imgAnnoBase.rtanno_b
      ~imgAnnoBase.sample_clinical
      ~imgAnnoBase.sampleid
      ~imgAnnoBase.samples
      ~imgAnnoBase.scale
      ~imgAnnoBase.scaled_all_annos
      ~imgAnnoBase.scaled_good_tissue_anno
      ~imgAnnoBase.scaled_regression_anno
      ~imgAnnoBase.scaled_rt_anno
      ~imgAnnoBase.scaled_tissue_outline_anno
      ~imgAnnoBase.scaled_tumor_anno
      ~imgAnnoBase.slideid
      ~imgAnnoBase.tile_size
      ~imgAnnoBase.tissue_outline_anno
      ~imgAnnoBase.tumor_anno
   
   