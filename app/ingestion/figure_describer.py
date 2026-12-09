
import json
from pathlib import Path

from google import genai
from google.genai import types

from app.config import settings


def describe_figure(client, figure: dict) -> str:
    image_path = Path(figure["image_path"])

    if not image_path.exists():
        raise FileNotFoundError(f"Figure image not found: {image_path}")

    image_bytes = image_path.read_bytes()

    prompt = f"""
You are analysing a figure from a machine learning textbook.

Figure label: {figure['label']}
PDF page: {figure['page']}
Caption: {figure['caption_text']}

Carefully inspect the supplied figure.

Write a detailed but concise description that includes:
1. What the figure represents.
2. Important visual elements, diagrams, or plotted curves.
3. Axis names, labels, legends, and visible values where relevant.
4. Relationships or comparisons shown.
5. The main takeaway supported by the figure.

Rules:
- Use only information visible in the figure or provided caption.
- Do not invent labels, values, or conclusions.
- Preserve technical terminology.
- Make the description useful for answering student questions.
- Return plain text, not Markdown.
"""

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=[
            prompt,
            types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/png",
            ),
        ],
    )

    description = (response.text or "").strip()

    if not description:
        raise ValueError(
            f"Gemini returned an empty description for {figure['label']}"
        )

    return description


def generate_figure_metadata(
    figures: list[dict],
    output_path: Path,
) -> list[dict]:

    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing from .env")

    client = genai.Client(api_key=settings.google_api_key)

    metadata = []

    for index, figure in enumerate(figures, start=1):
        print(
            f"Describing figure {index}/{len(figures)}: "
            f"{figure['label']}"
        )

        try:
            description = describe_figure(client, figure)

            metadata.append({
                "id": figure["id"],
                "label": figure["label"],
                "page": figure["page"],
                "type": "figure",
                "caption": figure["caption_text"],
                "description": description,
                "image_path": figure["image_path"],
            })

        except Exception as error:
            print(f"Failed to describe {figure['label']}: {error}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(
        f"\nSaved {len(metadata)}/{len(figures)} "
        f"figure descriptions to {output_path}"
    )

    return metadata
