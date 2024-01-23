astropathdb.sample.sampletools.sampleObj
========================================

.. currentmodule:: astropathdb.sample.sampletools

.. autoclass:: sampleObj

   
   .. automethod:: __init__

   
   .. rubric:: Methods

   .. autosummary::
   
      ~sampleObj.__init__
      ~sampleObj.add_sql_filter
      ~sampleObj.annoBase_sampleid_setter
      ~sampleObj.anno_ref_reset
      ~sampleObj.cell_2D_mesh
      ~sampleObj.cell_geom
      ~sampleObj.cells_in_sample
      ~sampleObj.check_authentication
      ~sampleObj.clear_class_attr
      ~sampleObj.color_transformation
      ~sampleObj.construct_query
      ~sampleObj.convert_to_geom
      ~sampleObj.create_2D_mesh
      ~sampleObj.create_tile_grid
      ~sampleObj.cube_hex_to_bytes
      ~sampleObj.dbstring
      ~sampleObj.get_BB_px_offset
      ~sampleObj.get_anno
      ~sampleObj.get_annos
      ~sampleObj.get_auto_mask
      ~sampleObj.get_cell_count
      ~sampleObj.get_cube_img
      ~sampleObj.get_ellipse_kernel
      ~sampleObj.get_fractional_max
      ~sampleObj.get_fractional_min
      ~sampleObj.get_fractional_tile_edges
      ~sampleObj.get_hpf_count
      ~sampleObj.get_img_layer
      ~sampleObj.get_large_image_cube_region
      ~sampleObj.get_params
      ~sampleObj.get_phenotype
      ~sampleObj.get_pixel_BB
      ~sampleObj.get_ptype
      ~sampleObj.get_ptype_count
      ~sampleObj.get_ptype_regions
      ~sampleObj.get_region_pixel_location
      ~sampleObj.get_regions_all_ptypes
      ~sampleObj.get_rt_anno
      ~sampleObj.get_sample_string
      ~sampleObj.get_scaled_anno
      ~sampleObj.get_sql_table
      ~sampleObj.get_tile_BB
      ~sampleObj.gquery
      ~sampleObj.im_grouped_noise_reduction
      ~sampleObj.imclose
      ~sampleObj.imdilate
      ~sampleObj.imerode
      ~sampleObj.imgBase_BB_setter
      ~sampleObj.imgBase_im_cube_setter
      ~sampleObj.imgBase_im_setter
      ~sampleObj.imgBase_sampleid_setter
      ~sampleObj.immask
      ~sampleObj.imopen
      ~sampleObj.imsize_filter
      ~sampleObj.imthreshold_image
      ~sampleObj.imthreshold_max
      ~sampleObj.imthreshold_median
      ~sampleObj.init_table
      ~sampleObj.list_functions
      ~sampleObj.list_procedures
      ~sampleObj.list_tables
      ~sampleObj.mask_to_annotation
      ~sampleObj.mask_to_geom
      ~sampleObj.open_connection
      ~sampleObj.overlap_stats
      ~sampleObj.pixel_to_tile
      ~sampleObj.queriesBase_database_setter
      ~sampleObj.query
      ~sampleObj.query_img_cube_region
      ~sampleObj.reset_BB
      ~sampleObj.reset_BB_px_offset
      ~sampleObj.sam_mask_to_geom
      ~sampleObj.sampleBase_database_setter
      ~sampleObj.sampleBase_sampleid_setter
      ~sampleObj.scale_geom
      ~sampleObj.sciBase_database_setter
      ~sampleObj.set_color_img_anno
      ~sampleObj.set_color_img_full
      ~sampleObj.set_color_img_good_tissue_anno
      ~sampleObj.set_color_img_region
      ~sampleObj.set_color_img_regression_anno
      ~sampleObj.set_color_img_rt_anno
      ~sampleObj.set_color_img_tissue_outline_anno
      ~sampleObj.set_color_img_tumor_anno
      ~sampleObj.set_cube_img_full
      ~sampleObj.set_cube_img_region
      ~sampleObj.set_table
      ~sampleObj.sql_between_filter
      ~sampleObj.sql_bit_filter
      ~sampleObj.sql_cell_type_filters
      ~sampleObj.sql_expr_filter
      ~sampleObj.sql_filter
      ~sampleObj.sql_location_filter
      ~sampleObj.sql_ptype_filter
      ~sampleObj.sql_table_prefix
      ~sampleObj.structuring_element
      ~sampleObj.subset_table
      ~sampleObj.threshold_mask
      ~sampleObj.tile_to_pixel
      ~sampleObj.write_to_database
      ~sampleObj.wsiMirror_database_setter
   
   

   
   
   .. rubric:: Attributes

   .. autosummary::
   
      ~sampleObj.BB
      ~sampleObj.DB_MIXING_MATRIX
      ~sampleObj.DEFAULT_MIXING_MATRIX
      ~sampleObj.affine
      ~sampleObj.align
      ~sampleObj.all_annos
      ~sampleObj.annotations
      ~sampleObj.batch
      ~sampleObj.calibrations
      ~sampleObj.cellall
      ~sampleObj.cellgeom
      ~sampleObj.cellpos
      ~sampleObj.cellposzindex
      ~sampleObj.celltag
      ~sampleObj.cellzindex
      ~sampleObj.clinical
      ~sampleObj.cohort
      ~sampleObj.constants
      ~sampleObj.cores
      ~sampleObj.ctrlcores
      ~sampleObj.ctrlfluxes
      ~sampleObj.ctrlsamples
      ~sampleObj.database
      ~sampleObj.densitytablecd8
      ~sampleObj.duplicates
      ~sampleObj.exposures
      ~sampleObj.exprmarkers
      ~sampleObj.exprphenotype
      ~sampleObj.extendedclinical
      ~sampleObj.fieldgeometry
      ~sampleObj.fieldoverlaps
      ~sampleObj.good_tissue_anno
      ~sampleObj.hotspotcd8
      ~sampleObj.hpf
      ~sampleObj.hpfall
      ~sampleObj.im
      ~sampleObj.im_cube
      ~sampleObj.level
      ~sampleObj.live_status
      ~sampleObj.markers
      ~sampleObj.mergconfig
      ~sampleObj.mixing_matrix
      ~sampleObj.neighbors
      ~sampleObj.neighborsdr
      ~sampleObj.neighborsrr
      ~sampleObj.phenotype
      ~sampleObj.phenotype_i
      ~sampleObj.ptype_i
      ~sampleObj.randomcell
      ~sampleObj.regression_anno
      ~sampleObj.responders
      ~sampleObj.response
      ~sampleObj.rt_anno
      ~sampleObj.rtanno_b
      ~sampleObj.sample_clinical
      ~sampleObj.sampleid
      ~sampleObj.samples
      ~sampleObj.scale
      ~sampleObj.scaled_all_annos
      ~sampleObj.scaled_good_tissue_anno
      ~sampleObj.scaled_regression_anno
      ~sampleObj.scaled_rt_anno
      ~sampleObj.scaled_tissue_outline_anno
      ~sampleObj.scaled_tumor_anno
      ~sampleObj.slideid
      ~sampleObj.tile_size
      ~sampleObj.tissue_outline_anno
      ~sampleObj.tumor_anno
   
   