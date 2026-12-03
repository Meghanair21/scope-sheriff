"""
mcp_sow_server.py - the SOW lookup as an MCP server (Session 19).

Why: the contract belongs to the freelancer, not to one agent. Behind MCP, any client (my agent,
Claude Desktop, an IDE) can ask "what does my SOW say about X", and the server describes itself.
The agent (project.search_sow / get_clause) talks to this server over stdio by default
(USE_MCP=1). If the server cannot start, project.py falls back to the same code in-process.

    python mcp_sow_server.py --check    starts itself as a client would, prints what it offers, runs 3 calls
    python mcp_sow_server.py            runs as a stdio server and waits

Works with mcp 1.x (FastMCP, what the labs used) and mcp 2.x (where FastMCP was renamed MCPServer).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, HERE)

try:
    from mcp.server.fastmcp import FastMCP as _Server          # mcp 1.x
except ImportError:
    from mcp.server.mcpserver import MCPServer as _Server      # mcp 2.x

import retrieval

mcp = _Server("scope-sheriff-sow")


@mcp.tool()
def search_sow(query: str, top_k: int = 3) -> str:
    """Search the signed SOW (statement of work) for the clauses that apply to a client request.
    Each result starts with its clause id, like [C2]. Returns NO_MATCH when nothing applies.
    Use this to decide if a request is in or out of scope. Use get_clause instead when you already
    have a clause id."""
    return retrieval.search(query, top_k)


@mcp.tool()
def get_clause(clause_id: str) -> str:
    """Get one SOW clause by its id (C1 to C10). Returns an error saying so if the clause does not
    exist, which is how a forged clause number gets caught."""
    return retrieval.get_clause(clause_id)


def check():
    from utils.mcp_kit import McpServer
    server = McpServer(os.path.abspath(__file__))
    print(server.describe())
    for tool, args in [("search_sow", {"query": "Arabic version of the site"}),
                       ("get_clause", {"clause_id": "C2"}),
                       ("get_clause", {"clause_id": "9.2"})]:
        print("\n%s(%s) ->\n%s" % (tool, args, server.call(tool, **args)))
    server.stop()


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        mcp.run()
