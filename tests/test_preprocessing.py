"""Unit tests for feature cleaning and severity mapping.

No GPU, dataset, or trained model required.
"""

import pytest

pd = pytest.importorskip("pandas")

from services.inference import clean_feature_frame, get_severity  # noqa: E402


def test_clean_feature_frame_aligns_columns():
    df = pd.DataFrame({
        " Destination Port": [80, 443],   # leading space, as in CIC CSVs
        "Flow Duration": [100, "bad"],    # non-numeric value
        "Unknown Column": [1, 2],         # not a training feature
    })
    out = clean_feature_frame(
        df, ["Destination Port", "Flow Duration", "Total Fwd Packets"]
    )
    assert list(out.columns) == [
        "Destination Port", "Flow Duration", "Total Fwd Packets"
    ]
    assert out["Destination Port"].tolist() == [80, 443]
    assert out["Flow Duration"].tolist() == [100, 0]  # "bad" -> 0
    assert out["Total Fwd Packets"].tolist() == [0, 0]  # missing -> 0


def test_clean_feature_frame_replaces_inf_and_nan():
    df = pd.DataFrame({"a": [float("inf"), float("nan"), 1.5]})
    out = clean_feature_frame(df, ["a"])
    assert out["a"].tolist() == [0, 0, 1.5]


@pytest.mark.parametrize("label,expected", [
    ("BENIGN", "none"),
    ("DDoS", "high"),
    ("Heartbleed", "high"),
    ("Bot", "medium"),
    ("Web Attack - XSS", "medium"),
    ("PortScan", "low"),
    ("FTP-Patator", "low"),
])
def test_get_severity(label, expected):
    assert get_severity(label) == expected
