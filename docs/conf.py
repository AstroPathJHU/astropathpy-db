# pylint: skip-file
# Configuration file for the Sphinx documentation builder.

# -- Path setup --------------------------------------------------------------

import pathlib
import os
import sys
from datetime import datetime
from importlib.metadata import metadata

from spatialdata import SpatialData

sys.path.insert(
    0, os.path.abspath("../src/astropathdb")
)  # Source code dir relative to this file

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
# from: https://github.com/scverse/spatialdata-plot/blob/main/docs/conf.py

info = metadata("astropathdb")
project_name = info["Name"]
author = info["Author"]
copyright = f"{datetime.now():%Y}, {author}"
version = info["Version"]
release = info["Version"]

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

nitpicky = True
nitpick_ignore = [
    ("py:class", "anndata._core.aligned_mapping.AxisArrays"),
    ("py:class", "anndata._core.aligned_mapping.AxisArraysView"),
    ("py:class", "Annotated[int, ResolutionRange()]"),
]

extensions = [
    "sphinx.ext.napoleon",
    "nbsphinx",
    "sphinx.ext.intersphinx",
    "sphinx.ext.autodoc",
    "sphinx_autodoc_typehints",
    "autoapi.extension",
    "sphinx_design",
    "sphinx.ext.autosectionlabel",
    "sphinx.ext.extlinks",
    "sphinx.ext.todo",
    # "sphinxcontrib.plantuml",
]
autosummary_generate = False  # sphinx.ext.autosummary

templates_path = ["_templates"]
exclude_patterns = [
    "_build",
    "Thumbs.db",
    ".DS_Store",
]
#
intersphinx_mapping = dict(
    python=("https://docs.python.org/3", None),
    pandas=("http://pandas.pydata.org/pandas-docs/dev", None),
    geopandas=("https://geopandas.org/en/stable", None),
    sqlalchemy=("https://docs.sqlalchemy.org/en/20", None),
    # numpy=("https://numpy.org/devdocs/", None),
    anndata=("https://anndata.readthedocs.io/en/stable/", None),
    spatialdata=("https://spatialdata.scverse.org/en/stable/", None),
    spatialdata_io=(
        "https://spatialdata.scverse.org/projects/io/en/stable/",
        None,
    ),
)
#
# -- Options for HTML output ---------------------------

html_theme = "pydata_sphinx_theme"
html_title = project_name
html_static_path = ["_static"]
html_logo = "./_figs/astropathdb_logo.svg"
html_favicon = "./_figs/astropathdb_favicon.ico"

html_theme_options = {
    "header_links_before_dropdown": 4,
    "navigation_with_keys": False,
}

html_css_files = [
    "custom.css",
]

# html_theme_options = {
#    "source_repository": "https://github.com/AstroPathJHU/astropathpy-db",
#    "source_branch": "master",
#    "source_directory": "docs/",
# }

# html_baseurl = ''

# autodoc
python_use_unqualified_type_names = True
autodoc_typehints = "description"
autodoc_typehints_description_target = "documented_params"
autodoc_class_signature = "separated"
# autodoc_preserve_defaults = False
#
# sphinx_autodoc_typehints
# always_document_param_types = True
always_use_bars_union = True
# typehints_document_rtype = False
# typehints_defaults = "comma"
simplify_optional_unions = True
# typehints_use_signature = False
#
# autoapi
autoapi_root = str("_generated")
autoapi_dirs = [pathlib.Path("../src/astropathdb")]
autoapi_own_page_level = "attribute"
autoapi_keep_files = False
autoapi_options = [
    "members",
    "inherited-members",
    "show-inheritance",
    "show-module-summary",
    "private-members",
]
autoapi_generate_api_docs = True
autoapi_add_toctree_entry = True
autoapi_template_dir = pathlib.Path(os.path.abspath("./_templates"))
#
# plantuml
# expects plantuml.jar in _extens folder
# won't be loaded to github.
#
# plantuml_jar = f"{os.path.abspath('.')}/_extens/plantuml.jar"
# plantuml = f"java -jar {plantuml_jar}"
# plantuml_output_format = "svg"

# don't document SpatialData elements
spatialdata_elements = [
    f".{spatialdata_element}"
    for spatialdata_element in dir(SpatialData)
    if spatialdata_element.startswith("_") is False
    and spatialdata_element != "query"
]

inherited_elements_to_skip = tuple(["with_traceback"] + spatialdata_elements)


def elements_to_skip(app, what, name, obj, skip, options):
    if what == "package" and "_docs" in name:
        return True
    if what in ("attribute", "method", "data", "property") and obj.inherited:
        if "._" in name or name.endswith(inherited_elements_to_skip):
            return True
    return skip


def setup(sphinx):
    sphinx.connect("autoapi-skip-member", elements_to_skip)
