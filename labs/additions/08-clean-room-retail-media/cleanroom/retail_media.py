"""Retail media economics on top of clean-room outputs: ROAS vs incremental ROAS (iROAS).

Platform-reported ROAS credits every exposed buyer's spend to the campaign; iROAS credits only the
buyers above the control-group baseline. The gap is what an SA should surface when a brand compares
retail media networks (Amazon Ads, Criteo, Citrus/Epsilon, Tesco/Dunnhumby, Boots…).
"""


def media_plan_summary(lift_row: dict, spend_gbp: float) -> dict:
    buyers = lift_row["exposed_buyers"]
    avg_basket = lift_row["exposed_revenue_gbp"] / buyers if buyers else 0.0
    incremental_revenue = lift_row["incremental_buyers"] * avg_basket
    return {
        "spend_gbp": spend_gbp,
        "attributed_revenue_gbp": round(lift_row["exposed_revenue_gbp"], 2),
        "incremental_revenue_gbp": round(incremental_revenue, 2),
        "platform_roas": round(lift_row["exposed_revenue_gbp"] / spend_gbp, 2),
        "iroas": round(incremental_revenue / spend_gbp, 2),
        "share_of_credit_that_is_incremental": round(lift_row["incremental_buyers"] / buyers, 3) if buyers else 0.0,
    }
