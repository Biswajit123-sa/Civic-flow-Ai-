from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("all-MiniLM-L6-v2")


CATEGORY_EXAMPLES = {
    "Road Damage": [
        "There is a pothole on the road.",
        "The road surface is broken and damaged.",
        "A damaged road is causing problems for vehicles."
    ],

    "Waste Management": [
        "Garbage is overflowing near the market.",
        "Waste is scattered on the street.",
        "The garbage collection service is not working."
    ],

    "Water Supply": [
        "There is a water leakage from a pipe.",
        "People are not receiving water supply.",
        "A broken water pipeline is wasting water."
    ],

    "Street Lighting": [
        "The street light is not working.",
        "There is darkness on the road at night.",
        "A public street lamp is damaged."
    ],

    "Drainage": [
        "The drainage system is blocked.",
        "Dirty water is overflowing from the drain.",
        "The drain is clogged."
    ],

    "Public Sanitation": [
        "The public toilet is dirty.",
        "There is an unhygienic public area.",
        "The public restroom needs cleaning."
    ],

    "Traffic Management": [
        "Traffic signals are not working.",
        "There is a traffic congestion problem.",
        "Traffic signs are damaged."
    ],

    "Other": [
        "There is another civic problem in the area.",
        "An unidentified public infrastructure problem."
    ]
}


def classify_complaint(description: str):

    complaint_embedding = model.encode(
        description,
        convert_to_tensor=True
    )

    category_scores = {}

    for category, examples in CATEGORY_EXAMPLES.items():

        example_embeddings = model.encode(
            examples,
            convert_to_tensor=True
        )

        similarities = util.cos_sim(
            complaint_embedding,
            example_embeddings
        )

        category_scores[category] = float(
            similarities.mean().item()
        )

    best_category = max(
        category_scores,
        key=category_scores.get
    )

    confidence = category_scores[best_category]

    return {
        "category": best_category,
        "confidence": round(confidence, 4)
    }