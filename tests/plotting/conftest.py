"""Hotspot AUC tables shaped as density estimation returns them."""

import pandas as pd
import pytest


@pytest.fixture
def auc_data():
    """AUC for two cell groups across unsorted fractions of HPFs."""
    index = pd.Index(["Other;PD1+;PD1:2of3", "FoxP3CD8;PD1-"], name="mytype")
    columns = pd.Index([0.57, 0.01, 0.29, 0.5], name="mrank")
    return pd.DataFrame(0.6, index=index, columns=columns)
