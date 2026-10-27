from uuid import UUID

from lifepilot.application.ports.id_generator import IdGenerator
from lifepilot.infrastructure.id_generator import Uuid4Generator

FIXED_ID = UUID("00000000-0000-4000-8000-000000000001")


class FixedIdGenerator:
    # 保存测试预先指定的内部对象标识。
    def __init__(self, object_id: UUID) -> None:
        self._object_id = object_id

    # 每次返回测试指定的同一标识，使结果可以稳定断言。
    def new_id(self) -> UUID:
        return self._object_id


# 验证固定生成器无需继承 Protocol 也能满足接口。
def test_fixed_id_generator_matches_port() -> None:
    generator: IdGenerator = FixedIdGenerator(FIXED_ID)

    assert generator.new_id() == FIXED_ID


# 验证真实生成器连续返回不同的 UUID v4。
def test_uuid4_generator_returns_distinct_version_four_ids() -> None:
    generator: IdGenerator = Uuid4Generator()

    first_id = generator.new_id()
    second_id = generator.new_id()

    assert isinstance(first_id, UUID)
    assert isinstance(second_id, UUID)
    assert first_id.version == 4
    assert second_id.version == 4
    assert first_id != second_id
