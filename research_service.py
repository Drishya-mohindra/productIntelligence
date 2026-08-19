import os
import re
from urllib.parse import urlparse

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


# How much each source carries for product data. A manufacturer page states
# specifications first-hand, a distributor or datasheet page usually repeats
# them accurately, a retail listing partially, and a video or forum page
# rarely states them at all.

DATASHEET_DOMAINS = (
    "digikey", "mouser", "rs-online", "farnell", "newark", "alldatasheet",
    "octopart", "grainger", "radwell", "conrad", "elfa", "distrelec"
)

RETAIL_DOMAINS = (
    "amazon", "walmart", "ebay", "homedepot", "lowes", "flipkart",
    "industrybuying", "toolstation", "screwfix", "alibaba", "indiamart"
)

LOW_SIGNAL_DOMAINS = (
    "youtube", "facebook", "instagram", "twitter", "x.com", "reddit",
    "pinterest", "tiktok", "quora", "linkedin"
)

SPEC_TERMS = (
    "voltage", "volt", "watt", "rpm", "weight", "dimension", "torque",
    "capacity", "chuck", "speed", "power", "battery"
)

# Relevance is a blend of signals rather than a single test, so two sources
# that both mention the product still separate by how usable they are.
RELEVANCE_WEIGHTS = {
    "semantic": 0.45,
    "mpn": 0.20,
    "brand": 0.10,
    "domain": 0.15,
    "specs": 0.10
}


def normalize(value):

    # Part numbers are printed with different spacing and punctuation
    # ("GSR 120-LI", "GSR120 Li"), so compare on letters and digits only.

    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def domain_of(url):

    host = urlparse(str(url or "")).netloc.lower()

    if host.startswith("www."):
        host = host[4:]

    return host


# The tier a domain falls into, and what that tier is worth. The label is
# carried through to the response so the dashboard can say why a source ranks
# where it does instead of showing a bare number.

def classify_domain(domain, brand):

    brand_key = normalize(brand)

    if brand_key and brand_key in normalize(domain):
        return 1.0, "manufacturer"

    if any(name in domain for name in DATASHEET_DOMAINS):
        return 0.85, "distributor"

    if any(name in domain for name in RETAIL_DOMAINS):
        return 0.60, "retail"

    if any(name in domain for name in LOW_SIGNAL_DOMAINS):
        return 0.20, "community"

    return 0.45, "other"


def domain_weight(domain, brand):

    return classify_domain(domain, brand)[0]


def match_strength(term, title, content):

    key = normalize(term)

    if not key:
        return 0.0

    if key in normalize(title):
        return 1.0

    if key in normalize(content):
        return 0.60

    # The exact string is absent, so fall back to its parts: a page listing
    # "GSR 120" for the "GSR 120-LI" is still about the product.

    tokens = [
        normalize(token)
        for token in re.split(r"[\s\-_/,]+", str(term))
        if len(normalize(token)) >= 3
    ]

    haystack = normalize(title + " " + content)

    if not tokens:
        return 0.0

    matched = [token for token in tokens if token in haystack]

    if len(matched) == len(tokens):
        return 0.50

    if matched:
        return 0.25

    return 0.0


def spec_density(text):

    lowered = text.lower()

    hits = sum(1 for term in SPEC_TERMS if term in lowered)

    return min(hits / 6.0, 1.0)


def score_source(source, brand, mpn):

    title = source.get("title", "")
    content = source.get("content", "")

    # Tavily's own semantic score, kept as the largest single signal.
    raw = source.get("semantic_score")

    semantic = (
        max(0.0, min(float(raw), 1.0))
        if isinstance(raw, (int, float))
        else 0.5
    )

    weight, tier = classify_domain(source.get("domain", ""), brand)

    signals = {
        "semantic": round(semantic, 4),
        "mpn": match_strength(mpn, title, content),
        "brand": match_strength(brand, title, content),
        "domain": weight,
        "specs": round(spec_density(title + " " + content), 4)
    }

    total = sum(
        RELEVANCE_WEIGHTS[name] * value
        for name, value in signals.items()
    )

    return int(round(min(total, 1.0) * 100)), signals, tier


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
            max_results=8
        )

    except ResearchError:
        raise

    except Exception as error:

        hint = ""

        if not api_key():
            hint = (
                " The request ran in Tavily's keyless mode, which is rate "
                "limited. Add TAVILY_API_KEY to .env for higher limits."
            )

        message = str(error).rstrip(".")

        raise ResearchError(
            f"Tavily search failed: {message}.{hint}"
        )

    results = []

    for item in response.get("results", []):

        url = item.get("url", "")

        results.append({
            "title": item.get("title") or url or "Untitled source",
            "url": url,
            "domain": domain_of(url),
            "source_type": "web",
            "content": item.get("content") or "",
            "semantic_score": item.get("score")
        })

    return query, results


def rank_sources(results, brand, mpn):

    ranked = []

    for source in results:

        relevance, signals, tier = score_source(
            source,
            brand,
            mpn
        )

        source["relevance"] = relevance
        source["relevance_signals"] = signals
        source["source_tier"] = tier

        ranked.append(source)

    # Highest relevance first, with the raw semantic score breaking ties so
    # the order stays stable instead of depending on Tavily's ordering.

    ranked.sort(
        key=lambda item: (
            item["relevance"],
            item["relevance_signals"]["semantic"]
        ),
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
