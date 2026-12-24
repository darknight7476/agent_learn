from enum import Enum
from pydantic import BaseModel, Field, model_validator


class NextAction(str, Enum):
    CONTINUE = "continue"
    REPLAN = "replan"
    RETRY = "retry"
    FINISH = "finish"


class ReflectionResult(BaseModel):
    score: int = Field(ge=0, le=100)
    is_sufficient: bool
    missing_information: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    next_action: NextAction

    # 加一个 @model_validator(mode="after") 一致性校验：
    @model_validator(mode='after')
    def validate_consistency(self):
        if self.next_action == NextAction.FINISH:
            if not self.is_sufficient:
                raise ValueError("信息不充足")
            if self.score < 75:
                raise ValueError("未达到阈值")
            if self.missing_information:
                raise ValueError("仍有待办未完成")
        if self.next_action == NextAction.CONTINUE:
            if self.is_sufficient:
                raise ValueError("信息已充足时不能 continue")
            if not (self.missing_information or self.issues or self.suggestions):
                raise ValueError("缺少下一步改进方向")
        if self.next_action == NextAction.RETRY or self.next_action == NextAction.REPLAN:
            if self.is_sufficient:
                raise ValueError("信息已充足不用重试")
            if self.score >= 75:
                raise ValueError("已达阈值不用重试")

        return self
