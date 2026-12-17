"""Ядро SupportBot AI: хранилище (s7, s8), контур адаптации (s9) и переходы S0–S6."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

from core.faq_data import DEFAULT_FAQ
from core.models import SystemConfig, SystemState
from core.tfidf_engine import TfidfEngine


class SupportBotCore:
    def __init__(
        self,
        config: Optional[SystemConfig] = None,
        faq_items: Optional[List[Dict[str, Any]]] = None,
        data_dir: str = "data",
    ) -> None:
        self.config = config or SystemConfig()
        self.data_dir = data_dir
        self._dir_ready = False
        try:
            os.makedirs(self.data_dir, exist_ok=True)
            self._dir_ready = os.path.isdir(self.data_dir)
        except Exception:
            self._dir_ready = False

        self.faq_path = os.path.join(self.data_dir, "faq_store.json")
        self.log_path = os.path.join(self.data_dir, "session_log.jsonl")
        self._memory_fallback_buffer: List[Dict[str, Any]] = []

        self.faq_items: List[Dict[str, Any]] = self._load_or_init_faq(faq_items)
        self.engine = TfidfEngine()
        self.engine.fit(self.faq_items)

        w_map = {item["id"]: float(item.get("weight", 1.0)) for item in self.faq_items}
        self.state = SystemState(
            w_faq=w_map,
            vocab=list(self.engine.vocab),
            idf=dict(self.engine.idf),
            tfidf_docs=dict(self.engine.doc_vectors),
            mode_state="S6" if not self._dir_ready else "S0",
        )
        if not self._dir_ready:
            self.state.c_ctx["safe_mode"] = True

    def _load_or_init_faq(self, faq_items: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        if faq_items is not None:
            items = [dict(x) for x in faq_items]
        elif os.path.exists(self.faq_path):
            try:
                with open(self.faq_path, "r", encoding="utf-8") as f:
                    items = json.load(f)
            except Exception:
                items = [dict(x) for x in DEFAULT_FAQ]
        else:
            items = [dict(x) for x in DEFAULT_FAQ]
        for it in items:
            it.setdefault("weight", 1.0)
        return items

    def save_faq(self) -> bool:
        try:
            if not self._dir_ready:
                os.makedirs(self.data_dir, exist_ok=True)
                self._dir_ready = True
            for it in self.faq_items:
                it["weight"] = float(self.state.w_faq.get(it["id"], it.get("weight", 1.0)))
            tmp_path = self.faq_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(self.faq_items, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, self.faq_path)
            self.state.c_ctx["safe_mode"] = False
            if self.state.mode_state == "S6":
                self.state.mode_state = "S0"
            return True
        except Exception:
            self.state.c_ctx["safe_mode"] = True
            self.state.mode_state = "S6"
            return False

    def append_log(self, event: Dict[str, Any]) -> bool:
        rec = {"ts": round(time.time(), 3), "step": self.state.step_count, **event}
        try:
            if not self._dir_ready:
                os.makedirs(self.data_dir, exist_ok=True)
                self._dir_ready = True
            with open(self.log_path, "a", encoding="utf-8") as f:
                if self._memory_fallback_buffer:
                    for buf_rec in self._memory_fallback_buffer:
                        f.write(json.dumps(buf_rec, ensure_ascii=False) + "\n")
                    self._memory_fallback_buffer.clear()
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return True
        except Exception:
            self._memory_fallback_buffer.append(rec)
            self.state.c_ctx["safe_mode"] = True
            self.state.mode_state = "S6"
            return False

    def reset_to_defaults(self) -> Dict[str, Any]:
        """Сбрасывает базу FAQ, веса и пороги конфигурации к базовым значениям."""
        self.config = SystemConfig()
        self.faq_items = [dict(x) for x in DEFAULT_FAQ]
        for it in self.faq_items:
            it.setdefault("weight", 1.0)
        self.state.w_faq = {it["id"]: float(it.get("weight", 1.0)) for it in self.faq_items}
        self.state.c_ctx = {
            "last_query": "",
            "last_top_ids": [],
            "clarify_turns": 0,
            "safe_mode": False,
        }
        self.state.m_kpi = {
            "precision_at_1": 0.84,
            "auto_resolve_rate": 0.68,
            "escalation_rate": 0.22,
            "feedback_gain": 0.12,
            "avg_latency_sec": 0.35,
        }
        self.state.step_count = 0
        self.state.mode_state = "S0"
        info = self.rebuild_index()
        self.append_log({"event": "reset_to_defaults", **info})
        return info

    def rebuild_index(self) -> Dict[str, Any]:
        t0 = time.perf_counter()
        self.engine.fit(self.faq_items)
        for it in self.faq_items:
            self.state.w_faq.setdefault(it["id"], float(it.get("weight", 1.0)))
        self.state.vocab = list(self.engine.vocab)
        self.state.idf = dict(self.engine.idf)
        self.state.tfidf_docs = dict(self.engine.doc_vectors)
        self.save_faq()
        elapsed = time.perf_counter() - t0
        info = {
            "faq_count": len(self.faq_items),
            "vocab_size": len(self.state.vocab),
            "elapsed_sec": round(elapsed, 4),
        }
        self.append_log({"event": "rebuild_index", **info})
        return info

    def apply_controls(
        self,
        tau_high: Optional[float] = None,
        tau_low: Optional[float] = None,
        alpha_fb: Optional[float] = None,
    ) -> SystemConfig:
        cfg = self.config
        if tau_high is not None:
            cfg.tau_high = max(0.05, min(0.99, float(tau_high)))
        if tau_low is not None:
            cfg.tau_low = max(0.01, min(cfg.tau_high - 0.02, float(tau_low)))
        if alpha_fb is not None:
            cfg.alpha_fb = max(0.005, min(0.25, float(alpha_fb)))
        self.append_log({
            "event": "update_controls",
            "tau_high": cfg.tau_high,
            "tau_low": cfg.tau_low,
            "alpha_fb": cfg.alpha_fb,
        })
        return cfg

    def evaluate_precision_at_1(self, benchmark: List[Tuple[str, Optional[str]]]) -> Dict[str, Any]:
        if not benchmark:
            return {"precision_at_1": 0.0, "correct": 0, "total": 0}
        correct = 0
        for q, expected_id in benchmark:
            ranked = self.engine.rank(q, self.faq_items, self.state.w_faq, top_k=1)
            top_id = ranked[0][0]["id"] if ranked and ranked[0][1] >= self.config.tau_low else None
            if top_id == expected_id:
                correct += 1
        p1 = round(correct / len(benchmark), 4)
        self.state.m_kpi["precision_at_1"] = p1
        return {"precision_at_1": p1, "correct": correct, "total": len(benchmark)}

    def step(
        self,
        query_text: Optional[str] = None,
        feedback: Optional[str] = None,
        target_faq_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        self.state.step_count += 1
        cfg = self.config

        updated_weights: Dict[str, float] = {}
        if feedback in ("up", "down"):
            cand_ids = [target_faq_id] if target_faq_id else list(self.state.c_ctx.get("last_top_ids", [])[:1])
            sign = 1.0 if feedback == "up" else -1.0
            for fid in cand_ids:
                if fid in self.state.w_faq:
                    old_w = self.state.w_faq[fid]
                    new_w = max(cfg.w_min, min(cfg.w_max, old_w + sign * cfg.alpha_fb))
                    self.state.w_faq[fid] = round(new_w, 4)
                    updated_weights[fid] = self.state.w_faq[fid]
            r_t = 1.0 if feedback == "up" else 0.0
            prev_fb = self.state.m_kpi.get("feedback_gain", 0.12)
            self.state.m_kpi["feedback_gain"] = round(
                (1.0 - cfg.beta_kpi) * prev_fb + cfg.beta_kpi * (0.15 if r_t > 0.5 else 0.05),
                4,
            )
            self.save_faq()
            self.append_log({
                "event": "feedback",
                "polarity": feedback,
                "updated_weights": updated_weights,
                "feedback_gain": self.state.m_kpi["feedback_gain"],
            })
            if not query_text:
                elapsed = time.perf_counter() - t0
                self.state.mode_state = "S6" if self.state.c_ctx.get("safe_mode") else "S0"
                return {
                    "state": self.state.mode_state,
                    "response_type": "feedback_recorded",
                    "message": f"Оценка учтена ({feedback}). Обновлённые веса: {updated_weights}",
                    "confidence": 1.0,
                    "top_candidates": [],
                    "latency_sec": round(elapsed, 4),
                    "updated_weights": updated_weights,
                    "kpi": dict(self.state.m_kpi),
                }

        q = (query_text or "").strip()
        if not q:
            self.state.mode_state = "S6" if self.state.c_ctx.get("safe_mode") else "S0"
            return {
                "state": self.state.mode_state,
                "response_type": "idle",
                "message": "Ожидание запроса пользователя.",
                "confidence": 0.0,
                "top_candidates": [],
                "latency_sec": round(time.perf_counter() - t0, 4),
                "updated_weights": updated_weights,
                "kpi": dict(self.state.m_kpi),
            }

        self.state.mode_state = "S1"
        enriched_q = q
        if self.state.c_ctx.get("clarify_turns", 0) > 0 and self.state.c_ctx.get("last_query"):
            enriched_q = f"{self.state.c_ctx['last_query']} {q}"

        ranked = self.engine.rank(enriched_q, self.faq_items, self.state.w_faq, top_k=3)
        self.state.mode_state = "S2"

        top_item, top_conf, _ = ranked[0] if ranked else (None, 0.0, 0.0)
        second_conf = ranked[1][1] if len(ranked) > 1 else 0.0
        top_ids = [it["id"] for it, _, _ in ranked if it is not None]
        self.state.c_ctx["last_query"] = q
        self.state.c_ctx["last_top_ids"] = top_ids

        candidates_view = [
            {
                "id": it["id"],
                "topic": it["topic"],
                "question": it["question"],
                "confidence": round(conf, 4),
                "weight": round(self.state.w_faq.get(it["id"], 1.0), 4),
            }
            for it, conf, _ in ranked
            if it is not None
        ]

        if top_item is not None and top_conf >= cfg.tau_high:
            self.state.mode_state = "S3"
            self.state.c_ctx["clarify_turns"] = 0
            resp_type = "answer"
            message = f"[{top_item['topic']} | {top_item['id']}] {top_item['answer']}"
        elif top_item is not None and top_conf >= cfg.tau_low and self.state.c_ctx.get("clarify_turns", 0) < 1:
            self.state.mode_state = "S4"
            self.state.c_ctx["clarify_turns"] = self.state.c_ctx.get("clarify_turns", 0) + 1
            resp_type = "clarify"
            opts = "; ".join(f"{it['id']}: {it['question']}" for it, _, _ in ranked[:2] if it is not None)
            message = f"Уточните, пожалуйста, какой сценарий ближе к вашей задаче: {opts}?"
        elif top_item is not None and top_conf >= cfg.tau_low:
            self.state.mode_state = "S3"
            self.state.c_ctx["clarify_turns"] = 0
            resp_type = "answer_low_conf"
            message = f"[Возможный ответ — {top_item['topic']}] {top_item['answer']}"
        else:
            self.state.mode_state = "S5"
            self.state.c_ctx["clarify_turns"] = 0
            resp_type = "escalation"
            message = (
                "Уверенность ответа ниже порога. Запрос подготовлен к эскалации оператору первой линии "
                "(карточка тикета сформирована в журнале сессий)."
            )

        elapsed = time.perf_counter() - t0
        prev_lat = self.state.m_kpi.get("avg_latency_sec", 0.35)
        self.state.m_kpi["avg_latency_sec"] = round((1.0 - cfg.beta_kpi) * prev_lat + cfg.beta_kpi * elapsed, 4)

        self.append_log({
            "event": "query",
            "query": q,
            "state": self.state.mode_state,
            "response_type": resp_type,
            "top_id": top_item["id"] if top_item else None,
            "confidence": round(top_conf, 4),
            "latency_sec": round(elapsed, 4),
        })

        return {
            "state": self.state.mode_state,
            "response_type": resp_type,
            "message": message,
            "confidence": round(top_conf, 4),
            "top_candidates": candidates_view,
            "latency_sec": round(elapsed, 4),
            "updated_weights": updated_weights,
            "kpi": dict(self.state.m_kpi),
        }
