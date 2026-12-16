from io import BytesIO

import pandas as pd

from supplyshield.pages.export import to_labelled_csv


def test_export_keeps_data_and_labels_every_row():
    exported = to_labelled_csv(pd.DataFrame({"unit": ["°C", "mm"], "value": [1.5, 2.0]}), climate_input="demo")
    result = pd.read_csv(BytesIO(exported), encoding="utf-8-sig")
    assert result["unit"].tolist() == ["°C", "mm"]
    assert result["climate_input"].eq("demo").all()
    assert result["data_notice"].str.contains("SYNTHETIC").all()
