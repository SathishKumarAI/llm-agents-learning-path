"""What a model call cost, from the dated price table in config.PRICES.

Owns: price_of() and cost_usd(). A model with no row has no cost (None); a price is never guessed.
Does not own: the prices themselves (config.PRICES) or where a cost is shown (CLI /cost, web).
"""

from agentkit import config


def price_of(model_name: str) -> config.Price | None:
    """The row for this model. The longest prefix wins, so a specific row beats a general one."""
    rows = [prefix for prefix in config.PRICES if model_name.startswith(prefix)]
    return config.PRICES[max(rows, key=len)] if rows else None


def cost_usd(model_name: str, tokens_in: int, tokens_out: int) -> float | None:
    """USD for these tokens, or None if the model has no checked price."""
    price = price_of(model_name)
    if price is None:
        return None
    return (tokens_in * price.per_in + tokens_out * price.per_out) / 1_000_000
