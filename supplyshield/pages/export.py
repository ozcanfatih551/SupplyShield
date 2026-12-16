"""CSV export shared by the Streamlit pages."""

import pandas as pd


def to_labelled_csv(data: pd.DataFrame, **context: object) -> bytes:
    """Return Excel-friendly CSV bytes with the run settings repeated on each row.

    Every export carries a notice so that synthetic results stay identifiable.
    """
    labelled = data.assign(**context, data_notice="SYNTHETIC SUPPLIER DATA - PROTOTYPE OUTPUT")
    return labelled.to_csv(index=False).encode("utf-8-sig")
