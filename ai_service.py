import re

# The category used when nothing identifies the product type confidently.
GENERIC_CATEGORY = "Industrial Product"

GENERIC_APPLICATIONS = ["Industrial applications"]

# How many distinct specifications count as a full spec sheet for scoring.
SPEC_TARGET = 5

# How many independent domains count as full corroboration.
DOMAIN_TARGET = 3

# Only sources scoring at least this well are read for facts. A page that
# barely matches the part number may be about a different product, and a wrong
# specification is worse than a missing one.
TRUSTED_RELEVANCE = 50

# The user's own description states what the product is, so a term matched
# there outweighs the same term appearing in scraped page text.
DESCRIPTION_WEIGHT = 3

# Below this a category is a guess rather than a reading: one description hit
# clears it, page text alone needs three separate terms.
CATEGORY_THRESHOLD = 3

# How many separate domains must mention a feature before it is believed.
FEATURE_DOMAIN_SUPPORT = 2


# Categories are scored, not matched in priority order, so a stray mention of
# "sensor" on a printer's page cannot outvote the product's own description.

CATEGORIES = (
    {
        "name": "Power Tools",
        "terms": (
            "drill", "driver", "impact wrench", "angle grinder", "grinder",
            "sander", "circular saw", "jigsaw", "rotary hammer",
            "screwdriver", "power tool"
        ),
        "applications": [
            "Drilling",
            "Fastening and installation",
            "Maintenance and repair"
        ]
    },
    {
        "name": "Printing and Labeling",
        "terms": (
            "printer", "printhead", "print head", "print engine", "label",
            "labeling", "labelling", "thermal transfer", "barcode", "ribbon"
        ),
        "applications": [
            "Label and tag printing",
            "Barcode and asset tracking",
            "Warehouse and logistics"
        ]
    },
    {
        "name": "Industrial Pumps",
        "terms": (
            "pump", "impeller", "centrifugal", "multistage", "suction head",
            "diaphragm"
        ),
        "applications": [
            "Fluid transfer",
            "Water supply and pressure boosting",
            "Process and circulation systems"
        ]
    },
    {
        "name": "Electric Motors",
        "terms": (
            "electric motor", "gearmotor", "servo motor", "induction motor",
            "stator", "rotor", "frame size"
        ),
        "applications": [
            "Industrial machinery",
            "Equipment drives",
            "Conveyors and fans"
        ]
    },
    {
        "name": "Industrial Sensors",
        "terms": (
            "sensor", "proximity switch", "photoelectric", "transducer",
            "transmitter", "encoder", "thermocouple"
        ),
        "applications": [
            "Process monitoring",
            "Automation and control",
            "Condition and safety monitoring"
        ]
    },
    {
        "name": "Controls and Automation",
        "terms": (
            "plc", "programmable logic controller", "hmi",
            "variable frequency drive", "vfd", "servo drive", "contactor",
            "relay module"
        ),
        "applications": [
            "Machine control",
            "Process automation",
            "Drive and motion control"
        ]
    },
    {
        "name": "Bearings and Power Transmission",
        "terms": (
            "bearing", "coupling", "gearbox", "sprocket", "timing belt",
            "chain drive"
        ),
        "applications": [
            "Rotating equipment",
            "Drivetrain assemblies",
            "Maintenance and replacement"
        ]
    },
    {
        "name": "Valves and Fittings",
        "terms": (
            "valve", "actuator", "flange", "regulator", "manifold", "fitting"
        ),
        "applications": [
            "Flow control",
            "Piping systems",
            "Process isolation"
        ]
    }
)


FEATURE_RULES = (
    ("battery", "Battery powered"),
    ("cordless", "Cordless operation"),
    ("compact", "Compact design"),
    ("lightweight", "Lightweight design"),
    ("brushless", "Brushless motor"),
    ("stainless steel", "Stainless steel construction"),
    ("variable speed", "Variable speed control"),
    ("waterproof", "Sealed against water and dust")
)


# A unit spelled out ("850 Watts") states a specification. A bare symbol
# ("10W") may be something else entirely - in "10L x 10W x 15H" the W is a
# width - so spelled-out units are read first and only consulted symbols
# second, and symbol matches sitting inside a dimension chain are skipped.

WORD_UNIT = 2
SYMBOL_UNIT = 1

# Every accepted unit spelling, its multiplier to the normalised unit, and the
# range a real value falls in. The range is what stops a "5 G" out of a model
# number being published as a weight.

SPEC_RULES = (
    (
        "Voltage", "V", (1, 1000),
        (
            (r"(\d+(?:\.\d+)?)\s*volts?\b", 1, WORD_UNIT),
            (r"(\d+(?:\.\d+)?)\s*V(?:AC|DC)?\b", 1, SYMBOL_UNIT)
        )
    ),
    (
        "Power", "W", (1, 500000),
        (
            (r"(\d+(?:\.\d+)?)\s*kilowatts?\b", 1000, WORD_UNIT),
            (r"(\d+(?:\.\d+)?)\s*horsepower\b", 745.7, WORD_UNIT),
            (r"(\d+(?:\.\d+)?)\s*watts?\b", 1, WORD_UNIT),
            (r"(\d+(?:\.\d+)?)\s*kW\b", 1000, SYMBOL_UNIT),
            (r"(\d+(?:\.\d+)?)\s*HP\b", 745.7, SYMBOL_UNIT),
            (r"(\d+(?:\.\d+)?)\s*W\b", 1, SYMBOL_UNIT)
        )
    ),
    (
        "Speed", "rpm", (1, 100000),
        (
            (r"(\d[\d,]*(?:\.\d+)?)\s*(?:rpm|r/min)\b", 1, WORD_UNIT),
        )
    ),
    (
        "Torque", "Nm", (0.1, 20000),
        (
            (
                r"(\d+(?:\.\d+)?)\s*"
                r"(?:newton\s*met(?:re|er)s?|Nm|N·m|N-m|N\.m)\b",
                1,
                WORD_UNIT
            ),
        )
    ),
    (
        "Weight", "kg", (0.05, 5000),
        (
            (r"(\d+(?:\.\d+)?)\s*(?:kilograms?|kg)\b", 1, WORD_UNIT),
            (r"(\d+(?:\.\d+)?)\s*(?:pounds?|lbs?)\b", 0.4536, WORD_UNIT),
            (r"(\d+(?:\.\d+)?)\s*grams?\b", 0.001, WORD_UNIT),
            (r"(\d+(?:\.\d+)?)\s*g\b", 0.001, SYMBOL_UNIT)
        )
    ),
    (
        "Battery capacity", "Ah", (0.1, 1000),
        (
            (r"(\d+(?:\.\d+)?)\s*mAh\b", 0.001, WORD_UNIT),
            (r"(\d+(?:\.\d+)?)\s*(?:Ah|amp[- ]?hours?)\b", 1, WORD_UNIT)
        )
    ),
    (
        "Flow rate", "L/min", (0.1, 100000),
        (
            (
                r"(\d+(?:\.\d+)?)\s*(?:l|litres?|liters?)\s*/\s*min\b",
                1,
                WORD_UNIT
            ),
            (
                r"(\d+(?:\.\d+)?)\s*(?:m3|m³)\s*/\s*h(?:our|r)?\b",
                16.667,
                WORD_UNIT
            )
        )
    )
)

# "10L x 10W x 15H" - a number wedged between multiplication signs is part of a
# dimension string, whatever letter follows it.

DIMENSION_BEFORE = re.compile(r"[x×]\s*$", re.IGNORECASE)

DIMENSION_AFTER = re.compile(r"^\s*[x×]\s*\d", re.IGNORECASE)

# Motor and pump ratings are quoted as fractions ("1/2 HP"), where the plain
# number pattern would read the denominator as the value. Voltages are written
# the same way ("230/400V") but there both figures are real, so only
# horsepower is rewritten.

FRACTIONAL_HP = re.compile(
    r"\b(\d+)\s*/\s*(\d+)\s*(?=(?:HP|horsepower)\b)",
    re.IGNORECASE
)


def mentions(text, term):

    # Word boundaries keep "motor" out of "motorcycle" and "label" out of
    # "labelled by", and allow the plural of any listed term.

    pattern = r"\b" + re.escape(term) + r"(?:s|es)?\b"

    return re.search(pattern, text, re.IGNORECASE) is not None


def count_terms(text, terms):

    # Distinct terms, not occurrences, so one word repeated across a long page
    # cannot carry a category on its own.

    return sum(1 for term in terms if mentions(text, term))


def trusted_sources(sources):

    return [
        source
        for source in sources
        if source.get("relevance", 0) >= TRUSTED_RELEVANCE
    ]


def format_value(value, unit):

    if value >= 100:
        number = f"{value:.0f}"
    else:
        number = f"{round(value, 2):g}"

    return f"{number} {unit}"


def normalize_fractions(text):

    def to_decimal(match):

        denominator = int(match.group(2))

        if denominator == 0:
            return match.group(0)

        return f"{int(match.group(1)) / denominator:g} "

    return FRACTIONAL_HP.sub(to_decimal, text)


def in_dimension_string(text, match):

    return bool(
        DIMENSION_BEFORE.search(text[max(0, match.start() - 3):match.start()])
        or DIMENSION_AFTER.match(text[match.end():match.end() + 4])
    )


def first_plausible(text, pattern, multiplier, bounds, tier):

    low, high = bounds

    # finditer, not search: an implausible first match should not stop a real
    # value later in the same page.

    for match in re.finditer(pattern, text, re.IGNORECASE):

        if tier == SYMBOL_UNIT and in_dimension_string(text, match):
            continue

        try:
            value = float(match.group(1).replace(",", "")) * multiplier

        except ValueError:
            continue

        if low <= value <= high:
            return value, match.start()

    return None


def specifications_in(text):

    # One source's worth of text, read in its original case so units come out
    # as "12 V" rather than "12 v".

    text = normalize_fractions(text)

    found = {}

    for name, unit, bounds, rules in SPEC_RULES:

        # Spelled-out units first, and within a tier the value appearing
        # earliest wins: a listing states the product's own "2.0Ah" before it
        # mentions a "1500 mAh" spare.

        for tier in (WORD_UNIT, SYMBOL_UNIT):

            candidates = [
                candidate
                for candidate in (
                    first_plausible(
                        text,
                        pattern,
                        multiplier,
                        bounds,
                        tier
                    )
                    for pattern, multiplier, rule_tier in rules
                    if rule_tier == tier
                )
                if candidate is not None
            ]

            if candidates:

                value, _position = min(
                    candidates,
                    key=lambda candidate: candidate[1]
                )

                found[name] = format_value(value, unit)

                break

    return found


def extract_specifications(sources):

    # Read each source separately and keep the value the most sources agree on,
    # weighted by how relevant they are. Pooling every page into one blob is
    # what used to let a neighbouring product's numbers land on this record.

    votes = {}

    # Which domains reported the winning value, so the dashboard can show a
    # specification's backing rather than presenting every field as equally
    # certain. A value read off one page is not the same claim as one four
    # independent sites agree on.

    backing = {}

    for source in trusted_sources(sources):

        text = "{} {}".format(
            source.get("title", ""),
            source.get("content", "")
        )

        weight = 1 + source.get("relevance", 0) / 100

        domain = source.get("domain") or source.get("url", "")

        for name, value in specifications_in(text).items():

            tally = votes.setdefault(name, {})

            tally[value] = tally.get(value, 0) + weight

            backing.setdefault(name, {}).setdefault(value, set()).add(domain)

    specifications = {}

    support = {}

    # Iterating the rules keeps the field order stable across products.
    for name, _unit, _bounds, _rules in SPEC_RULES:

        if name in votes:

            # Sources arrive highest relevance first, so on a tied vote the
            # value from the strongest source is the one already stored.

            value = max(
                votes[name].items(),
                key=lambda entry: entry[1]
            )[0]

            specifications[name] = value

            support[name] = len(backing[name][value])

    return specifications, support


def classify(description, text):

    ranked = []

    for category in CATEGORIES:

        score = (
            DESCRIPTION_WEIGHT * count_terms(description, category["terms"]) +
            count_terms(text, category["terms"])
        )

        ranked.append((score, category))

    best_score, best = max(
        ranked,
        key=lambda entry: entry[0]
    )

    if best_score < CATEGORY_THRESHOLD:
        return GENERIC_CATEGORY

    return best["name"]


def detect_features(description, sources):

    # A term in the description describes this product. A term in page text may
    # be site furniture about something else - Zebra's printer pages advertise
    # "corded and cordless barcode scanners" - so page evidence has to appear
    # on two independent domains before it counts as a feature.

    features = []

    for term, label in FEATURE_RULES:

        if mentions(description, term):
            features.append(label)
            continue

        domains = {
            source.get("domain") or source.get("url", "")
            for source in sources
            if mentions(source.get("content", ""), term)
        }

        if len(domains) >= FEATURE_DOMAIN_SUPPORT:
            features.append(label)

    return features


def applications_for(category):

    for entry in CATEGORIES:

        if entry["name"] == category:
            return list(entry["applications"])

    return list(GENERIC_APPLICATIONS)


def score_confidence(sources, specifications):

    # Confidence answers "how well is this backed up?", so it looks at the
    # evidence: how strong the best sources are, how many independent sites
    # agree, and whether any specification could actually be read out of them.
    # Completeness answers a different question - see score_completeness.

    if not sources:
        return 0.0

    relevances = sorted(
        (source.get("relevance", 0) for source in sources),
        reverse=True
    )

    best = relevances[0] / 100

    leaders = relevances[:3]
    average_top = sum(leaders) / (100 * len(leaders))

    domains = {
        source.get("domain") or source.get("url", "")
        for source in sources
    }

    corroboration = min(len(domains) / DOMAIN_TARGET, 1.0)

    grounded = 1.0 if specifications else 0.0

    confidence = (
        0.35 * best +
        0.25 * average_top +
        0.25 * corroboration +
        0.15 * grounded
    )

    return round(min(confidence, 1.0), 2)


def score_completeness(
    category,
    features,
    applications,
    specifications,
    keywords
):

    # Completeness answers "how much of the output got filled in?" - it counts
    # populated fields and ignores source quality entirely, which is what keeps
    # it a separate reading from confidence.

    filled = (
        0.35 * min(len(specifications) / SPEC_TARGET, 1.0) +
        0.20 * (1.0 if category != GENERIC_CATEGORY else 0.0) +
        0.20 * min(len(features) / 3, 1.0) +
        0.15 * (1.0 if applications != GENERIC_APPLICATIONS else 0.0) +
        0.10 * (1.0 if keywords else 0.0)
    )

    return round(min(filled, 1.0), 2)


def enrich_product(brand, mpn, description, sources):

    # Facts come from the sources worth trusting, not from every result, and
    # the description is read alongside them because it is the one statement
    # about the product that did not come off a search page.

    evidence = " ".join(
        source.get("content", "")
        for source in trusted_sources(sources)
    )

    category = classify(description, evidence)

    detected_features = detect_features(
        description,
        trusted_sources(sources)
    )

    applications = applications_for(category)

    specifications, spec_support = extract_specifications(sources)

    keywords = [
        brand,
        mpn,
        category
    ]

    quality = {
        "confidence": score_confidence(
            sources,
            specifications
        ),

        # Scored on what research actually detected, before the placeholder
        # line below is added for display.
        "completeness": score_completeness(
            category,
            detected_features,
            applications,
            specifications,
            keywords
        ),

        "source_count": len(sources),

        # How many results cleared TRUSTED_RELEVANCE and were actually read
        # for facts. The gap between this and source_count is the part of the
        # result set the extractor deliberately ignored.
        "trusted_count": len(trusted_sources(sources))
    }

    features = list(detected_features)

    if not features:

        if sources:
            features.append("Product features identified from research")
        else:
            features.append("No web sources found for this brand and MPN")

    # Sources arrive ranked from research_service, but sort again here so the
    # dashboard is guaranteed highest relevance first whatever the caller did.

    source_list = [
        {
            "title": source.get("title", "Untitled source"),
            "url": source.get("url", ""),
            "domain": source.get("domain", ""),
            "relevance": source.get("relevance", 0),

            # Carried through from research so the dashboard can show what
            # kind of page this is and which signals earned its score,
            # instead of an unexplained number.
            "source_tier": source.get("source_tier", "other"),
            "relevance_signals": source.get("relevance_signals", {}),
            "used_for_facts": (
                source.get("relevance", 0) >= TRUSTED_RELEVANCE
            )
        }
        for source in sources
    ]

    source_list.sort(
        key=lambda source: source["relevance"],
        reverse=True
    )

    return {
        "product": {
            "name": f"{brand} {mpn}",
            "brand": brand,
            "mpn": mpn,
            "description": description
        },

        "classification": {
            "category": category
        },

        "features": features,

        "applications": applications,

        "specifications": specifications,

        # name -> how many independent domains reported this exact value.
        "specification_support": spec_support,

        "keywords": keywords,

        "quality": quality,

        "sources": source_list
    }
