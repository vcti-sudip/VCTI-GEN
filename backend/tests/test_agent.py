from app.agents.graph import run_agent


def test_run_agent_handles_weather_query():
    result = run_agent("What is the weather in Bangalore?")

    assert isinstance(result, dict)
    assert result["answer"]
    assert result["tools_used"]
    assert any(tool["name"] == "get_weather" for tool in result["tools_used"])


def test_run_agent_supports_no_tool_response():
    result = run_agent("Hello there, how are you?")

    assert isinstance(result, dict)
    assert result["answer"]
    assert result["tools_used"] == []
