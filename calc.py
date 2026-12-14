from math import ceil

ACTIVITY = {"sedentary": 1.2, "light": 1.375, "moderate": 1.55, "active": 1.725}
DEFAULT_RATE = {"lose": 0.5, "gain": 0.25}
MAX_RATE = {"lose": 0.75, "gain": 0.5}


def calculate(age, sex, height_cm, current, target, activity="light", duration=None):
    """Return goal, daily calories, weeks and warnings. Raise ValueError if not feasible."""
    m = height_cm / 100
    if target / m**2 < 18.5:
        raise ValueError(f"Target weight is too low. Lowest allowed is {ceil(18.5 * m**2 * 10) / 10} kg.")

    bmr = 10 * current + 6.25 * height_cm - 5 * age + (5 if sex == "male" else -161)
    tdee = bmr * ACTIVITY[activity]
    floor = 1500 if sex == "male" else 1200
    diff = target - current
    warnings = []

    if diff == 0:
        return {"goal": "maintain", "daily_calories": round(max(tdee, floor)),
                "weeks": duration or 4, "warnings": warnings}

    goal = "lose" if diff < 0 else "gain"
    if goal == "lose" and tdee <= floor:
        raise ValueError("A diet-only plan is not safe here. Increase activity or see a dietitian.")

    rate = abs(diff) / duration if duration else DEFAULT_RATE[goal]
    if rate > MAX_RATE[goal]:
        rate = MAX_RATE[goal]
        warnings.append("Duration was too short, so it has been extended to a safe pace.")

    calories = tdee + (-1 if goal == "lose" else 1) * rate * 1100
    if goal == "lose" and calories < floor:
        calories = floor
        rate = (tdee - floor) / 1100
        warnings.append(f"Calories held at the {floor} kcal minimum, so it will take longer.")

    weeks = ceil(round(abs(diff) / rate, 6))
    if duration and not warnings:
        weeks = duration
    if weeks > 104:
        warnings.append("This takes over 2 years. Consider a smaller first target.")

    return {"goal": goal, "daily_calories": round(calories), "weeks": weeks, "warnings": warnings}