# visualizer.py — MiniDB ASCII Pipeline Visualizer

"""
Provides an ASCII box-diagram view of the MiniDB execution pipeline.
Used when config.MODE == "VISUAL".
"""


def show_pipeline() -> None:
    """Print the ASCII box pipeline diagram."""
    print()
    print("┌──────────────┐")
    print("│   TOKENIZER  │")
    print("└───────┬──────┘")
    print("        ▼")
    print("┌──────────────┐")
    print("│    PARSER    │")
    print("└───────┬──────┘")
    print("        ▼")
    print("┌──────────────┐")
    print("│   EXECUTOR   │")
    print("└───────┬──────┘")
    print("        ▼")
    print("┌──────────────┐")
    print("│ STORAGE ENG  │")
    print("└───────┬──────┘")
    print("        ▼")
    print("┌──────────────┐")
    print("│ FILE SYSTEM  │")
    print("└──────────────┘")
    print()
