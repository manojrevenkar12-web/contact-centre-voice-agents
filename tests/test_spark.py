import shutil

import pytest

pytestmark = pytest.mark.spark


def test_funnel_per_intent(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    pytest.importorskip("pyspark")
    if shutil.which("java") is None:
        pytest.skip("no Java runtime")
    from voiceagents.analytics import spark_funnel

    monkeypatch.setattr(spark_funnel, "OUT", tmp_path)
    rows = spark_funnel.funnel(spark_funnel.export_records(60))
    by = {(r["design"], r["intent"]): r for r in rows}
    assert sum(r["calls"] for r in rows) == 120
    mort = [r for (d, i), r in by.items() if i == "mortgage"]
    assert all(r["handover"] == 1.0 for r in mort)
    assert (tmp_path / "funnel.parquet").exists()
