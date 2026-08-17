class QoSProfile:
    def __init__(self, depth: int = 10) -> None:
        self.depth = depth
        self.durability = None
        self.reliability = None


class ReliabilityPolicy:
    RELIABLE = object()
    BEST_EFFORT = object()


class DurabilityPolicy:
    TRANSIENT_LOCAL = object()
    VOLATILE = object()
