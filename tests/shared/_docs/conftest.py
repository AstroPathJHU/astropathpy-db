"""Synthetic definitions of the database schema pages."""

import pytest
import yaml


@pytest.fixture
def schema_path(tmp_path, request):
    """A schema folder of a docs folder whose definitions describe two databases.

    Accepts ``param`` from ``request`` as a dict: a yml name replaces that definition file,
    and ``folder`` replaces the schema folder under ``tmp_path``.
    """
    params = dict(getattr(request, "param", {}))
    path = tmp_path / params.pop("folder", "docs/data_reference/database_schema")
    descriptions = [("samples", "Samples."), ("clinical", "Clinical."), ("gridarea", "Grid.")]
    descriptions += [("cell", "Cells."), ("celltag", "Cell tags."), ("annotations", "Notes.")]
    table_definitions = {table: {"short_description": text} for table, text in descriptions}
    table_definitions["samples"]["long_description"] = "One per slide."
    definitions = {
        "data_types": {
            "int": {"length": 4},
            "float": {"length": 8},
            "varchar": {"length": 1024},
        },
        "table_definitions": table_definitions,
        "terms": {
            "astroid": {"category": "identity", "description": "The AstroID."},
            "sampleid": {"description": "The sample."},
            "slideid": {"category": "identity", "description": "The slide."},
            "area": {
                "category": "identity",
                "description": {"gridarea": "Region area.", "celltag": "Cell area."},
            },
            "tdist": {"category": "identity", "description": "Tumor distance."},
            "mean480": {"category": "intensity", "description": "Mean 480."},
            "c480": {"category": "intensity", "description": "Calibrated 480."},
            "meanall": {"category": "intensity", "description": "Mean of all."},
        },
        "measurement_categories": {
            "identity": {"title": "Identity", "description": "Who and where."},
            "intensity": {
                "title": "Intensity",
                "description": "Channel intensities.",
                "pattern": {
                    "statistic": {"mean": "Mean.", "c": "Calibrated."},
                    "channel": {"480": "Opal 480."},
                },
            },
        },
        "database_columns": {
            "db001_DR2": {
                "samples": {
                    "sampleid": "int",
                    "astroid": "varchar",
                    "slideid": "varchar",
                    "treatment": "varchar",
                },
                "clinical": {"astroid": "varchar", "sampleid": "int", "slideid": "varchar"},
                "gridarea": {"area": "float"},
                "cell": {"mean480": "float", "meanall": "float", "area": "float"},
            },
            "db002_DR3": {
                "samples": {"sampleid": "int", "astroid": "varchar"},
                "celltag": {"c480": "float", "area": "float"},
                "scratch": {"astroid": "varchar"},
            },
        },
    } | params
    templates = {
        "schema_template": "TEMPLATE (template) short",
        "schema_template_long": "TEMPLATE (template) long",
        "schema_template_table": "tab DATABASE: csv/database/template_schema.csv",
        "schema_template_global": "Schema",
        "schema_template_global_table": "tab DATABASE: DATABASE_schema.csv",
        "measurement_definitions_template": "Measurements\n",
    }
    (path / "defs" / "yml").mkdir(parents=True)
    (path / "defs" / "rst").mkdir()
    for name, definition in definitions.items():
        text = yaml.safe_dump(definition, sort_keys=False)
        (path / "defs" / "yml" / f"{name}.yml").write_text(text, encoding="utf-8")
    for name, text in templates.items():
        (path / "defs" / "rst" / f"{name}.txt").write_text(text, encoding="utf-8")
    return path
