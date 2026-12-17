# pylint: skip-file
# Configuration file for the Sphinx documentation builder.

# -- Path setup --------------------------------------------------------------

import pathlib
import sys
from datetime import datetime
from importlib.metadata import metadata
from zoneinfo import ZoneInfo

pkg_name = "astropathdb"
github_url = "https://github.com/AstroPathJHU/astropathpy-db"
sys.path.insert(
    0, str(pathlib.Path(f"../src/{pkg_name}").resolve())
)  # Source code dir relative to this file
sys.path.insert(0, str(pathlib.Path().resolve()))  # For extensions
#
# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
#
info = metadata(pkg_name)
project = info["name"]
author = info["author"]
tz = ZoneInfo("America/New_York")
copyright = f"{datetime.now(tz=tz):%Y}, {author}"
release = info["version"]
version = release.split("+")[0]
#
# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration
#
nitpicky = True
classes_to_ignore = [
    # the segment_anything package publishes no intersphinx inventory
    "segment_anything.SamPredictor",
    "segment_anything.predictor.Sam",
]
nitpick_ignore = [("py:class", name) for name in classes_to_ignore]

extensions = [
    "sphinx.ext.napoleon",
    "myst_nb",
    "autoapi.extension",
    "sphinx.ext.intersphinx",
    "sphinx.ext.autodoc",
    "sphinx_design",
    "sphinx_iconify",
    "sphinx.ext.autosectionlabel",
    "sphinx.ext.extlinks",
    "sphinx.ext.todo",
    "_extens.force_interpd",
    "_extens.database_schema",
]
source_suffix = {".rst": "restructuredtext", ".ipynb": "myst-nb", ".myst": "myst-nb"}
templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
#
intersphinx_mapping = dict(
    anndata=("https://anndata.scverse.org/en/stable", None),
    dask=("https://docs.dask.org/en/stable", None),
    datashader=("https://datashader.org", None),
    geopandas=("https://geopandas.org/en/stable", None),
    holoviews=("https://holoviews.org", None),
    keyring=("https://keyring.readthedocs.io/en/stable", None),
    matplotlib=("https://matplotlib.org/stable", None),
    numpy=("https://numpy.org/doc/stable/", None),
    pandas=("http://pandas.pydata.org/pandas-docs/dev", None),
    panel=("https://panel.holoviz.org/en/docs/latest", None),
    param=("https://param.holoviz.org/en/docs/latest", None),
    python=("https://docs.python.org/3", None),
    scipy=("https://docs.scipy.org/doc/scipy", None),
    sidus=("https://astropathjhu.github.io/sidus/", None),
    sqlalchemy=("https://docs.sqlalchemy.org/en/20", None),
    spatialdata=("https://spatialdata.scverse.org/en/stable", None),
    spatialdata_io=("https://spatialdata.scverse.org/projects/io/en/stable", None),
    torch=("https://docs.pytorch.org/docs/stable", None),
    urllib3=("https://urllib3.readthedocs.io/en/stable", None),
    xarray=("https://docs.xarray.dev/en/stable", None),
)
#
# -- Options for HTML output ---------------------------------------------------
#
html_theme = "shibuya"
html_title = project
#
# Besides _static, the star image the hero and title band tile, which _extens/star_field.py draws.
html_static_path = ["_static", "_figs/stars-dark.svg"]
#
# The theme's stylesheets, loaded in this order: the tokens, then each surface they style.
html_css_files = [
    "css/tokens.css",
    "css/fonts.css",
    "css/site-chrome.css",
    "css/hero.css",
    "css/title-band.css",
    "css/content.css",
]
#
# Shibuya builds the copy-page button's URL and the canonical links from this.
html_baseurl = "https://docs.astropath.org/"
#
html_logo = f"./_figs/{pkg_name}_logo_header.svg"
html_favicon = f"./_figs/{pkg_name}_favicon.svg"
#
html_last_updated_fmt = ""
#
# Shibuya builds its "Edit this page" and repository links out of these keys.
html_context = {
    "source_type": "github",
    "source_user": "AstroPathJHU",
    "source_repo": "astropathpy-db",
    "source_version": "main",
    "source_docs_path": "/docs/",
}
#
# The theme's default right sidebar also carries two advertisement slots.
html_sidebars = {
    "**": [
        "sidebars/copy-page.html",
        "sidebars/localtoc.html",
        "sidebars/repo-stats.html",
        "sidebars/edit-this-page.html",
    ]
}
#
html_theme_options = {
    "accent_color": "plum",
    "color_mode": "auto",
    "github_url": github_url,
    "globaltoc_expand_depth": 0,
    "toctree_maxdepth": 3,
    "nav_links": [
        {"title": "Getting Started", "url": "getting_started/index"},
        {"title": "User Guide", "url": "user_guide/index"},
        {"title": "Tutorials", "url": "tutorials/index"},
        {"title": "Examples", "url": "examples/index"},
        {"title": "Data Reference", "url": "data_reference/index"},
        {"title": "API", "url": "_generated/index"},
        {
            "title": "More",
            "children": [
                {"title": "Contributing", "url": "contributing"},
                {"title": "Helpful Resources", "url": "helpful_resources"},
            ],
        },
        {
            "title": "AstroPath",
            "url": "https://www.astropath.org/",
            "external": True,
            "summary": "The official website for the AstroPath project.",
            "nav_links_align": "right",
        },
        {
            "title": "CellView",
            "url": "https://web.idies.jhu.edu/cellview/#/",
            "external": True,
            "summary": "The interactive viewer for AstroPath datasets.",
            "nav_links_align": "right",
        },
    ],
}
#
autosummary_generate = False  # sphinx.ext.autosummary
#
# -- Options for myst-nb -----------------------------------------------------
#
myst_enable_extensions = ["colon_fence", "deflist"]
nb_execution_mode = "off"
nb_scroll_outputs = True
# linkcheck ranks only text types; let it render the outputs stored as html or javascript alone
nb_mime_priority_overrides = [
    ("linkcheck", "text/html", 40),
    ("linkcheck", "application/javascript", 50),
]
suppress_warnings = ["mystnb.unknown_mime_type", "mystnb.exec"]
#
# -- Options for sphinx-iconify ----------------------------------------------
#
# Shibuya bundles the <iconify-icon> component the :iconify: role writes, so add no script.
iconify_script_url = ""
#
# -- Options for autosectionlabel --------------------------------------------
#
autosectionlabel_prefix_document = True
autosectionlabel_maxdepth = 1
#
# -- Options for the start ---------------------------------------------------
#
napoleon_use_admonition_for_examples = True
napoleon_preprocess_types = True
#
autodoc_typehints = "description"
autodoc_typehints_description_target = "all"
#
python_use_unqualified_type_names = True
add_module_names = False
#
# -- Options for autoapi -----------------------------------------------------
#
autoapi_root = "_generated"
autoapi_dirs = [pathlib.Path(f"../src/{pkg_name}")]
autoapi_own_page_level = "function"
autoapi_keep_files = False
autoapi_options = [
    "members",
    "inherited-members",
    "show-inheritance",
    "private-members",
    "undoc-members",
]
autoapi_generate_api_docs = True
autoapi_add_toctree_entry = True
autoapi_template_dir = pathlib.Path("./_templates").resolve()
