from app.agents.semantic_engine import calculate_similarity

complaint1 = "A large pothole is damaging vehicles on the road."

complaint2 = "A big hole on the street is creating problems for cars."

complaint3 = "Garbage is overflowing near the market."

print("Similar complaints:", calculate_similarity(complaint1, complaint2))

print("Different complaints:", calculate_similarity(complaint1, complaint3))