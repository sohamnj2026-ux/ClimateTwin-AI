
import pytest

from services.climate_engine import (
    get_regional_reference_normal,
    REGIONAL_REFERENCE_NORMALS,
    DEFAULT_MONTHLY_REFERENCE,
)


@pytest.mark.parametrize(
    "location, expected_state",
    [
        ("Pune", "maharashtra"),
        ("Pune, Maharashtra", "maharashtra"),
        ("Mumbai", "maharashtra"),
        ("Nagpur", "maharashtra"),
        ("Indore", "madhya pradesh"),
        ("Bhopal", "madhya pradesh"),
        ("Jaipur", "rajasthan"),
        ("Ahmedabad", "gujarat"),
        ("Bengaluru", "karnataka"),
        ("Chennai", "tamil nadu"),
    ],
)
def test_city_location_maps_to_expected_state(location, expected_state):
    result = get_regional_reference_normal(location, 12)

    expected = REGIONAL_REFERENCE_NORMALS[expected_state][12]

    assert result["normal_temperature"] == expected["temp"]
    assert result["normal_monthly_rainfall"] == expected["rain"]
    assert result["normal_humidity"] == expected["humidity"]
    assert result["reference_source"] == (
        "State-level regional reference estimate"
    )


def test_unknown_location_uses_generic_fallback():
    result = get_regional_reference_normal("Unknown City", 12)

    expected = DEFAULT_MONTHLY_REFERENCE[12]

    assert result["normal_temperature"] == expected["temp"]
    assert result["normal_monthly_rainfall"] == expected["rain"]
    assert result["normal_humidity"] == expected["humidity"]
    assert result["reference_source"] == (
        "Generic fallback reference estimate"
    )


@pytest.mark.parametrize("month", range(1, 13))
def test_reference_data_contains_all_months(month):
    result = get_regional_reference_normal("Pune", month)

    assert result["month"] == month
    assert 0 <= result["normal_humidity"] <= 100
    assert result["normal_temperature"] > 0
    assert result["normal_monthly_rainfall"] >= 0
    assert result["normal_7day_rainfall"] >= 0


def test_default_location_uses_maharashtra():
    result = get_regional_reference_normal(None, 12)

    expected = REGIONAL_REFERENCE_NORMALS["maharashtra"][12]

    assert result["normal_temperature"] == expected["temp"]
    assert result["normal_monthly_rainfall"] == expected["rain"]


def test_location_matching_is_case_insensitive():
    lower = get_regional_reference_normal("pune", 12)
    upper = get_regional_reference_normal("PUNE", 12)

    assert lower == upper
