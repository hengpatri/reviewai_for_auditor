from review_app.core.metrics import Outcomes, fmt, metrics


def test_f2_weights_recall_twice_as_much_as_precision():
    m = metrics(Outcomes(tp=36, fp=3, fn=14, duplicates=0, unlabelled=0))
    assert round(m.recall, 2) == 0.72 and round(m.precision, 2) == 0.92
    assert m.f2 == 5 * m.precision * m.recall / (4 * m.precision + m.recall)


def test_nothing_to_measure_is_none():
    m = metrics(Outcomes(0, 0, 0, 0, 0))
    assert (m.recall, m.precision, m.f2, m.f1) == (None, None, None, None)
    assert fmt(None) == "n/a" and fmt(0.984) == "0.98"


def test_recall_and_precision_zero_give_f2_zero():
    assert metrics(Outcomes(0, 2, 3, 0, 0)).f2 == 0.0
