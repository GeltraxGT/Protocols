"""k-of-n approval workflow model.

RESEARCH TOY -- do not use in production.  This models the *rules* of a
quorum approval flow (who may approve, how many distinct approvals unlock
execution, when a proposal expires).  It does not authenticate anyone:
member identifiers are plain hashable labels, approvals carry no signature,
and nothing here should gate a real action.

Rules
-----
* A :class:`QuorumGroup` has distinct ``members`` and a threshold ``k``
  with ``1 <= k <= len(members)``.
* A proposal starts ``pending``.  It becomes ``approved`` the moment it has
  ``k`` distinct member approvals, and only then may it execute
  (:meth:`QuorumGroup.can_execute`).
* Time is discrete ticks, moved only by :meth:`QuorumGroup.advance`.  A
  still-pending proposal whose expiry tick is reached becomes ``expired``
  and can no longer be approved or executed.  An already-approved proposal
  stays approved (expiry bounds the approval window, not execution).
* Duplicate approvals and approvals from non-members are rejected.
  Consequently a single member can never execute anything when ``k > 1``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Hashable, Iterable, List, Optional, Set

__all__ = [
    "Proposal",
    "QuorumGroup",
    "WorkflowError",
    "DuplicateApprovalError",
    "NonMemberError",
    "ProposalExpiredError",
    "UnknownProposalError",
    "PENDING",
    "APPROVED",
    "EXPIRED",
    "DEFAULT_EXPIRY_TICKS",
]

PENDING = "pending"
APPROVED = "approved"
EXPIRED = "expired"

#: Approval window for a proposal when none is specified, in ticks.
DEFAULT_EXPIRY_TICKS = 10


class WorkflowError(ValueError):
    """Base class for workflow rule violations (a ``ValueError``)."""


class DuplicateApprovalError(WorkflowError):
    """A member tried to approve the same proposal twice."""


class NonMemberError(WorkflowError):
    """A non-member tried to approve a proposal."""


class ProposalExpiredError(WorkflowError):
    """An approval was attempted on an expired proposal."""


class UnknownProposalError(WorkflowError, KeyError):
    """The named proposal does not exist in this group."""


@dataclass
class Proposal:
    """One proposed action awaiting quorum approval.

    RESEARCH TOY -- ``action`` is an opaque label, never executed here.
    ``expiry_ticks`` is the approval window measured from the tick at which
    the proposal is added to a group; ``None`` uses the group's default.
    """

    id: Hashable
    action: object = ""
    expiry_ticks: Optional[int] = None

    # Bookkeeping filled in by QuorumGroup.propose(); not constructor args
    # in normal use.
    created_tick: int = field(default=0, repr=False)
    approvals: Set[Hashable] = field(default_factory=set, repr=False)


class QuorumGroup:
    """A group whose proposals need ``k`` distinct member approvals.

    RESEARCH TOY -- see module docstring.  ``members`` is an iterable of
    distinct hashable labels; ``k`` is the approval threshold.
    ``expiry_ticks`` is the default approval window for new proposals.
    """

    def __init__(
        self,
        members: Iterable[Hashable],
        k: int,
        expiry_ticks: int = DEFAULT_EXPIRY_TICKS,
    ) -> None:
        members = list(members)
        if not members:
            raise ValueError("a quorum group needs at least one member")
        if len(set(members)) != len(members):
            raise ValueError("members must be distinct")
        if isinstance(k, bool) or not isinstance(k, int):
            raise ValueError("k must be an int")
        if not 1 <= k <= len(members):
            raise ValueError("k must satisfy 1 <= k <= len(members)")
        if (
            isinstance(expiry_ticks, bool)
            or not isinstance(expiry_ticks, int)
            or expiry_ticks < 1
        ):
            raise ValueError("expiry_ticks must be a positive int")

        self.members: List[Hashable] = members
        self._member_set = set(members)
        self.k = k
        self.n = len(members)
        self.expiry_ticks = expiry_ticks
        self.tick = 0
        self.proposals: Dict[Hashable, Proposal] = {}

    # -- proposal lifecycle -------------------------------------------------

    def propose(self, proposal, action: object = "", expiry_ticks=None) -> Proposal:
        """Add a proposal and return it.

        Accepts either a :class:`Proposal` or an ``id`` plus ``action``
        (``group.propose("p1", "send message")``).  Proposal ids must be
        unique within the group.  The approval window starts at the
        current tick.
        """
        if not isinstance(proposal, Proposal):
            proposal = Proposal(id=proposal, action=action, expiry_ticks=expiry_ticks)
        elif expiry_ticks is not None:
            proposal.expiry_ticks = expiry_ticks
        if proposal.id in self.proposals:
            raise ValueError(f"duplicate proposal id: {proposal.id!r}")
        window = (
            self.expiry_ticks if proposal.expiry_ticks is None else proposal.expiry_ticks
        )
        if isinstance(window, bool) or not isinstance(window, int) or window < 1:
            raise ValueError("expiry_ticks must be a positive int")
        proposal.expiry_ticks = window
        proposal.created_tick = self.tick
        proposal.approvals = set()
        self.proposals[proposal.id] = proposal
        return proposal

    # Alias with the other natural name.
    add_proposal = propose

    def _get(self, proposal_id: Hashable) -> Proposal:
        try:
            return self.proposals[proposal_id]
        except KeyError:
            raise UnknownProposalError(f"unknown proposal: {proposal_id!r}") from None

    def _is_expired(self, proposal: Proposal) -> bool:
        return (
            len(proposal.approvals) < self.k
            and self.tick >= proposal.created_tick + proposal.expiry_ticks
        )

    def status(self, proposal_id: Hashable) -> str:
        """Return ``"pending"``, ``"approved"`` or ``"expired"``."""
        proposal = self._get(proposal_id)
        if len(proposal.approvals) >= self.k:
            return APPROVED
        if self._is_expired(proposal):
            return EXPIRED
        return PENDING

    def approvals(self, proposal_id: Hashable) -> Set[Hashable]:
        """Return a copy of the set of members who have approved."""
        return set(self._get(proposal_id).approvals)

    def approval_count(self, proposal_id: Hashable) -> int:
        """Return how many distinct members have approved."""
        return len(self._get(proposal_id).approvals)

    def can_execute(self, proposal_id: Hashable) -> bool:
        """True only with at least ``k`` distinct approvals (and unexpired
        at the moment the threshold was reached -- approval is terminal)."""
        return self.status(proposal_id) == APPROVED

    # -- actions ------------------------------------------------------------

    def approve(self, member: Hashable, proposal_id: Hashable) -> str:
        """Record ``member``'s approval of ``proposal_id``.

        Returns the proposal's new status.  Raises :class:`NonMemberError`
        for non-members, :class:`DuplicateApprovalError` for a second
        approval by the same member, :class:`ProposalExpiredError` once the
        approval window has closed, and :class:`UnknownProposalError` for
        an unknown proposal id.
        """
        proposal = self._get(proposal_id)
        if member not in self._member_set:
            raise NonMemberError(f"not a group member: {member!r}")
        if member in proposal.approvals:
            raise DuplicateApprovalError(
                f"{member!r} already approved {proposal_id!r}"
            )
        if self._is_expired(proposal):
            raise ProposalExpiredError(f"proposal expired: {proposal_id!r}")
        proposal.approvals.add(member)
        return self.status(proposal_id)

    def advance(self, ticks: int = 1) -> int:
        """Move time forward ``ticks`` ticks; return the current tick.

        Pending proposals whose approval window closes become ``expired``
        (observed via :meth:`status`); approved proposals are unaffected.
        """
        if isinstance(ticks, bool) or not isinstance(ticks, int) or ticks < 0:
            raise ValueError("ticks must be a non-negative int")
        self.tick += ticks
        return self.tick

    # ``now`` reads naturally for the current tick.
    @property
    def now(self) -> int:
        return self.tick
