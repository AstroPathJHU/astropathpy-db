"""Density and patient tables shaped as the density procedures return them."""

import pandas as pd
import pytest


@pytest.fixture
def hotspot_data():
    """LAG3 densities of four samples at one fraction of HPFs, beside one PD1 row."""
    dens = {
        "CD8;LAG3+": [6, 7, 1, 2],
        "CD8;LAG3+;LAG3:1of3": [2, 4, 3, 1],
        "CD8;LAG3+;LAG3:3of3": [1, 3, 2, 4],
        "CD8;LAG3-": [1, 2, 3, 4],
        "CD8;PD1-": [1, 1, 1, 1],
    }
    rows = [(s, mytype, d) for mytype, values in dens.items() for s, d in enumerate(values, 1)]
    return pd.DataFrame(rows, columns=["sampleid", "mytype", "dens"]).assign(mrank=0.5, run=1)


@pytest.fixture
def patient_data():
    """Six patients ranked in opposite orders by two features and split over two sites."""
    features = {"Tumor;all": [6, 5, 4, 3, 2, 1], "CD8;all": [1, 2, 3, 4, 5, 6]}
    return pd.DataFrame({**features, "site": list("aabbab")})


@pytest.fixture
def groups_df():
    """Samples 1 and 2 form group 1; samples 3 and 4 form group 0."""
    return pd.DataFrame({"sampleid": [1, 2, 3, 4], "groups": [1, 1, 0, 0]})
