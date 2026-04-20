def estimate_co2_grams(distance_m: float, mode: str = "car", eco: bool = True) -> float:
    if mode == "walk":
        return 0.0
    if mode == "bike":
        return 0.0
    # base factors in g/km (very rough)
    factor = 160.0 if mode == "car" else 600.0
    if eco and mode == "car":
        factor *= 0.65
    return (distance_m / 1000.0) * factor


