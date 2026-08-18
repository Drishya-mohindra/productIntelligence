import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()


class ResearchError(Exception):
    """Raised when web research cannot be completed."""
    pass


_tavily = None


def get_client():

    # The client is created on first use, not at import time, so a missing
    # or invalid key cannot stop the API from starting up.

    global _tavily

    if _tavily is None:
        _tavily = TavilyClient(api_key=api_key() or None)

    return _tavily


def api_key():

    key = os.getenv("TAVILY_API_KEY", "")

    # Treat the .env.example placeholder as "not set".
    if key.startswith("your_"):
        return ""

    return key


def build_search_query(brand, mpn, description):
    return f"{brand} {mpn} {description}"


def search_sources(brand, mpn, description):

    query = build_search_query(
        brand,
        mpn,
        description
    )

    try:
        response = get_client().search(
            query=query,
            search_depth="basic",
            max_results=5
        )

    except ResearchError:
        raise

    except Exception as error:

        hint = ""

        if not api_key():
            hint = (
                " No TAVILY_API_KEY is set, so the request ran in Tavily's "
                "rate-limited keyless mode. Copy .env.example to .env and "
                "add your Tavily key."
            )

        message = str(error).rstrip(".")

        raise ResearchError(
            f"Tavily search failed: {message}.{hint}"
        )

    results = []

    for item in response.get("results", []):

        results.append({
            "title": item.get("title") or item.get("url", "Untitled source"),
            "url": item.get("url", ""),
            "source_type": "web",
            "content": item.get("content") or ""
        })

    return query, results


def rank_sources(results, brand, mpn):

    ranked = []

    for source in results:

        score = 0

        content = (
            source["content"] + " " +
            source["title"]
        ).lower()

        if brand.lower() in content:
            score += 30

        if mpn.lower() in content:
            score += 40

        source["relevance"] = score

        ranked.append(source)

    ranked.sort(
        key=lambda x: x["relevance"],
        reverse=True
    )

    return ranked


def extract_facts(results):

    specifications = {}

    for source in results:

        text = source["content"].lower()

        if "voltage" in text:
            specifications["voltage"] = "Found in source"

        if "weight" in text:
            specifications["weight"] = "Found in source"

        if "battery" in text:
            specifications["battery"] = "Found in source"

        if "speed" in text:
            specifications["speed"] = "Found in source"

        if "dimensions" in text:
            specifications["dimensions"] = "Found in source"

    return specifications


def research_product(brand, mpn, description):

    query, results = search_sources(
        brand,
        mpn,
        description
    )

    ranked_sources = rank_sources(
        results,
        brand,
        mpn
    )

    specifications = extract_facts(
        ranked_sources
    )

    return {
        "product": {
            "brand": brand,
            "mpn": mpn,
            "description": description
        },
        "search_query": query,
        "specifications": specifications,
        "sources": ranked_sources,
        "research_status": "completed"
    }
