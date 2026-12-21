"""The refusals of a command: each is written as a usage error, whichever command raises it."""

from flowgraph.about.document import AboutFormatError
from flowgraph.about.through import AboutThroughError
from flowgraph.across.external_asked import ExternalNameHeldError
from flowgraph.across.feature_item import OpenWorkItemError
from flowgraph.across.knowledge_document import KnowledgeFormatError
from flowgraph.across.knowledge_list import KindListedError
from flowgraph.across.knowledge_place import SideHeldError
from flowgraph.across.knowledge_sided import UnplacedSideError
from flowgraph.across.knowledge_supersede import LineRefError
from flowgraph.across.relation_depends import StartWaitsError
from flowgraph.across.term_document import TermsFormatError
from flowgraph.across.term_item import TermExistsError
from flowgraph.across.term_remove import ProcessTermError, TermNamedError
from flowgraph.across.term_rename import TermAboutStartedError
from flowgraph.brief.document import BriefFormatError
from flowgraph.brief.not_named import NotNamedError
from flowgraph.brief.path_scope import PathScopeError
from flowgraph.command.record_pull_request import OutsideRecordError
from flowgraph.command.start import FeatureNotStartedError, NoWorkItemError
from flowgraph.command.start_branch import BranchExistsError
from flowgraph.context import ContextBudgetError
from flowgraph.criterion import (
    CasesError,
    CommitError,
    CommitNeededError,
    ComparisonError,
    CriterionError,
    DecisionError,
    EmptyPartError,
    FailingTestError,
    InvariantsError,
)
from flowgraph.criterion.seen_on import SeenOnError
from flowgraph.development import GateError, GitError
from flowgraph.development.approval import ApprovalError
from flowgraph.development.commit_held import CommitNotHeldError
from flowgraph.development.commit_task import CommitTaskError
from flowgraph.development.complete_worktree import LandFirstError
from flowgraph.development.driver import NoComplexityError
from flowgraph.development.limits import LimitError
from flowgraph.development.named_files import FilesNotNamedError
from flowgraph.development.named_sha import NoNamedFileError
from flowgraph.development.overlap import FilesHeldError
from flowgraph.development.parallel import ParallelError
from flowgraph.development.release import ReleaseError
from flowgraph.development.scope import NotOnMainError, OutOfScopeError
from flowgraph.development.spike_task import SpikeTaskError
from flowgraph.development.sync import SyncError
from flowgraph.development.task_check import CheckError, TaskCheckError
from flowgraph.development.version import VersionError
from flowgraph.development.way import LandError
from flowgraph.feature import (
    FeatureFileError,
    FeatureMismatchError,
    FeatureNotFoundError,
    NoCriterionError,
)
from flowgraph.goal.model import EmptyGoalError, GoalDriverError, GoalHoursError
from flowgraph.graph import FormatError
from flowgraph.graph.read import RelationReadError
from flowgraph.held import UnwritableTextError
from flowgraph.item.commands import ItemIdError
from flowgraph.item.progress import ProgressLineError
from flowgraph.knowledge import MarkError
from flowgraph.parent import FeatureIdError, RealizesError
from flowgraph.record import ConfigError
from flowgraph.record.archive import ArchivedError
from flowgraph.record.init import NoDirectoryError, RecordHeldError
from flowgraph.record.lock import LockedError
from flowgraph.relation import RelationError
from flowgraph.shortfall.document import ShortfallFormatError
from flowgraph.shortfall.since import NoWorkTreeError, UnknownRefError
from flowgraph.spike.description import SpikeDescriptionError
from flowgraph.status import PaceError, StatusFormatError
from flowgraph.status.flow_report import FlowAskedError
from flowgraph.status.show_document import ShowFormatError
from flowgraph.status.top import NothingToStartError
from flowgraph.store.queue import NotInBacklogError, SameItemError, UnderFeatureError
from flowgraph.store.queue_file import QueueFileError, QueueMismatchError
from flowgraph.task import (
    BlockedError,
    CompletedAlreadyError,
    GuardError,
    ItemInBacklogError,
    NoTaskError,
    NotBlockedError,
    NotStartedError,
    OpenTaskError,
    StartedAlreadyError,
    TaskIdError,
    TaskInProgressError,
    TaskNotFoundError,
    TaskRemovedError,
)
from flowgraph.term import TermError, TermFileError, TermMismatchError, TermNotFoundError
from flowgraph.tracker.port import TrackerError
from flowgraph.tracker.pull import NoDriftAskedError
from flowgraph.tracker.token import TokenMissingError
from flowgraph.work_item import (
    ComplexityError,
    DeviationError,
    NoPartError,
    NoSuchPartError,
    NotVerifiableError,
    RemovedAlreadyError,
    VerifiedAlreadyError,
    WorkItemFileError,
    WorkItemIdError,
    WorkItemMismatchError,
    WorkItemNotFoundError,
)
from flowgraph.work_item.agent import AgentError
from flowgraph.work_item.external_name import ExternalNameError
from flowgraph.work_item.slug import SlugError

# The refusals of a command, each written as a usage error; a git step refused among them, and
# a file of the record that holds no work item, no Feature or no queue (B-0019), and a relation
# that names nothing or closes a cycle when the record is read (S-0078), and making a record where
# one is held or in no directory (S-0082), and a release refused or of a version that is none
# (S-0091), and a text of a file of the record that UTF-8 cannot encode (B-0042),
# and a write whose file reads back different, its file as it was (B-0039), and a tracker call
# refused or failed, or a token file missing, said as a refusal of the push (U-0108).
REFUSED = (
    RecordHeldError,
    NoDirectoryError,
    ConfigError,
    ArchivedError,
    WorkItemFileError,
    WorkItemMismatchError,
    FeatureFileError,
    FeatureMismatchError,
    QueueFileError,
    QueueMismatchError,
    UnwritableTextError,
    ItemIdError,
    LandFirstError,
    ProgressLineError,
    WorkItemIdError,
    FeatureIdError,
    RealizesError,
    FeatureNotFoundError,
    NoCriterionError,
    NoWorkItemError,
    FeatureNotStartedError,
    SlugError,
    AgentError,
    GitError,
    LockedError,
    LandError,
    ApprovalError,
    GateError,
    ReleaseError,
    SyncError,
    VersionError,
    CheckError,
    SpikeTaskError,
    GuardError,
    TaskCheckError,
    FilesNotNamedError,
    NoNamedFileError,
    NotOnMainError,
    BranchExistsError,
    ParallelError,
    FilesHeldError,
    LimitError,
    OutOfScopeError,
    CommitError,
    CommitNeededError,
    CommitNotHeldError,
    CommitTaskError,
    EmptyPartError,
    CriterionError,
    InvariantsError,
    CasesError,
    FailingTestError,
    SeenOnError,
    ComparisonError,
    DecisionError,
    NoPartError,
    NoSuchPartError,
    DeviationError,
    RemovedAlreadyError,
    NotVerifiableError,
    VerifiedAlreadyError,
    WorkItemNotFoundError,
    TaskIdError,
    TaskNotFoundError,
    NoTaskError,
    NoComplexityError,
    NotStartedError,
    StartedAlreadyError,
    BlockedError,
    NotBlockedError,
    TaskInProgressError,
    ItemInBacklogError,
    OpenTaskError,
    OpenWorkItemError,
    CompletedAlreadyError,
    TaskRemovedError,
    NotInBacklogError,
    SameItemError,
    UnderFeatureError,
    RelationError,
    RelationReadError,
    StartWaitsError,
    NothingToStartError,
    PaceError,
    KindListedError,
    MarkError,
    KnowledgeFormatError,
    UnplacedSideError,
    LineRefError,
    SideHeldError,
    ComplexityError,
    SpikeDescriptionError,
    FormatError,
    AboutFormatError,
    AboutThroughError,
    StatusFormatError,
    FlowAskedError,
    BriefFormatError,
    ShowFormatError,
    ShortfallFormatError,
    UnknownRefError,
    NoWorkTreeError,
    TermsFormatError,
    NotNamedError,
    PathScopeError,
    GoalDriverError,
    EmptyGoalError,
    GoalHoursError,
    ContextBudgetError,
    TermError,
    TermFileError,
    TermMismatchError,
    TermNotFoundError,
    TermExistsError,
    TermNamedError,
    ProcessTermError,
    TermAboutStartedError,
    TrackerError,
    NoDriftAskedError,
    TokenMissingError,
    ExternalNameError,
    ExternalNameHeldError,
    OutsideRecordError,
)
