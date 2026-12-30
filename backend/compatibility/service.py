from backend.discovery.schemas import AgentDiscoveryResponse
from backend.compatibility.schemas import (
    CompatibilityCheck,
    CompatibilityResponse,
)


class AgentCompatibilityService:

    @staticmethod
    def check_compatibility(
        source: AgentDiscoveryResponse,
        target: AgentDiscoveryResponse,
    ) -> CompatibilityResponse:

        checks = []
        limitations = []

        source_capabilities = {
            capability.name.lower()
            for capability in source.capabilities
        }

        target_capabilities = {
            capability.name.lower()
            for capability in target.capabilities
        }

        shared_capabilities = (
            source_capabilities & target_capabilities
        )

        if shared_capabilities:
            checks.append(
                CompatibilityCheck(
                    compatible=True,
                    reason=(
                        "Shared capabilities found: "
                        + ", ".join(sorted(shared_capabilities))
                    ),
                )
            )
        else:
            checks.append(
                CompatibilityCheck(
                    compatible=False,
                    reason="No shared capabilities found.",
                )
            )

        if source.discovered and target.discovered:
            checks.append(
                CompatibilityCheck(
                    compatible=True,
                    reason="Both agents were successfully discovered.",
                )
            )
        else:
            checks.append(
                CompatibilityCheck(
                    compatible=False,
                    reason="One or both agents could not be discovered.",
                )
            )

        if not source_capabilities or not target_capabilities:
            limitations.append(
                "One or both agents have no declared capabilities."
            )

        compatible = all(
            check.compatible for check in checks
        )

        score = (
            100.0
            if compatible
            else (
                50.0
                if source.discovered and target.discovered
                else 0.0
            )
        )

        limitations.append(
            "This check evaluates declared metadata only; "
            "it does not verify agent identity, behavior, or safety."
        )

        return CompatibilityResponse(
            source_agent=source.agent_name or source.url,
            target_agent=target.agent_name or target.url,
            compatible=compatible,
            score=score,
            checks=checks,
            limitations=limitations,
        )
