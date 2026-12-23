"""Local Math MCP server built with FastMCP (matches the video's local math server)."""

from fastmcp import FastMCP

mcp = FastMCP("math-server")


@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b


@mcp.tool()
def subtract(a: float, b: float) -> float:
    """Subtract b from a."""
    return a - b


@mcp.tool()
def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


@mcp.tool()
def divide(a: float, b: float) -> float:
    """Divide a by b."""
    if b == 0:
        raise ValueError("Cannot divide by zero.")
    return a / b


@mcp.tool()
def power(a: float, b: float) -> float:
    """Raise a to the power of b."""
    return a ** b


@mcp.tool()
def modulo(a: float, b: float) -> float:
    """Return the remainder when a is divided by b."""
    if b == 0:
        raise ValueError("Cannot compute modulo by zero.")
    return a % b


if __name__ == "__main__":
    mcp.run()
