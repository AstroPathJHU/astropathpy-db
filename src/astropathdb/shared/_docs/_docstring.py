"""
Create docstrings for inherited classes kwargs

Logic is from matplotlib\\:
https://github.com/matplotlib/matplotlib/blob/main/lib/matplotlib/_docstring.py
"""

from sidus.shared._docs._docstring import _KwdocLoader, _KwdocSubstitution


class _SciBaseKwdocLoader(_KwdocLoader):
    _base_class_ids = [
        "astropathdb.db_io.build_astrodb_utils.dbconnect.SciBase",
    ]


interpd = _KwdocSubstitution(default_loader=_SciBaseKwdocLoader())
