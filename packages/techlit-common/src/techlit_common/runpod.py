from dataclasses import dataclass, field
from typing import Protocol

RunPodAction = str


@dataclass(slots=True)
class FakeRunPodGateway:
    """Deterministic gateway used by tests and local development."""

    calls: list[RunPodAction] = field(default_factory=list)
    active_pods: list[str] = field(default_factory=list)

    def create_pod(self, *, template_id: str, name: str | None = None) -> str:
        self.calls.append("create_pod")
        pod_id = f"pod-{len(self.calls)}"
        self.active_pods.append(pod_id)
        return pod_id

    def start_pod(self, pod_id: str) -> None:
        self.calls.append("start_pod")
        if pod_id not in self.active_pods:
            self.active_pods.append(pod_id)

    def delete_pod(self, pod_id: str) -> None:
        self.calls.append("delete_pod")
        if pod_id in self.active_pods:
            self.active_pods.remove(pod_id)


class RunPodGateway(Protocol):
    def create_pod(self, *, template_id: str, name: str | None = None) -> str: ...

    def start_pod(self, pod_id: str) -> None: ...

    def delete_pod(self, pod_id: str) -> None: ...


@dataclass(frozen=True, slots=True)
class ManagedTemplatePolicy:
    template_id: str = "bii5d425kp"
    inactivity_cleanup_minutes: int = 20

    def __post_init__(self) -> None:
        if not self.template_id:
            raise ValueError("RUNPOD_TEMPLATE_ID is required.")
        if self.inactivity_cleanup_minutes <= 0:
            raise ValueError("Inactivity cleanup must be positive.")
