from pathlib import Path

import pandas as pd
import pytest

from scripts.shared.import_survey import Observation, ingest
from src.evaluation import ranking_metrics


def test_template():
    paths = Path("datasets/templates")
    assert (
        list(pd.read_excel(paths / "business_financial_survey.xlsx", engine="openpyxl"))
        == list(pd.read_csv(paths / "business_training_template.csv"))
        == list(Observation.model_fields)
    )


def test_import(tmp_path):
    record = dict(
        business_id="TEST",
        consent="YES",
        category="Test",
        subcategory="Test",
        province="Phnom Penh",
        district="Test",
        commune="Test",
        opening_date="2020-01-01",
        observation_start="2020-02-01",
        observation_end="2020-02-29",
        collection_date="2020-03-01",
        closed="YES",
        currency="KHR",
        source="INTERVIEW",
        monthly_profit=-100,
    )
    file = tmp_path / "test.csv"

    def write(rows):
        pd.DataFrame(rows, columns=list(Observation.model_fields)).to_csv(
            file, index=False
        )

    write([record])
    assert pd.read_csv(ingest(file, tmp_path / "out")).monthly_profit.iloc[0] == -100
    with pytest.raises(FileExistsError):
        ingest(file, tmp_path / "out")
    for row in [
        dict(consent="NO"),
        dict(source="SIMULATED"),
        dict(monthly_rent=-5),
        dict(observation_start="2010-01-01"),
    ]:
        write([record | row])
        with pytest.raises(ValueError):
            ingest(file, tmp_path / "other")
    write([record, record])
    with pytest.raises(ValueError):
        ingest(file, tmp_path / "other")


def test_no_judgments():
    with pytest.raises(ValueError):
        ranking_metrics(["cafe"], {}, 1)
