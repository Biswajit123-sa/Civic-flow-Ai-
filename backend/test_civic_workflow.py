
from app.agents.civic_workflow import analyze_complaint

description = "An exposed electric wire is hanging near a school."

result = analyze_complaint(description)

print("\nCIVICFLOW AI ANALYSIS")
print("----------------------")
print("Complaint:", result["description"])
print("Predicted Category:", result["category"])
print("Category Confidence:", result["category_confidence"])
print("Predicted Priority:", result["priority"])
print("Priority Confidence:", result["priority_confidence"])
