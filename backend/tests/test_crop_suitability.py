
import pytest

from app import calculate_crop_suitability


SOIL = {
    "moisture": 55,
    "ph": 6.5,
    "npk_score": 80,
    "soil_type": "Loamy"
}

CLIMATE = {
    "temperature": 28,
    "rainfall": 0,
    "normal_rainfall": 20
}


def test_suitability_does_not_depend_on_seven_day_rainfall():
    dry_result = calculate_crop_suitability(
        "Bajra", CLIMATE, SOIL, "Kharif"
    )

    rainy_climate = {
        **CLIMATE,
        "rainfall": 100,
        "normal_rainfall": 20
    }

    rainy_result = calculate_crop_suitability(
        "Bajra", rainy_climate, SOIL, "Kharif"
    )

    assert dry_result["score"] == rainy_result["score"]
    assert dry_result["rainfall_score"] is None
    assert rainy_result["rainfall_score"] is None


def test_suitability_does_not_depend_on_expected_rainfall():
    first_result = calculate_crop_suitability(
        "Rice",
        {**CLIMATE, "expected_rainfall": 150},
        SOIL,
        "Kharif"
    )

    second_result = calculate_crop_suitability(
        "Rice",
        {**CLIMATE, "expected_rainfall": 2000},
        SOIL,
        "Kharif"
    )

    assert first_result["score"] == second_result["score"]


def test_suitability_score_stays_between_zero_and_100():
    result = calculate_crop_suitability(
        "Bajra",
        {"temperature": 28},
        {
            "moisture": 55,
            "ph": 6.5,
            "npk_score": 80,
            "soil_type": "Loamy"
        },
        "Kharif"
    )

    assert 0 <= result["score"] <= 100


def test_season_compatibility_affects_suitability():
    kharif_result = calculate_crop_suitability(
        "Bajra", CLIMATE, SOIL, "Kharif"
    )

    rabi_result = calculate_crop_suitability(
        "Bajra", CLIMATE, SOIL, "Rabi"
    )

    assert kharif_result["season_score"] == 100
    assert rabi_result["season_score"] == 40
    assert kharif_result["score"] > rabi_result["score"]
