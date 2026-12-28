from pydantic import BaseModel, ConfigDict, Field, model_validator


class RecommendationRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )

    province: str = Field(
        default="Phnom Penh",
        min_length=1
    )

    latitude: float = Field(
        default=11.5564,
        ge=-90,
        le=90
    )

    longitude: float = Field(
        default=104.9282,
        ge=-180,
        le=180
    )

    investment_budget: float = Field(
        default=5000,
        gt=0
    )

    emergency_reserve: float = Field(
        default=1000,
        ge=0
    )

    max_rent: float = Field(
        default=300,
        ge=0
    )

    available_space: float = Field(
        default=40,
        gt=0
    )

    working_capital_months: int = Field(
        default=3,
        ge=0,
        le=60
    )

    preferred_categories: list[str] = Field(
        default_factory=list
    )

    radius_m: int = Field(
        default=1000,
        gt=0,
        le=50000
    )

    top_n: int = Field(
        default=5,
        ge=1,
        le=12
    )

    @model_validator(mode="after")
    def validate_budget(self):

        if self.emergency_reserve >= self.investment_budget:
            raise ValueError(
                "Reserve must be less than investment budget"
            )

        return self