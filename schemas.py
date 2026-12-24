from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Severity = Literal["low", "medium", "high", "critical"]
Status = Literal["open", "closed", "in_progress", "pending", "pending_customer", "cancelled"]

class IncidentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length = 1, max_length = 200)
    description: str = Field(min_length = 1)
    severity: Severity
    status: Status = "open"
    service_id: int = Field(gt = 0)


class IncidentRead(IncidentCreate):
    id: int
    model_config = ConfigDict(from_attributes = True)
    