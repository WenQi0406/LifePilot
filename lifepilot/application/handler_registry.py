from collections.abc import Mapping
from typing import Generic, Protocol, TypeVar

from lifepilot.application.intervention_router import InterventionRoutingResult
from lifepilot.application.none_handler import NoneHandlerResult, handle_alpha0_none
from lifepilot.domain.event import Event
from lifepilot.domain.intervention import InterventionLevel


# Alpha 0 Event Handler 使用统一调用形状，Registry 无需了解具体业务实现。
class Alpha0EventHandler(Protocol):
    def __call__(
        self,
        *,
        candidate: Event,
        routing: InterventionRoutingResult,
    ) -> NoneHandlerResult: ...


HandlerType = TypeVar("HandlerType")


class HandlerNotConfiguredError(LookupError):
    # 保存缺失级别，便于 application 和测试进行稳定判断。
    def __init__(self, level: InterventionLevel) -> None:
        self.level = level
        super().__init__(f"No handler configured for intervention level: {level.value}")


class HandlerRegistry(Generic[HandlerType]):
    # Registry 只负责固定映射，不执行 Handler 或选择替代级别。
    def __init__(self, handlers: Mapping[InterventionLevel, HandlerType]) -> None:
        # 复制配置，避免调用方后续修改原字典而静默改变路由行为。
        self._handlers = dict(handlers)

    def get(self, level: InterventionLevel) -> HandlerType:
        try:
            return self._handlers[level]
        except KeyError as error:
            # 缺少映射是配置错误，不能回退到 NONE 或任意其他 Handler。
            raise HandlerNotConfiguredError(level) from error


# Alpha 0 只可能产生 NONE 路由，因此当前工厂只注册已实现的处理器。
def build_alpha0_handler_registry() -> HandlerRegistry[Alpha0EventHandler]:
    return HandlerRegistry({InterventionLevel.NONE: handle_alpha0_none})
