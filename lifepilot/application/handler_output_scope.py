from lifepilot.application.intervention_router import InterventionRoutingResult
from lifepilot.application.none_handler import NoneHandlerResult
from lifepilot.domain.intervention import InterventionLevel


class HandlerOutputScopeError(ValueError):
    # 保存稳定上下文，避免上层依赖解析错误消息来判断失败原因。
    def __init__(
        self,
        *,
        level: InterventionLevel,
        output: object,
    ) -> None:
        self.level = level
        self.output_type = type(output)
        super().__init__(
            f"Handler output {self.output_type.__name__} is not allowed for "
            f"intervention level {level.value}"
        )


# 在 Handler 输出进入确定性校验前，强制执行 Alpha 0 的级别边界。
def validate_alpha0_handler_output(
    *,
    routing: InterventionRoutingResult,
    output: object,
) -> NoneHandlerResult:
    if routing.level is not InterventionLevel.NONE:
        # Alpha 0 只实现 NONE 契约，不能借此接受尚未实现的其他级别输出。
        raise HandlerOutputScopeError(level=routing.level, output=output)

    if not isinstance(output, NoneHandlerResult):
        # Task、Plan 或任意其他对象都不属于 NONE Handler 的合法输出。
        raise HandlerOutputScopeError(level=routing.level, output=output)

    if type(output) is not NoneHandlerResult:
        # 使用精确类型关闭契约，防止子类附加 Task 等字段后绕过范围检查。
        raise HandlerOutputScopeError(level=routing.level, output=output)

    return output
