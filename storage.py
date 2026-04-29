# storage.py — MiniDB File-Based Storage Engine

import os
import re
import config
import index_manager

DATA_DIR = "data"
META_DIR = "metadata"


# ── CREATE TABLE ──────────────────────────────────────────────────────

def create_table(table: str, columns: list[tuple[str, str]]) -> None:
    """Create an empty .tbl data file and a .meta metadata file.

    columns: list of (name, type) pairs, e.g. [("id","INT"), ("name","STRING")]
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(META_DIR, exist_ok=True)

    tbl_path = os.path.join(DATA_DIR, f"{table}.tbl")
    meta_path = os.path.join(META_DIR, f"{table}.meta")

    # ── Guard: table already exists? ──
    if os.path.exists(tbl_path):
        print("Table already exists.")
        return

    if config.is_debug():
        col_display = ", ".join(f"{n} {t}" for n, t in columns)
        print()
        print("➤ STORAGE ENGINE")
        print(f"   └─ Creating Table  : {table}")
        print(f"   └─ Data File       : {DATA_DIR}/{table}.tbl")
        print(f"   └─ Meta File       : {META_DIR}/{table}.meta")
        print(f"   └─ Columns         : {col_display}")

    # Create empty data file
    with open(tbl_path, "w", encoding="utf-8") as f:
        pass  # intentionally empty

    # Write metadata
    with open(meta_path, "w", encoding="utf-8") as f:
        f.write("Columns:\n")
        for col_name, col_type in columns:
            f.write(f"{col_name} {col_type}\n")

    if config.is_debug():
        print()
        print("➤ FILE SYSTEM")
        print(f"   └─ {table}.tbl created")
        print(f"   └─ {table}.meta created")
        print()
        print("FINAL RESULT")
        print("────────────────────────────────────────────────────────────")
        print("✅ Table Created Successfully")
        print("════════════════════════════════════════════════════════════")
    else:
        print("Table Created Successfully")


# ── DROP TABLE ────────────────────────────────────────────────────────

def drop_table(table: str) -> None:
    """Delete the .tbl data file and the .meta metadata file for a table."""
    tbl_path = os.path.join(DATA_DIR, f"{table}.tbl")
    meta_path = os.path.join(META_DIR, f"{table}.meta")

    # ── Guard: table must exist ──
    if not os.path.exists(tbl_path):
        print("ERROR: Table does not exist.")
        return

    if config.is_debug():
        print()
        print("➤ STORAGE ENGINE")
        print(f"   └─ Dropping Table  : {table}")
        print(f"   └─ Data File       : {DATA_DIR}/{table}.tbl")
        print(f"   └─ Meta File       : {META_DIR}/{table}.meta")

    # Remove data file
    os.remove(tbl_path)

    # Remove metadata file if it exists
    if os.path.exists(meta_path):
        os.remove(meta_path)

    if config.is_debug():
        print()
        print("➤ FILE SYSTEM")
        print(f"   └─ {table}.tbl deleted")
        print(f"   └─ {table}.meta deleted")
        print()
        print("FINAL RESULT")
        print("────────────────────────────────────────────────────────────")
        print("✅ Table Dropped Successfully")
        print("════════════════════════════════════════════════════════════")
    else:
        print("Table Dropped Successfully")


# ── TRUNCATE ──────────────────────────────────────────────────────────

def truncate(table: str) -> None:
    """Clear all rows from data/<table>.tbl, preserving metadata."""
    tbl_path = os.path.join(DATA_DIR, f"{table}.tbl")

    # ── Guard: table must exist ──
    if not os.path.exists(tbl_path):
        print("ERROR: Table does not exist.")
        return

    if config.is_debug():
        print()
        print("➤ STORAGE ENGINE")
        print(f"   └─ Truncating      : {table}")
        print(f"   └─ Data File       : {DATA_DIR}/{table}.tbl")
        print("   └─ Mode            : Truncate")
        print("   └─ Rows Deleted    : ALL")

    with open(tbl_path, "w", encoding="utf-8") as f:
        pass  # clear contents

    if config.is_debug():
        print()
        print("➤ FILE SYSTEM")
        print(f"   └─ {table}.tbl cleared")
        print()
        print("FINAL RESULT")
        print("────────────────────────────────────────────────────────────")
        print("✅ Table Truncated Successfully")
        print("════════════════════════════════════════════════════════════")
    else:
        print("Table Truncated Successfully")


# ── SELECT ────────────────────────────────────────────────────────────

def _compute_aggregate(func: str, agg_col: str | None,
                       group_rows: list[list[str]],
                       col_names: list[str],
                       col_types: dict[str, str]):
    """Compute a single aggregate value over *group_rows*.

    Returns an int, float, or the string "NULL".
    """
    if func == "COUNT" and agg_col is None:
        return len(group_rows)

    if agg_col not in col_names:
        return "NULL"

    a_idx = col_names.index(agg_col)
    a_type = col_types.get(agg_col, "STRING")
    is_num = a_type in ("INT", "FLOAT", "BIGINT")

    if is_num:
        values = [float(r[a_idx]) for r in group_rows
                  if a_idx < len(r) and r[a_idx] != "NULL"]
    else:
        values = [r[a_idx] for r in group_rows
                  if a_idx < len(r) and r[a_idx] != "NULL"]

    if not values:
        return "NULL"

    if func == "COUNT":
        return len(values)
    if func == "SUM":
        result = sum(values)
        if isinstance(result, float) and result == int(result):
            return int(result)
        return result
    if func == "AVG":
        return sum(values) / len(values)
    if func == "MIN":
        result = min(values)
        if is_num and isinstance(result, float) and result == int(result):
            return int(result)
        return result
    if func == "MAX":
        result = max(values)
        if is_num and isinstance(result, float) and result == int(result):
            return int(result)
        return result
    return "NULL"


def select(table: str, columns: str | list[str] = "*",
           where_conditions: list[dict] | None = None,
           order_by: dict | None = None,
           aggregates: list[dict] | dict | None = None) -> None:
    """Read and display rows from data/<table>.tbl in aligned format.

    columns can be "*" (all) or a list of column names to project.
    where_conditions is a list of {column, operator, value, logic} dicts.
    order_by is {column, direction} with direction 'ASC' or 'DESC'.
    aggregates may be:
        - a list of {function, column} dicts  (simple aggregate, no GROUP BY)
        - a dict with keys functions, group_by, having, select_columns
          (GROUP BY mode — packed by the parser)
        - None  (normal SELECT)
    Supported operators: = != > < >= <=
    """
    tbl_path = os.path.join(DATA_DIR, f"{table}.tbl")

    # ── Guard: table must exist ──
    if not os.path.exists(tbl_path):
        print("ERROR: Table does not exist.")
        return

    # Read column names from metadata
    meta_columns = _read_columns(table)
    col_names = [name for name, _ in meta_columns] if meta_columns else []
    col_types = {name: ctype.upper() for name, ctype in meta_columns}

    # ── Resolve WHERE conditions (shared by all paths) ──
    resolved_conditions: list[dict] = []
    if where_conditions:
        for cond in where_conditions:
            wc = cond["column"]
            wo = cond["operator"]
            wv = cond["value"]
            if wc not in col_names:
                print(f"ERROR: Column '{wc}' does not exist.")
                return
            w_idx = col_names.index(wc)
            w_type = col_types.get(wc, "STRING")
            if (w_type == "STRING" or w_type.startswith("VARCHAR(")) and wo not in ("=", "!="):
                print("ERROR: Invalid operator for STRING type.")
                return
            if w_type == "STRING" or w_type.startswith("VARCHAR("):
                if wv and wv.startswith('"') and wv.endswith('"'):
                    clean_v = wv[1:-1]
                else:
                    clean_v = wv
            else:
                clean_v = wv
            resolved_conditions.append({"index": w_idx, "operator": wo, "value": clean_v, "type": w_type, "column": wc, "logic": cond.get("logic")})

    # ══════════════════════════════════════════════════════════════════
    # GROUP BY PATH
    # ══════════════════════════════════════════════════════════════════
    if isinstance(aggregates, dict):
        agg_functions: list[dict] = aggregates.get("functions", [])
        group_by_cols: list[str] = aggregates.get("group_by", [])
        having: dict | None = aggregates.get("having")
        select_cols: list[str] = aggregates.get("select_columns", [])

        if config.is_debug():
            print()
            print("➤ STORAGE ENGINE")
            print(f"   └─ Open File       : {DATA_DIR}/{table}.tbl")
            print("   └─ Mode            : Read (GROUP BY)")

        # Validate GROUP BY columns exist
        for gc in group_by_cols:
            if gc not in col_names:
                print(f"ERROR: Column '{gc}' does not exist.")
                return

        # Validate SELECT columns — each must be in GROUP BY or be an aggregate
        for sc in select_cols:
            if sc == "*":
                print("ERROR: Cannot SELECT * with GROUP BY.")
                return
            if sc not in group_by_cols:
                print(f"ERROR: Column '{sc}' must appear in GROUP BY or be aggregated.")
                return

        # Validate aggregate columns exist
        for agg in agg_functions:
            ac = agg["column"]
            if ac is not None and ac not in col_names:
                print(f"ERROR: Column '{ac}' does not exist.")
                return
            a_type = col_types.get(ac, "STRING") if ac else "INT"
            is_num = a_type in ("INT", "FLOAT", "BIGINT")
            if agg["function"] in ("SUM", "AVG") and ac is not None and not is_num:
                print(f"ERROR: {agg['function']} requires a numeric column.")
                return

        # 1. Load all rows
        index_used = False
        matching_line_numbers: set[int] = set()
        
        if (resolved_conditions and len(resolved_conditions) == 1 and 
            resolved_conditions[0].get("logic") is None):  # Single simple condition
            cond = resolved_conditions[0]
            col_name = cond["column"]
            operator = cond["operator"]
            value = cond["value"]
            
            # Check if index exists for this column
            if index_manager.index_exists(table, col_name):
                if operator == "=":
                    # Use hash index
                    hash_index = index_manager.load_hash_index(table, col_name)
                    if hash_index:
                        matching_line_numbers = set(index_manager.search_hash(hash_index, value))
                        index_used = True
                        if config.is_debug():
                            print()
                            print("➤ INDEX MANAGER")
                            print(f"   └─ Using HASH index on {col_name}")
                            print(f"   └─ Matching rows: {len(matching_line_numbers)}")
                
                elif operator in (">", "<", ">=", "<="):
                    # Use sorted index
                    sorted_index = index_manager.load_sorted_index(table, col_name)
                    if sorted_index:
                        matching_line_numbers = set(index_manager.search_range(sorted_index, operator, value))
                        index_used = True
                        if config.is_debug():
                            print()
                            print("➤ INDEX MANAGER")
                            print(f"   └─ Using SORTED index on {col_name}")
                            print(f"   └─ Operator: {operator}")
                            print(f"   └─ Matching rows: {len(matching_line_numbers)}")
        
        all_rows: list[list[str]] = []
        if index_used and matching_line_numbers:
            # Load only matching rows using index
            with open(tbl_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f):
                    line = line.strip()
                    if line and line_num in matching_line_numbers:
                        all_rows.append(line.split(","))
        else:
            # Full table scan
            if config.is_debug() and resolved_conditions:
                print()
                print("➤ INDEX MANAGER")
                print(f"   └─ No index → Full Scan")
            
            with open(tbl_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        all_rows.append(line.split(","))

        # 2. Apply WHERE filtering
        if resolved_conditions:
            rows = [r for r in all_rows if _match_all(r, resolved_conditions)]
        else:
            rows = all_rows

        if config.is_debug() and resolved_conditions:
            print()
            print("➤ FILTER")
            print("   └─ Conditions      :")
            for rc in resolved_conditions:
                print(f"        {rc['column']} {rc['operator']} {rc['value']}")
            print(f"   └─ Matching Rows   : {len(rows)}")

        # 3. Group rows by GROUP BY columns
        gb_indices = [col_names.index(gc) for gc in group_by_cols]
        groups: dict[tuple, list[list[str]]] = {}
        for row in rows:
            key = tuple(row[idx] if idx < len(row) else "NULL" for idx in gb_indices)
            groups.setdefault(key, []).append(row)

        if config.is_debug():
            print()
            print("➤ GROUP BY")
            print(f"   └─ Columns         : {', '.join(group_by_cols)}")
            print(f"   └─ Groups Found    : {len(groups)}")

        # 4. Compute aggregates per group and build result rows
        # Header: select_cols first, then aggregate labels
        # Use aliases for display when present
        agg_aliases: dict[str, str] = aggregates.get("aliases", {})
        # Reverse alias map: original_label → alias
        alias_rev: dict[str, str] = {v: k for k, v in agg_aliases.items()}

        headers: list[str] = list(select_cols)
        # Also build internal_headers (canonical names for ORDER BY lookup)
        internal_headers: list[str] = list(select_cols)
        for agg in agg_functions:
            cd = agg["column"] if agg["column"] is not None else "*"
            canon = f"{agg['function']}({cd})"
            internal_headers.append(canon)
            if agg.get("alias"):
                headers.append(agg["alias"])
            else:
                headers.append(canon)

        result_rows: list[list[str]] = []
        for key, group_rows in groups.items():
            result_row: list[str] = []
            # Group-by column values
            for v in key:
                result_row.append(v)
            # Aggregate values
            for agg in agg_functions:
                val = _compute_aggregate(
                    agg["function"], agg["column"],
                    group_rows, col_names, col_types,
                )
                result_row.append(str(val))
            result_rows.append(result_row)

        if config.is_debug():
            for key, group_rows in groups.items():
                print(f"   └─ Group {key}  : {len(group_rows)} row(s)")

        # 5. Apply HAVING filter
        if having:
            h_func = having["function"]
            h_col = having["column"]
            h_op = having["operator"]
            h_val = having["value"]

            filtered_rows: list[list[str]] = []
            for key, result_row in zip(groups.keys(), result_rows):
                group_rows = groups[key]
                h_result = _compute_aggregate(
                    h_func, h_col, group_rows, col_names, col_types,
                )
                # Compare aggregate result against HAVING value
                try:
                    a = float(h_result) if h_result != "NULL" else None
                    b = float(h_val)
                except (ValueError, TypeError):
                    a, b = None, None

                passed = False
                if a is not None and b is not None:
                    if h_op == "=":
                        passed = a == b
                    elif h_op == "!=":
                        passed = a != b
                    elif h_op == ">":
                        passed = a > b
                    elif h_op == "<":
                        passed = a < b
                    elif h_op == ">=":
                        passed = a >= b
                    elif h_op == "<=":
                        passed = a <= b

                if passed:
                    filtered_rows.append(result_row)

            result_rows = filtered_rows

            if config.is_debug():
                cd = h_col if h_col is not None else "*"
                print()
                print("➤ HAVING")
                print(f"   └─ Condition       : {h_func}({cd}) {h_op} {h_val}")
                print(f"   └─ Groups Remaining: {len(result_rows)}")

        # 6. Apply ORDER BY on grouped results (multi-column)
        if order_by:
            ob_list = order_by if isinstance(order_by, list) else [order_by]

            # Resolve each ORDER BY entry to an index + numeric flag
            sort_specs: list[tuple[int, bool, bool]] = []  # (idx, reverse, is_numeric)
            for ob_entry in ob_list:
                ob_val = ob_entry.get("value") or ob_entry.get("column", "")
                ob_dir = ob_entry.get("direction", "ASC")
                reverse = ob_dir == "DESC"

                # Try display headers first (alias or canon)
                if ob_val in headers:
                    ob_idx = headers.index(ob_val)
                elif ob_val in internal_headers:
                    ob_idx = internal_headers.index(ob_val)
                elif ob_val in agg_aliases:
                    # ob_val is an alias → look up display header
                    if ob_val in headers:
                        ob_idx = headers.index(ob_val)
                    else:
                        canon = agg_aliases[ob_val]
                        if canon in internal_headers:
                            ob_idx = internal_headers.index(canon)
                        else:
                            print(f"ERROR: Column or alias '{ob_val}' does not exist in result set.")
                            return
                else:
                    print(f"ERROR: Column or alias '{ob_val}' does not exist in result set.")
                    return

                # Determine if numeric
                canon_name = internal_headers[ob_idx]
                if canon_name in col_types:
                    is_numeric = col_types[canon_name] in ("INT", "FLOAT", "BIGINT")
                elif "(" in canon_name:
                    is_numeric = True  # aggregate results are numeric
                else:
                    is_numeric = False

                sort_specs.append((ob_idx, reverse, is_numeric))

            # Stable sort: apply from last key to first
            for ob_idx, reverse, is_numeric in reversed(sort_specs):
                if is_numeric:
                    result_rows.sort(
                        key=lambda r, _i=ob_idx: (
                            1 if r[_i] == "NULL" else 0,
                            float(r[_i]) if r[_i] != "NULL" else 0.0,
                        ),
                        reverse=reverse,
                    )
                else:
                    result_rows.sort(
                        key=lambda r, _i=ob_idx: (
                            1 if r[_i] == "NULL" else 0,
                            r[_i] if r[_i] != "NULL" else "",
                        ),
                        reverse=reverse,
                    )

            if config.is_debug():
                print()
                print("➤ ORDER BY")
                for ob_entry in ob_list:
                    ob_val = ob_entry.get("value") or ob_entry.get("column", "")
                    ob_dir = ob_entry.get("direction", "ASC")
                    print(f"   └─ Column          : {ob_val}")
                    print(f"   └─ Direction       : {ob_dir}")

        # 7. Print formatted grouped table
        if not result_rows:
            print("No rows found.")
            return

        num_cols = len(headers)
        widths = [len(h) for h in headers]
        for row in result_rows:
            for ci in range(num_cols):
                val = row[ci] if ci < len(row) else ""
                widths[ci] = max(widths[ci], len(val))

        header_line = " | ".join(headers[ci].ljust(widths[ci]) for ci in range(num_cols))
        separator = "-" * len(header_line)

        print()
        print(header_line)
        print(separator)
        for row in result_rows:
            line = " | ".join(
                (row[ci] if ci < len(row) else "").ljust(widths[ci])
                for ci in range(num_cols)
            )
            print(line)
        print()
        return

    # ══════════════════════════════════════════════════════════════════
    # SIMPLE AGGREGATE PATH (no GROUP BY) — backward-compatible list
    # ══════════════════════════════════════════════════════════════════
    if isinstance(aggregates, list) and aggregates:
        if config.is_debug():
            print()
            print("➤ STORAGE ENGINE")
            print(f"   └─ Open File       : {DATA_DIR}/{table}.tbl")
            print("   └─ Mode            : Read (Aggregate)")

        # Read all rows
        index_used = False
        matching_line_numbers: set[int] = set()
        
        if (resolved_conditions and len(resolved_conditions) == 1 and 
            resolved_conditions[0].get("logic") is None):  # Single simple condition
            cond = resolved_conditions[0]
            col_name = cond["column"]
            operator = cond["operator"]
            value = cond["value"]
            
            # Check if index exists for this column
            if index_manager.index_exists(table, col_name):
                if operator == "=":
                    # Use hash index
                    hash_index = index_manager.load_hash_index(table, col_name)
                    if hash_index:
                        matching_line_numbers = set(index_manager.search_hash(hash_index, value))
                        index_used = True
                        if config.is_debug():
                            print()
                            print("➤ INDEX MANAGER")
                            print(f"   └─ Using HASH index on {col_name}")
                            print(f"   └─ Matching rows: {len(matching_line_numbers)}")
                
                elif operator in (">", "<", ">=", "<="):
                    # Use sorted index
                    sorted_index = index_manager.load_sorted_index(table, col_name)
                    if sorted_index:
                        matching_line_numbers = set(index_manager.search_range(sorted_index, operator, value))
                        index_used = True
                        if config.is_debug():
                            print()
                            print("➤ INDEX MANAGER")
                            print(f"   └─ Using SORTED index on {col_name}")
                            print(f"   └─ Operator: {operator}")
                            print(f"   └─ Matching rows: {len(matching_line_numbers)}")
        
        all_rows: list[list[str]] = []
        if index_used and matching_line_numbers:
            # Load only matching rows using index
            with open(tbl_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f):
                    line = line.strip()
                    if line and line_num in matching_line_numbers:
                        all_rows.append(line.split(","))
        else:
            # Full table scan
            if config.is_debug() and resolved_conditions:
                print()
                print("➤ INDEX MANAGER")
                print(f"   └─ No index → Full Scan")
            
            with open(tbl_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        all_rows.append(line.split(","))

        # Filter
        if resolved_conditions:
            rows = [r for r in all_rows if _match_all(r, resolved_conditions)]
        else:
            rows = all_rows

        if config.is_debug() and resolved_conditions:
            print()
            print("➤ FILTER")
            print("   └─ Conditions      :")
            for rc in resolved_conditions:
                print(f"        {rc['column']} {rc['operator']} {rc['value']}")
            print(f"   └─ Matching Rows   : {len(rows)}")

        # Compute each aggregate
        results: list[tuple[str, str]] = []   # (label, value)
        for agg in aggregates:
            func = agg["function"]
            agg_col = agg["column"]
            col_display = agg_col if agg_col is not None else "*"

            if func == "COUNT" and agg_col is None:
                result = len(rows)
            else:
                # Validate column
                if agg_col not in col_names:
                    print(f"ERROR: Column '{agg_col}' does not exist.")
                    return
                a_idx = col_names.index(agg_col)
                a_type = col_types.get(agg_col, "STRING")
                is_num = a_type in ("INT", "FLOAT", "BIGINT")

                if func in ("SUM", "AVG") and not is_num:
                    print(f"ERROR: {func} requires a numeric column.")
                    return

                # Filter out NULL values for aggregates
                if is_num:
                    values = [float(r[a_idx]) for r in rows
                              if a_idx < len(r) and r[a_idx] != "NULL"]
                else:
                    values = [r[a_idx] for r in rows
                              if a_idx < len(r) and r[a_idx] != "NULL"]

                if not values:
                    results.append((f"{func}({col_display})", "NULL"))
                    continue

                if func == "COUNT":
                    result = len(values)
                elif func == "SUM":
                    result = sum(values)
                elif func == "AVG":
                    result = sum(values) / len(values)
                elif func == "MIN":
                    result = min(values)
                elif func == "MAX":
                    result = max(values)
                else:
                    print(f"ERROR: Unknown aggregate function '{func}'.")
                    return

                # Clean display for INT results
                if is_num and isinstance(result, float) and result == int(result) and func != "AVG":
                    result = int(result)

            results.append((f"{func}({col_display})", str(result)))

            if config.is_debug():
                print()
                print("➤ AGGREGATE")
                print(f"   └─ Function        : {func}")
                print(f"   └─ Column          : {col_display}")
                print(f"   └─ Rows Evaluated  : {len(rows)}")
                print(f"   └─ Result          : {result}")

        # Print all results
        print()
        for label, val in results:
            print(f"{label} = {val}")
        print()
        return

    # ══════════════════════════════════════════════════════════════════
    # NORMAL SELECT PATH
    # ══════════════════════════════════════════════════════════════════

    # ── Resolve projected columns & indices ──
    if columns == "*":
        projected_names = col_names
        projected_indices = list(range(len(col_names)))
    else:
        # Validate each requested column exists
        for c in columns:
            if c not in col_names:
                print(f"ERROR: Column '{c}' does not exist.")
                return
        projected_names = list(columns)
        projected_indices = [col_names.index(c) for c in columns]

    if config.is_debug():
        print()
        print("➤ STORAGE ENGINE")
        print(f"   └─ Open File       : {DATA_DIR}/{table}.tbl")
        print("   └─ Mode            : Read")
        cols_display = "*" if columns == "*" else ", ".join(projected_names)
        print(f"   └─ Columns         : {cols_display}")

    # ── Try to use index if a simple WHERE condition exists ──
    index_used = False
    matching_line_numbers: set[int] = set()
    
    if (resolved_conditions and len(resolved_conditions) == 1 and 
        resolved_conditions[0].get("logic") is None):  # Single simple condition
        cond = resolved_conditions[0]
        col_name = cond["column"]
        operator = cond["operator"]
        value = cond["value"]
        
        # Check if index exists for this column
        if index_manager.index_exists(table, col_name):
            if operator == "=":
                # Use hash index
                hash_index = index_manager.load_hash_index(table, col_name)
                if hash_index:
                    matching_line_numbers = set(index_manager.search_hash(hash_index, value))
                    index_used = True
                    if config.is_debug():
                        print()
                        print("➤ INDEX MANAGER")
                        print(f"   └─ Using HASH index on {col_name}")
                        print(f"   └─ Matching rows: {len(matching_line_numbers)}")
            
            elif operator in (">", "<", ">=", "<="):
                # Use sorted index
                sorted_index = index_manager.load_sorted_index(table, col_name)
                if sorted_index:
                    matching_line_numbers = set(index_manager.search_range(sorted_index, operator, value))
                    index_used = True
                    if config.is_debug():
                        print()
                        print("➤ INDEX MANAGER")
                        print(f"   └─ Using SORTED index on {col_name}")
                        print(f"   └─ Operator: {operator}")
                        print(f"   └─ Matching rows: {len(matching_line_numbers)}")

    # Read rows (either indexed or full scan)
    all_rows: list[list[str]] = []
    if index_used and matching_line_numbers:
        # Load only matching rows using index
        with open(tbl_path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f):
                line = line.strip()
                if line and line_num in matching_line_numbers:
                    all_rows.append(line.split(","))
    else:
        # Full table scan
        if config.is_debug() and resolved_conditions:
            print()
            print("➤ INDEX MANAGER")
            print(f"   └─ No index → Full Scan")
        
        with open(tbl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    all_rows.append(line.split(","))

    # ── Filter rows ──
    if resolved_conditions:
        rows = [r for r in all_rows if _match_all(r, resolved_conditions)]
    else:
        rows = all_rows

    if config.is_debug() and resolved_conditions:
        print()
        print("➤ FILTER")
        print("   └─ Conditions      :")
        for rc in resolved_conditions:
            print(f"        {rc['column']} {rc['operator']} {rc['value']}")
        print(f"   └─ Matching Rows   : {len(rows)}")

    # ── ORDER BY (multi-column) ──
    if order_by:
        ob_list = order_by if isinstance(order_by, list) else [order_by]

        sort_specs: list[tuple[int, bool, bool]] = []  # (idx, reverse, is_numeric)
        for ob_entry in ob_list:
            ob_col = ob_entry.get("value") or ob_entry.get("column", "")
            ob_dir = ob_entry.get("direction", "ASC")
            if ob_col not in col_names:
                print(f"ERROR: Column '{ob_col}' does not exist.")
                return
            ob_idx = col_names.index(ob_col)
            ob_type = col_types.get(ob_col, "STRING")
            is_numeric = ob_type in ("INT", "FLOAT", "BIGINT")
            reverse = ob_dir == "DESC"
            sort_specs.append((ob_idx, reverse, is_numeric))

        # Stable sort: apply from last key to first
        for ob_idx, reverse, is_numeric in reversed(sort_specs):
            if is_numeric:
                rows.sort(
                    key=lambda r, _i=ob_idx: (
                        1 if (_i >= len(r) or r[_i] == "NULL") else 0,
                        float(r[_i]) if (_i < len(r) and r[_i] != "NULL") else 0.0
                    ),
                    reverse=reverse,
                )
            else:
                rows.sort(
                    key=lambda r, _i=ob_idx: (
                        1 if (_i >= len(r) or r[_i] == "NULL") else 0,
                        r[_i] if (_i < len(r) and r[_i] != "NULL") else ""
                    ),
                    reverse=reverse,
                )

        if config.is_debug():
            print()
            print("➤ ORDER BY")
            for ob_entry in ob_list:
                ob_col = ob_entry.get("value") or ob_entry.get("column", "")
                ob_dir = ob_entry.get("direction", "ASC")
                is_numeric = col_types.get(ob_col, "STRING") in ("INT", "FLOAT", "BIGINT")
                print(f"   └─ Column          : {ob_col}")
                print(f"   └─ Direction       : {ob_dir}")
                print(f"   └─ Type            : {'Numeric' if is_numeric else 'Lexicographic'}")


    # ── No results ──
    if not rows:
        print("No rows found.")
        return

    # ── Build aligned output (only projected columns) ──
    if not projected_names:
        for row in rows:
            print(" | ".join(row))
        return

    num_proj = len(projected_names)
    widths = [len(name) for name in projected_names]
    for row in rows:
        for pi, ci in enumerate(projected_indices):
            val = row[ci] if ci < len(row) else ""
            widths[pi] = max(widths[pi], len(val))

    header = " | ".join(projected_names[pi].ljust(widths[pi]) for pi in range(num_proj))
    separator = "-" * len(header)

    print()
    print(header)
    print(separator)
    for row in rows:
        line = " | ".join(
            (row[ci] if ci < len(row) else "").ljust(widths[pi])
            for pi, ci in enumerate(projected_indices)
        )
        print(line)
    print()


# ── INDEX MANAGEMENT ──────────────────────────────────────────────────

def _rebuild_indexes_for_table(table: str) -> None:
    """Rebuild all existing indexes for a table.
    
    This function is called after INSERT, UPDATE, or DELETE operations
    to keep indexes in sync with the data file.
    """
    import os
    import glob
    
    # Find all indexes for this table
    index_dir = "index"
    pattern = os.path.join(index_dir, f"{table}_*.hash")
    
    # Get all hash index files for this table
    hash_files = glob.glob(pattern)
    
    for hash_file in hash_files:
        # Extract column name from filename: table_column.hash
        filename = os.path.basename(hash_file)
        # Format: {table}_{column}.hash
        col_name = filename[len(table) + 1:-5]  # Remove "table_" prefix and ".hash" suffix
        
        # Rebuild the index for this column
        index_manager.create_index(table, col_name)


# ── helpers ───────────────────────────────────────────────────────────

def _match_all(row: list[str], conditions: list[dict]) -> bool:
    """Return True if the row matches the conditions (AND / OR logic)."""
    result = False
    for cond in conditions:
        idx = cond["index"]
        hit = idx < len(row) and _compare(
            row[idx], cond["operator"], cond["value"], cond["type"]
        )
        logic = cond.get("logic")
        if logic is None:
            result = hit          # first condition
        elif logic == "AND":
            result = result and hit
        elif logic == "OR":
            result = result or hit
    return result


def _compare(row_val: str, operator: str, target: str, col_type: str) -> bool:
    """Compare row_val against target using the given operator.

    For INT / FLOAT / BIGINT columns, values are cast before comparison.
    For STRING / VARCHAR columns, only = and != are allowed (caller must guard).
    """
    if col_type in ("INT", "FLOAT", "BIGINT"):
        try:
            a = float(row_val)
            b = float(target)
        except ValueError:
            return False
        if operator == "=":
            return a == b
        if operator == "!=":
            return a != b
        if operator == ">":
            return a > b
        if operator == "<":
            return a < b
        if operator == ">=":
            return a >= b
        if operator == "<=":
            return a <= b
    else:
        # STRING / VARCHAR — only = and !=
        if operator == "=":
            return row_val == target
        if operator == "!=":
            return row_val != target
    return False


def _read_columns(table: str) -> list[tuple[str, str]]:
    """Read column definitions from metadata/<table>.meta.

    Returns a list of (name, type) tuples, or an empty list if the
    metadata file is missing or malformed.
    """
    meta_path = os.path.join(META_DIR, f"{table}.meta")
    if not os.path.exists(meta_path):
        return []

    columns = []
    with open(meta_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line == "Columns:":
                continue
            # Split into name + rest-of-line to preserve types like VARCHAR(50)
            idx = line.index(" ") if " " in line else -1
            if idx > 0:
                col_name = line[:idx]
                col_type = line[idx + 1:]
                columns.append((col_name, col_type))
    return columns


def _validate_and_clean(values: list[str], columns: list[tuple[str, str]]) -> list[str] | None:
    """Validate each value against its column type and return cleaned values.

    - INT   : must be unquoted digits (optional leading minus)
    - FLOAT : must be unquoted valid float
    - STRING: must be enclosed in double quotes; quotes are stripped for storage

    Returns the cleaned value list on success, or None on failure.
    """
    cleaned: list[str] = []

    if config.is_debug():
        print()
        print("➤ TYPE VALIDATION")

    for (col_name, col_type), raw in zip(columns, values):
        col_type = col_type.upper()
        ok = True

        # NULL is valid for any column type
        if raw == "NULL":
            cleaned.append("NULL")
            if config.is_debug():
                print(f"   └─ Column : {col_name} ({col_type})")
                print(f"   └─ Value  : NULL")
                print(f"   └─ Status : OK (NULL)")
            continue

        if col_type == "INT":
            if raw.startswith('"') and raw.endswith('"'):
                ok = False
            elif not re.fullmatch(r"-?\d+", raw):
                ok = False
            if ok:
                cleaned.append(raw)

        elif col_type == "FLOAT":
            if raw.startswith('"') and raw.endswith('"'):
                ok = False
            else:
                try:
                    float(raw)
                except ValueError:
                    ok = False
            if ok:
                cleaned.append(raw)

        elif col_type == "STRING":
            if raw.startswith('"') and raw.endswith('"'):
                cleaned.append(raw[1:-1])  # strip quotes for storage
            else:
                ok = False

        elif col_type.startswith("VARCHAR("):
            # Extract max length from VARCHAR(n)
            max_len = int(col_type[8:-1])
            if raw.startswith('"') and raw.endswith('"'):
                stripped = raw[1:-1]
                if len(stripped) > max_len:
                    print(f"ERROR: Value exceeds VARCHAR length.")
                    return None
                cleaned.append(stripped)
            else:
                ok = False

        else:
            # Unknown type — pass through without validation
            cleaned.append(raw)

        if config.is_debug():
            status = "OK" if ok else "INVALID"
            print(f"   └─ Column : {col_name} ({col_type})")
            print(f"   └─ Value  : {raw}")
            print(f"   └─ Status : {status}")

        if not ok:
            print(f"ERROR: Type mismatch for column {col_name}.")
            return None

    return cleaned


# ── INSERT ────────────────────────────────────────────────────────────

def insert(table: str, insert_columns: list[str] | None,
           rows: list[list[str]]) -> None:
    """Append one or more rows to data/<table>.tbl.

    insert_columns: explicit column list from the statement, or None for
                    positional values that must match all metadata columns.
    rows:           list of value-lists (one per row to insert).

    Validates column count, data types, and primary key uniqueness per row.
    Rows with duplicate PKs are skipped; other valid rows are still inserted.
    """
    tbl_path = os.path.join(DATA_DIR, f"{table}.tbl")

    # ── Guard: table must exist ──
    if not os.path.exists(tbl_path):
        print("ERROR: Table does not exist.")
        return

    meta_columns = _read_columns(table)  # [(name, type), ...]
    col_names = [name for name, _ in meta_columns] if meta_columns else []

    # ── Validate supplied column names (if given) ──
    if insert_columns is not None and meta_columns:
        for c in insert_columns:
            if c not in col_names:
                print(f"ERROR: Column '{c}' does not exist.")
                return
        # Primary key must be included
        pk_name = col_names[0]
        if pk_name not in insert_columns:
            print(f"ERROR: Primary key column '{pk_name}' must be provided.")
            return

    # ── Collect existing PKs for uniqueness check ──
    existing_pks: set[str] = set()
    if meta_columns:
        with open(tbl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    existing_pks.add(line.split(",")[0])

    if config.is_debug():
        print()
        print("➤ STORAGE ENGINE")
        print(f"   └─ Open File       : {DATA_DIR}/{table}.tbl")
        print("   └─ Mode            : Append (multi-row)")
        print(f"   └─ Rows to Insert  : {len(rows)}")

    inserted_count = 0

    with open(tbl_path, "a", encoding="utf-8") as f:
        for row_idx, raw_values in enumerate(rows):
            # ── Build full-width row ──
            if insert_columns is not None and meta_columns:
                # Column-specified: fill defaults, then map provided values
                if len(raw_values) != len(insert_columns):
                    print(f"ERROR: Row {row_idx + 1} — column count mismatch "
                          f"(expected {len(insert_columns)}, got {len(raw_values)}).")
                    continue
                # Start with NULL defaults for every column
                full_values: list[str] = []
                for _, ctype in meta_columns:
                    full_values.append("NULL")
                # Place supplied values at their correct positions
                for ci, cname in enumerate(insert_columns):
                    target_idx = col_names.index(cname)
                    full_values[target_idx] = raw_values[ci]
            else:
                # Positional: row must match full column count
                full_values = list(raw_values)
                if meta_columns and len(full_values) != len(meta_columns):
                    print(f"ERROR: Row {row_idx + 1} — column count mismatch "
                          f"(expected {len(meta_columns)}, got {len(full_values)}).")
                    continue

            # ── Type validation ──
            if meta_columns:
                cleaned = _validate_and_clean(full_values, meta_columns)
                if cleaned is None:
                    print(f"(Skipping row {row_idx + 1})")
                    continue
                full_values = cleaned

            # ── Primary key uniqueness ──
            if meta_columns:
                pk_name = col_names[0]
                new_pk = full_values[0]

                if config.is_debug():
                    print()
                    print("➤ CONSTRAINT CHECK")
                    print(f"   └─ Primary Key Column : {pk_name}")
                    print(f"   └─ New Value          : {new_pk}")

                if new_pk in existing_pks:
                    if config.is_debug():
                        print("   └─ Duplicate Found!")
                        print(f"   └─ Skipping row {row_idx + 1}.")
                    print(f"ERROR: Duplicate primary key value '{new_pk}'. Skipping row {row_idx + 1}.")
                    continue

                if config.is_debug():
                    print("   └─ No Conflict Detected.")

                existing_pks.add(new_pk)

            row_str = ",".join(full_values)

            if config.is_debug():
                print(f"   └─ Data Written    : {row_str}")

            f.write(row_str + "\n")
            inserted_count += 1

    if config.is_debug():
        print()
        print("➤ FILE SYSTEM")
        print(f"   └─ {table}.tbl updated")
        print(f"   └─ Rows Written    : {inserted_count} / {len(rows)}")
        print()
        print("FINAL RESULT")
        print("────────────────────────────────────────────────────────────")
        print(f"✅ {inserted_count} Row(s) Inserted Successfully")
        print("════════════════════════════════════════════════════════════")
    else:
        print("Row(s) Inserted Successfully")

    # Rebuild indexes for this table
    _rebuild_indexes_for_table(table)


# ── UPDATE ────────────────────────────────────────────────────────────

def update(table: str, set_clauses: list[dict],
           where_conditions: list[dict] | None = None) -> None:
    """Update rows in data/<table>.tbl where all conditions match.

    set_clauses is a list of {column, value} dicts.
    where_conditions is a list of {column, operator, value} dicts (AND logic).
    Rewrites the entire file after modification.
    """
    tbl_path = os.path.join(DATA_DIR, f"{table}.tbl")

    # ── Guard: table must exist ──
    if not os.path.exists(tbl_path):
        print("ERROR: Table does not exist.")
        return

    columns = _read_columns(table)
    col_names = [name for name, _ in columns]
    col_types = {name: ctype.upper() for name, ctype in columns}

    # ── Resolve SET clauses ──
    resolved_sets: list[dict] = []
    for sc in set_clauses:
        s_col = sc["column"]
        s_val = sc["value"]
        if s_col not in col_names:
            print(f"ERROR: Column '{s_col}' does not exist.")
            return
        s_idx = col_names.index(s_col)
        s_type = col_types.get(s_col, "STRING")

        # Clean / validate set value by type
        if s_type == "STRING":
            if s_val.startswith('"') and s_val.endswith('"'):
                clean_val = s_val[1:-1]
            else:
                clean_val = s_val
        elif s_type.startswith("VARCHAR("):
            max_len = int(s_type[8:-1])
            if s_val.startswith('"') and s_val.endswith('"'):
                clean_val = s_val[1:-1]
                if len(clean_val) > max_len:
                    print("ERROR: Value exceeds VARCHAR length.")
                    return
            else:
                clean_val = s_val
        elif s_type == "INT":
            if not re.fullmatch(r"-?\d+", s_val):
                print(f"ERROR: Type mismatch for column {s_col}.")
                return
            clean_val = s_val
        elif s_type == "FLOAT":
            try:
                float(s_val)
            except ValueError:
                print(f"ERROR: Type mismatch for column {s_col}.")
                return
            clean_val = s_val
        else:
            clean_val = s_val

        resolved_sets.append({"index": s_idx, "value": clean_val, "column": s_col})

    # ── Resolve WHERE conditions ──
    resolved_conditions: list[dict] = []
    if where_conditions:
        for cond in where_conditions:
            wc = cond["column"]
            wo = cond["operator"]
            wv = cond["value"]
            if wc not in col_names:
                print(f"ERROR: Column '{wc}' does not exist.")
                return
            w_idx = col_names.index(wc)
            w_type = col_types.get(wc, "STRING")
            if (w_type == "STRING" or w_type.startswith("VARCHAR(")) and wo not in ("=", "!="):
                print("ERROR: Invalid operator for STRING type.")
                return
            if w_type == "STRING" or w_type.startswith("VARCHAR("):
                if wv.startswith('"') and wv.endswith('"'):
                    clean_v = wv[1:-1]
                else:
                    clean_v = wv
            else:
                clean_v = wv
            resolved_conditions.append({"index": w_idx, "operator": wo, "value": clean_v, "type": w_type, "column": wc, "logic": cond.get("logic")})

    # ── Read all rows ──
    all_rows: list[list[str]] = []
    with open(tbl_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                all_rows.append(line.split(","))

    # ── Update matching rows ──
    match_count = 0
    for row in all_rows:
        if _match_all(row, resolved_conditions):
            for rs in resolved_sets:
                row[rs["index"]] = rs["value"]
            match_count += 1

    if config.is_debug():
        print()
        print("➤ FILTER")
        print("   └─ Conditions      :")
        for rc in resolved_conditions:
            print(f"        {rc['column']} {rc['operator']} {rc['value']}")
        print(f"   └─ Matching Rows   : {match_count}")

    if match_count == 0:
        print("No rows updated.")
        return

    # ── Rewrite file ──
    if config.is_debug():
        print()
        print("➤ STORAGE ENGINE")
        print(f"   └─ Open File       : {DATA_DIR}/{table}.tbl")
        print("   └─ Mode            : Write")
        print(f"   └─ Rows Modified   : {match_count}")

    with open(tbl_path, "w", encoding="utf-8") as f:
        for row in all_rows:
            f.write(",".join(row) + "\n")

    if config.is_debug():
        print()
        print("➤ FILE SYSTEM")
        print(f"   └─ {table}.tbl updated")
        print()
        print("FINAL RESULT")
        print("────────────────────────────────────────────────────────────")
        print("✅ Row(s) Updated Successfully")
        print("════════════════════════════════════════════════════════════")
    else:
        print("Row(s) Updated Successfully")

    # Rebuild indexes for this table
    _rebuild_indexes_for_table(table)


# ── DELETE ────────────────────────────────────────────────────────────

def delete(table: str, where_conditions: list[dict] | None = None) -> None:
    """Delete rows from data/<table>.tbl.

    If where_conditions is None, truncates the table (deletes all rows).
    Otherwise deletes rows matching all conditions (AND logic).
    Metadata is preserved in both cases.
    """
    tbl_path = os.path.join(DATA_DIR, f"{table}.tbl")

    # ── Guard: table must exist ──
    if not os.path.exists(tbl_path):
        print("ERROR: Table does not exist.")
        return

    # ── Truncate (no WHERE) ──
    if where_conditions is None:
        if config.is_debug():
            print()
            print("➤ STORAGE ENGINE")
            print("   └─ Mode            : Truncate")
            print("   └─ Rows Deleted    : ALL")

        with open(tbl_path, "w", encoding="utf-8") as f:
            pass  # clear contents

        if config.is_debug():
            print()
            print("➤ FILE SYSTEM")
            print(f"   └─ {table}.tbl updated")
            print()
            print("FINAL RESULT")
            print("────────────────────────────────────────────────────────────")
            print("✅ Row(s) Deleted Successfully")
            print("════════════════════════════════════════════════════════════")
        else:
            print("Row(s) Deleted Successfully")
        return

    # ── Conditional delete ──
    columns = _read_columns(table)
    col_names = [name for name, _ in columns]
    col_types = {name: ctype.upper() for name, ctype in columns}

    # ── Resolve WHERE conditions ──
    resolved_conditions: list[dict] = []
    if where_conditions:
        for cond in where_conditions:
            wc = cond["column"]
            wo = cond["operator"]
            wv = cond["value"]
            if wc not in col_names:
                print(f"ERROR: Column '{wc}' does not exist.")
                return
            w_idx = col_names.index(wc)
            w_type = col_types.get(wc, "STRING")
            if (w_type == "STRING" or w_type.startswith("VARCHAR(")) and wo not in ("=", "!="):
                print("ERROR: Invalid operator for STRING type.")
                return
            if w_type == "STRING" or w_type.startswith("VARCHAR("):
                if wv.startswith('"') and wv.endswith('"'):
                    clean_v = wv[1:-1]
                else:
                    clean_v = wv
            else:
                clean_v = wv
            resolved_conditions.append({"index": w_idx, "operator": wo, "value": clean_v, "type": w_type, "column": wc, "logic": cond.get("logic")})

    # ── Read all rows ──
    all_rows: list[list[str]] = []
    with open(tbl_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                all_rows.append(line.split(","))

    total = len(all_rows)
    remaining = [r for r in all_rows if not _match_all(r, resolved_conditions)]
    deleted_count = total - len(remaining)

    if config.is_debug():
        print()
        print("➤ FILTER")
        print("   └─ Conditions      :")
        for rc in resolved_conditions:
            print(f"        {rc['column']} {rc['operator']} {rc['value']}")
        print(f"   └─ Matching Rows   : {deleted_count}")
        print()
        print("➤ STORAGE ENGINE")
        print("   └─ Mode            : Rewrite")
        print(f"   └─ Rows Scanned    : {total}")
        print(f"   └─ Rows Deleted    : {deleted_count}")

    if deleted_count == 0:
        print("No rows deleted.")
        return

    # ── Rewrite file ──
    with open(tbl_path, "w", encoding="utf-8") as f:
        for row in remaining:
            f.write(",".join(row) + "\n")

    if config.is_debug():
        print()
        print("➤ FILE SYSTEM")
        print(f"   └─ {table}.tbl updated")
        print()
        print("FINAL RESULT")
        print("────────────────────────────────────────────────────────────")
        print("✅ Row(s) Deleted Successfully")
        print("════════════════════════════════════════════════════════════")
    else:
        print("Row(s) Deleted Successfully")

    # Rebuild indexes for this table
    _rebuild_indexes_for_table(table)


# ── ALTER TABLE ───────────────────────────────────────────────────────

def alter(table: str, operations: list[dict]) -> None:
    """Apply ALTER TABLE operations (ADD, DROP, MODIFY, RENAME_COLUMN, RENAME_TABLE).

    Updates both metadata and data files as required.
    """
    tbl_path = os.path.join(DATA_DIR, f"{table}.tbl")
    meta_path = os.path.join(META_DIR, f"{table}.meta")

    # ── Guard: table must exist ──
    if not os.path.exists(tbl_path):
        print("ERROR: Table does not exist.")
        return

    # Load metadata (column list)
    columns = _read_columns(table)  # list of (name, type)

    # Load all rows into memory
    all_rows: list[list[str]] = []
    with open(tbl_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                all_rows.append(line.split(","))

    structure_changed = False  # track if data file needs rewrite

    if config.is_debug():
        print()
        print("➤ STORAGE ENGINE")
        print(f"   └─ Altering Table  : {table}")
        print(f"   └─ Data File       : {DATA_DIR}/{table}.tbl")
        print(f"   └─ Meta File       : {META_DIR}/{table}.meta")
        print(f"   └─ Rows Loaded     : {len(all_rows)}")
        print(f"   └─ Operations      : {len(operations)}")

    for op in operations:
        action = op["action"]

        # ── ADD COLUMN ────────────────────────────────────────────
        if action == "ADD":
            new_col = op["column"]
            new_type = op["datatype"]
            col_names = [name for name, _ in columns]
            if new_col in col_names:
                print(f"ERROR: Column '{new_col}' already exists.")
                return
            # Determine default value — NULL for all types
            default = "NULL"
            columns.append((new_col, new_type))
            for row in all_rows:
                row.append(default)
            structure_changed = True

            if config.is_debug():
                print()
                print(f"   ➤ ADD COLUMN")
                print(f"      └─ Column       : {new_col}")
                print(f"      └─ Type         : {new_type}")
                print(f"      └─ Default      : '{default}'")

        # ── DROP COLUMN ───────────────────────────────────────────
        elif action == "DROP":
            drop_col = op["column"]
            col_names = [name for name, _ in columns]
            if drop_col not in col_names:
                print(f"ERROR: Column '{drop_col}' does not exist.")
                return
            drop_idx = col_names.index(drop_col)
            if drop_idx == 0:
                print("ERROR: Cannot drop primary key column.")
                return
            columns.pop(drop_idx)
            for row in all_rows:
                if drop_idx < len(row):
                    row.pop(drop_idx)
            structure_changed = True

            if config.is_debug():
                print()
                print(f"   ➤ DROP COLUMN")
                print(f"      └─ Column       : {drop_col}")
                print(f"      └─ Index        : {drop_idx}")

        # ── MODIFY COLUMN ─────────────────────────────────────────
        elif action == "MODIFY":
            mod_col = op["column"]
            new_type = op["datatype"]
            col_names = [name for name, _ in columns]
            if mod_col not in col_names:
                print(f"ERROR: Column '{mod_col}' does not exist.")
                return
            mod_idx = col_names.index(mod_col)
            columns[mod_idx] = (mod_col, new_type)

            if config.is_debug():
                print()
                print(f"   ➤ MODIFY COLUMN")
                print(f"      └─ Column       : {mod_col}")
                print(f"      └─ New Type     : {new_type}")

        # ── RENAME COLUMN ─────────────────────────────────────────
        elif action == "RENAME_COLUMN":
            old_name = op["old"]
            new_name = op["new"]
            col_names = [name for name, _ in columns]
            if old_name not in col_names:
                print(f"ERROR: Column '{old_name}' does not exist.")
                return
            if new_name in col_names:
                print(f"ERROR: Column '{new_name}' already exists.")
                return
            ren_idx = col_names.index(old_name)
            columns[ren_idx] = (new_name, columns[ren_idx][1])

            if config.is_debug():
                print()
                print(f"   ➤ RENAME COLUMN")
                print(f"      └─ Old Name     : {old_name}")
                print(f"      └─ New Name     : {new_name}")

        # ── RENAME TABLE ──────────────────────────────────────────
        elif action == "RENAME_TABLE":
            new_table = op["new_table"]
            new_tbl_path = os.path.join(DATA_DIR, f"{new_table}.tbl")
            new_meta_path = os.path.join(META_DIR, f"{new_table}.meta")
            if os.path.exists(new_tbl_path):
                print(f"ERROR: Table '{new_table}' already exists.")
                return
            os.rename(tbl_path, new_tbl_path)
            if os.path.exists(meta_path):
                os.rename(meta_path, new_meta_path)
            # Update paths for subsequent operations
            tbl_path = new_tbl_path
            meta_path = new_meta_path
            table = new_table

            if config.is_debug():
                print()
                print(f"   ➤ RENAME TABLE")
                print(f"      └─ New Name     : {new_table}")
                print(f"      └─ Data File    : {DATA_DIR}/{new_table}.tbl")
                print(f"      └─ Meta File    : {META_DIR}/{new_table}.meta")

    # ── Rewrite metadata file ──
    with open(meta_path, "w", encoding="utf-8") as f:
        f.write("Columns:\n")
        for col_name, col_type in columns:
            f.write(f"{col_name} {col_type}\n")

    # ── Rewrite data file if structure changed ──
    if structure_changed:
        with open(tbl_path, "w", encoding="utf-8") as f:
            for row in all_rows:
                f.write(",".join(row) + "\n")

    if config.is_debug():
        print()
        print("➤ FILE SYSTEM")
        print(f"   └─ {os.path.basename(meta_path)} updated")
        if structure_changed:
            print(f"   └─ {os.path.basename(tbl_path)} updated")
        print()
        print("FINAL RESULT")
        print("────────────────────────────────────────────────────────────")
        print("✅ Table Altered Successfully")
        print("════════════════════════════════════════════════════════════")
    else:
        print("Table Altered Successfully")
