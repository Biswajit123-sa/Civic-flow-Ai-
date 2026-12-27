from app.agents.priority_engine import predict_priority

complaints = [
    "An exposed electric wire is hanging near a school.",
    "Garbage is overflowing near the market.",
    "A park bench needs minor painting."
]

for complaint in complaints:
    result = predict_priority(complaint)

    print("\nComplaint:", complaint)
    print("Predicted Priority:", result["priority"])
    print("Confidence:", result["confidence"])