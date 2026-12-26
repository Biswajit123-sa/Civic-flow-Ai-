from app.agents.classification_engine import classify_complaint

complaints = [
    "A large pothole is damaging vehicles on the road.",
    "Garbage is overflowing near the market.",
    "Water is leaking from a broken pipeline.",
    "Street lights are not working at night.",
    "The drainage system is blocked with dirty water.",
    "The public toilet is very dirty.",
    "Traffic signals are not working properly."
]

for complaint in complaints:
    result = classify_complaint(complaint)

    print("\nComplaint:", complaint)
    print("Predicted Category:", result["category"])
    print("Confidence Score:", result["confidence"])