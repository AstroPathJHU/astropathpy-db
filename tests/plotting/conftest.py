"""Hotspot AUC, density, survival, and count tables, and a sample to plot zooms into."""

import pandas as pd
import pytest
from sidus.testing import (
    AnnotationPolygonConfig,
    CellPolygonConfig,
    ImageConfig,
    create_image,
    create_polygons,
)
from spatialdata import SpatialData


@pytest.fixture
def auc_data():
    """AUC for two cell groups across unsorted fractions of HPFs."""
    index = pd.Index(["Other;PD1+;PD1:2of3", "FoxP3CD8;PD1-"], name="mytype")
    columns = pd.Index([0.57, 0.01, 0.29, 0.5], name="mrank")
    return pd.DataFrame(0.6, index=index, columns=columns)


@pytest.fixture
def density_table():
    """Densities of eight samples; tumor falls with sampleid at 0.2 of fields, else all rise."""
    samples = list(range(1, 9))
    densities = (("Tumor;all", 0.2, samples[::-1]), ("Tumor;all", 1.0, samples))
    densities += (("CD8;all", 0.2, samples), ("CD8;all", 1.0, samples))
    tables = [
        pd.DataFrame({"sampleid": samples, "mytype": mytype, "dens": dens, "mrank": mrank})
        for mytype, mrank, dens in densities
    ]
    return pd.concat(tables, ignore_index=True)


@pytest.fixture
def survival_data():
    """Follow-up months equal to sampleid for eight samples; samples 2 and 5 are censored."""
    died = [1, 0, 1, 1, 0, 1, 1, 1]
    return pd.DataFrame({"sampleid": range(1, 9), "months": range(1, 9), "died": died})


@pytest.fixture
def count_table():
    """Cells and area of two phenotypes in six samples; sample 6 has no response."""
    response = ["Responder"] * 6 + ["Non-Responder"] * 4 + [None] * 2
    counts = {
        "sampleid": [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6],
        "response": response,
        "stage": ["II", "II", "III", "III"] * 3,
        "phenotype": ["CD8", "Tumor"] * 6,
        "cells": [5, 10, 1, 2, 20, 30, 7, 8, 100, 1, 4, 4],
        "area": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0],
    }
    return pd.DataFrame(counts)


@pytest.fixture
def zoom_sample():
    """Sample 546 with a 512 pixel image at three scales, annotations, and phenotyped cells."""
    elements = {
        "sampleid_546_image": create_image(ImageConfig(multiscale=True)),
        "sampleid_546_annotations": create_polygons(AnnotationPolygonConfig(sampleid="546")),
        "sampleid_546_cells_boundaries": create_polygons(CellPolygonConfig(sampleid="546")),
    }
    return SpatialData.init_from_elements(elements)
