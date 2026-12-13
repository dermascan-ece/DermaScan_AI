"""Generated numerical properties; no clinical cohort is simulated."""

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from dermascan.statistical_inputs import positive_probability, probabilities_array

PROPERTY = settings(max_examples=80, derandomize=True, database=None, deadline=None)


@PROPERTY
@given(
    st.lists(
        st.floats(min_value=0.01, max_value=1, allow_nan=False, allow_infinity=False),
        min_size=2,
        max_size=9,
    )
)
def test_normalized_probability_aggregation_matches_direct_sum(values):
    row = np.array(values, dtype=float)
    row /= row.sum()
    matrix = row.reshape(1, -1)
    cleaned = probabilities_array(matrix)
    selected = list(range(1, len(row)))
    actual = positive_probability(matrix, selected)
    assert 0 <= actual[0] <= 1
    np.testing.assert_allclose(actual, cleaned[:, selected].sum(axis=1), atol=1e-14)
    np.testing.assert_allclose(cleaned.sum(axis=1), 1, atol=1e-14)


@PROPERTY
@given(st.floats(min_value=0.00001, max_value=1, allow_nan=False, allow_infinity=False))
def test_true_negative_probabilities_are_rejected_without_repair(delta):
    with pytest.raises(ValueError):
        probabilities_array(np.array([[-delta, 1 + delta]]))


@PROPERTY
@given(st.integers(min_value=2, max_value=9), st.integers(min_value=0, max_value=1000000))
def test_permuting_classes_preserves_total_positive_probability(classes, seed):
    rng = np.random.default_rng(seed)
    row = rng.dirichlet(np.ones(classes))
    permutation = rng.permutation(classes)
    mask = np.array([i % 2 == 0 for i in range(classes)])
    left = positive_probability(row.reshape(1, -1), np.flatnonzero(mask).tolist())
    right = positive_probability(
        row[permutation].reshape(1, -1), np.flatnonzero(mask[permutation]).tolist()
    )
    np.testing.assert_allclose(left, right, rtol=0, atol=1e-14)
