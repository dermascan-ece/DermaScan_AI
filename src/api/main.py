"""API DermaScan : point d'entrée FastAPI.

Squelette : seule la route GET /health est implémentée. POST /analyze,
GET /model-info et GET /metrics suivent l'issue #11.
"""

from fastapi import FastAPI

app = FastAPI(
    title="DermaScan AI",
    description=(
        "Aide à l'orientation de lésions cutanées. "
        "Projet pédagogique, ce n'est pas un dispositif médical."
    ),
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
