# executor.py — MiniDB Executor

import config
import storage
import index_manager


def execute(ast: dict) -> None:
    """Execute a parsed AST command.

    Currently supports:
        CREATE — delegates to storage.create_table(table, columns)
        CREATE_INDEX — delegates to index_manager.create_index(table, column)
        DROP   — delegates to storage.drop_table(table)
        SELECT — delegates to storage.select(table, ...)
        UPDATE — delegates to storage.update(table, ...)
        DELETE — delegates to storage.delete(table, ...)
        TRUNCATE — delegates to storage.truncate(table)
        INSERT — delegates to storage.insert(table, values)
        ANALYZE — delegates to normalization.analyzer.analyze_schema(table, fds)

    Mode behaviour:
        DEBUG  — full verbose educational trace
        VISUAL — ASCII box pipeline via visualizer
        NORMAL — no trace output
    """
    op = ast.get("type", "").upper()

    if op == "CREATE":
        _exec_create(ast)
    elif op == "CREATE_INDEX":
        _exec_create_index(ast)
    elif op == "DROP":
        _exec_drop(ast)
    elif op == "SELECT":
        _exec_select(ast)
    elif op == "UPDATE":
        _exec_update(ast)
    elif op == "DELETE":
        _exec_delete(ast)
    elif op == "TRUNCATE":
        _exec_truncate(ast)
    elif op == "INSERT":
        _exec_insert(ast)
    elif op == "ALTER":
        _exec_alter(ast)
    elif op == "ANALYZE":
        _exec_analyze(ast)
    else:
        raise ValueError(f"Unsupported operation: {op}")


# ── helpers ───────────────────────────────────────────────────────────

def _print_debug_pipeline(operation: str) -> None:
    """Print the educational DEBUG pipeline block."""
    print()
    print("➤ EXECUTOR")
    print(f"   └─ Operation Identified: {operation}")
    print()
    print("PROCESS PIPELINE")
    print("────────────────────────────────────────────────────────────")
    print("[1] TOKENIZER")
    print("        │")
    print("        ▼")
    print("[2] PARSER")
    print("        │")
    print("        ▼")
    print("[3] EXECUTOR")
    print("        │")
    print("        ▼")
    print("[4] STORAGE ENGINE")
    print("        │")
    print("        ▼")
    print("[5] FILE SYSTEM")
    print("────────────────────────────────────────────────────────────")


def _show_visual_pipeline() -> None:
    """Show the ASCII box diagram via the visualizer module."""
    try:
        from visualizer import show_pipeline
        show_pipeline()
    except ImportError:
        print("[WARN] visualizer module not available.")


def _emit_pipeline_trace(operation: str) -> None:
    """Emit the appropriate pipeline trace based on current mode."""
    if config.is_debug():
        _print_debug_pipeline(operation)
    elif config.is_visual():
        _show_visual_pipeline()


# ── CREATE TABLE ──────────────────────────────────────────────────────

def _exec_create(ast: dict) -> None:
    """Handle CREATE TABLE by forwarding to the storage engine."""
    table = ast["table"]
    columns = ast["columns"]

    _emit_pipeline_trace("CREATE")

    storage.create_table(table, columns)


# ── CREATE INDEX ──────────────────────────────────────────────────────

def _exec_create_index(ast: dict) -> None:
    """Handle CREATE INDEX by forwarding to the index manager."""
    table = ast["table"]
    column = ast["column"]

    _emit_pipeline_trace("CREATE_INDEX")

    if config.is_debug():
        print()
        print("➤ INDEX MANAGER")
        print(f"   └─ Creating index for {table}.{column}")

    index_manager.create_index(table, column)

    if config.is_debug():
        print()
        print("FINAL RESULT")
        print("────────────────────────────────────────────────────────────")
        print(f"✅ Index Created Successfully on {table}({column})")
        print("════════════════════════════════════════════════════════════")
    else:
        print(f"Index Created Successfully on {table}({column})")


# ── DROP TABLE ────────────────────────────────────────────────────────

def _exec_drop(ast: dict) -> None:
    """Handle DROP TABLE by forwarding to the storage engine."""
    table = ast["table"]

    _emit_pipeline_trace("DROP")

    storage.drop_table(table)


# ── TRUNCATE ──────────────────────────────────────────────────────────

def _exec_truncate(ast: dict) -> None:
    """Handle TRUNCATE TABLE by forwarding to the storage engine."""
    table = ast["table"]

    _emit_pipeline_trace("TRUNCATE")

    storage.truncate(table)


# ── SELECT ────────────────────────────────────────────────────────────

def _exec_select(ast: dict) -> None:
    """Handle SELECT by forwarding to the storage engine."""
    table = ast["table"]
    columns = ast.get("columns", "*")
    where_conditions = ast.get("where_conditions", [])
    order_by = ast.get("order_by")
    aggregates = ast.get("aggregates")

    _emit_pipeline_trace("SELECT")

    storage.select(table, columns, where_conditions, order_by, aggregates)


# ── UPDATE ────────────────────────────────────────────────────────────

def _exec_update(ast: dict) -> None:
    """Handle UPDATE by forwarding to the storage engine."""
    table = ast["table"]

    _emit_pipeline_trace("UPDATE")

    storage.update(
        table,
        ast["set_clauses"],
        ast["where_conditions"],
    )


# ── DELETE ────────────────────────────────────────────────────────────

def _exec_delete(ast: dict) -> None:
    """Handle DELETE by forwarding to the storage engine."""
    table = ast["table"]

    _emit_pipeline_trace("DELETE")

    storage.delete(
        table,
        ast["where_conditions"],
    )


# ── INSERT ────────────────────────────────────────────────────────────

def _exec_insert(ast: dict) -> None:
    """Handle INSERT by forwarding to the storage engine."""
    table = ast["table"]
    columns = ast.get("columns")
    rows = ast.get("rows")

    _emit_pipeline_trace("INSERT")

    storage.insert(table, columns, rows)


# ── ALTER TABLE ───────────────────────────────────────────────────────

def _exec_alter(ast: dict) -> None:
    """Handle ALTER TABLE by forwarding to the storage engine."""
    table = ast["table"]
    operations = ast["operations"]

    _emit_pipeline_trace("ALTER")

    storage.alter(table, operations)


# ── ANALYZE (SCHEMA NORMALIZATION) ────────────────────────────────────

def _exec_analyze(ast: dict) -> None:
    """Handle ANALYZE by forwarding to the normalization analyzer."""
    table = ast["table"]
    fds = ast["fds"]

    _emit_pipeline_trace("ANALYZE")

    from normalization.analyzer import analyze_schema
    analyze_schema(table, fds)
