def evaluate(traffic, population, demand, competition):
    score = round(.30*traffic + .20*population + .35*demand + .15*(100-competition), 2)
    return score, 'High potential' if score >= 75 else 'Moderate potential' if score >= 50 else 'Low potential'
