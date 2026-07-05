import pandas as pd

from app.services.profiling import profile_dataframe


def test_profile_dataframe_includes_counts_and_preview() -> None:
    frame = pd.DataFrame(
        {
            "product": ["Laptop", "Mouse", "Laptop", None],
            "revenue": [1200.0, 39.0, 1299.0, None],
        }
    )

    profile = profile_dataframe(
        dataset_id="dataset-1",
        table_name="dataset_1",
        filename="orders.csv",
        frame=frame,
    )

    assert profile.row_count == 4
    assert len(profile.columns) == 2
    assert profile.columns[0].missing_count == 1
    assert profile.columns[0].unique_count == 2
    assert profile.preview_rows[3]["product"] is None
    assert profile.preview_rows[3]["revenue"] is None
