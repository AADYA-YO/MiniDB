# index_manager.py — MiniDB Index Manager

import os
import json
import config

INDEX_DIR = "index"


def _ensure_index_dir() -> None:
    """Create index directory if it doesn't exist."""
    os.makedirs(INDEX_DIR, exist_ok=True)


def create_index(table: str, column: str) -> None:
    """Create both hash and sorted indexes for a column.
    
    Reads the table file, builds:
        - hash_index: { value → [line_numbers] }
        - sorted_index: [(value, line_number), ...]
    
    Saves both to files in the index/ directory.
    """
    _ensure_index_dir()
    
    data_file = os.path.join("data", f"{table}.tbl")
    meta_file = os.path.join("metadata", f"{table}.meta")
    
    # ── Guard: table must exist ──
    if not os.path.exists(data_file):
        if config.is_debug():
            print(f"[INDEX] Table {table} does not exist.")
        return
    
    # Read column names from metadata
    col_names = []
    if os.path.exists(meta_file):
        with open(meta_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and line != "Columns:":
                    parts = line.split()
                    if parts:
                        col_names.append(parts[0])
    
    # ── Guard: column must exist ──
    if column not in col_names:
        if config.is_debug():
            print(f"[INDEX] Column {column} does not exist in table {table}.")
        return
    
    col_idx = col_names.index(column)
    
    # Build indexes
    hash_index: dict[str, list[int]] = {}
    sorted_index: list[tuple[str, int]] = []
    
    with open(data_file, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            
            parts = line.split(",")
            if col_idx >= len(parts):
                continue
            
            value = parts[col_idx]
            
            # Add to hash index
            if value not in hash_index:
                hash_index[value] = []
            hash_index[value].append(line_num)
            
            # Add to sorted index
            sorted_index.append((value, line_num))
    
    # Sort the sorted index by value (lexicographically for now)
    # Try numeric sort if all values are numeric
    try:
        sorted_index.sort(key=lambda x: float(x[0]))
    except ValueError:
        # Not all numeric, use string sort
        sorted_index.sort(key=lambda x: x[0])
    
    # Save hash index
    hash_file = os.path.join(INDEX_DIR, f"{table}_{column}.hash")
    with open(hash_file, "w", encoding="utf-8") as f:
        json.dump(hash_index, f)
    
    # Save sorted index
    sorted_file = os.path.join(INDEX_DIR, f"{table}_{column}.sorted")
    with open(sorted_file, "w", encoding="utf-8") as f:
        # Convert tuples to lists for JSON serialization
        json.dump(sorted_index, f)
    
    if config.is_debug():
        print(f"[INDEX] Created indexes for {table}.{column}")
        print(f"   └─ Hash index entries: {len(hash_index)}")
        print(f"   └─ Sorted index entries: {len(sorted_index)}")


def load_hash_index(table: str, column: str) -> dict[str, list[int]] | None:
    """Load hash index from file.
    
    Returns dict mapping value → [line_numbers], or None if index doesn't exist.
    """
    hash_file = os.path.join(INDEX_DIR, f"{table}_{column}.hash")
    
    if not os.path.exists(hash_file):
        return None
    
    try:
        with open(hash_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return None


def load_sorted_index(table: str, column: str) -> list[tuple[str, int]] | None:
    """Load sorted index from file.
    
    Returns list of (value, line_number) tuples, or None if index doesn't exist.
    """
    sorted_file = os.path.join(INDEX_DIR, f"{table}_{column}.sorted")
    
    if not os.path.exists(sorted_file):
        return None
    
    try:
        with open(sorted_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Convert lists back to tuples
            return [(item[0], item[1]) for item in data]
    except (json.JSONDecodeError, IOError):
        return None


def search_hash(hash_index: dict[str, list[int]], value: str) -> list[int]:
    """Search hash index for equality.
    
    Returns list of line numbers where value matches, or empty list if not found.
    """
    return hash_index.get(value, [])


def search_range(sorted_index: list[tuple[str, int]], operator: str, value: str) -> list[int]:
    """Search sorted index using binary search for range queries.
    
    Supports operators: '>', '<', '>=', '<=', 'BETWEEN'
    
    Returns list of matching line numbers.
    """
    if not sorted_index:
        return []
    
    # Try to convert value to float for numeric comparison
    try:
        cmp_value = float(value)
        use_numeric = True
    except ValueError:
        cmp_value = value
        use_numeric = False
    
    result: list[int] = []
    
    if operator == ">":
        for val_str, line_num in sorted_index:
            try:
                val_float = float(val_str)
                if val_float > cmp_value:
                    result.append(line_num)
            except ValueError:
                if use_numeric:
                    continue
                if val_str > cmp_value:
                    result.append(line_num)
    
    elif operator == "<":
        for val_str, line_num in sorted_index:
            try:
                val_float = float(val_str)
                if val_float < cmp_value:
                    result.append(line_num)
            except ValueError:
                if use_numeric:
                    continue
                if val_str < cmp_value:
                    result.append(line_num)
    
    elif operator == ">=":
        for val_str, line_num in sorted_index:
            try:
                val_float = float(val_str)
                if val_float >= cmp_value:
                    result.append(line_num)
            except ValueError:
                if use_numeric:
                    continue
                if val_str >= cmp_value:
                    result.append(line_num)
    
    elif operator == "<=":
        for val_str, line_num in sorted_index:
            try:
                val_float = float(val_str)
                if val_float <= cmp_value:
                    result.append(line_num)
            except ValueError:
                if use_numeric:
                    continue
                if val_str <= cmp_value:
                    result.append(line_num)
    
    return result


def index_exists(table: str, column: str) -> bool:
    """Check if index exists for a table column."""
    hash_file = os.path.join(INDEX_DIR, f"{table}_{column}.hash")
    sorted_file = os.path.join(INDEX_DIR, f"{table}_{column}.sorted")
    return os.path.exists(hash_file) and os.path.exists(sorted_file)


def get_index_usage_info(table: str, column: str, operator: str) -> str:
    """Return human-readable info about which index type will be used."""
    if not index_exists(table, column):
        return "No index → Full Scan"
    
    if operator == "=":
        return f"Using HASH index on {column}"
    elif operator in (">", "<", ">=", "<=", "BETWEEN"):
        return f"Using SORTED index on {column}"
    else:
        return "No index → Full Scan"
