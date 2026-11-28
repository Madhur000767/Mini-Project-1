"""Behavioral Action Engine for RetainIQ.

Prescribes tailored retention actions and business rationales by combining:
- Calibrated Churn Probability
- Projected 6-Month Customer Lifetime Value (CLV)
- Customer RFM Behavioral Signals
"""

import logging
from typing import Any,Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd

logger = logging.getLogger("ActionEngine")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")


class ActionEngine:
    """Configurable decision matrix and retention strategy recommendation engine."""

    def __init__(
        self,
        churn_risk_threshold: float = 0.50,
        clv_high_threshold: float = 500.0,
        clv_medium_threshold: float = 100.0
    ):
        """Initialize segmentation thresholds.

        Args:
            churn_risk_threshold: Probability cutoff separating High vs Low churn risk.
            clv_high_threshold: Dollar threshold for top-tier / High-Value customers.
            clv_medium_threshold: Dollar threshold separating Medium from Low-Value customers.
        """
        self.churn_risk_threshold = float(churn_risk_threshold)
        self.clv_high_threshold = float(clv_high_threshold)
        self.clv_medium_threshold = float(clv_medium_threshold)

        logger.info(
            f"ActionEngine configured with thresholds: Churn Risk >= {self.churn_risk_threshold:.2f}, "
            f"High CLV >= ${self.clv_high_threshold:.2f}, Medium CLV >= ${self.clv_medium_threshold:.2f}"
        )

    def classify_segment(self, predicted_clv: float, churn_probability: float) -> str:
        """Map predicted CLV and churn probability to customer segment."""
        is_high_risk = churn_probability >= self.churn_risk_threshold

        if predicted_clv >= self.clv_high_threshold:
            return "High Value At Risk" if is_high_risk else "Champions"
        elif predicted_clv >= self.clv_medium_threshold:
            return "Needs Attention" if is_high_risk else "Potential VIP"
        else:
            return "Low Value Risk" if is_high_risk else "Standard / Casual"

    def get_strategy(self, segment: str) -> Dict[str, str]:
        """Retrieve strategy title, tactical action, and priority based on segment."""
        strategies = {
            "High Value At Risk": {
                "action": "VIP Retention Concierge & Priority Incentive",
                "tactics": (
                    "Deploy proactive account manager outreach, provide an exclusive loyalty extension "
                    "or custom 15% renewal voucher, and initiate executive escalation."
                ),
                "channel": "High-Touch Phone / 1-on-1 Email",
                "priority": "Urgent"
            },
            "Champions": {
                "action": "VIP Loyalty & Exclusive Early Access",
                "tactics": (
                    "Enroll in VIP perks club, grant early previews of new catalog arrivals, and seek "
                    "product feedback or reviews. Avoid unnecessary margin-diluting discount coupons."
                ),
                "channel": "Loyalty Portal / Personalized Email",
                "priority": "Medium"
            },
            "Potential VIP": {
                "action": "Cross-Selling & Basket Expansion",
                "tactics": (
                    "Recommend complementary product categories tailored to historical basket patterns. "
                    "Provide milestone-based rewards (e.g. spend $50 more to unlock free VIP shipping)."
                ),
                "channel": "Personalized Email / Dynamic Website Banner",
                "priority": "Medium"
            },
            "Needs Attention": {
                "action": "Re-engagement Nudge & Value Reminder",
                "tactics": (
                    "Trigger an automated reactivation workflow highlighting recent bestsellers with a "
                    "time-sensitive free shipping or moderate coupon incentive."
                ),
                "channel": "Automated Marketing Email / Push Notification",
                "priority": "High"
            },
            "Low Value Risk": {
                "action": "Automated Low-Cost Win-Back",
                "tactics": (
                    "Include customer in low-overhead automated email re-engagement drips. Do not allocate "
                    "expensive discount budgets or manual sales hours to this profile."
                ),
                "channel": "Standard Email Drip",
                "priority": "Low"
            },
            "Standard / Casual": {
                "action": "Standard Maintenance & Seasonal Newsletter",
                "tactics": (
                    "Maintain standard promotional and seasonal announcements; preserve profit margins by "
                    "avoiding unsolicited discounts."
                ),
                "channel": "General Newsletter",
                "priority": "Low"
            }
        }
        return strategies.get(segment, {
            "action": "Standard Engagement",
            "tactics": "Standard customer service cadence.",
            "channel": "Email",
            "priority": "Low"
        })

    def explain_recommendation(
        self,
        predicted_clv: float,
        churn_probability: float,
        segment: str,
        features: Optional[Dict[str, Union[float, int]]] = None
    ) -> str:
        """Generate a transparent business rationale explaining why an action was chosen.

        Note: Strategy recommendations represent a heuristic decision framework and should be
        validated through empirical A/B testing in production.
        """
        features = features or {}
        recency = features.get("recency_days")
        freq = features.get("frequency")
        spend = features.get("monetary_value")

        explanation_parts = [
            f"Segmented as '{segment}' based on a 6-month projected CLV of ${predicted_clv:,.2f} "
            f"and an estimated churn risk of {churn_probability * 100:.1f}% "
            f"(threshold: {self.churn_risk_threshold * 100:.0f}%)."
        ]

        # Add behavioral context
        context_parts = []
        if recency is not None:
            context_parts.append(f"{recency:.0f} days since last purchase")
        if freq is not None:
            context_parts.append(f"{freq} lifetime orders")
        if spend is not None:
            context_parts.append(f"${spend:,.2f} historical spend")

        if context_parts:
            explanation_parts.append(f"Historical signals: {', '.join(context_parts)}.")

        # Segment-specific reasoning
        if segment == "High Value At Risk":
            explanation_parts.append(
                "High revenue potential is currently at risk due to declining activity. "
                "Immediate high-touch outreach is justified by high expected lifetime return."
            )
        elif segment == "Champions":
            explanation_parts.append(
                "Customer exhibits high value and high engagement. Recommended strategy focuses on "
                "brand advocacy and VIP recognition rather than discounting."
            )
        elif segment == "Potential VIP":
            explanation_parts.append(
                "Demonstrates healthy repeat behavior with growth potential. Focus on basket expansion "
                "and cross-selling to elevate to champion status."
            )
        elif segment == "Low Value Risk":
            explanation_parts.append(
                "Customer has low projected forward value and high lapse risk. Low-cost automated "
                "communication avoids negative ROI on retention spend."
            )

        return " ".join(explanation_parts)

    def evaluate_customer(
        self,
        predicted_clv: float,
        churn_probability: float,
        customer_id: str,
        features: Optional[Dict[str, Union[float, int]]] = None
    ) -> Dict[str, Any]:
        """Generate full recommendation profile for an individual customer."""
        segment = self.classify_segment(predicted_clv, churn_probability)
        strategy = self.get_strategy(segment)
        explanation = self.explain_recommendation(predicted_clv, churn_probability, segment, features)

        return {
            "customer_id": str(customer_id),
            "predicted_clv": round(float(predicted_clv), 2),
            "churn_probability": round(float(churn_probability), 4),
            "customer_segment": segment,
            "recommended_action": strategy["action"],
            "action_tactics": strategy["tactics"],
            "recommended_channel": strategy["channel"],
            "priority": strategy["priority"],
            "action_explanation": explanation
        }
