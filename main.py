import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict
from ai_service import enrich_product
from research_service import research_product, ResearchError

app = FastAPI(title="Product Intelligence API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# What the user provides
class ProductInput(BaseModel):
    brand: str
    mpn: str
    description: str


# What our system produces
# These models mirror exactly what the frontend reads in displayResult(),
# so /docs stays in sync with the dashboard.
class Product(BaseModel):
    name: str
    brand: str
    mpn: str
    description: str


class Classification(BaseModel):
    category: str


class Quality(BaseModel):
    confidence: float
    completeness: float
    source_count: int


class Source(BaseModel):
    title: str
    url: str
    relevance: int


class ProductIntelligence(BaseModel):
    product: Product
    classification: Classification
    features: List[str]
    applications: List[str]
    specifications: Dict[str, str]
    keywords: List[str]
    quality: Quality
    sources: List[Source]


FRONTEND = os.path.join(os.path.dirname(__file__), "index.html")


@app.api_route("/", methods=["GET", "HEAD"])
def home():

    # Serving the dashboard from the API itself means one deployment and one
    # origin, so there is no cross-origin call and no host to hard-code.

    if os.path.exists(FRONTEND):
        return FileResponse(FRONTEND)

    return {
        "message": "Product Intelligence API is running!"
    }


@app.get("/api")
def api_root():
    return {
        "message": "Product Intelligence API is running!"
    }


@app.api_route("/health", methods=["GET", "HEAD"])
def health():

    # The frontend calls this on load so it can tell "backend is down"
    # apart from "backend is up but the Tavily key is missing".

    api_key = os.getenv("TAVILY_API_KEY")

    return {
        "status": "ok",
        "research_configured": bool(
            api_key and not api_key.startswith("your_")
        )
    }


@app.post("/product", response_model=ProductIntelligence)
def create_product(product: ProductInput):

    try:
        research = research_product(
            product.brand,
            product.mpn,
            product.description
        )

    except ResearchError as error:
        raise HTTPException(status_code=502, detail=str(error))

    result = enrich_product(
        product.brand,
        product.mpn,
        product.description,
        research["sources"]
    )

    return result


@app.post("/research")
def research(product: ProductInput):

    try:
        return research_product(
            product.brand,
            product.mpn,
            product.description
        )

    except ResearchError as error:
        raise HTTPException(status_code=502, detail=str(error))
