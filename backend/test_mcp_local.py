import asyncio

from cvscreen.mcp_client import get_mcp_tools


async def main():

    print("\n=== MCP TOOL DISCOVERY ===")

    tools = await get_mcp_tools()

    for tool in tools:
        print(f"Tool: {tool.name}")
        print(f"Description: {tool.description}")
        print("-" * 50)

    tool_map = {
        tool.name: tool
        for tool in tools
    }

    print("\n=== TRAINING TOOL TEST ===")

    training = await tool_map[
        "suggere_formation"
    ].ainvoke({
        "competence_manquante": "Apache Spark"
    })

    print(training)

    print("\n=== JOB REQUIREMENTS TEST ===")

    job = await tool_map[
        "liste_competences_requises"
    ].ainvoke({
        "job_id": 2
    })

    print(job)

    print("\n=== UNKNOWN JOB TEST ===")

    unknown = await tool_map[
        "liste_competences_requises"
    ].ainvoke({
        "job_id": 999999
    })

    print(unknown)

    print("\n=== MCP TEST COMPLETED ===")


if __name__ == "__main__":
    asyncio.run(main())