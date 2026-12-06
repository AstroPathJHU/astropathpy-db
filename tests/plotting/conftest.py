"""Hotspot AUC, density, and survival tables shaped as their sources return them."""

import pandas as pd
import pytest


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
