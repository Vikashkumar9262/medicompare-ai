from pydantic import BaseModel, Field, HttpUrl
class CompareRequest(BaseModel):
    units: int = Field(default=10,ge=1,le=10000)
