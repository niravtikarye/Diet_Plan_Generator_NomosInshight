import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import main
from llm import MealPlan

client = TestClient(main.app)
BASE = dict(age=25, sex="male", height_cm=170, current_weight_kg=80,
            target_weight_kg=70, diet_type="veg")


@pytest.fixture(autouse=True)
def no_real_ai(monkeypatch):
    monkeypatch.setattr(main, "meal_plan", lambda diet, cal: ([], False))


def post(**changes):
    return client.post("/plan", json={**BASE, **changes})


# Group A: bad requests the app should reject
@pytest.mark.parametrize("changes", [
    dict(age=17),
    dict(height_cm=0),
    dict(current_weight_kg=-5),
    dict(diet_type="vegan"),
    dict(duration_weeks=0),
    dict(age="abc"),
    dict(target_weight_kg=45),
    dict(sex="female", age=60, height_cm=145, current_weight_kg=40,
         target_weight_kg=39, activity="sedentary"),
])
def test_rejected(changes):
    assert post(**changes).status_code == 422


def test_ai_down(monkeypatch):
    def boom(*args):
        raise RuntimeError("timeout")
    monkeypatch.setattr(main, "meal_plan", boom)
    assert post().status_code == 502


# Group B: weak points where the current code is expected to FAIL
def test_very_high_target_rejected():
    assert post(target_weight_kg=200).status_code == 422


def test_underweight_person_can_gain_gradually():
    assert post(current_weight_kg=45, target_weight_kg=52).status_code == 200


def test_egg_in_veg_plan_rejected(monkeypatch):
    days = [{"day": 1, "meals": [{"name": "Breakfast", "items": "Egg omelette",
                                  "calories": 400, "protein_g": 20}]}]
    monkeypatch.setattr(main, "meal_plan", lambda d, c: (days, False))
    assert post().status_code == 502


def test_empty_meals_rejected():
    with pytest.raises(ValidationError):
        MealPlan(days=[{"day": i, "meals": []} for i in range(1, 8)])


def test_plan_longer_than_two_years_is_limited():
    r = post(sex="female", age=50, height_cm=150, current_weight_kg=60,
             target_weight_kg=45, activity="sedentary")
    assert r.json()["weeks"] <= 104