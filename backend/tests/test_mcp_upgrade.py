import asyncio
from cvscreen.mcp_client import mcp_session, call_tool

def test_training_mcp():
    async def example():
        async with mcp_session() as session:
            tools = (await session.list_tools()).tools
            assert {"suggere_formation","liste_competences_requises"} <= {t.name for t in tools}
            data = await call_tool(session,"suggere_formation",{"competence_manquante":"Apache Spark"})
            assert data["success"] and "Spark" in data["formation"]
            unknown = await call_tool(session,"liste_competences_requises",{"job_id":"not_a_real_job"})
            assert unknown["success"] is False
    asyncio.run(example())
