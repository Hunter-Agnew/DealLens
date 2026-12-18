from pydantic import BaseModel, ConfigDict, Field, model_validator


class Deal(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )
    name: str = Field(min_length=1, max_length=140)
    sector: str = Field(min_length=1, max_length=140)
    revenue: float = Field(ge=0.01, le=1e6)
    ebitda: float = Field(ge=0.01, le=1e6)
    fcf: float = Field(ge=0.01, le=1e6)
    growth: float = Field(ge=-20, le=50)
    ask: float = Field(ge=0.01, le=1e6)
    note: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def valid_cash(self):
        if not self.fcf <= self.ebitda <= self.revenue:
            raise ValueError("Outside supported cash conversion range")
        return self
