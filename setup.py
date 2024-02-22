"""
this is the setup settings for astropathdb-py
"""

import pathlib
from setuptools import find_packages, setup


here = pathlib.Path(__file__).parent

requirements = [
    "scikit-image",
    "dask",
    "SciServer @ git+https://github.com/sciserver/SciScript-Python.git/#egg=pkg&subdirectory=py3",  # noqa: E501
    "numpy",
    "Pillow",
    "requests",
    "geopandas",
    "shapely",
    "pandas",
    "opencv-python",
    "matplotlib",
    "seaborn",
    "imantics",
    "numba",
    "sqlalchemy",
    "dataclasses",
    "torch",
    "torchvision",
    "segment.anything",
    "geoalchemy2 @ git+https://github.com/beng1290/geoalchemy2.git ",
]

#
setup(
    # Metadata
    name="astropathdb",
    version="0.00.0002",
    author="AstroPath",
    author_email="bgreen42@jh.edu",
    license="MIT",
    url="https://github.com/AstroPathJHU/astropathpy",
    description="data basing",
    # Package info
    packages=find_packages(),
    install_requires=requirements,
    python_requires=">=3.8",
    package_data={"astropathdb": ["creds/*.txt"]},
    include_package_data=True,
    extras_require={
        "scipy": ["scipy"],
        "test": [
            "black",
            "flake8",
            "pylint",
        ],
        "docs": [
            "sphinx",
            "sphinx_rtd_theme",
            "nbsphinx",
            "pandoc",
            "IPython",
            "ipykernel",
        ],
    },
)
#
