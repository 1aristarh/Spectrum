from spectrum.specfmt import tidy


def test_market_dependent_header_and_bullets_are_dropped():
    raw = "Market-dependent versions:; · Li-Ion 4056 mAh - Nano SIM model; · Li-Ion 4288 mAh - eSIM only model"
    assert tidy(raw) == "Li-Ion 4056 mAh - Nano SIM model; Li-Ion 4288 mAh - eSIM only model"


def test_plain_values_are_unchanged():
    assert tidy("Li-Po 5000 mAh") == "Li-Po 5000 mAh"
    assert tidy("30W wired, PD, 50% in 30 min; Wireless") == "30W wired, PD, 50% in 30 min; Wireless"


def test_empty_values():
    assert tidy(None) is None
    assert tidy("Market-dependent versions:;") is None
