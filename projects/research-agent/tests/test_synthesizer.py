from unittest.mock import patch

from langchain_core.messages import AIMessage

from app.agent.synthesizer import synthesize


def test_synthesizer():
    with patch("app.agent.synthesizer.llm") as MockLLm:
        MockLLm.invoke.return_value = AIMessage(content='断言')
        result = synthesize("q", {'task_1': '231'}, {'task_1': 'qew'})
        assert result is '断言'
        MockLLm.invoke.assert_called_once()
        messages = MockLLm.invoke.call_args.args[0]
        assert messages[0][0] == "system" and messages[1][0] == "human"
        system_text, human_text = messages[0][1], messages[1][1]
        assert "<sources>" in human_text
        assert "<task_result>" in human_text
        assert "</sources>" in human_text
        assert "</task_result>" in human_text
