from setuptools import find_packages, setup
import pathlib

here = pathlib.Path(__file__).parent

requirements = [
    "SciServer",
    "numpy",
    "Pillow",
    "requests",
    "geopandas",
    "shapely",
    "pandas",
    "opencv-python",
    "matplotlib",
    "imantics",
    "numba"
]

#
setup(
    # Metadata
    name='astropathdb',
    version='0.00.0001',
    author="AstroPath",
    author_email="bgreen42@jh.edu",
    license="MIT",
    url="https://github.com/AstroPathJHU/astropathpy",
    description="data basing",
    # Package info
    scripts = ['astropathdb/scripts/sciserverinstall.py'],
    packages=find_packages(),
    install_requires=requirements,
    extras_require={
        "scipy": ["scipy"],
    },
    python_requires=">=3.8",
    package_data ={"astropathdb":['creds/*.txt']},
    include_package_data=True
)
#