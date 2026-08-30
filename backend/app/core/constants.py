from enum import Enum

class ContextScope(str, Enum):
    CATEGORY = 'category'
    MERCHANT = 'merchant'
    CUSTOMER = 'customer'
    TRIGGER = 'trigger'

class TriggerKind(str, Enum):
    RESEARCH_DIGEST = 'research_digest'
    PERF_SPIKE = 'perf_spike'
    PERF_DIP = 'perf_dip'
    MILESTONE_REACHED = 'milestone_reached'
    RECALL_DUE = 'recall_due'
    FESTIVAL_UPCOMING = 'festival_upcoming'
    COMPETITOR_OPENED = 'competitor_opened'
    GENERIC = 'generic'

class EngagementLever(str, Enum):
    LOSS_AVERSION = 'loss_aversion'
    CURIOSITY = 'curiosity'
    SOCIAL_PROOF = 'social_proof'
    ROI_VALUE = 'roi_value'
    PEER_BENCHMARK = 'peer_benchmark'
    SEASONAL_BEAT = 'seasonal_beat'

class ReplyAction(str, Enum):
    SEND = 'send'
    WAIT = 'wait'
    END = 'end'
