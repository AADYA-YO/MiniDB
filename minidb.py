# minidb.py — MiniDB Interactive CLI

import sys
import config

# Optional imports — these modules may not exist yet.
# Each layer should call config.is_debug() internally to decide
# whether to emit its own trace output.
try:
    from tokenizer import tokenize
except ImportError:
    tokenize = None

try:
    from parser import parse
except ImportError:
    parse = None

try:
    from executor import execute
except ImportError:
    execute = None


BANNER = r"""
  __  __ _       _ ____  ____
 |  \/  (_)_ __ (_)  _ \| __ )
 | |\/| | | '_ \| | | | |  _ \
 | |  | | | | | | | |_| | |_) |
 |_|  |_|_|_| |_|_|____/|____/
          v1.0  —  Educational RDBMS
"""


def handle_set_command(raw: str) -> bool:
    """Handle SET MODE DEBUG / SET MODE NORMAL / SET MODE VISUAL.

    Returns True if the input was a recognised SET command (consumed),
    False otherwise (pass through to the normal pipeline).
    """
    parts = raw.strip().rstrip(";").split()
    # Expect: SET MODE <value>
    if len(parts) == 3 and parts[0].upper() == "SET" and parts[1].upper() == "MODE":
        config.set_mode(parts[2])
        return True
    return False


def run_pipeline(raw: str) -> None:
    """Feed a SQL string through tokenizer → parser → executor.

    Layer-specific debug output is handled inside each module
    via config.is_debug(). The CLI only prints the raw-input header.
    Any exception is caught and printed cleanly so the REPL continues.
    """
    try:
        if config.is_debug():
            print(f"\n{'='*60}")
            print(f"[DEBUG][CLI] Raw input received: {raw!r}")
            print(f"{'='*60}")

        # ---------- Tokenize ----------
        if tokenize is None:
            print("[ERROR] tokenizer module not available.")
            return
        tokens = tokenize(raw)

        # ---------- Parse ----------
        if parse is None:
            print("[ERROR] parser module not available.")
            return
        ast = parse(tokens)

        # ---------- Execute ----------
        if execute is None:
            print("[ERROR] executor module not available.")
            return
        execute(ast)

        if config.is_debug():
            print(f"{'='*60}\n")

    except Exception as e:
        print(f"ERROR: {e}")


def repl() -> None:
    """Read-Eval-Print Loop for MiniDB."""
    print(BANNER)
    print(f"  Current mode: {config.MODE}")
    print("  Type SQL statements ending with ';'")
    print("  SET MODE DEBUG;   — enable verbose trace")
    print("  SET MODE NORMAL;  — standard output only")
    print("  SET MODE VISUAL;  — ASCII pipeline diagram")
    print("  Type 'exit' or 'quit' to leave.\n")

    buffer = ""

    while True:
        try:
            prompt = "minidb> " if not buffer else "   ...> "
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        stripped = line.strip()

        # Exit commands
        if stripped.lower() in ("exit", "quit", "exit;", "quit;"):
            print("Goodbye!")
            break

        buffer += " " + line if buffer else line

        # Wait for a semicolon to delimit a complete statement
        if ";" not in buffer:
            continue

        # May contain multiple statements separated by ';'
        statements = buffer.split(";")
        buffer = ""

        for stmt in statements:
            stmt = stmt.strip()
            if not stmt:
                continue

            # Check for SET MODE first
            if handle_set_command(stmt + ";"):
                continue

            # Normal pipeline
            run_pipeline(stmt + ";")


if __name__ == "__main__":
    repl()
