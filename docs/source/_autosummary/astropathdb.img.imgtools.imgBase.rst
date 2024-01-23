astropathdb.img.imgtools.imgBase
================================

.. currentmodule:: astropathdb.img.imgtools

.. autoclass:: imgBase

   
   .. automethod:: __init__

   
   .. rubric:: Methods

   .. autosummary::
   
      ~imgBase.__init__
      ~imgBase.add_sql_filter
      ~imgBase.cells_in_sample
      ~imgBase.check_authentication
      ~imgBase.clear_class_attr
      ~imgBase.color_transformation
      ~imgBase.construct_query
      ~imgBase.create_tile_grid
      ~imgBase.cube_hex_to_bytes
      ~imgBase.dbstring
      ~imgBase.get_BB_px_offset
      ~imgBase.get_cell_count
      ~imgBase.get_cube_img
      ~imgBase.get_ellipse_kernel
      ~imgBase.get_fractional_max
      ~imgBase.get_fractional_min
      ~imgBase.get_fractional_tile_edges
      ~imgBase.get_hpf_count
      ~imgBase.get_img_layer
      ~imgBase.get_large_image_cube_region
      ~imgBase.get_params
      ~imgBase.get_phenotype
      ~imgBase.get_pixel_BB
      ~imgBase.get_ptype
      ~imgBase.get_ptype_count
      ~imgBase.get_region_pixel_location
      ~imgBase.get_sample_string
      ~imgBase.get_sql_table
      ~imgBase.get_tile_BB
      ~imgBase.im_grouped_noise_reduction
      ~imgBase.imclose
      ~imgBase.imdilate
      ~imgBase.imerode
      ~imgBase.imgBase_BB_setter
      ~imgBase.imgBase_im_cube_setter
      ~imgBase.imgBase_im_setter
      ~imgBase.imgBase_sampleid_setter
      ~imgBase.immask
      ~imgBase.imopen
      ~imgBase.imsize_filter
      ~imgBase.imthreshold_image
      ~imgBase.imthreshold_max
      ~imgBase.imthreshold_median
      ~imgBase.init_table
      ~imgBase.list_functions
      ~imgBase.list_procedures
      ~imgBase.list_tables
      ~imgBase.pixel_to_tile
      ~imgBase.queriesBase_database_setter
      ~imgBase.query
      ~imgBase.query_img_cube_region
      ~imgBase.reset_BB
      ~imgBase.reset_BB_px_offset
      ~imgBase.sampleBase_database_setter
      ~imgBase.sampleBase_sampleid_setter
      ~imgBase.sciBase_database_setter
      ~imgBase.set_color_img_full
      ~imgBase.set_color_img_region
      ~imgBase.set_cube_img_full
      ~imgBase.set_cube_img_region
      ~imgBase.set_table
      ~imgBase.sql_between_filter
      ~imgBase.sql_bit_filter
      ~imgBase.sql_cell_type_filters
      ~imgBase.sql_expr_filter
      ~imgBase.sql_filter
      ~imgBase.sql_location_filter
      ~imgBase.sql_ptype_filter
      ~imgBase.sql_table_prefix
      ~imgBase.structuring_element
      ~imgBase.subset_table
      ~imgBase.threshold_mask
      ~imgBase.tile_to_pixel
      ~imgBase.wsiMirror_database_setter
   
   

   
   
   .. rubric:: Attributes

   .. autosummary::
   
      ~imgBase.BB
      ~imgBase.DB_MIXING_MATRIX
      ~imgBase.DEFAULT_MIXING_MATRIX
      ~imgBase.affine
      ~imgBase.align
      ~imgBase.annotations
      ~imgBase.batch
      ~imgBase.calibrations
      ~imgBase.cellall
      ~imgBase.cellgeom
      ~imgBase.cellpos
      ~imgBase.cellposzindex
      ~imgBase.celltag
      ~imgBase.cellzindex
      ~imgBase.clinical
      ~imgBase.cohort
      ~imgBase.constants
      ~imgBase.cores
      ~imgBase.ctrlcores
      ~imgBase.ctrlfluxes
      ~imgBase.ctrlsamples
      ~imgBase.database
      ~imgBase.densitytablecd8
      ~imgBase.duplicates
      ~imgBase.exposures
      ~imgBase.exprmarkers
      ~imgBase.exprphenotype
      ~imgBase.extendedclinical
      ~imgBase.fieldgeometry
      ~imgBase.fieldoverlaps
      ~imgBase.hotspotcd8
      ~imgBase.hpf
      ~imgBase.hpfall
      ~imgBase.im
      ~imgBase.im_cube
      ~imgBase.level
      ~imgBase.live_status
      ~imgBase.markers
      ~imgBase.mergconfig
      ~imgBase.mixing_matrix
      ~imgBase.neighbors
      ~imgBase.neighborsdr
      ~imgBase.neighborsrr
      ~imgBase.phenotype
      ~imgBase.phenotype_i
      ~imgBase.ptype_i
      ~imgBase.randomcell
      ~imgBase.responders
      ~imgBase.response
      ~imgBase.rtanno_b
      ~imgBase.sample_clinical
      ~imgBase.sampleid
      ~imgBase.samples
      ~imgBase.scale
      ~imgBase.slideid
      ~imgBase.tile_size
   
   