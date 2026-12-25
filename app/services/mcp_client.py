
import json

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.config import settings


async def call_mcp_tool(
    token: str,
    tool_name: str,
    arguments: dict
):
    """
    Connects to the authenticated MCP server and executes a tool.
    """

    if not token:
        raise ValueError("Authentication token is required.")

    if not tool_name:
        raise ValueError("Tool name is required.")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        settings.mcp_server_url,
        headers=headers
    ) as (read_stream, write_stream, _):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            result = await session.call_tool(
                tool_name,
                arguments=arguments
            )

            if result.isError:
                error_messages = [
                    item.text
                    for item in result.content
                    if hasattr(item, "text")
                ]

                raise RuntimeError(
                    "; ".join(error_messages)
                    or f"MCP tool '{tool_name}' failed."
                )

            if result.structuredContent is not None:
                return result.structuredContent

            response = []

            for item in result.content:
                if hasattr(item, "text"):
                    text = item.text

                    try:
                        response.append(json.loads(text))
                    except (json.JSONDecodeError, TypeError):
                        response.append(text)

            if len(response) == 1:
                return response[0]

            return response
