
from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("all-MiniLM-L6-v2")

PRIORITY_EXAMPLES = {
    "High": [
        "An exposed electric wire is creating danger for pedestrians.",
        "Severe flooding is putting people's lives at risk.",
        "A major road collapse is causing serious accidents.",
        "A dangerous gas or water pipeline leak needs urgent attention."
    ],
    "Medium": [
        "Garbage is overflowing near the market.",
        "A road has potholes causing inconvenience to vehicles.",
        "The drainage system is blocked.",
        "Street lights are not working in the area."
    ],
    "Low": [
        "A public park bench needs minor repair.",
        "A small signboard is damaged.",
        "A public wall needs painting.",
        "Minor maintenance is required in a public area."
    ]
}

def predict_priority(description: str):
    complaint_embedding = model.encode(
        description,
        convert_to_tensor=True
    )

    scores = {}

    for priority, examples in PRIORITY_EXAMPLES.items():
        example_embeddings = model.encode(
            examples,
            convert_to_tensor=True
        )

        similarity = util.cos_sim(
            complaint_embedding,
            example_embeddings
        )

        scores[priority] = float(similarity.mean().item())

    best_priority = max(scores, key=scores.get)

    return {
        "priority": best_priority,
        "confidence": round(scores[best_priority], 4)
    }
