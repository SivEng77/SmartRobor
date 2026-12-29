"""Validate all rows before creating a new local, unverified observation batch."""

from datetime import date
from pathlib import Path
from typing import Annotated, Literal

import pandas as pd
from pydantic import Field, model_validator

from src.financial_engine import Amount, D, Strict

Text = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[^=+@\-]")]


class Observation(Strict):
    business_id: str = Field(pattern="^[A-Za-z0-9_]{4,40}$")
    consent: Literal["YES"]
    category: Text
    subcategory: Text
    province: Text
    district: Text
    commune: Text
    opening_date: date
    observation_start: date
    observation_end: date
    collection_date: date
    closed: Literal["YES", "NO"]
    source: Literal["INTERVIEW", "LEDGER"]
    currency: Literal["USD", "KHR"]
    startup_capital: Amount | None = None
    equipment_cost: Amount | None = None
    initial_inventory: Amount | None = None
    monthly_rent: Amount | None = None
    employee_expenses: Amount | None = None
    utility_expenses: Amount | None = None
    monthly_sales: Amount | None = None
    monthly_operating_expenses: Amount | None = None
    monthly_profit: D | None = Field(None, max_digits=15, decimal_places=2)
    daily_customers: int | None = Field(None, ge=0)
    average_transaction: Amount | None = None
    owner_experience_years: int | None = Field(None, ge=0, le=100)
    digital_payments: Literal["YES", "NO"] | None = None

    @model_validator(mode="after")
    def dates(self):
        if (
            not self.opening_date
            <= self.observation_start
            <= self.observation_end
            <= self.collection_date
            <= date.today()
        ):
            raise ValueError("Invalid timeline")
        return self


def ingest(file: Path, directory: Path) -> Path:
    data = (
        pd.read_excel(file, dtype=object)
        if file.suffix == ".xlsx"
        else pd.read_csv(file, dtype=str)
    )
    if data.empty or set(data) != set(Observation.model_fields):
        raise ValueError("Expected complete header and at least one record")
    rows = [
        Observation(**r).model_dump()
        for r in data.astype(object).where(data.notna(), None).to_dict("records")
    ]
    clean = pd.DataFrame(rows)
    if clean.duplicated(["business_id", "observation_start"]).any():
        raise ValueError("Repeated observation")
    directory.mkdir(exist_ok=True, parents=True)
    output = directory / (file.stem + ".csv")
    clean.to_csv(output, index=False, mode="x")
    return output


if __name__ == "__main__":
    import sys

    print(ingest(Path(sys.argv[1]), Path("datasets/v2/observed_pending_review")))
