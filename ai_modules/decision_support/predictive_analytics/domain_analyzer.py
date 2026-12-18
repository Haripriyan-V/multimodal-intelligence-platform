"""Business Intelligence and Financial/Market analytical signal extraction."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

FINANCIAL_KEYWORDS = {
    "price", "close", "open", "high", "low", "volume", "return", "returns",
    "volatility", "stock", "ticker", "asset", "market", "target", "yield", "spread",
}

BUSINESS_KEYWORDS = {
    "sales", "revenue", "profit", "cost", "spend", "monthly_spend", "churn",
    "tenure", "customer", "ticket", "tickets", "conversion", "retention", "margin",
}


def analyze_domain_signals(
    eda_summary: Optional[Dict[str, Any]] = None,
    nlp_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Derive factual BI and Financial/Market observations from actual column stats and NLP."""
    if not eda_summary and not nlp_result:
        return {"detected_domains": [], "insights": [], "disclaimers": []}

    cols = [str(c).lower() for c in (eda_summary or {}).get("overview", {}).get("column_names", [])]
    fin_matches = [c for c in cols if any(k in c for k in FINANCIAL_KEYWORDS)]
    bi_matches = [c for c in cols if any(k in c for k in BUSINESS_KEYWORDS)]

    detected_domains: List[str] = []
    insights: List[Dict[str, Any]] = []
    disclaimers: List[str] = []

    numeric_stats = (eda_summary or {}).get("statistical_summary", {}).get("numeric", {})
    outliers = (eda_summary or {}).get("outliers", {})

    if fin_matches:
        detected_domains.append("financial_market_analytics")
        disclaimers.append(
            "Financial and market analytics describe historical statistical dispersion only and do NOT constitute investment advice or guaranteed price forecasts."
        )
        # Measure dispersion/volatility proxy (coefficient of variation) for matched numeric columns
        volatility_notes = []
        for col_name, stats in numeric_stats.items():
            if col_name.lower() in fin_matches:
                mean_val = stats.get("mean")
                std_val = stats.get("std")
                if mean_val and std_val is not None and abs(mean_val) > 1e-9:
                    cv = round(abs(std_val / mean_val), 3)
                    volatility_notes.append({"column": col_name, "coeff_of_variation": cv})
        volatility_notes.sort(key=lambda x: x["coeff_of_variation"], reverse=True)
        insights.append(
            {
                "domain": "financial_market_analytics",
                "title": "Market Volatility & Dispersion Profile",
                "detail": (
                    f"Identified {len(fin_matches)} market/financial indicator column(s). "
                    + (
                        f"Highest relative dispersion observed in '{volatility_notes[0]['column']}' (CV = {volatility_notes[0]['coeff_of_variation']})."
                        if volatility_notes
                        else "Inspect historical volatility before fitting directional predictors."
                    )
                ),
                "evidence": {
                    "matched_columns": fin_matches[:10],
                    "top_dispersion": volatility_notes[:5],
                    "high_outlier_features": [
                        c for c in outliers if c.lower() in fin_matches and outliers[c].get("outlier_count", 0) > 0
                    ][:5],
                },
            }
        )

    if bi_matches:
        detected_domains.append("business_intelligence")
        insights.append(
            {
                "domain": "business_intelligence",
                "title": "Business KPI & Customer Behavior Indicators",
                "detail": (
                    f"Detected {len(bi_matches)} business KPI feature(s) ({', '.join(bi_matches[:5])}). "
                    "Correlate operational KPIs with ML feature importances to prioritize interventions."
                ),
                "evidence": {"matched_columns": bi_matches[:10]},
            }
        )

    if nlp_result and nlp_result.get("sentiment"):
        sent = nlp_result["sentiment"]
        insights.append(
            {
                "domain": "textual_sentiment_signal",
                "title": "Unstructured Text Sentiment Signal",
                "detail": (
                    f"Textual input scored '{sent.get('label')}' "
                    f"(confidence: {sent.get('confidence', 'N/A')}) via {sent.get('method')}."
                ),
                "evidence": {
                    "label": sent.get("label"),
                    "distribution": sent.get("distribution"),
                },
            }
        )

    return {
        "detected_domains": detected_domains,
        "insights": insights,
        "disclaimers": disclaimers,
    }
