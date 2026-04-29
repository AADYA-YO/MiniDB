# normalization/analyzer.py — Schema Normalization Analysis

import os
import config
import storage


def analyze_schema(table: str, fds: list[tuple[str, list[str]]]) -> None:
    """Analyze table schema for normalization violations.
    
    Args:
        table: Table name to analyze
        fds: List of functional dependencies as (lhs, [rhs1, rhs2, ...]) tuples
    
    Checks:
        - Candidate keys
        - 2NF violations
        - 3NF violations
        - Anomalies (insertion, update, deletion)
    """
    
    # ── Read table schema ──
    columns_data = storage._read_columns(table)
    
    if not columns_data:
        print(f"ERROR: Table '{table}' does not exist or has no columns.")
        return
    
    columns = [name for name, _ in columns_data]
    
    if config.is_debug():
        print()
        print("➤ NORMALIZATION ANALYZER")
        print(f"   └─ Table            : {table}")
        print(f"   └─ Columns          : {', '.join(columns)}")
        print(f"   └─ Functional Dependencies:")
        for lhs, rhs in fds:
            rhs_str = ", ".join(rhs)
            print(f"       {lhs} → {rhs_str}")
    
    # ── Validate FDs ──
    for lhs, rhs in fds:
        # LHS can be comma-separated
        lhs_attrs = set(a.strip() for a in lhs.split(","))
        for attr in lhs_attrs:
            if attr not in columns:
                print(f"ERROR: Attribute '{attr}' in FD not found in schema.")
                return
        for attr in rhs:
            if attr not in columns:
                print(f"ERROR: Attribute '{attr}' in FD not found in schema.")
                return
    
    # ── Find candidate keys ──
    candidate_keys = _find_candidate_keys(columns, fds)
    
    if config.is_debug():
        print()
        print("   └─ Candidate Key Computation...")
        for ck in candidate_keys:
            ck_str = ", ".join(sorted(ck))
            closure = _closure(ck, fds)
            closure_str = ", ".join(sorted(closure))
            print(f"       {ck_str} → closure({ck_str}) = {{{closure_str}}}")
    
    # ── Check 2NF ──
    nf2_ok, nf2_violations = _check_2nf(columns, fds, candidate_keys)
    
    # ── Check 3NF ──
    # Optimization: If 2NF is violated, automatically mark 3NF as violated
    # since 3NF is stricter than 2NF
    if not nf2_ok:
        # 3NF automatically violated due to 2NF violation
        nf3_ok = False
        # Use special marker to indicate 3NF violated due to 2NF violation
        nf3_violations = [("2NF_VIOLATION",)]
        
        if config.is_debug():
            print()
            print("➤ NORMALIZATION OPTIMIZATION")
            print("   └─ 2NF violated → skipping 3NF check")
    else:
        # Only check 3NF if 2NF is satisfied
        nf3_ok, nf3_violations = _check_3nf(columns, fds, candidate_keys)
    
    # ── Detect anomalies ──
    has_anomalies = not nf3_ok or not nf2_ok
    
    # ── Print results ──
    print()
    print("NORMALIZATION ANALYSIS REPORT")
    print("════════════════════════════════════════════════════════════")
    print()
    
    # Candidate keys
    if candidate_keys:
        ck_strs = [", ".join(sorted(ck)) for ck in candidate_keys]
        if len(ck_strs) == 1:
            print(f"Candidate Key(s): {ck_strs[0]}")
        else:
            print("Candidate Key(s):")
            for ck_str in ck_strs:
                print(f"  • {ck_str}")
    else:
        print("Candidate Key(s): No valid candidate key found")
    
    print()
    
    # 2NF Status
    if nf2_ok:
        print("2NF: OK")
    else:
        print("2NF: Violated")
        print("Reason:")
        for lhs, rhs in nf2_violations:
            print(f"  • {lhs} → {rhs}")
    
    print()
    
    # 3NF Status
    if nf3_ok:
        print("3NF: OK")
    else:
        print("3NF: Violated")
        print("Reason:")
        for violation in nf3_violations:
            # Check if this is a special marker indicating 2NF violation
            if violation[0] == "2NF_VIOLATION":
                print(f"  • 2NF is violated")
            else:
                # Normal 3NF violation: (lhs, rhs_list)
                lhs = violation[0]
                rhs = violation[1]
                # Handle both formats: single attr (from 2NF) or list (from 3NF)
                if isinstance(rhs, list):
                    rhs_str = ", ".join(rhs)
                else:
                    rhs_str = rhs
                print(f"  • {lhs} → {rhs_str}")
    
    print()
    
    # Anomalies
    if has_anomalies:
        print("Anomalies:")
        print("  • Insertion Anomaly")
        print("  • Update Anomaly")
        print("  • Deletion Anomaly")
    else:
        print("Anomalies: None")
    
    print()
    print("════════════════════════════════════════════════════════════")


# ── CLOSURE FUNCTION ──────────────────────────────────────────────────

def _closure(attrs: set[str] | list[str], fds: list[tuple[str, list[str]]]) -> set[str]:
    """Compute the closure of a set of attributes.
    
    Algorithm:
    1. Start with the given attributes
    2. Repeatedly apply FDs until no new attributes are added
    3. Return the final set
    """
    if isinstance(attrs, list):
        attrs = set(attrs)
    else:
        attrs = set(attrs)
    
    result = set(attrs)
    changed = True
    
    while changed:
        changed = False
        for lhs, rhs in fds:
            # Parse LHS (can be comma-separated)
            lhs_attrs = set(a.strip() for a in lhs.split(","))
            
            # If LHS is a subset of current result, add RHS
            if lhs_attrs <= result:
                for r in rhs:
                    if r not in result:
                        result.add(r)
                        changed = True
    
    return result


# ── CANDIDATE KEY FINDING ─────────────────────────────────────────────

def _find_candidate_keys(columns: list[str], fds: list[tuple[str, list[str]]]) -> list[set[str]]:
    """Find all candidate keys (minimal superkeys).
    
    Algorithm:
    1. Generate all non-empty subsets of attributes
    2. For each subset, compute its closure
    3. If closure == all columns, it's a superkey
    4. Keep only minimal superkeys (remove supersets)
    """
    from itertools import combinations
    
    n = len(columns)
    superkeys = []
    
    # Try subsets from smallest to largest
    for r in range(1, n + 1):
        for subset in combinations(columns, r):
            subset_set = set(subset)
            closure = _closure(subset_set, fds)
            
            if closure == set(columns):
                # Check if this is already a superset of a known candidate key
                is_minimal = True
                for ck in superkeys:
                    if subset_set > ck:  # subset_set is a superset of ck
                        is_minimal = False
                        break
                
                if is_minimal:
                    # Remove any candidate keys that are supersets of this one
                    superkeys = [ck for ck in superkeys if not (ck > subset_set)]
                    superkeys.append(subset_set)
    
    return superkeys


# ── 2NF CHECK ─────────────────────────────────────────────────────────

def _check_2nf(columns: list[str], fds: list[tuple[str, list[str]]], 
               candidate_keys: list[set[str]]) -> tuple[bool, list[tuple[str, str]]]:
    """Check if the relation is in 2NF.
    
    2NF rule: No non-prime attribute is partially dependent on any candidate key.
    
    Partial dependency: Part of a composite key determines a non-key attribute.
    
    Returns: (is_ok, violations_list)
    """
    if not candidate_keys:
        return False, []
    
    # Get all prime attributes (attributes in some candidate key)
    prime_attrs = set()
    for ck in candidate_keys:
        prime_attrs.update(ck)
    
    non_prime_attrs = set(columns) - prime_attrs
    
    violations = []
    
    # Check each candidate key
    for ck in candidate_keys:
        if len(ck) <= 1:
            # Single-attribute key, no partial dependency possible
            continue
        
        # For composite keys, check if any subset determines a non-prime attribute
        from itertools import combinations
        
        for r in range(1, len(ck)):
            for subset in combinations(ck, r):
                subset_set = set(subset)
                subset_closure = _closure(subset_set, fds)
                
                # Find non-prime attributes determined by this subset
                determined = subset_closure - subset_set
                bad_determined = determined & non_prime_attrs
                
                if bad_determined:
                    for attr in bad_determined:
                        subset_str = ", ".join(sorted(subset))
                        violations.append((subset_str, attr))
    
    return len(violations) == 0, violations


# ── 3NF CHECK ─────────────────────────────────────────────────────────

def _check_3nf(columns: list[str], fds: list[tuple[str, list[str]]], 
               candidate_keys: list[set[str]]) -> tuple[bool, list[tuple[str, list[str]]]]:
    """Check if the relation is in 3NF.
    
    3NF rule: For each FD X → Y:
    - X is a superkey, OR
    - Y consists only of prime attributes
    
    Returns: (is_ok, violations_list)
    """
    if not candidate_keys:
        return False, []
    
    # Get all prime attributes
    prime_attrs = set()
    for ck in candidate_keys:
        prime_attrs.update(ck)
    
    violations = []
    
    for lhs, rhs in fds:
        lhs_attrs = set(a.strip() for a in lhs.split(","))
        rhs_set = set(rhs)
        
        # Check if LHS is a superkey
        lhs_closure = _closure(lhs_attrs, fds)
        is_superkey = lhs_closure == set(columns)
        
        # Check if all RHS attributes are prime
        all_rhs_prime = rhs_set <= prime_attrs
        
        # 3NF satisfied if: LHS is superkey OR all RHS are prime
        if not (is_superkey or all_rhs_prime):
            violations.append((lhs, rhs))
    
    return len(violations) == 0, violations


# ── UTILITY FUNCTIONS ─────────────────────────────────────────────────

def get_analysis_info(table: str, fds: list[tuple[str, list[str]]]) -> dict:
    """Get analysis results as a dictionary (for programmatic use).
    
    Returns: {
        'columns': [...],
        'candidate_keys': [...],
        'is_2nf': bool,
        'is_3nf': bool,
        'anomalies': [...]
    }
    """
    columns_data = storage._read_columns(table)
    if not columns_data:
        return {'error': f"Table '{table}' does not exist"}
    
    columns = [name for name, _ in columns_data]
    candidate_keys = _find_candidate_keys(columns, fds)
    
    nf2_ok, _ = _check_2nf(columns, fds, candidate_keys)
    nf3_ok, _ = _check_3nf(columns, fds, candidate_keys)
    
    anomalies = []
    if not nf3_ok or not nf2_ok:
        anomalies = ["Insertion Anomaly", "Update Anomaly", "Deletion Anomaly"]
    
    return {
        'columns': columns,
        'candidate_keys': [list(ck) for ck in candidate_keys],
        'is_2nf': nf2_ok,
        'is_3nf': nf3_ok,
        'anomalies': anomalies
    }
