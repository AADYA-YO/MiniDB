# tokenizer.py — MiniDB Tokenizer

import re
import config

# Regex pattern: matches double-quoted strings as a single token,
# parentheses, commas, semicolons, comparison operators (<=, >=, !=,
# <, >, =), arrow (->), '*', and contiguous non-whitespace words.
_TOKEN_PATTERN = re.compile(
    r"""("(?:[^"\\]|\\.)*"|->|\(|\)|,|;|<=|>=|!=|<|>|=|\*|[^-\s(),;=<>!*"]+)""",
    re.IGNORECASE,
)


def tokenize(query: str) -> list[str]:
    """Split a SQL query string into an ordered list of tokens.

    Separates keywords, identifiers, parentheses, commas, operators,
    and semicolons.  Extra whitespace is ignored.

    If config.is_debug() is True, prints an educational trace of the
    tokenization step.
    """
    tokens = _TOKEN_PATTERN.findall(query)

    if config.is_debug():
        token_display = " | ".join(tokens)
        print()
        print("➤ TOKENIZER")
        print("   └─ Breaking query into tokens")
        print("   └─ Tokens Generated:")
        print(f"   └─ {token_display}")

    return tokens
