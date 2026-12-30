from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from app.ml.forecasting import eda


@pytest.fixture
def monthly_data():
    return pd.DataFrame(
        {
            "meter_id": [1, 1, 1, 1, 2, 2, 2, 2],
            "month_start": pd.to_datetime(
                [
                    "2025-01-01",
                    "2025-02-01",
                    "2025-03-01",
                    "2025-04-01",
                    "2025-01-01",
                    "2025-02-01",
                    "2025-03-01",
                    "2025-04-01",
                ]
            ),
            "monthly_consumption_kwh": [
                100.0,
                110.0,
                120.0,
                130.0,
                150.0,
                160.0,
                170.0,
                180.0,
            ],
        }
    )


def mock_database(rows):
    db = MagicMock()
    db.execute.return_value.all.return_value = rows
    return db


def test_load_monthly_data_success():
    rows = [
        (1, pd.Timestamp("2025-01-01"), 100.5),
        (2, pd.Timestamp("2025-01-01"), 150.5),
    ]
    db = mock_database(rows)

    with patch.object(eda, "SessionLocal", return_value=db):
        result = eda.load_monthly_data()

    assert len(result) == 2
    assert result["meter_id"].tolist() == [1, 2]
    assert result["monthly_consumption_kwh"].tolist() == [100.5, 150.5]
    assert pd.api.types.is_datetime64_any_dtype(result["month_start"])
    assert result["monthly_consumption_kwh"].dtype == float

    db.close.assert_called_once()


def test_load_monthly_data_empty_records():
    db = mock_database([])

    with patch.object(eda, "SessionLocal", return_value=db):
        with pytest.raises(
            ValueError,
            match="No cleaned monthly records found",
        ):
            eda.load_monthly_data()

    db.close.assert_called_once()


def test_load_monthly_data_missing_consumption():
    rows = [
        (1, pd.Timestamp("2025-01-01"), None),
    ]
    db = mock_database(rows)

    with patch.object(eda, "SessionLocal", return_value=db):
        with pytest.raises(
            ValueError,
            match="Monthly consumption contains missing values",
        ):
            eda.load_monthly_data()

    db.close.assert_called_once()


def test_load_monthly_data_negative_consumption():
    rows = [
        (1, pd.Timestamp("2025-01-01"), -10.0),
    ]
    db = mock_database(rows)

    with patch.object(eda, "SessionLocal", return_value=db):
        with pytest.raises(
            ValueError,
            match="Negative monthly consumption values found",
        ):
            eda.load_monthly_data()

    db.close.assert_called_once()


def test_load_monthly_data_invalid_numeric_value():
    rows = [
        (1, pd.Timestamp("2025-01-01"), "invalid"),
    ]
    db = mock_database(rows)

    with patch.object(eda, "SessionLocal", return_value=db):
        with pytest.raises(ValueError):
            eda.load_monthly_data()

    db.close.assert_called_once()


def test_load_monthly_data_closes_database_on_error():
    db = MagicMock()
    db.execute.side_effect = RuntimeError("Database error")

    with patch.object(eda, "SessionLocal", return_value=db):
        with pytest.raises(RuntimeError, match="Database error"):
            eda.load_monthly_data()

    db.close.assert_called_once()


def test_generate_summary_statistics(monthly_data, capsys):
    eda.generate_summary_statistics(monthly_data)

    output = capsys.readouterr().out

    assert "Overall Monthly Consumption Statistics" in output
    assert "Meter-wise Monthly Consumption Statistics" in output
    assert "average" in output
    assert "minimum" in output
    assert "maximum" in output
    assert "standard_deviation" in output


def test_plot_monthly_consumption(monthly_data, tmp_path):
    with (
        patch.object(eda, "REPORTS_DIR", tmp_path),
        patch.object(eda.plt, "figure") as figure,
        patch.object(eda.plt, "plot") as plot,
        patch.object(eda.plt, "savefig") as savefig,
        patch.object(eda.plt, "close") as close,
        patch.object(eda.plt, "title"),
        patch.object(eda.plt, "xlabel"),
        patch.object(eda.plt, "ylabel"),
        patch.object(eda.plt, "legend"),
        patch.object(eda.plt, "xticks"),
        patch.object(eda.plt, "grid"),
        patch.object(eda.plt, "tight_layout"),
    ):
        eda.plot_monthly_consumption(monthly_data)

    figure.assert_called_once()
    assert plot.call_count == 2
    savefig.assert_called_once()
    assert savefig.call_args.args[0] == (tmp_path / "monthly_consumption_trend.png")
    close.assert_called_once()


def test_plot_consumption_distribution(monthly_data, tmp_path):
    with (
        patch.object(eda, "REPORTS_DIR", tmp_path),
        patch.object(eda.plt, "figure") as figure,
        patch.object(eda.plt, "hist") as hist,
        patch.object(eda.plt, "savefig") as savefig,
        patch.object(eda.plt, "close") as close,
        patch.object(eda.plt, "title"),
        patch.object(eda.plt, "xlabel"),
        patch.object(eda.plt, "ylabel"),
        patch.object(eda.plt, "grid"),
        patch.object(eda.plt, "tight_layout"),
    ):
        eda.plot_consumption_distribution(monthly_data)

    figure.assert_called_once()
    hist.assert_called_once()
    savefig.assert_called_once()
    assert savefig.call_args.args[0] == (tmp_path / "consumption_distribution.png")
    close.assert_called_once()


def test_plot_meter_consumption_boxplot(monthly_data, tmp_path):
    with (
        patch.object(eda, "REPORTS_DIR", tmp_path),
        patch.object(eda.plt, "figure") as figure,
        patch.object(pd.DataFrame, "boxplot") as boxplot,
        patch.object(eda.plt, "savefig") as savefig,
        patch.object(eda.plt, "close") as close,
        patch.object(eda.plt, "title"),
        patch.object(eda.plt, "suptitle"),
        patch.object(eda.plt, "xlabel"),
        patch.object(eda.plt, "ylabel"),
        patch.object(eda.plt, "grid"),
        patch.object(eda.plt, "tight_layout"),
    ):
        eda.plot_meter_consumption_boxplot(monthly_data)

    figure.assert_called_once()
    boxplot.assert_called_once()
    assert boxplot.call_args.kwargs["column"] == ("monthly_consumption_kwh")
    assert boxplot.call_args.kwargs["by"] == "meter_id"
    savefig.assert_called_once()
    assert savefig.call_args.args[0] == (tmp_path / "meter_consumption_boxplot.png")
    close.assert_called_once()


def test_analyze_feature_correlation(monthly_data, tmp_path, capsys):
    featured_data = pd.DataFrame(
        {
            "monthly_consumption_kwh": [100, 110, 120, 130],
            "lag_1": [90, 100, 110, 120],
            "lag_2": [80, 90, 100, 110],
            "lag_3": [70, 80, 90, 100],
            "target_next_month": [110, 120, 130, 140],
        }
    )

    with (
        patch.object(eda, "REPORTS_DIR", tmp_path),
        patch.object(eda, "create_features", return_value=featured_data) as features,
        patch.object(eda.plt, "figure") as figure,
        patch.object(eda.plt, "imshow", return_value=MagicMock()) as imshow,
        patch.object(eda.plt, "colorbar") as colorbar,
        patch.object(eda.plt, "xticks") as xticks,
        patch.object(eda.plt, "yticks") as yticks,
        patch.object(eda.plt, "text") as text,
        patch.object(eda.plt, "title"),
        patch.object(eda.plt, "tight_layout"),
        patch.object(eda.plt, "savefig") as savefig,
        patch.object(eda.plt, "close") as close,
    ):
        eda.analyze_feature_correlation(monthly_data)

    features.assert_called_once_with(monthly_data)
    figure.assert_called_once()
    imshow.assert_called_once()
    colorbar.assert_called_once()
    xticks.assert_called_once()
    yticks.assert_called_once()
    assert text.call_count == 25
    savefig.assert_called_once()
    assert savefig.call_args.args[0] == (tmp_path / "feature_correlation_heatmap.png")
    close.assert_called_once()

    output = capsys.readouterr().out
    assert "Feature Correlation Matrix" in output
