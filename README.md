# Product Intelligence AI

An AI-powered product research and enrichment system that transforms basic manufacturer information into structured product intelligence.

## 🚀 Overview

Product information is often scattered across different websites and sources. Manually researching specifications, features, applications, and other product details can be time-consuming.

**Product Intelligence AI** automates this process.

The user provides:

* Brand
* Manufacturer Part Number (MPN)
* Product Description

The system researches relevant web sources, extracts useful product information, and presents the results through a professional dashboard.

## ✨ Features

* 🔎 Automated product web research
* 🏷️ Product identification using brand and MPN
* 📂 Product category classification
* ⚙️ Specification extraction
* ✨ Feature extraction
* 🏭 Application identification
* 🔑 Keyword generation
* 📊 Confidence and completeness scoring
* 🔗 Research source references
* 🖥️ Interactive web dashboard

## 🏗️ Architecture

```text
User
  ↓
Frontend
HTML + CSS + JavaScript
  ↓
FastAPI REST API
  ↓
Web Research
Tavily
  ↓
Source Processing
  ↓
Fact & Specification Extraction
  ↓
Product Enrichment
  ↓
Structured Product Intelligence
  ↓
Dashboard
```

## 🛠️ Technology Stack

### Frontend

* HTML
* CSS
* JavaScript

### Backend

* Python
* FastAPI

### Research

* Tavily Search API

### Data Processing

* Python
* Regular expressions
* Rule-based enrichment

## 📁 Project Structure

```text
product-intelligence-ai/
│
├── .gitignore
├── .env.example
├── README.md
├── requirements.txt
│
├── main.py               # FastAPI app and routes
├── ai_service.py         # Enrichment and specification extraction
├── research_service.py   # Tavily web research
│
└── index.html            # Dashboard frontend
```

All files live at the repository root, so the backend and the frontend are
started from the same directory.

## ⚙️ Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd product-intelligence-ai
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

macOS / Linux:

```bash
source venv/bin/activate
```

Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure API keys

Copy the example file and fill in your own key:

```bash
cp .env.example .env
```

```text
TAVILY_API_KEY=your_actual_tavily_key
```

A key is optional. Without one the backend runs research in Tavily's keyless
mode, which works but is rate limited - the dashboard behaves the same either
way, and only reports the limit if a search actually hits it.

**Never upload `.env` to GitHub.**

## ▶️ Running the Backend

From the repository root:

```bash
uvicorn main:app --reload
```

The API will run at:

```text
http://127.0.0.1:8000
```

API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## 🖥️ Running the Frontend

With the backend already running, open `index.html` using VS Code Live Server,
or serve it from the repository root:

```bash
python -m http.server 5500
```

Then visit `http://127.0.0.1:5500/index.html`.

The page calls the backend at `http://127.0.0.1:8000`. If you run the backend on
a different host or port, update `API_BASE` at the top of the `<script>` block in
`index.html`.

On load the page calls `/health` and shows a banner only if the backend is
unreachable.

Enter a product's:

* Brand
* MPN
* Description

Then click:

**Generate Product Intelligence**

## 📈 Scoring

Three numbers are reported, and each measures a different thing.

**Relevance (0-100, per source)** - how useful one page is for this product.
Blended from Tavily's semantic score (45%), whether the MPN appears in the
title or body (20%), the brand (10%), what kind of site it is (15%: the
manufacturer's own domain outranks a distributor, which outranks a retail
listing, which outranks a video or forum page) and how many specification
terms the page contains (10%). Sources are returned highest score first.

**Confidence** - how well the sources back up the extracted data: the strength
of the best source, the average of the top three, how many independent domains
agree, and whether any specification could actually be read out of them.

**Completeness** - how much of the product record got filled in: specifications
found, whether the category was identified specifically, features detected,
applications, and keywords. It ignores source quality entirely, which is what
keeps it a separate reading from confidence.

## 🧪 Example

### Input

```text
Brand: Bosch
MPN: GSR 120-LI
Description: Cordless drill driver
```

### Output

The system can return:

* Product information
* Category
* Features
* Applications
* Specifications
* Keywords
* Confidence score
* Completeness score
* Research sources

## 🚀 Deployment

The backend also serves `index.html`, so this deploys as **one service** - there
is no separate frontend host, no cross-origin call, and no URL to hard-code.
The page finds the API on its own origin and falls back to
`http://127.0.0.1:8000` during local development.

Included config:

```text
Procfile       # web: uvicorn main:app --host 0.0.0.0 --port $PORT
runtime.txt    # Python version pin
render.yaml    # Render blueprint
```

### Deploying on Render (or any similar host)

1. Push this repository to GitHub.
2. Create a new **Web Service** pointing at the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add an environment variable `TAVILY_API_KEY` with your key.

Two things matter on every host:

* **Bind to `0.0.0.0` and the platform's `$PORT`.** Defaulting to `127.0.0.1:8000`
  makes the service unreachable from outside the container.
* **Set `TAVILY_API_KEY` in the host's environment.** `.env` is gitignored, so it
  is never pushed - the key has to be configured in the dashboard.

Visit the deployed URL and the dashboard loads directly.

## 🔐 Security

API keys are stored locally in:

```text
.env
```

The `.env` file is excluded from Git using `.gitignore`.

A `.env.example` file is provided with placeholder values for setup.

**Never commit or share real API keys.**

## 🔮 Future Scope

Possible future improvements include:

* LLM-based product enrichment
* Product comparison
* PDF and datasheet extraction
* Advanced source verification
* Larger product databases
* Product report export
* Automated product catalog generation

## 🎯 Project Goal

The goal of Product Intelligence AI is to reduce manual product research and transform scattered product information into structured, useful, and presentation-ready product intelligence.

## 👥 Hackathon Project

Built as a hackathon prototype demonstrating automated product research, information extraction, enrichment, and visualization.
