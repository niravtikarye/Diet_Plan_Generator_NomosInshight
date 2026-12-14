import json
import os

from pydantic import BaseModel, Field


class Meal(BaseModel):
    name: str
    items: str
    calories: int
    protein_g: int


class Day(BaseModel):
    day: int
    meals: list[Meal]


class MealPlan(BaseModel):
    days: list[Day] = Field(min_length=7, max_length=7)


PROMPT = """Create a 7-day Indian meal plan. Diet: {diet}. Each day has Breakfast, Lunch, Snack and Dinner
totalling about {calories} kcal. {rule} Use common, affordable foods with household portions.
Vary meals across days.
Reply with JSON only, in this shape:
{{"days":[{{"day":1,"meals":[{{"name":"Breakfast","items":"...","calories":400,"protein_g":12}}]}}]}}"""

RULES = {"veg": "No meat, fish or egg; dairy is allowed.", "non_veg": "Egg, chicken and fish are allowed.","eggitarian":"Eggs are allowed."}


def sample_plan(diet, calories):
    """Used when there is no API key. Portions are scaled from a 1800 kcal base."""
    protein = "paneer curry" if diet == "veg" else "chicken curry"
    base = [("Breakfast", "Vegetable poha with curd", 400, 12),
            ("Lunch", f"2 roti, rice, dal, {protein}, salad", 650, 28),
            ("Snack", "Roasted chana and one fruit", 200, 8),
            ("Dinner", "2 roti, mixed vegetable sabzi, buttermilk", 550, 18)]
    k = calories / 1800
    meals = [{"name": n, "items": f"{i} ({k:.1f}x portion)", "calories": round(c * k),
              "protein_g": round(p * k)} for n, i, c, p in base]
    return {"days": [{"day": d, "meals": meals} for d in range(1, 8)]}


def meal_plan(diet, calories):
    """Return (days, is_sample)."""
    if not os.getenv("OPENAI_API_KEY"):
        return sample_plan(diet, calories)["days"], True

    from openai import OpenAI

    reply = OpenAI().chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[{"role": "user", "content": PROMPT.format(
            diet=diet, calories=calories, rule=RULES[diet])}],
        response_format={"type": "json_object"},
    )
    plan = MealPlan.model_validate(json.loads(reply.choices[0].message.content))
    return plan.model_dump()["days"], False