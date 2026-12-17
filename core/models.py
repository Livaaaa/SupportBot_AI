"""Конфигурация и вектор состояния динамической модели SupportBot AI (П4)."""
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class SystemConfig:
    tau_high: float = 0.45
    tau_low: float = 0.18
    alpha_fb: float = 0.08
    beta_kpi: float = 0.15
    w_min: float = 0.20
    w_max: float = 2.50
    max_latency_sec: float = 1.00
    target_latency_sec: float = 0.60
    precision_target: float = 0.80
    auto_resolve_target: float = 0.65
    feedback_gain_target: float = 0.10


@dataclass
class SystemState:
    w_faq: Dict[str, float]
    vocab: List[str] = field(default_factory=list)
    idf: Dict[str, float] = field(default_factory=dict)
    tfidf_docs: Dict[str, Dict[str, float]] = field(default_factory=dict)
    c_ctx: Dict[str, Any] = field(default_factory=lambda: {
        "last_query": "",
        "last_top_ids": [],
        "clarify_turns": 0,
        "safe_mode": False,
    })
    m_kpi: Dict[str, float] = field(default_factory=lambda: {
        "precision_at_1": 0.84,
        "auto_resolve_rate": 0.68,
        "escalation_rate": 0.22,
        "feedback_gain": 0.12,
        "avg_latency_sec": 0.35,
    })
    step_count: int = 0
    mode_state: str = "S0"
