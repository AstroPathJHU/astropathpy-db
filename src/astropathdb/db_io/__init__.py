"""
Tools and methods for building an :class:`.AstroDB` instance.

The class builds an ORM mapping and mirrors some of the objects
from the database as properties.
"""

from .build_astrodb import AstroDB
from .load_astro_sample import load_astrosample

__all__ = (
    "AstroDB",
    "load_astrosample",
)
