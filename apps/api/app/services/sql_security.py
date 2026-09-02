import sqlglot
import sqlglot.expressions as exp
from typing import Tuple, Set
import re

# Forbidden AST node types (covers DROP, DELETE, INSERT, UPDATE, ALTER, CREATE, TRUNCATE, etc.)
# Build dynamically to handle sqlglot version differences (Revoke/Grant/Copy may not exist)
_candidates = ["Insert", "Delete", "Update", "Drop", "Alter", "Create", "Command", "Copy", "Grant", "Revoke", "TruncateTable"]
FORBIDDEN_AST_TYPES = tuple(getattr(exp, name) for name in _candidates if hasattr(exp, name))
if not FORBIDDEN_AST_TYPES:
    FORBIDDEN_AST_TYPES = (exp.Drop,)

FORBIDDEN_FUNCS = {"pg_read_file","pg_ls_dir","pg_sleep","copy","lo_import","dblink","pg_terminate_backend"}
MAX_LIMIT = 10000
DEFAULT_LIMIT = 1000
QUERY_TIMEOUT_MS = 30000

def _detect_multiple_statements(sql: str) -> bool:
    """Detect semicolon injection (multiple statements). Allow single trailing semicolon."""
    stripped = sql.strip()
    # Remove trailing semicolon
    if stripped.endswith(";"):
        stripped = stripped[:-1].strip()
    # If still contains semicolon, it's multiple statements
    return ";" in stripped

def _get_limit_value(limit_expr) -> int | None:
    try:
        if limit_expr is None:
            return None
        expr = limit_expr.args.get("expression")
        if expr is None:
            return None
        # Handle Neg (e.g., LIMIT -1)
        if isinstance(expr, exp.Neg):
            inner = expr.this
            val = inner.name if hasattr(inner, "name") else str(inner)
            return -int(str(val).strip())
        if hasattr(expr, "is_string") and expr.is_string:
            return None
        val = expr.name if hasattr(expr, "name") else str(expr)
        return int(str(val).strip())
    except:
        return None

def validate_sql(sql: str, allowed_tables: Set[str], allowed_columns: Set[str] = None) -> Tuple[bool, str, str]:
    """
    Validate LLM-generated SQL through AST pipeline.
    Returns (ok, error, sanitized_sql)
    """
    if not sql or not sql.strip():
        return False, "Empty SQL", ""

    # Multiple statements / semicolon injection (before parsing)
    if _detect_multiple_statements(sql):
        # Try to parse to see if it's just Union etc - but semicolon usually separates statements
        # sqlglot parse_one will only parse first statement, so we block if semicolon present and not Union
        # Allow single trailing semicolon already removed
        # If contains semicolon, block
        return False, "Multiple statements not allowed", ""

    # Early forbidden keywords via regex word boundaries (excluding comments)
    # Strip comments for keyword check
    without_comments = re.sub(r'--.*?$|/\*.*?\*/', '', sql, flags=re.MULTILINE|re.DOTALL)
    upper_nc = without_comments.upper()

    # System catalog abuse - check before AST
    if "PG_CATALOG" in upper_nc:
        return False, "Access to pg_catalog is not allowed", ""

    try:
        parsed = sqlglot.parse_one(sql, read="postgres")
    except Exception as e:
        return False, f"SQL parse error: {e}", ""

    if parsed is None:
        return False, "Unable to parse SQL", ""

    # Reject queries containing SQL comments. The sanitized SQL is built from
    # the original text, so a trailing comment would comment out the enforced
    # LIMIT and defeat row-count capping; comments also let keywords hide from
    # the text-level checks. Analytical SELECTs never need comments.
    if any(getattr(node, "comments", None) for node in parsed.walk()):
        return False, "SQL comments are not allowed", ""

    # Only SELECT (or UNION of SELECTs, or WITH) allowed
    # Allow Select, Union, With (which wraps Select)
    allowed_roots = (exp.Select, exp.Union)
    # With is wrapper - check if parsed is With
    if isinstance(parsed, exp.Command):
        return False, "Only SELECT queries are allowed", ""
    if not isinstance(parsed, allowed_roots):
        # Check for WITH wrapping
        if isinstance(parsed, exp.Select) or isinstance(parsed, exp.Union):
            pass
        else:
            # Check if it's a Command containing SELECT (e.g., With)
            # sqlglot With is not a root, but Select with CTE has with arg
            # If parsed is Select with CTE, it will be Select instance
            # So if not Select/Union, block
            # Also block any forbidden AST nodes anywhere
            for forbidden_type in FORBIDDEN_AST_TYPES:
                if parsed.find(forbidden_type):
                    return False, f"Forbidden operation: {forbidden_type.__name__}", ""
            return False, "Only SELECT queries are allowed", ""

    # Forbidden AST nodes (covers many keywords robustly)
    for forbidden_type in FORBIDDEN_AST_TYPES:
        if parsed.find(forbidden_type):
            return False, f"Forbidden operation: {forbidden_type.__name__}", ""

    # Also check for some keywords that are not AST types but should be blocked (VACUUM etc)
    # These are often Command nodes
    if isinstance(parsed, exp.Command):
        return False, "Forbidden operation: command not allowed", ""

    # Forbidden functions (case-insensitive, schema-qualified)
    for func in parsed.find_all(exp.Func):
        # func.sql() gives full call, func.name gives function name part
        try:
            fname = func.sql(dialect="postgres").split("(")[0].strip().lower()
            # strip schema
            fname = fname.split(".")[-1].lower()
            for blocked in FORBIDDEN_FUNCS:
                if blocked.lower() == fname or blocked.lower() in fname:
                    return False, f"Forbidden function: {blocked}", ""
        except:
            pass
        # Also direct name check
        try:
            fname2 = func.name.lower() if hasattr(func, 'name') else ""
            for blocked in FORBIDDEN_FUNCS:
                if blocked.lower() in fname2:
                    return False, f"Forbidden function: {blocked}", ""
        except:
            pass

    # Schema validation - tables must be in allowed set
    tables = set()
    for t in parsed.find_all(exp.Table):
        # Handle CTE aliases: CTE tables are not real tables; they are defined in WITH
        # sqlglot represents CTEs as Table nodes too, but we should not flag CTE names
        # CTE names appear in With, but also as Table references
        # To distinguish, check if table is a CTE definition - for simplicity, if table name is 'cte', allow it if it was defined
        # For now, collect all table names and later filter out known CTE names
        tbl = t.name.lower() if hasattr(t, 'name') else str(t).lower()
        if "." in tbl:
            tbl = tbl.split(".")[-1]
        # Remove empty
        if tbl:
            tables.add(tbl)
    # Extract CTE names to exclude from allowlist check
    cte_names = set()
    for cte in parsed.find_all(exp.CTE):
        try:
            alias = cte.alias.lower() if hasattr(cte, 'alias') and cte.alias else ""
            if alias:
                cte_names.add(alias)
            else:
                # alternative: cte.find(exp.Table)
                tbl = cte.find(exp.Table)
                if tbl:
                    cte_names.add(tbl.name.lower())
        except:
            pass
    # Also via With
    with_node = parsed.args.get("with")
    if with_node:
        for cte in with_node.find_all(exp.CTE):
            try:
                alias = cte.args.get("alias")
                if alias:
                    # alias is Alias or Identifier
                    name = alias.name if hasattr(alias, 'name') else str(alias).lower()
                    cte_names.add(name.lower())
            except:
                pass
    tables_without_cte = tables - cte_names
    if allowed_tables:
        allowed_norm = {x.lower() for x in allowed_tables}
        # Also allow information_schema (for introspection) but block pg_catalog already handled
        for tbl in tables_without_cte:
            if tbl not in allowed_norm:
                # Allow if it's a CTE or subquery alias that happens to be table-like? No
                return False, f"Table not authorized: {tbl}", ""

    # Enforce LIMIT (via AST)
    limit_expr = parsed.args.get("limit")
    # For Union, need to check each union's limit? Simpler: check via string if union
    if isinstance(parsed, exp.Union):
        # For union, check overall limit if present
        pass
    sanitized = sql.strip().rstrip(";")
    lim_val = _get_limit_value(limit_expr)
    if lim_val is not None:
        if lim_val < 0:
            return False, "LIMIT cannot be negative", ""
        if lim_val == 0:
            # Allow LIMIT 0 (returns no rows) - but treat as valid
            pass
        elif lim_val > MAX_LIMIT:
            return False, f"LIMIT exceeds maximum {MAX_LIMIT}", ""
        # sanitized keeps original (without extra LIMIT)
        sanitized = sql.strip().rstrip(";")
    else:
        # No limit found - append default
        # Don't append if it's an aggregation without need? Always append for safety.
        sanitized = sql.strip().rstrip(";") + f" LIMIT {DEFAULT_LIMIT}"

    # Complexity validation - count joins
    join_count = len(list(parsed.find_all(exp.Join)))
    if join_count > 5:
        return False, "Too many JOINs (max 5)", ""

    return True, "", sanitized

def sanitize_table_name(name: str) -> str:
    import re
    safe = re.sub(r'[^a-zA-Z0-9_]', '_', name).lower()
    if not safe or not safe[0].isalpha():
        safe = "t_" + safe
    return safe[:60]
