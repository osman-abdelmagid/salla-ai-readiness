"""
scorer.py
---------
Reads salla_raw.csv (raw product data, no scores).
Applies 4-dimension AI readiness model.
Outputs salla_scored.csv.

4 Dimensions:
  1. Content Completeness  — can AI understand what this product is?
  2. Product Specificity   — can AI match it to a specific query?
  3. Social Proof          — will AI rank it above competitors?
  4. Bilingual Discovery   — can AI find it in both Arabic and English?

Each dimension: Strong / Weak / Missing + binary pass (1/0)

Readiness:
  4 pass → AI Ready
  2-3    → Partially Ready
  0-1    → AI Invisible

Usage:
  python scorer.py
"""

import pandas as pd
import re

INPUT  = "salla_raw.csv"
OUTPUT = "salla_scored.csv"

# ── Specificity patterns ──────────────────────────────────────────────
AR_UNITS = re.compile(
    r'\d+\s*(كجم|جرام|غرام|مل|لتر|سم|متر|واط|امبير|فولت|قطعة|حبة|علبة|طقم)',
    re.IGNORECASE
)
EN_SPECS = re.compile(
    r'\d+(\.\d+)?\s*(inch|انش|mp|hz|gb|tb|mb|mah|rpm|mm|cm|kg|ml|oz|w\b)',
    re.IGNORECASE
)
AR_ATTRS = re.compile(
    r'(اسود|ابيض|احمر|ازرق|اخضر|بني|رمادي|ذهبي|فضي|وردي|'
    r'أسود|أبيض|أحمر|أزرق|أخضر|'
    r'قطن|جلد|ألومنيوم|خشب|معدن|بلاستيك|'
    r'للرجال|للنساء|للاطفال|للأطفال|للجنسين|'
    r'مقاس|حجم|وزن|سعة|اللون|الخامة|المادة)',
    re.IGNORECASE
)


# ═══════════════════════════════════════════════════════════════════
# DIMENSION 1 — CONTENT COMPLETENESS
# Can AI understand what this product is?
# Pass: has description flag AND description >= 100 chars
# ═══════════════════════════════════════════════════════════════════
def dim1_content(row):
    desc = str(row.get("description_ar", "") or "")
    desc = re.sub(r'<[^>]+>', '', desc).strip()
    dlen = len(desc)
    flag = int(row.get("has_description", 0) or 0)

    if flag and dlen >= 100:
        return "Strong", 1, dlen
    elif flag and dlen >= 30:
        return "Weak", 0, dlen
    else:
        return "Missing", 0, dlen


# ═══════════════════════════════════════════════════════════════════
# DIMENSION 2 — PRODUCT SPECIFICITY
# Can AI match this to a specific user query?
# Pass: signals from 2+ different types OR 3+ total hits
# ═══════════════════════════════════════════════════════════════════
def dim2_specificity(row):
    desc = str(row.get("description_ar", "") or "")
    name = str(row.get("name_ar", "") or "")
    text = name + " " + desc

    ar_hits   = len(AR_UNITS.findall(text))
    en_hits   = len(EN_SPECS.findall(text))
    attr_hits = len(AR_ATTRS.findall(text))

    signal_types = sum([ar_hits > 0, en_hits > 0, attr_hits > 0])
    total_hits   = ar_hits + en_hits + attr_hits

    if signal_types >= 2 or total_hits >= 3:
        return "Strong", 1, total_hits
    elif total_hits >= 1:
        return "Weak", 0, total_hits
    else:
        return "Missing", 0, 0


# ═══════════════════════════════════════════════════════════════════
# DIMENSION 3 — SOCIAL PROOF
# Will AI rank this product above competitors?
# Pass: 10+ reviews (meaningful signal, not just 1-2)
# ═══════════════════════════════════════════════════════════════════
def dim3_social(row):
    count = float(row.get("rating_count", 0) or 0)

    if count >= 10:
        return "Strong", 1
    elif count >= 1:
        return "Weak", 0
    else:
        return "Missing", 0


# ═══════════════════════════════════════════════════════════════════
# DIMENSION 4 — BILINGUAL DISCOVERABILITY
# Can AI find this in English language queries?
# Pass: meaningful English name (not just product codes)
# ═══════════════════════════════════════════════════════════════════
def dim4_bilingual(row):
    name_en = str(row.get("name_en", "") or "").strip()
    name_ar = str(row.get("name_ar", "") or "")
    desc    = str(row.get("description_ar", "") or "")

    # Strong: real English name with 6+ actual letters
    en_letters = re.sub(r'[^a-zA-Z\s]', '', name_en)
    has_real_en_name = len(en_letters.strip()) >= 6

    # Weak: 2+ English words (4+ chars each) in text — excludes codes like P9
    en_words = re.findall(r'[a-zA-Z]{4,}', name_ar + " " + desc)
    has_en_words = len(en_words) >= 2

    if has_real_en_name:
        return "Strong", 1
    elif has_en_words:
        return "Weak", 0
    else:
        return "Missing", 0


# ═══════════════════════════════════════════════════════════════════
# CLASSIFICATION
# ═══════════════════════════════════════════════════════════════════
def classify(passes):
    if passes == 4:
        return "AI Ready"
    elif passes >= 2:
        return "Partially Ready"
    else:
        return "AI Invisible"


# ═══════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════
def main():
    print(f"Reading {INPUT}...")
    df = pd.read_csv(INPUT, encoding="utf-8-sig")
    print(f"  {len(df)} products, {len(df.columns)} columns")

    print("Applying 4-dimension model...")
    results = []
    for _, row in df.iterrows():
        d1_label, d1_pass, desc_len   = dim1_content(row)
        d2_label, d2_pass, spec_count = dim2_specificity(row)
        d3_label, d3_pass             = dim3_social(row)
        d4_label, d4_pass             = dim4_bilingual(row)

        total = d1_pass + d2_pass + d3_pass + d4_pass

        results.append({
            "d1_content_label":     d1_label,
            "d1_content_pass":      d1_pass,
            "d1_desc_length":       desc_len,
            "d2_specificity_label": d2_label,
            "d2_specificity_pass":  d2_pass,
            "d2_specific_terms":    spec_count,
            "d3_social_label":      d3_label,
            "d3_social_pass":       d3_pass,
            "d4_bilingual_label":   d4_label,
            "d4_bilingual_pass":    d4_pass,
            "dimensions_passing":   total,
            "readiness":            classify(total),
        })

    scores = pd.DataFrame(results)
    final  = pd.concat([df.reset_index(drop=True), scores], axis=1)
    final.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Saved {OUTPUT} — {len(final)} rows, {len(final.columns)} columns")

    # ── Summary ──────────────────────────────────────────────────
    print("\n" + "="*55)
    print("AI READINESS SUMMARY")
    print("="*55)

    total_n = len(final)
    dist    = final["readiness"].value_counts()

    print("\nOVERALL:")
    for label in ["AI Ready", "Partially Ready", "AI Invisible"]:
        n   = dist.get(label, 0)
        pct = n / total_n * 100
        bar = "█" * int(pct / 5)
        print(f"  {label:<18} {bar:<20} {n:>3} ({pct:.0f}%)")

    print("\nBY CATEGORY:")
    for cat in ["electronics", "fashion", "food", "beauty", "home"]:
        sub = final[final["category"] == cat]
        if sub.empty:
            continue
        dist_cat = sub["readiness"].value_counts()
        print(f"\n  {cat.upper()}")
        for label in ["AI Ready", "Partially Ready", "AI Invisible"]:
            n   = dist_cat.get(label, 0)
            pct = n / len(sub) * 100
            print(f"    {label:<18} {n:>3} ({pct:.0f}%)")

    print("\nDIMENSION PASS RATES:")
    dims = {
        "Content Completeness": "d1_content_pass",
        "Product Specificity":  "d2_specificity_pass",
        "Social Proof":         "d3_social_pass",
        "Bilingual Discovery":  "d4_bilingual_pass",
    }
    for name, col in dims.items():
        pct = final[col].mean() * 100
        bar = "█" * int(pct / 5)
        print(f"  {name:<22} {bar:<20} {pct:.0f}%")

    print("\nKEY NUMBERS:")
    print(f"  AI Ready:           {(final['readiness']=='AI Ready').mean()*100:.0f}%")
    print(f"  Partially Ready:    {(final['readiness']=='Partially Ready').mean()*100:.0f}%")
    print(f"  AI Invisible:       {(final['readiness']=='AI Invisible').mean()*100:.0f}%")
    print(f"  Fail specificity:   {(final['d2_specificity_pass']==0).mean()*100:.0f}%")
    print(f"  Fail social proof:  {(final['d3_social_pass']==0).mean()*100:.0f}%")
    print(f"  Fail bilingual:     {(final['d4_bilingual_pass']==0).mean()*100:.0f}%")

    print("\nBIGGEST GAP BY CATEGORY:")
    for cat in ["electronics", "fashion", "food", "beauty", "home"]:
        sub = final[final["category"] == cat]
        if sub.empty:
            continue
        gap_col  = min(dims.values(), key=lambda c: sub[c].mean())
        gap_name = [k for k, v in dims.items() if v == gap_col][0]
        gap_pct  = sub[gap_col].mean() * 100
        print(f"  {cat:<15} {gap_name} ({gap_pct:.0f}% pass)")


if __name__ == "__main__":
    main()
