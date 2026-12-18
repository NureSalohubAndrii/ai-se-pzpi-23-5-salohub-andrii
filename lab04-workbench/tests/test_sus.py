import pytest

from eval.sus import sus_score


def test_sus_score_known_values():
    assert sus_score([4, 2, 4, 2, 4, 2, 4, 2, 4, 2]) == 75.0
    assert sus_score([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]) == 100.0
    assert sus_score([1, 5, 1, 5, 1, 5, 1, 5, 1, 5]) == 0.0


def test_sus_score_validates_length_and_range():
    with pytest.raises(ValueError):
        sus_score([4, 2, 4])
    with pytest.raises(ValueError):
        sus_score([6, 2, 4, 2, 4, 2, 4, 2, 4, 2])
