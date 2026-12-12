"""Campus Mart stock MCP server. FastMCP turns a Python function into a tool
with @mcp.tool(); the function's docstring becomes the tool description."""
import re

try:                                   # mcp 1.x (course environment)
    from mcp.server.fastmcp import FastMCP
except ImportError:                    # mcp 2.x
    from mcp.server.mcpserver import MCPServer as FastMCP

mcp = FastMCP("stock_server")

STOCK = {
    "milk": {"size": "1 litre", "qty": 24, "price": 280},
    "rice": {"size": "5 kg", "qty": 0, "price": 1650},
    "eggs": {"size": "1 dozen", "qty": 40, "price": 420},
    "cooking oil": {"size": "1 litre", "qty": 15, "price": 610},
    "bread": {"size": "large loaf", "qty": 30, "price": 180},
    "tea": {"size": "500 g", "qty": 8, "price": 950},
}


@mcp.tool()
def check_stock(item: str) -> dict:
    """Check whether a Campus Mart product is in stock and get its live price in Rs.
    Use for any question about availability, quantity or price of a product."""
    # TODO 4
    query = item.lower()
    for name, info in STOCK.items():
        # word-boundary match, so "price" does not match "rice"
        if re.search(rf"\b{re.escape(name)}\b", query):
            return {
                "item": name,
                "size": info["size"],
                "in_stock": info["qty"] > 0,
                "quantity": info["qty"],
                "price_rs": info["price"],
            }
    return {"error": "Item not found", "available_items": list(STOCK)}


if __name__ == "__main__":
    mcp.run()
