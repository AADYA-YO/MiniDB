# parser.py — MiniDB Parser

import config


def parse(tokens: list[str]) -> dict:
    """Parse a flat token list into a command dictionary (AST).

    Currently supports:
        CREATE TABLE <table> ( <col> <type>, ... ) ;
        DROP TABLE <table> ;
        INSERT INTO <table> VALUES ( <val1>, <val2>, ... ) ;
        SELECT <cols|*> FROM <table> [WHERE <col> <op> <val> [AND ...]] ;
        UPDATE <table> SET <col> = <val> WHERE <col> <op> <val> [AND ...] ;
        DELETE FROM <table> WHERE <col> <op> <val> [AND ...] ;
        TRUNCATE TABLE <table> ;
        ANALYZE <table> FD <lhs> -> <rhs1>, <rhs2> [FD ...] ;

    Returns an AST dict.  Raises ValueError on malformed input.
    """
    if not tokens:
        raise ValueError("Empty token list — nothing to parse.")

    command = tokens[0].upper()

    if command == "CREATE":
        return _parse_create(tokens)
    if command == "DROP":
        return _parse_drop(tokens)
    if command == "INSERT":
        return _parse_insert(tokens)
    if command == "SELECT":
        return _parse_select(tokens)
    if command == "UPDATE":
        return _parse_update(tokens)
    if command == "DELETE":
        return _parse_delete(tokens)
    if command == "TRUNCATE":
        return _parse_truncate(tokens)
    if command == "ALTER":
        return _parse_alter(tokens)
    if command == "ANALYZE":
        return _parse_analyze(tokens)

    raise ValueError(f"Unsupported command: {tokens[0]}")


_VALID_OPS = ("=", "!=", ">", "<", ">=", "<=")


# ── ALTER TABLE ───────────────────────────────────────────────────────

def _parse_alter(tokens: list[str]) -> dict:
    """ALTER TABLE <table> <operation> [, <operation> ...] ;

    Supported operations:
        ADD <col> <type>
        DROP COLUMN <col>
        MODIFY <col> <type>
        RENAME COLUMN <old> TO <new>
        RENAME TO <new_table>
    Multiple ADD operations may be separated by commas.
    """

    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    if len(tokens) < 4:
        raise ValueError("Incomplete ALTER TABLE statement.")

    if tokens[1].upper() != "TABLE":
        raise ValueError(f"Expected 'TABLE' after 'ALTER', got '{tokens[1]}'.")

    table = tokens[2]

    operations: list[dict] = []
    i = 3
    while i < len(tokens):
        # skip commas between operations
        if tokens[i] == ",":
            i += 1
            continue

        action = tokens[i].upper()

        if action == "ADD":
            # ADD <col> <type>
            if i + 2 >= len(tokens):
                raise ValueError("Incomplete ADD clause in ALTER TABLE.")
            col_name = tokens[i + 1]
            type_token = tokens[i + 2].upper()
            i += 3
            if type_token == "VARCHAR":
                # Expect '(' <n> ')'
                if i + 2 > len(tokens) or tokens[i] != "(":
                    raise ValueError("Invalid VARCHAR definition in ALTER TABLE ADD.")
                n_token = tokens[i + 1]
                if i + 2 >= len(tokens) or tokens[i + 2] != ")":
                    raise ValueError("Invalid VARCHAR definition in ALTER TABLE ADD.")
                if not n_token.isdigit() or int(n_token) <= 0:
                    raise ValueError("Invalid VARCHAR definition in ALTER TABLE ADD.")
                col_type = f"VARCHAR({n_token})"
                i += 3
            else:
                col_type = type_token
            operations.append({"action": "ADD", "column": col_name, "datatype": col_type})

        elif action == "DROP":
            # DROP COLUMN <col>
            if i + 2 >= len(tokens):
                raise ValueError("Incomplete DROP COLUMN clause in ALTER TABLE.")
            if tokens[i + 1].upper() != "COLUMN":
                raise ValueError(f"Expected 'COLUMN' after 'DROP', got '{tokens[i + 1]}'.")
            col_name = tokens[i + 2]
            operations.append({"action": "DROP", "column": col_name})
            i += 3

        elif action == "MODIFY":
            # MODIFY <col> <type>
            if i + 2 >= len(tokens):
                raise ValueError("Incomplete MODIFY clause in ALTER TABLE.")
            col_name = tokens[i + 1]
            type_token = tokens[i + 2].upper()
            i += 3
            if type_token == "VARCHAR":
                if i + 2 > len(tokens) or tokens[i] != "(":
                    raise ValueError("Invalid VARCHAR definition in ALTER TABLE MODIFY.")
                n_token = tokens[i + 1]
                if i + 2 >= len(tokens) or tokens[i + 2] != ")":
                    raise ValueError("Invalid VARCHAR definition in ALTER TABLE MODIFY.")
                if not n_token.isdigit() or int(n_token) <= 0:
                    raise ValueError("Invalid VARCHAR definition in ALTER TABLE MODIFY.")
                col_type = f"VARCHAR({n_token})"
                i += 3
            else:
                col_type = type_token
            operations.append({"action": "MODIFY", "column": col_name, "datatype": col_type})

        elif action == "RENAME":
            # RENAME COLUMN <old> TO <new>  OR  RENAME TO <new_table>
            if i + 1 >= len(tokens):
                raise ValueError("Incomplete RENAME clause in ALTER TABLE.")
            next_kw = tokens[i + 1].upper()
            if next_kw == "COLUMN":
                # RENAME COLUMN <old> TO <new>
                if i + 4 >= len(tokens):
                    raise ValueError("Incomplete RENAME COLUMN clause in ALTER TABLE.")
                old_name = tokens[i + 2]
                if tokens[i + 3].upper() != "TO":
                    raise ValueError(f"Expected 'TO' in RENAME COLUMN, got '{tokens[i + 3]}'.")
                new_name = tokens[i + 4]
                operations.append({"action": "RENAME_COLUMN", "old": old_name, "new": new_name})
                i += 5
            elif next_kw == "TO":
                # RENAME TO <new_table>
                if i + 2 >= len(tokens):
                    raise ValueError("Incomplete RENAME TO clause in ALTER TABLE.")
                new_table = tokens[i + 2]
                operations.append({"action": "RENAME_TABLE", "new_table": new_table})
                i += 3
            else:
                raise ValueError(f"Expected 'COLUMN' or 'TO' after 'RENAME', got '{tokens[i + 1]}'.")

        else:
            raise ValueError(f"Unsupported ALTER TABLE operation: {tokens[i]}")

    if not operations:
        raise ValueError("No operations found in ALTER TABLE statement.")

    ast = {
        "type": "ALTER",
        "table": table,
        "operations": operations,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")
        print("   └─ Operations     :")
        for op in operations:
            if op["action"] == "ADD":
                print(f"       ADD {op['column']} {op['datatype']}")
            elif op["action"] == "DROP":
                print(f"       DROP COLUMN {op['column']}")
            elif op["action"] == "MODIFY":
                print(f"       MODIFY {op['column']} {op['datatype']}")
            elif op["action"] == "RENAME_COLUMN":
                print(f"       RENAME COLUMN {op['old']} TO {op['new']}")
            elif op["action"] == "RENAME_TABLE":
                print(f"       RENAME TO {op['new_table']}")

    return ast


def _parse_where_conditions(tokens: list[str], start: int) -> tuple[list[dict], int]:
    """Parse one or more WHERE conditions joined by AND / OR.

    tokens[start] must be the first column name after WHERE.
    Returns (conditions, end_index) where conditions is a list of
    {column, operator, value, logic} dicts and end_index is the
    position of the first unconsumed token.
    The first condition's logic is None; subsequent ones are 'AND' or 'OR'.
    """
    conditions: list[dict] = []
    i = start
    logic: str | None = None          # first condition has no preceding connector
    while True:
        if i + 2 >= len(tokens):
            raise ValueError("Incomplete WHERE clause.")
        col = tokens[i]
        op = tokens[i + 1]
        if op not in _VALID_OPS:
            raise ValueError(f"Unsupported operator: {op}")
        val = tokens[i + 2]
        conditions.append({
            "column": col,
            "operator": op,
            "value": val,
            "logic": logic,
        })
        i += 3
        if i < len(tokens) and tokens[i].upper() == "AND":
            logic = "AND"
            i += 1
            continue
        if i < len(tokens) and tokens[i].upper() == "OR":
            logic = "OR"
            i += 1
            continue
        break
    return conditions, i


# ── CREATE TABLE / CREATE INDEX ─────────────────────────────────────

def _parse_create(tokens: list[str]) -> dict:
    """Route to CREATE TABLE or CREATE INDEX parser."""
    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    if len(tokens) < 2:
        raise ValueError("Incomplete CREATE statement.")

    if tokens[1].upper() == "TABLE":
        return _parse_create_table(tokens)
    elif tokens[1].upper() == "INDEX":
        return _parse_create_index(tokens)
    else:
        raise ValueError(f"Expected 'TABLE' or 'INDEX' after 'CREATE', got '{tokens[1]}'.")


def _parse_create_table(tokens: list[str]) -> dict:
    """CREATE TABLE <table> ( col1 type1, col2 type2, … ) ;"""

    # Strip trailing semicolon if present (in case called standalone)
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    # Minimum valid: CREATE TABLE t ( c T )  →  7 tokens
    if len(tokens) < 7:
        raise ValueError("Incomplete CREATE TABLE statement.")

    table = tokens[2]  # preserve original case

    if tokens[3] != "(":
        raise ValueError(f"Expected '(' after table name, got '{tokens[3]}'.")

    if tokens[-1] != ")":
        raise ValueError(f"Expected ')' at end of column definitions, got '{tokens[-1]}'.")

    # Tokens between '(' and ')' — parse (name, type) pairs separated by commas
    inner = tokens[4:-1]

    columns = []
    i = 0
    while i < len(inner):
        # skip commas between column definitions
        if inner[i] == ",":
            i += 1
            continue

        col_name = inner[i]
        i += 1

        if i >= len(inner):
            raise ValueError(f"Missing type for column '{col_name}'.")

        type_token = inner[i].upper()
        i += 1

        if type_token == "VARCHAR":
            # Expect '(' <n> ')'
            if (i + 2) > len(inner) or inner[i] != "(":
                raise ValueError("Invalid VARCHAR definition.")
            n_token = inner[i + 1]
            if (i + 2) >= len(inner) or inner[i + 2] != ")":
                raise ValueError("Invalid VARCHAR definition.")
            if not n_token.isdigit() or int(n_token) <= 0:
                raise ValueError("Invalid VARCHAR definition.")
            col_type = f"VARCHAR({n_token})"
            i += 3  # skip '(' n ')'
        else:
            col_type = type_token

        columns.append((col_name, col_type))

    if not columns:
        raise ValueError("No column definitions found.")

    ast = {
        "type": "CREATE",
        "table": table,
        "columns": columns,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")
        print("   └─ Columns        :")
        for cname, ctype in columns:
            print(f"       {cname} {ctype}")

    return ast


def _parse_create_index(tokens: list[str]) -> dict:
    """CREATE INDEX ON <table> ( <column> ) ;"""

    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    # Minimum valid: CREATE INDEX ON t ( c )  →  7 tokens
    if len(tokens) < 7:
        raise ValueError("Incomplete CREATE INDEX statement.")

    if tokens[2].upper() != "ON":
        raise ValueError(f"Expected 'ON' after 'CREATE INDEX', got '{tokens[2]}'.")

    table = tokens[3]

    if tokens[4] != "(":
        raise ValueError(f"Expected '(' after table name, got '{tokens[4]}'.")

    if tokens[-1] != ")":
        raise ValueError(f"Expected ')' at end of CREATE INDEX, got '{tokens[-1]}'.")

    # Get column name
    if len(tokens) < 6:
        raise ValueError("Missing column name in CREATE INDEX.")

    column = tokens[5]

    ast = {
        "type": "CREATE_INDEX",
        "table": table,
        "column": column,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")
        print(f"   └─ Target Column  : {ast['column']}")

    return ast


# ── TRUNCATE TABLE ────────────────────────────────────────────────────

def _parse_truncate(tokens: list[str]) -> dict:
    """TRUNCATE TABLE <table> ;"""

    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    # Minimum valid: TRUNCATE TABLE t  →  3 tokens
    if len(tokens) < 3:
        raise ValueError("Incomplete TRUNCATE TABLE statement.")

    if tokens[1].upper() != "TABLE":
        raise ValueError(f"Expected 'TABLE' after 'TRUNCATE', got '{tokens[1]}'.")

    if len(tokens) > 3:
        raise ValueError("TRUNCATE TABLE does not accept extra tokens.")

    table = tokens[2]

    ast = {
        "type": "TRUNCATE",
        "table": table,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")

    return ast


# ── DROP TABLE ────────────────────────────────────────────────────────

def _parse_drop(tokens: list[str]) -> dict:
    """DROP TABLE <table> ;"""

    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    # Minimum valid: DROP TABLE t  →  3 tokens
    if len(tokens) < 3:
        raise ValueError("Incomplete DROP TABLE statement.")

    if tokens[1].upper() != "TABLE":
        raise ValueError(f"Expected 'TABLE' after 'DROP', got '{tokens[1]}'.")

    table = tokens[2]  # preserve original case

    ast = {
        "type": "DROP",
        "table": table,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")

    return ast


# ── SELECT ────────────────────────────────────────────────────────────

def _parse_select(tokens: list[str]) -> dict:
    """SELECT <cols|*|AGGREGATE(col) [AS alias]> FROM <table>
       [WHERE ...] [GROUP BY ...] [HAVING ...] [ORDER BY ...] ;"""

    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    # Minimum valid: SELECT * FROM t  →  4 tokens
    if len(tokens) < 4:
        raise ValueError("Incomplete SELECT statement.")

    _AGG_FUNCS = ("COUNT", "SUM", "AVG", "MIN", "MAX")
    aggregates: list[dict] = []
    select_columns: list[str] = []          # non-aggregate columns
    aliases: dict[str, str] = {}            # alias → original name / agg label

    # ── Phase 1: Scan SELECT list (between SELECT and FROM) ──
    i = 1
    while i < len(tokens):
        if tokens[i].upper() == "FROM":
            break
        if tokens[i] == ",":
            i += 1
            continue
        # Aggregate: FUNC ( col/star ) [AS alias]
        if (tokens[i].upper() in _AGG_FUNCS
                and i + 3 < len(tokens)
                and tokens[i + 1] == "("
                and tokens[i + 3] == ")"):
            func_name = tokens[i].upper()
            agg_column = tokens[i + 2]
            if agg_column == "*":
                if func_name != "COUNT":
                    raise ValueError(f"{func_name}(*) is not supported. Specify a column.")
                agg_column = None
            agg_entry: dict = {"function": func_name, "column": agg_column}
            i += 4
            # Check for AS alias
            if i < len(tokens) and tokens[i].upper() == "AS":
                if i + 1 >= len(tokens) or tokens[i + 1].upper() == "FROM":
                    raise ValueError("Expected alias after 'AS'.")
                alias = tokens[i + 1]
                agg_entry["alias"] = alias
                cd = agg_column if agg_column is not None else "*"
                aliases[alias] = f"{func_name}({cd})"
                i += 2
            else:
                agg_entry["alias"] = None
            aggregates.append(agg_entry)
            continue
        # Regular column [AS alias] or *
        col_name = tokens[i]
        i += 1
        if col_name != "*" and i < len(tokens) and tokens[i].upper() == "AS":
            if i + 1 >= len(tokens) or tokens[i + 1].upper() == "FROM":
                raise ValueError("Expected alias after 'AS'.")
            alias = tokens[i + 1]
            aliases[alias] = col_name
            i += 2
        select_columns.append(col_name)

    from_index = i
    if from_index >= len(tokens) or tokens[from_index].upper() != "FROM":
        raise ValueError("Expected 'FROM' in SELECT statement.")

    if not select_columns and not aggregates:
        raise ValueError("Expected column list or '*' after 'SELECT'.")

    if from_index + 1 >= len(tokens):
        raise ValueError("Expected table name after 'FROM'.")

    # Determine selected_columns for AST
    if select_columns == ["*"]:
        selected_columns = "*"
    elif select_columns:
        selected_columns = select_columns
    else:
        selected_columns = "*"              # aggregates only → no projection

    table = tokens[from_index + 1]          # preserve original case

    # ── Phase 2: Parse optional clauses after FROM <table> ──
    next_pos = from_index + 2

    # Optional WHERE
    where_conditions: list[dict] = []
    if next_pos < len(tokens) and tokens[next_pos].upper() == "WHERE":
        where_conditions, next_pos = _parse_where_conditions(tokens, next_pos + 1)

    # Optional GROUP BY col1 [, col2 ...]
    group_by: list[str] = []
    if next_pos < len(tokens) and tokens[next_pos].upper() == "GROUP":
        if next_pos + 1 >= len(tokens) or tokens[next_pos + 1].upper() != "BY":
            raise ValueError("Expected 'BY' after 'GROUP'.")
        next_pos += 2
        while next_pos < len(tokens):
            kw = tokens[next_pos].upper()
            if kw in ("HAVING", "ORDER"):
                break
            if tokens[next_pos] == ",":
                next_pos += 1
                continue
            group_by.append(tokens[next_pos])
            next_pos += 1
        if not group_by:
            raise ValueError("Expected column name(s) after 'GROUP BY'.")

    # Optional HAVING aggregate_condition
    having: dict | None = None
    if next_pos < len(tokens) and tokens[next_pos].upper() == "HAVING":
        next_pos += 1
        if (next_pos < len(tokens)
                and tokens[next_pos].upper() in _AGG_FUNCS
                and next_pos + 3 < len(tokens)
                and tokens[next_pos + 1] == "("
                and tokens[next_pos + 3] == ")"):
            h_func = tokens[next_pos].upper()
            h_col = tokens[next_pos + 2]
            if h_col == "*":
                h_col = None
            next_pos += 4
            if next_pos + 1 >= len(tokens):
                raise ValueError("Incomplete HAVING clause — expected operator and value.")
            h_op = tokens[next_pos]
            if h_op not in _VALID_OPS:
                raise ValueError(f"Unsupported operator in HAVING: {h_op}")
            h_val = tokens[next_pos + 1]
            having = {
                "function": h_func,
                "column": h_col,
                "operator": h_op,
                "value": h_val,
            }
            next_pos += 2
        else:
            raise ValueError("Invalid HAVING clause — expected aggregate function.")

    # Optional ORDER BY — supports multiple comma-separated items
    # Each item: column|alias|FUNC(col) [ASC|DESC]
    order_by: list[dict] | None = None
    if next_pos < len(tokens) and tokens[next_pos].upper() == "ORDER":
        if next_pos + 1 >= len(tokens) or tokens[next_pos + 1].upper() != "BY":
            raise ValueError("Expected 'BY' after 'ORDER'.")
        if next_pos + 2 >= len(tokens):
            raise ValueError("Expected column name after 'ORDER BY'.")
        next_pos += 2
        order_by = []
        while next_pos < len(tokens):
            if tokens[next_pos] == ",":
                next_pos += 1
                continue
            # Check for aggregate expression: FUNC ( col ) [ASC|DESC]
            if (tokens[next_pos].upper() in _AGG_FUNCS
                    and next_pos + 3 < len(tokens)
                    and tokens[next_pos + 1] == "("
                    and tokens[next_pos + 3] == ")"):
                ob_func = tokens[next_pos].upper()
                ob_agg_col = tokens[next_pos + 2]
                if ob_agg_col == "*":
                    ob_agg_col = None
                cd = ob_agg_col if ob_agg_col is not None else "*"
                ob_value = f"{ob_func}({cd})"
                next_pos += 4
                ob_direction = "ASC"
                if next_pos < len(tokens) and tokens[next_pos].upper() in ("ASC", "DESC"):
                    ob_direction = tokens[next_pos].upper()
                    next_pos += 1
                order_by.append({"value": ob_value, "direction": ob_direction})
            else:
                # Simple column or alias
                ob_value = tokens[next_pos]
                next_pos += 1
                ob_direction = "ASC"
                if next_pos < len(tokens) and tokens[next_pos].upper() in ("ASC", "DESC"):
                    ob_direction = tokens[next_pos].upper()
                    next_pos += 1
                order_by.append({"value": ob_value, "direction": ob_direction})
        if not order_by:
            raise ValueError("Expected column/alias after 'ORDER BY'.")

    # ── Build aggregates payload for AST ──
    # When GROUP BY is present, pack everything into a dict so the
    # storage engine can unpack it without executor changes.
    if group_by:
        ast_aggregates: dict | list | None = {
            "functions": aggregates,
            "group_by": group_by,
            "having": having,
            "select_columns": select_columns,
            "aliases": aliases,
        }
    elif aggregates:
        ast_aggregates = aggregates          # backward-compatible list
    else:
        ast_aggregates = None

    ast = {
        "type": "SELECT",
        "table": table,
        "columns": selected_columns,
        "where_conditions": where_conditions,
        "order_by": order_by,
        "aggregates": ast_aggregates,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")
        if group_by and (aggregates or select_columns):
            parts = []
            for sc in select_columns:
                parts.append(sc)
            for agg in aggregates:
                cd = agg['column'] if agg['column'] is not None else '*'
                label = f"{agg['function']}({cd})"
                if agg.get('alias'):
                    label += f" AS {agg['alias']}"
                parts.append(label)
            print(f"   └─ Select         : {', '.join(parts)}")
        elif aggregates:
            parts = []
            for agg in aggregates:
                cd = agg['column'] if agg['column'] is not None else '*'
                parts.append(f"{agg['function']}({cd})")
            print(f"   └─ Aggregates     : {', '.join(parts)}")
        else:
            cols_display = "*" if selected_columns == "*" else ", ".join(selected_columns)
            print(f"   └─ Columns        : {cols_display}")
        if where_conditions:
            print("   └─ Conditions     :")
            for cond in where_conditions:
                prefix = f"{cond['logic']} " if cond['logic'] else ""
                print(f"        {prefix}{cond['column']} {cond['operator']} {cond['value']}")
        if group_by:
            print(f"   └─ Group By       : {', '.join(group_by)}")
        if having:
            cd = having['column'] if having['column'] is not None else '*'
            print(f"   └─ Having         : {having['function']}({cd}) {having['operator']} {having['value']}")
        if order_by:
            ob_parts = []
            for ob in order_by:
                ob_parts.append(f"{ob['value']} {ob['direction']}")
            print(f"   └─ Order By       : {', '.join(ob_parts)}")

    return ast


# ── UPDATE ────────────────────────────────────────────────────────────

def _parse_update(tokens: list[str]) -> dict:
    """UPDATE <table> SET <col>=<val>[, <col>=<val>...] WHERE <cond> [AND ...] ;"""

    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    # Minimum valid: UPDATE t SET c = v WHERE c = v  →  10 tokens
    if len(tokens) < 10:
        raise ValueError("Incomplete UPDATE statement.")

    table = tokens[1]

    if tokens[2].upper() != "SET":
        raise ValueError(f"Expected 'SET' after table name, got '{tokens[2]}'.")

    # ── Parse SET assignments until WHERE ──
    set_clauses: list[dict] = []
    i = 3
    while i < len(tokens):
        if tokens[i].upper() == "WHERE":
            break
        # skip commas between assignments
        if tokens[i] == ",":
            i += 1
            continue
        # Expect: column = value
        if i + 2 >= len(tokens):
            raise ValueError("Incomplete SET clause.")
        col = tokens[i]
        if tokens[i + 1] != "=":
            raise ValueError(f"Expected '=' after SET column '{col}', got '{tokens[i + 1]}'.")
        val = tokens[i + 2]
        set_clauses.append({"column": col, "value": val})
        i += 3

    if not set_clauses:
        raise ValueError("No SET assignments found.")

    if i >= len(tokens) or tokens[i].upper() != "WHERE":
        raise ValueError("Expected 'WHERE' after SET clauses.")

    where_conditions, _ = _parse_where_conditions(tokens, i + 1)

    ast = {
        "type": "UPDATE",
        "table": table,
        "set_clauses": set_clauses,
        "where_conditions": where_conditions,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")
        print("   └─ Set Clauses    :")
        for sc in set_clauses:
            print(f"        {sc['column']} = {sc['value']}")
        if where_conditions:
            print("   └─ Conditions     :")
            for cond in where_conditions:
                prefix = f"{cond['logic']} " if cond['logic'] else ""
                print(f"        {prefix}{cond['column']} {cond['operator']} {cond['value']}")

    return ast


# ── DELETE ────────────────────────────────────────────────────────────

def _parse_delete(tokens: list[str]) -> dict:
    """DELETE FROM <table> [WHERE <col> <op> <val> [AND ...]] ;"""

    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    # Minimum valid: DELETE FROM t  →  3 tokens
    if len(tokens) < 3:
        raise ValueError("Incomplete DELETE statement.")

    if tokens[1].upper() != "FROM":
        raise ValueError(f"Expected 'FROM' after 'DELETE', got '{tokens[1]}'.")

    table = tokens[2]

    where_conditions = None
    if len(tokens) > 3:
        if tokens[3].upper() != "WHERE":
            raise ValueError(f"Expected 'WHERE' after table name, got '{tokens[3]}'.")
        where_conditions, _ = _parse_where_conditions(tokens, 4)

    ast = {
        "type": "DELETE",
        "table": table,
        "where_conditions": where_conditions,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")
        if where_conditions:
            print("   └─ Conditions     :")
            for cond in where_conditions:
                prefix = f"{cond['logic']} " if cond['logic'] else ""
                print(f"        {prefix}{cond['column']} {cond['operator']} {cond['value']}")
        else:
            print("   └─ Conditions     : ALL ROWS")

    return ast


# ── INSERT ────────────────────────────────────────────────────────────

def _parse_insert(tokens: list[str]) -> dict:
    """INSERT INTO <table> [(col, ...)] VALUES (v, ...) [, (v, ...)] ;

    Supports:
        A) INSERT INTO t VALUES (v1, v2), (v3, v4) ;
        B) INSERT INTO t (c1, c2) VALUES (v1, v2), (v3, v4) ;
    """

    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]

    # Minimum valid: INSERT INTO t VALUES ( v )  →  7 tokens
    if len(tokens) < 7:
        raise ValueError("Incomplete INSERT statement.")

    if tokens[1].upper() != "INTO":
        raise ValueError(f"Expected 'INTO' after 'INSERT', got '{tokens[1]}'.")

    table = tokens[2]  # preserve original case

    i = 3
    insert_columns: list[str] | None = None

    # Check for optional column list: (col1, col2, ...)
    if tokens[i] == "(":
        # Could be column list OR VALUES starting with '(' — peek for VALUES keyword
        # If there's a VALUES keyword later, this '(' starts a column list
        # Find matching ')'
        close_paren = None
        for j in range(i + 1, len(tokens)):
            if tokens[j] == ")":
                close_paren = j
                break
        if close_paren is not None and close_paren + 1 < len(tokens) and tokens[close_paren + 1].upper() == "VALUES":
            # This is a column list
            insert_columns = [t for t in tokens[i + 1:close_paren] if t != ","]
            i = close_paren + 1  # now pointing at VALUES

    if tokens[i].upper() != "VALUES":
        raise ValueError(f"Expected 'VALUES' after table name, got '{tokens[i]}'.")
    i += 1  # move past VALUES

    # Parse multiple value groups: (v1, v2), (v3, v4)
    rows: list[list[str]] = []
    while i < len(tokens):
        # skip commas between value groups
        if tokens[i] == ",":
            i += 1
            continue

        if tokens[i] != "(":
            raise ValueError(f"Expected '(' to start value group, got '{tokens[i]}'.")
        i += 1  # past '('

        # Collect values until ')'
        vals: list[str] = []
        while i < len(tokens) and tokens[i] != ")":
            if tokens[i] == ",":
                i += 1
                continue
            vals.append(tokens[i].strip())
            i += 1

        if i >= len(tokens):
            raise ValueError("Expected ')' to close value group.")
        i += 1  # past ')'

        rows.append(vals)

    if not rows:
        raise ValueError("No value rows found in INSERT statement.")

    ast = {
        "type": "INSERT",
        "table": table,
        "columns": insert_columns,
        "rows": rows,
    }

    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")
        if insert_columns:
            print(f"   └─ Columns        : {', '.join(insert_columns)}")
        print(f"   └─ Rows           : {len(rows)}")
        for idx, row in enumerate(rows):
            print(f"       Row {idx + 1}: {row}")

    return ast


# ── ANALYZE (SCHEMA NORMALIZATION) ────────────────────────────────────

def _parse_analyze(tokens: list[str]) -> dict:
    """ANALYZE <table> FD <lhs> -> <rhs1>, <rhs2> [FD ...] ;
    
    Parses schema analysis with functional dependencies.
    
    Example:
        ANALYZE employees
        FD id -> name, department
        FD department -> manager;
    """
    
    # Strip trailing semicolon if present
    if tokens and tokens[-1] == ";":
        tokens = tokens[:-1]
    
    # Minimum: ANALYZE t FD x -> y  →  6 tokens
    if len(tokens) < 6:
        raise ValueError("Incomplete ANALYZE statement.")
    
    if tokens[0].upper() != "ANALYZE":
        raise ValueError(f"Expected 'ANALYZE', got '{tokens[0]}'.")
    
    table = tokens[1]
    
    # Parse functional dependencies
    fds: list[tuple[str, list[str]]] = []
    i = 2
    
    while i < len(tokens):
        # Skip commas between FD definitions
        if tokens[i] == ",":
            i += 1
            continue
        
        if tokens[i].upper() != "FD":
            raise ValueError(f"Expected 'FD' keyword, got '{tokens[i]}'.")
        i += 1
        
        # Expect: lhs -> rhs1, rhs2, ...
        if i >= len(tokens):
            raise ValueError("Incomplete FD — expected left-hand side.")
        
        # Parse LHS (single attribute or comma-separated list in parentheses)
        lhs_parts = []
        
        # Check if LHS starts with '('
        if i < len(tokens) and tokens[i] == "(":
            i += 1  # skip '('
            while i < len(tokens) and tokens[i] != ")":
                # Skip commas and collect attribute names only
                if tokens[i] != ",":
                    lhs_parts.append(tokens[i])
                i += 1
            if i >= len(tokens) or tokens[i] != ")":
                raise ValueError("Mismatched parentheses in LHS of FD.")
            i += 1  # skip ')'
        else:
            # Single attribute (no parentheses)
            if i >= len(tokens) or tokens[i] == "->":
                raise ValueError("Empty left-hand side in FD.")
            lhs_parts.append(tokens[i])
            i += 1
        
        if not lhs_parts:
            raise ValueError("Empty left-hand side in FD.")
        
        lhs = ",".join(lhs_parts)
        
        if i >= len(tokens) or tokens[i] != "->":
            raise ValueError("Expected '->' in FD.")
        i += 1  # past '->'
        
        # Parse RHS (comma-separated attributes)
        rhs = []
        while i < len(tokens) and tokens[i].upper() != "FD":
            # Skip commas and parentheses, collect attribute names only
            if tokens[i] != "," and tokens[i] != "(" and tokens[i] != ")":
                rhs.append(tokens[i])
            i += 1
        
        if not rhs:
            raise ValueError("Empty right-hand side in FD.")
        
        fds.append((lhs, rhs))
    
    if not fds:
        raise ValueError("No functional dependencies found.")
    
    ast = {
        "type": "ANALYZE",
        "table": table,
        "fds": fds,
    }
    
    if config.is_debug():
        print()
        print("➤ PARSER")
        print(f"   └─ Operation Type : {ast['type']}")
        print(f"   └─ Target Table   : {ast['table']}")
        print("   └─ Functional Dependencies:")
        for lhs, rhs in fds:
            rhs_str = ", ".join(rhs)
            print(f"       {lhs} → {rhs_str}")
    
    return ast
