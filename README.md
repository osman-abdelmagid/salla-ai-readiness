# Salla Merchant AI Readiness Analysis

An independent analysis of 500 Mahally product listings across 5 categories, measuring how ready Salla merchants are to be discovered and recommended by agentic AI shopping systems.

---

## Why This Matters

AI-powered shopping is already reshaping how consumers discover products. 31% of MENA consumers say AI search tools influence their purchasing decisions. Platforms like ChatGPT, Google Gemini, and Perplexity are increasingly being used to find and recommend products — and they rely on structured, rich, bilingual product data to do so.

The question this project asks: **are Salla's 68,000 merchants ready for this shift?**

---

## Key Findings

| Finding | Number |
|---|---|
| Products completely invisible to AI agents | **32%** |
| Products fully meeting AI discoverability criteria | **1%** |
| Products failing bilingual discoverability | **92%** |
| Products failing product specificity | **83%** |

The problem isn't that merchants have bad products. It's that their listings are structured for human browsing, not machine understanding.

---

## The Model

Rather than building a composite score, this project evaluates each product across **4 independent dimensions** that directly map to how agentic AI systems discover and rank products.

### Dimension 1 — Content Completeness
*Can AI understand what this product is?*

Checks whether the product has a meaningful description (has_description flag + 100+ characters of actual text). A listing without sufficient content cannot be understood or summarized by an AI agent.

- **Strong** (pass): description flag = true AND 100+ chars
- **Weak**: description flag = true but under 100 chars
- **Missing** (fail): no description

### Dimension 2 — Product Specificity
*Can AI match this product to a specific user query?*

Scans product name and description for measurable, structured attributes across three signal types:
- Arabic units (كجم، مل، سم، واط)
- English tech specs (GB, MP, Hz, inch, mAh)
- Arabic descriptive attributes (colors, materials, target audience, sizes)

Passes if signals come from 2+ different types OR 3+ total hits. This reflects how AI systems parse structured queries like "500ml olive oil" or "blue abaya for women."

- **Strong** (pass): 2+ signal types or 3+ total hits
- **Weak**: 1 signal hit
- **Missing** (fail): no specific terms found

### Dimension 3 — Social Proof
*Will AI rank this product above competitors?*

AI recommendation systems use review volume as a trust and ranking signal. 1-2 reviews is not a meaningful signal — 10+ indicates a product with genuine purchase history.

- **Strong** (pass): 10+ reviews
- **Weak**: 1-9 reviews
- **Missing** (fail): zero reviews

### Dimension 4 — Bilingual Discoverability
*Can AI find this product in English language queries?*

As Salla expands regionally and AI shopping becomes mainstream, English discoverability matters. This dimension checks for a meaningful English product name (not just product codes like "P9" or "A19").

- **Strong** (pass): English name with 6+ actual letters
- **Weak**: English words appear in Arabic text but no English name
- **Missing** (fail): Arabic only

### Readiness Classification

| Dimensions Passing | Classification |
|---|---|
| 4 | AI Ready |
| 2–3 | Partially Ready |
| 0–1 | AI Invisible |

---

## Results by Category

| Category | AI Ready | Partially Ready | AI Invisible |
|---|---|---|---|
| Electronics | 0% | 69% | 31% |
| Fashion | 0% | 76% | 24% |
| Food | 5% | 59% | 36% |
| Beauty | 2% | 67% % | 31% |
| Home | 0% | 61% | 39% |

**Biggest gap across all categories: Product Specificity and Bilingual Discoverability.**

---

## Data & Methodology

**Source:** Mahally.com — Salla's built-in marketplace aggregating 68,000+ merchant stores

**Collection method:** Selenium-based scraper extracting from Algolia InstantSearch JSON embedded in each category page. This gives structured product data directly from Salla's search index — the same data their own search engine uses.

**Sample:** 100 products per category, 5 categories, 500 total

**Categories:** Electronics, Fashion, Food, Beauty, Home

**Limitation:** 100 products per category is a sample, not a census. Results reflect products surfaced by Mahally's default ranking algorithm (which already filters for store trust score ≥ 3 and rating ≥ 4). The actual readiness gap across all 68,000 merchants may be wider.

---

## How to Run

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/salla-ai-readiness.git
cd salla-ai-readiness

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac/Linux

# 3. Install dependencies
pip install selenium webdriver-manager pandas openpyxl beautifulsoup4

# 4. Scrape fresh data (optional — salla_raw.csv already included)
python scraper.py

# 5. Apply scoring model
python scorer.py
```

**Output files:**
- `salla_raw.csv` — raw product data, no scoring
- `salla_scored.csv` — scored data with readiness classifications

---

## Project Structure

```
salla-ai-readiness/
├── scraper.py        # Fetches raw product data from Mahally
├── scorer.py         # Applies 4-dimension AI readiness model
├── salla_raw.csv     # Raw dataset (500 products, 20 columns)
├── salla_scored.csv  # Scored dataset (500 products, 32 columns)
└── README.md
```

---

## Questions This Analysis Raises

The numbers answer *what* — but the more interesting questions are *why* and *what next*:

- Is the specificity gap a merchant education problem or a platform tooling problem?
- Would AI-assisted listing creation (like Salla's upcoming AI tools) move the needle on specificity?
- How does readiness correlate with actual sales performance — do more AI-ready listings convert better?
- What would a merchant-facing "AI Readiness Score" look like as a Salla product feature?

---

*Independent analysis. Not affiliated with Salla.*
