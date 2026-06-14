"""
Port interfaces (dependency inversion boundary).
Infrastructure implementations depend on these; the domain never imports infrastructure.
"""
from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities import Approval, AuditEntry, Finding, Report, Scan
from app.domain.value_objects import FindingStatus, ScanStatus, ScanType


class ScanRepository(ABC):
    @abstractmethod
    async def save(self, scan: Scan) -> Scan: ...

    @abstractmethod
    async def get_by_id(self, scan_id: UUID, tenant_id: UUID) -> Scan | None: ...

    @abstractmethod
    async def get_by_hash(self, input_hash: str, tenant_id: UUID) -> Scan | None: ...

    @abstractmethod
    async def list_by_tenant(
        self,
        tenant_id: UUID,
        *,
        status: ScanStatus | None = None,
        scan_type: ScanType | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Scan], int]: ...

    @abstractmethod
    async def update_status(self, scan: Scan) -> None: ...


class FindingRepository(ABC):
    @abstractmethod
    async def save_bulk(self, findings: list[Finding]) -> list[Finding]: ...

    @abstractmethod
    async def get_by_id(self, finding_id: UUID, tenant_id: UUID) -> Finding | None: ...

    @abstractmethod
    async def list_by_scan(self, scan_id: UUID, tenant_id: UUID) -> list[Finding]: ...

    @abstractmethod
    async def list_by_tenant(
        self,
        tenant_id: UUID,
        *,
        status: FindingStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Finding], int]: ...

    @abstractmethod
    async def update(self, finding: Finding) -> None: ...


class ApprovalRepository(ABC):
    @abstractmethod
    async def save(self, approval: Approval) -> Approval: ...

    @abstractmethod
    async def get_by_id(self, approval_id: UUID, tenant_id: UUID) -> Approval | None: ...

    @abstractmethod
    async def get_by_scan(self, scan_id: UUID, tenant_id: UUID) -> Approval | None: ...

    @abstractmethod
    async def list_pending(self, tenant_id: UUID) -> list[Approval]: ...

    @abstractmethod
    async def update(self, approval: Approval) -> None: ...


class AuditRepository(ABC):
    @abstractmethod
    async def append(self, entry: AuditEntry) -> None: ...

    @abstractmethod
    async def list_by_tenant(
        self,
        tenant_id: UUID,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEntry]: ...


class ReportRepository(ABC):
    @abstractmethod
    async def save(self, report: Report) -> Report: ...

    @abstractmethod
    async def get_by_id(self, report_id: UUID, tenant_id: UUID) -> Report | None: ...

    @abstractmethod
    async def list_by_tenant(self, tenant_id: UUID, *, limit: int = 20, offset: int = 0) -> list[Report]: ...


class ScanEngine(ABC):
    """Port for the AI scan execution engine."""

    @abstractmethod
    async def run(self, scan: Scan) -> tuple[list[Finding], int]:
        """Execute a scan. Returns (findings, risk_score 0-100)."""
        ...
