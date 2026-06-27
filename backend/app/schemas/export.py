"""
NotaBene — Export schemas (OLA 2)
Created separately to avoid conflicts with OLA1 changes to experiment.py
"""
from __future__ import annotations

from pydantic import BaseModel


class ExportOptionsSchema(BaseModel):
    include_general: bool = True
    include_protocol: bool = True
    include_results: bool = True
    include_figures: bool = True
    include_reagents: bool = True
    include_animals: bool = True
    include_notes: bool = True
    include_history: bool = False
    include_comments: bool = False
    high_quality: bool = True
    include_toc: bool = False
