# config.py — MiniDB Global Configuration

# Execution mode: "NORMAL", "DEBUG", or "VISUAL"
#   NORMAL — standard DBMS-style output only
#   DEBUG  — educational verbose pipeline trace from every layer
#   VISUAL — ASCII box-diagram pipeline visualization
MODE = "NORMAL"

_VALID_MODES = ("NORMAL", "DEBUG", "VISUAL")


def set_mode(new_mode: str) -> None:
    """Switch the global execution mode at runtime."""
    global MODE
    new_mode = new_mode.upper().strip()
    if new_mode not in _VALID_MODES:
        print(f"[ERROR] Unknown mode '{new_mode}'. Use NORMAL, DEBUG, or VISUAL.")
        return
    MODE = new_mode
    print(f"[CONFIG] Mode set to {MODE}.")


def get_mode() -> str:
    """Return the current execution mode."""
    return MODE


def is_debug() -> bool:
    """Return True when DEBUG tracing is active."""
    return MODE == "DEBUG"


def is_visual() -> bool:
    """Return True when VISUAL pipeline mode is active."""
    return MODE == "VISUAL"
