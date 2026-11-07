from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, UrlConstraints
from pydantic_core import Url

Title = Annotated[str, Field(min_length=1, max_length=256)]
Description = Annotated[str, Field(min_length=1, max_length=2048)]
LongDescription = Annotated[str, Field(min_length=1, max_length=4096)]
URI = Annotated[Url, UrlConstraints(max_length=2048)]
Score = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]
Attempts = Annotated[int, Field(ge=3, le=10, strict=True)]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class Patch(Schema): ...
