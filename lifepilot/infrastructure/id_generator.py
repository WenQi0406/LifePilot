from uuid import UUID, uuid4


class Uuid4Generator:
    # 使用标准 UUID v4 生成新的内部对象标识。
    def new_id(self) -> UUID:
        return uuid4()
