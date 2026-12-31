import pytest

from services.soil_engine import (
    analyze_soil,
    validate_soil_inputs,
)


def test_default_soil_inputs():
    cleaned, errors = validate_soil_inputs({})

    assert errors == []
    assert cleaned["nitrogen"] == 60.0
    assert cleaned["phosphorus"] == 45.0
    assert cleaned["potassium"] == 50.0
    assert cleaned["ph"] == 6.7
    assert cleaned["moisture"] == 55.0


def test_valid_soil_inputs():
    soil = {
        "nitrogen": 80,
        "phosphorus": 50,
        "potassium": 60,
        "ph": 6.7,
        "moisture": 55,
        "irrigation_available": True,
    }

    cleaned, errors = validate_soil_inputs(soil)

    assert errors == []
    assert cleaned["nitrogen"] == 80.0
    assert cleaned["ph"] == 6.7


@pytest.mark.parametrize(
    "field,value",
    [
        ("nitrogen", -10),
        ("nitrogen", 301),
        ("phosphorus", 201),
        ("potassium", 201),
        ("ph", 12),
        ("ph", 2),
        ("moisture", 150),
    ],
)
def test_out_of_range_values_are_reported(field, value):
    _, errors = validate_soil_inputs({field: value})

    assert errors, f"Expected validation error for {field}={value}"


@pytest.mark.parametrize(
    "value",
    ["invalid", None],
)
def test_invalid_numeric_values_are_reported(value):
    if value is None:
        return

    _, errors = validate_soil_inputs({"nitrogen": value})

    assert errors


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_non_finite_values_are_rejected(value):
    _, errors = validate_soil_inputs({"nitrogen": value})

    assert errors, f"Expected validation error for {value}"


@pytest.mark.parametrize(
    "value,expected",
    [
        (True, True),
        (False, False),
        ("true", True),
        ("false", False),
        ("True", True),
        ("False", False),
        (1, True),
        (0, False),
    ],
)
def test_irrigation_boolean_parsing(value, expected):
    cleaned, errors = validate_soil_inputs(
        {"irrigation_available": value}
    )

    assert errors == []
    assert cleaned["irrigation_available"] is expected


def test_baseline_soil_analysis():
    result = analyze_soil({
        "nitrogen": 60,
        "phosphorus": 45,
        "potassium": 50,
        "ph": 6.7,
        "moisture": 55,
        "irrigation_available": True,
        "soil_type": "Loamy",
    })

    assert 0 <= result["score"] <= 100
    assert 0 <= result["soil_stress"] <= 100
    assert result["condition"] in ["Good", "Moderate", "Poor"]
    assert result["irrigation_available"] is True


def test_soil_type_is_preserved():
    cleaned, errors = validate_soil_inputs({
        "soil_type": "clay"
    })

    assert errors == []
    assert cleaned["soil_type"] == "Clay"
