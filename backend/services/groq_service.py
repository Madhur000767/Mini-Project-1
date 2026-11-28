
"""
Groq AI Service for RetainIQ.

Provides LLM-powered customer analysis, natural language filtering,
and cohort risk diagnostics grounded in customer telemetry.
"""

import os
import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

logger = logging.getLogger("GroqService")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

MODELS_TO_TRY = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b"
]


class GroqService:
    """Manages Groq LLM API interactions with automatic model fallback."""

    _instance = None

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if self.api_key:
            self.api_key = self.api_key.strip()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _call_groq(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 500
    ) -> Optional[str]:
        """Call Groq API with automatic model failover."""

        if not self.api_key:
            logger.warning(
                "GROQ_API_KEY is not configured. Using fallback mode."
            )
            return None

        for model in MODELS_TO_TRY:
            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }

            req = urllib.request.Request(
                GROQ_API_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "RetainIQ/2.0"
                }
            )

            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))

                choices = data.get("choices", [])
                if choices:
                    content = (
                        choices[0]
                        .get("message", {})
                        .get("content", "")
                    )

                    if isinstance(content, str) and content.strip():
                        return content.strip()

            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                logger.warning(
                    "Groq API call to %s failed: %s", model, e
                )
                continue
            except Exception:
                logger.exception(
                    "Unexpected error during Groq API call to %s", model
                )
                continue

        logger.warning("All Groq models failed. Using fallback mode.")
        return None

    def match_csv_columns(
        self,
        uploaded_columns: List[str],
        sample_row: Optional[Dict[str, Any]] = None
    ) -> Dict[str, str]:
        """Map uploaded CSV headers to RetainIQ feature names."""

        system_prompt = (
            "You are RetainIQ's intelligent data ingestion AI. "
            "Map uploaded CSV column names to these standard target features:\n"
            "- customer_id: Customer ID / unique user identifier\n"
            "- recency_days: Days since last purchase or order\n"
            "- frequency: Total count of purchases or orders\n"
            "- monetary_value: Total spend, revenue, or sales amount\n"
            "- tenure_days: Customer age or total days since first purchase\n"
            "- avg_order_value: Average order value or spend per order\n"
            "- avg_units_per_order: Average units or quantity per order\n"
            "- product_diversity: Count of distinct items/categories\n"
            "- discount_dependency: Discount rate or percentage of promo orders\n"
            "- avg_purchase_interval_days: Average days between purchases\n\n"
            "Respond ONLY with a raw JSON mapping target_feature "
            "to uploaded_column_name. Omit unmapped columns or set them to null."
        )

        user_content = f"Uploaded columns: {uploaded_columns}\n"

        if sample_row:
            user_content += f"Sample first row values: {sample_row}\n"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        raw = self._call_groq(
            messages,
            temperature=0.1,
            max_tokens=300
        )

        if raw:
            try:
                cleaned = raw.replace("```json", "").replace("```", "").strip()
                result = json.loads(cleaned)

                if isinstance(result, dict):
                    return result

            except (json.JSONDecodeError, TypeError) as e:
                logger.error("Failed to parse Groq column mapping: %s", e)

        return {}

    def parse_natural_language_filter(self, query: str) -> Dict[str, Any]:
        """Convert natural language into customer database filters."""

        if not query or not query.strip():
            return {
                "explanation": "No query provided. Showing all customers."
            }

        system_prompt = (
            "You are a precision database query translator for RetainIQ. "
            "Translate the user's query into a JSON object matching this schema:\n"
            "- segment: 'Champions' | 'Potential VIP' | 'High Value At Risk' | "
            "'Needs Attention' | 'Low Value Risk' | 'Standard / Casual' | 'All' | null\n"
            "- churn_tier: 'Low' (<35%) | 'Medium' (35%-50%) | "
            "'High' (>=50%) | 'All' | null\n"
            "- min_churn: float (0.0 to 100.0) or null\n"
            "- max_churn: float (0.0 to 100.0) or null\n"
            "- min_clv: float or null\n"
            "- max_clv: float or null\n"
            "- min_recency: float (days) or null\n"
            "- max_recency: float (days) or null\n"
            "- min_frequency: int or null\n"
            "- max_frequency: int or null\n"
            "- explanation: concise one-sentence description of filters applied\n\n"
            "Return ONLY raw JSON with these exact keys. No markdown."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query.strip()}
        ]

        raw_output = self._call_groq(
            messages,
            temperature=0.1,
            max_tokens=250
        )

        if raw_output:
            try:
                cleaned = (
                    raw_output.replace("```json", "")
                    .replace("```", "")
                    .strip()
                )
                parsed = json.loads(cleaned)

                if isinstance(parsed, dict):
                    return parsed

            except (json.JSONDecodeError, TypeError) as e:
                logger.error("Failed to parse Groq filter JSON: %s", e)

        return self._fallback_filter_parser(query)

    def _fallback_filter_parser(self, query: str) -> Dict[str, Any]:
        """Deterministic keyword-based parser used when Groq is unavailable."""

        import re

        q = query.lower()

        res = {
            "segment": None,
            "churn_tier": None,
            "min_churn": None,
            "max_churn": None,
            "min_clv": None,
            "max_clv": None,
            "min_recency": None,
            "max_recency": None,
            "min_frequency": None,
            "max_frequency": None,
            "explanation": f"Matched filters based on keywords in '{query}'."
        }

        if "champion" in q:
            res["segment"] = "Champions"
        elif "high value at risk" in q or (
            "high value" in q and
            any(word in q for word in ["risk", "leave", "churn"])
        ):
            res["segment"] = "High Value At Risk"
        elif "potential vip" in q or "vip" in q:
            res["segment"] = "Potential VIP"
        elif "needs attention" in q or "attention" in q:
            res["segment"] = "Needs Attention"
        elif "low value" in q:
            res["segment"] = "Low Value Risk"

        if "high risk" in q or "likely to leave" in q:
            res["churn_tier"] = "High"
        elif "low risk" in q:
            res["churn_tier"] = "Low"
        elif "medium risk" in q:
            res["churn_tier"] = "Medium"

        clv_match = re.search(
            r'(?:clv|spend|spent|revenue|value)'
            r'(?:\s*(?:>|>=|over|above|min|minimum|of))\s*\$?(\d+)',
            q
        )

        if clv_match:
            res["min_clv"] = float(clv_match.group(1))

        rec_match = re.search(
            r'(\d+)\s*(days?|months?)'
            r'(?:\s*(?:inactive|no purchase|without purchase|ago))',
            q
        )

        if rec_match:
            val = float(rec_match.group(1))

            if "month" in rec_match.group(2):
                val *= 30

            res["min_recency"] = val

        return res

    def analyze_customer(
        self,
        customer_id: str,
        features: Dict[str, Any],
        prediction: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze an individual customer's retention profile."""

        clv = float(prediction.get("predicted_clv", 0.0))
        churn = float(prediction.get("churn_probability", 0.0))
        segment = prediction.get(
            "customer_segment",
            "Standard / Casual"
        )
        action = prediction.get("recommended_action", "Engagement")

        recency = float(features.get("recency_days", 0.0) or 0.0)
        freq = int(features.get("frequency", 0) or 0)
        spend = float(features.get("monetary_value", 0.0) or 0.0)

        aov = float(
            features.get(
                "avg_order_value",
                spend / max(freq, 1)
            ) or 0.0
        )

        tenure = float(features.get("tenure_days", 0.0) or 0.0)
        diversity = int(features.get("product_diversity", 1) or 1)
        discount_dep = float(
            features.get("discount_dependency", 0.0) or 0.0
        )
        interval = float(
            features.get("avg_purchase_interval_days", 30.0) or 30.0
        )

        prompt_data = (
            f"Customer ID: {customer_id}\n"
            f"Customer Segment: {segment}\n"
            f"Predicted 6-Month CLV: ${clv:,.2f}\n"
            f"Predicted Churn Probability: {churn:.1f}%\n"
            f"Recommended Strategy: {action}\n"
            f"Days Since Last Purchase: {recency:.0f} days\n"
            f"Lifetime Frequency: {freq} orders\n"
            f"Total Historical Spend: ${spend:,.2f}\n"
            f"Average Order Value: ${aov:,.2f}\n"
            f"Average Purchase Interval: {interval:.1f} days\n"
            f"Tenure: {tenure:.0f} days\n"
            f"Product Diversity: {diversity} distinct categories\n"
            f"Discount Dependency: {discount_dep:.2f}\n"
        )

        system_prompt = (
            "You are RetainIQ's expert Customer Retention AI analyst. "
            "Analyze the provided customer retention profile. "
            "Every number and conclusion must match the supplied data. "
            "Do not invent or contradict numbers.\n\n"
            "Respond ONLY with a valid JSON object:\n"
            "{\n"
            '  "executive_summary": "2-sentence diagnosis",\n'
            '  "key_drivers": ["Observation 1", "Observation 2", "Observation 3"],\n'
            '  "churn_risk_level": "Critical | Elevated | Moderate | Low",\n'
            '  "retention_tactics": ["Tactic 1", "Tactic 2"],\n'
            '  "channel_strategy": "Recommended outreach channel and tone",\n'
            '  "data_validation": "Confirmed matches input telemetry"\n'
            "}\n"
            "Return raw JSON only."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt_data}
        ]

        raw_output = self._call_groq(
            messages,
            temperature=0.1,
            max_tokens=400
        )

        if raw_output:
            try:
                cleaned = (
                    raw_output.replace("```json", "")
                    .replace("```", "")
                    .strip()
                )
                result = json.loads(cleaned)

                if isinstance(result, dict):
                    return result

            except (json.JSONDecodeError, TypeError) as e:
                logger.error("Failed to parse Groq analysis JSON: %s", e)

        # Deterministic fallback analysis
        risk_level = (
            "Critical" if churn >= 50 and clv >= 500
            else "Elevated" if churn >= 50
            else "Moderate" if churn >= 35
            else "Low"
        )

        ratio = round(recency / max(interval, 1.0), 1)

        return {
            "executive_summary": (
                f"Customer {customer_id} is classified as {segment} "
                f"with a projected CLV of ${clv:,.2f} and a churn risk "
                f"of {churn:.1f}%. Their last purchase was "
                f"{recency:.0f} days ago ({ratio}x their typical "
                f"{interval:.0f}-day interval)."
            ),
            "key_drivers": [
                f"Lapse gap: {recency:.0f} days inactive vs average "
                f"purchase interval of {interval:.0f} days.",
                f"Historical value: ${spend:,.2f} spent over {freq} "
                f"orders (AOV: ${aov:,.2f}).",
                f"Promotional behavior: {discount_dep * 100:.0f}% "
                f"discount dependency indicates "
                f"{'high discount sensitivity' if discount_dep > 0.4 else 'lower discount sensitivity'}."
            ],
            "churn_risk_level": risk_level,
            "retention_tactics": [
                f"Deploy {action} aligned with their historical "
                f"order frequency of {freq} orders.",
                (
                    "Provide targeted margin-safe incentive."
                    if discount_dep > 0.4
                    else "Offer exclusive non-discount VIP recognition."
                )
            ],
            "channel_strategy": (
                f"Outreach via "
                f"{'VIP Phone / Direct Account Rep' if clv >= 500 else 'Personalized Automated Email'} "
                f"with emphasis on "
                f"{'value incentives' if discount_dep > 0.4 else 'exclusive product updates'}."
            ),
            "data_validation": (
                "Grounded and verified against customer telemetry."
            )
        }

    def analyze_cohort(
        self,
        summary_metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate executive retention insights for a customer cohort."""

        tot = int(summary_metrics.get("total_customers", 0))
        tot_clv = float(
            summary_metrics.get("total_predicted_clv", 0.0)
        )
        avg_churn = float(
            summary_metrics.get("avg_churn_risk", 0.0)
        )
        high_risk_cnt = int(
            summary_metrics.get("high_risk_count", 0)
        )
        high_risk_rev = float(
            summary_metrics.get("high_risk_revenue", 0.0)
        )

        if tot == 0:
            return {
                "headline": "Portfolio Awaiting Customer Data",
                "executive_brief": (
                    "Upload a customer dataset to generate "
                    "retention insights."
                ),
                "action_items": []
            }

        prompt_text = (
            f"Portfolio Summary:\n"
            f"Total Customers: {tot:,}\n"
            f"Projected 6-Month Revenue: ${tot_clv:,.2f}\n"
            f"Average Portfolio Churn Risk: {avg_churn:.1f}%\n"
            f"High-Value Customers at Risk: {high_risk_cnt:,}\n"
            f"High-Value Revenue at Risk: ${high_risk_rev:,.2f}\n"
        )

        system_prompt = (
            "You are RetainIQ's Chief Customer Officer AI. "
            "Create an executive retention briefing strictly matching "
            "the supplied numbers.\n"
            "Respond ONLY with a JSON object:\n"
            "{\n"
            '  "headline": "Concise impactful headline",\n'
            '  "executive_brief": "2-3 sentences summarizing portfolio health",\n'
            '  "strategic_priorities": ["Priority 1", "Priority 2", "Priority 3"]\n'
            "}\n"
            "Return raw JSON only."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt_text}
        ]

        raw_output = self._call_groq(
            messages,
            temperature=0.1,
            max_tokens=350
        )

        if raw_output:
            try:
                cleaned = (
                    raw_output.replace("```json", "")
                    .replace("```", "")
                    .strip()
                )
                result = json.loads(cleaned)

                if isinstance(result, dict):
                    return result

            except (json.JSONDecodeError, TypeError) as e:
                logger.error("Failed to parse Groq cohort JSON: %s", e)

        # Deterministic fallback
        risk_pct = round(
            (high_risk_rev / max(tot_clv, 1.0)) * 100,
            1
        )

        return {
            "headline": (
                f"${high_risk_rev:,.0f} Revenue Protection Priority"
            ),
            "executive_brief": (
                f"The portfolio comprises {tot:,} scored accounts "
                f"generating an estimated ${tot_clv:,.2f} over the next "
                f"6 months with an average churn risk of {avg_churn:.1f}%. "
                f"Notably, {high_risk_cnt:,} valuable customers represent "
                f"${high_risk_rev:,.2f} ({risk_pct}% of total pipeline) "
                f"at immediate risk."
            ),
            "strategic_priorities": [
                f"Mobilize high-touch retention support for "
                f"{high_risk_cnt:,} accounts representing "
                f"${high_risk_rev:,.2f} in endangered CLV.",
                f"Optimize automated re-engagement for cohorts nearing "
                f"the {avg_churn:.1f}% average churn threshold.",
                "Reserve discounts for high-discount-dependency accounts."
            ]
        }


def get_groq_service() -> GroqService:
    return GroqService.get_instance()
