"""Единая точка входа в приложение SupportBot AI.

Запуск графического интерфейса (PyQt6, с автоматическим переходом в --demo при сбое GUI):
    python3 main.py

Принудительный запуск консольного сценария (без GUI):
    python3 main.py --demo
"""
import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.bot_core import SupportBotCore
from core.faq_data import DEFAULT_FAQ
from gui.main_window import run_gui


def run_demo() -> None:
    demo_dir = BASE_DIR / "data"
    demo_dir.mkdir(parents=True, exist_ok=True)
    with open(demo_dir / "faq_store.json", "w", encoding="utf-8") as f:
        json.dump(DEFAULT_FAQ, f, ensure_ascii=False, indent=2)
    log_file = demo_dir / "session_log.jsonl"
    if log_file.exists():
        log_file.unlink()

    core = SupportBotCore(data_dir=str(demo_dir))
    print("=== 1. Инициализация и пересчёт индекса (u_2) ===")
    print(json.dumps(core.rebuild_index(), ensure_ascii=False))

    print("\n=== 2. Прогон типовых и нетипичных (S5) запросов ===")
    queries = [
        "не подключается корпоративный vpn из дома",
        "как сбросить пароль от учётной записи",
        "не приходит код 2fa при входе",
        "не работает корпоративный принтер в офисе",
        "оплата командировочных расходов по международному контракту",
    ]
    for q in queries:
        res = core.step(query_text=q)
        print(f"Q: {q}")
        print(f"   -> state={res['state']}, type={res['response_type']}, conf={res['confidence']}, lat={res['latency_sec']}s")
        print(f"   -> msg: {res['message']}")

    print("\n=== 3. Сценарий уточнения диалога (S4 -> доуточнение -> S3) ===")
    core.apply_controls(tau_high=0.75, tau_low=0.10, alpha_fb=0.08)
    amb_res = core.step(query_text="корпоративный доступ")
    print(f"Q1: корпоративный доступ -> state={amb_res['state']}, type={amb_res['response_type']}, conf={amb_res['confidence']}")
    print(f"   -> msg: {amb_res['message']}")
    if amb_res["state"] == "S4":
        follow_res = core.step(query_text="vpn сертификат ошибка")
        print(f"Q2 (уточнение): vpn сертификат ошибка -> state={follow_res['state']}, type={follow_res['response_type']}, conf={follow_res['confidence']}")
        print(f"   -> msg: {follow_res['message']}")
    core.apply_controls(tau_high=0.45, tau_low=0.18, alpha_fb=0.08)

    print("\n=== 4. Контур обратной связи (s9) и оценка Precision@1 ===")
    fb_up = core.step(feedback="up", target_faq_id="faq_03")
    fb_down = core.step(feedback="down", target_faq_id="faq_09")
    print("Feedback up:", fb_up["updated_weights"], "| Feedback down:", fb_down["updated_weights"])

    benchmark = [
        ("не подключается корпоративный vpn из дома", "faq_03"),
        ("как сбросить пароль или разблокировать учётную запись", "faq_01"),
        ("не приходит код двухфакторной аутентификации 2fa", "faq_02"),
        ("как настроить корпоративную почту на смартфоне", "faq_04"),
        ("как проверить статус заявки в service desk", "faq_05"),
        ("как запросить установку лицензионного по", "faq_06"),
        ("не открывается общий сетевой диск из дома", "faq_07"),
        ("переполнен почтовый ящик не отправляются письма с вложением", "faq_08"),
        ("не работает корпоративный принтер в офисе", "faq_09"),
        ("оформление доступа для нового сотрудника стажёра", "faq_10"),
        ("оплата командировочных расходов по международному контракту", None),
    ]
    print("Precision@1 benchmark:", json.dumps(core.evaluate_precision_at_1(benchmark), ensure_ascii=False))

    print("\n=== 5. Проверка устойчивости при сбое I/O (S6) ===")
    bad_core = SupportBotCore(data_dir=core.faq_path)
    ok_log = bad_core.append_log({"event": "test_io_failure"})
    print("append_log on invalid path returned:", ok_log, "| safe_mode:", bad_core.state.c_ctx["safe_mode"], "| state:", bad_core.state.mode_state, "| buffered:", len(bad_core._memory_fallback_buffer))

    reset_info = core.reset_to_defaults()
    print("\n=== 6. Сброс к базовым значениям ===")
    print("Reset info:", json.dumps(reset_info, ensure_ascii=False), "| weights:", core.state.w_faq)


def main() -> None:
    parser = argparse.ArgumentParser(description="SupportBot AI — интеллектуальный чат-бот службы поддержки")
    parser.add_argument("--demo", action="store_true", help="Запустить консольный демонстрационный сценарий без GUI")
    args = parser.parse_args()

    if args.demo:
        run_demo()
        return

    try:
        run_gui(data_dir=str(BASE_DIR / "data"))
    except RuntimeError as exc:
        print(f"[Предупреждение GUI]: {exc}")
        print("Переключаюсь на консольный демонстрационный сценарий (--demo)...\n")
        run_demo()


if __name__ == "__main__":
    main()
