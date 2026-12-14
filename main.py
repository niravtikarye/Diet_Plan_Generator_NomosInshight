from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from calc import calculate
from llm import meal_plan

load_dotenv()
app = FastAPI(title="AI Diet Plan Generator")


class Profile(BaseModel):
    age: int = Field(ge=18, le=65)
    sex: Literal["male", "female"]
    height_cm: float = Field(ge=120, le=220)
    current_weight_kg: float = Field(ge=35, le=200)
    target_weight_kg: float = Field(ge=35, le=200)
    diet_type: Literal["veg", "non_veg","eggitarian"]
    activity: Literal["sedentary", "light", "moderate", "active"] = "light"
    duration_weeks: int | None = Field(default=None, ge=1, le=104)


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.post("/plan")
def plan(p: Profile):
    try:
        result = calculate(p.age, p.sex, p.height_cm, p.current_weight_kg,
                           p.target_weight_kg, p.activity, p.duration_weeks)
    except ValueError as e:
        raise HTTPException(422, str(e))
    try:
        days, is_sample = meal_plan(p.diet_type, result["daily_calories"])
    except Exception as e:
        print("LLM error:", e)
        raise HTTPException(502, "Could not generate meals. Please try again.")
    if is_sample:
        result["warnings"].append("No API key set: showing a fixed sample menu, not an AI plan.")
    return {**result, "days": days}