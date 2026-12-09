"""Shared metadata contract. Missing demographic annotations stay missing."""

from typing import Literal

import pandera.polars as pa
import polars as pl
from pydantic import BaseModel, ConfigDict, Field, model_validator


class ImageRecord(BaseModel):
    model_config = ConfigDict(extra="allow")
    image_id: str = Field(min_length=1)
    dataset: str = Field(min_length=1)
    image_path: str = Field(min_length=1)
    original_label: str = Field(min_length=1)
    standardized_label: str | None = None
    patient_id: str | None = None
    lesion_id: str | None = None
    image_type: str = "unknown"
    skin_tone: str | None = None
    skin_tone_source: str | None = None
    risk_label: Literal[0, 1] | None = None
    role: Literal["internal", "external"] = "internal"

    @model_validator(mode="after")
    def require_annotation_source(self) -> "ImageRecord":
        if self.skin_tone is not None and not self.skin_tone_source:
            raise ValueError("Annotated skin tone requires skin_tone_source")
        return self


def validate_metadata(frame: pl.DataFrame) -> pl.DataFrame:
    if frame.is_empty():
        raise ValueError("The metadata catalogue is empty")
    # Pydantic validates semantics; Pandera validates the tabular contract.
    rows = [ImageRecord.model_validate(row).model_dump() for row in frame.to_dicts()]
    result = pl.DataFrame(rows, infer_schema_length=None)
    schema = pa.DataFrameSchema(
        {
            name: pa.Column(pl.String, nullable=False)
            for name in ["image_id", "dataset", "image_path", "original_label", "image_type"]
        },
        unique=["image_id"],
        strict=False,
    )
    schema.validate(result)
    if result["image_path"].str.strip_chars().eq("").any():
        raise ValueError("Empty image path")
    return result
