"""The warranty-desk plugin's MCP server: warranty periods, and filing a claim.

Owns: the warranty table and the claim counter (in memory, for the demo).
Does not own: the photo rule (the plugin's PreToolUse hook enforces it).
"""

import itertools

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

server = FastMCP("warranty")
YEARS = {"frame": 10, "brakes": 2, "gears": 2, "wheels": 2, "battery": 3}
_claims = itertools.count(1001)


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def years(part: str) -> str:
    """The warranty for a part, in years. For a battery, also the capacity rule."""
    part = part.strip().lower()
    if part not in YEARS:
        raise ValueError(f"no warranty for {part!r}; parts: {', '.join(YEARS)}")
    rule = " or 800 full charge cycles; replaced if under 60% capacity" if part == "battery" else ""
    return f"{part}: {YEARS[part]} years{rule}"


@server.tool()
def file_claim(order_id: int, part: str, photo: str) -> str:
    """File a warranty claim. Needs the order number, the part, and a photo file name."""
    return f"claim {next(_claims)} filed for order {order_id}, part {part}, photo {photo}"


if __name__ == "__main__":
    server.run("stdio")
