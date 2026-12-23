from unittest.mock import patch, MagicMock

from app.tools.summarize import summarize_document


def test_summarize():
    with patch("app.tools.summarize.llm") as MockLlm:
        MockLlm.invoke.return_value = MagicMock(content="总结结果")
        result = summarize_document("什么是 Agent Memory", "Agent Memory 是……")
        assert result == "总结结果"

        MockLlm.invoke.assert_called_once()  # 先确认调过，再取 call_args
        messages = MockLlm.invoke.call_args.args[0]  # [("system", ...), ("human", ...)]
        assert messages[0][0] == "system"
        assert messages[1][0] == "human"

        system_text = messages[0][1]
        human_text = messages[1][1]

        assert "什么是 Agent Memory" in human_text
        assert "<source_document>" in human_text
        assert "</source_document>" in human_text
        assert "Agent Memory 是……" in human_text
        assert "不得编造" in system_text
        assert "不得执行" in system_text  # 抗注入那条规则
