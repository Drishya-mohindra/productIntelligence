import os
import time
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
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

    # How many of those sources cleared the trust bar and were read for facts.
    trusted_count: int = 0


class Source(BaseModel):
    title: str
    url: str
    domain: str
    relevance: int

    # manufacturer / distributor / retail / community / other - what kind of
    # page this is, which is a large part of why it ranks where it does.
    source_tier: str = "other"

    # The individual signals behind `relevance`, so the score can be opened up
    # rather than taken on faith.
    relevance_signals: Dict[str, float] = Field(default_factory=dict)

    used_for_facts: bool = False


class Meta(BaseModel):
    search_query: str
    elapsed_ms: int
    research_configured: bool


class ProductIntelligence(BaseModel):
    product: Product
    classification: Classification
    features: List[str]
    applications: List[str]
    specifications: Dict[str, str]

    # Field name -> how many independent domains reported that exact value.
    specification_support: Dict[str, int] = Field(default_factory=dict)

    keywords: List[str]
    quality: Quality
    sources: List[Source]
    meta: Meta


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

    started = time.perf_counter()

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

    # What the pipeline actually did, reported alongside what it found. The
    # dashboard shows the query it ran so a user can tell a thin result apart
    # from a badly phrased search.

    api_key = os.getenv("TAVILY_API_KEY")

    result["meta"] = {
        "search_query": research.get("search_query", ""),
        "elapsed_ms": int((time.perf_counter() - started) * 1000),
        "research_configured": bool(
            api_key and not api_key.startswith("your_")
        )
    }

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
