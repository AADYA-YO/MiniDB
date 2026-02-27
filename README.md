# MiniDB

MiniDB is a small, educational Python-based mini database engine designed to demonstrate parsing, storage, and query execution concepts. It's lightweight and intended for learning, experimentation, and small local datasets.

**Key features**
- Simple SQL-like parsing and execution pipeline
- Pluggable storage and tokenizer components
- Visualizer for inspecting internal structures
- Data and metadata stored in the `data/` and `metadata/` directories (ignored from Git)

## Requirements
- Python 3.10+ (uses `X | Y` union type syntax)
- No external dependencies required

## Quick start
1. Clone the repository:

```powershell
git clone https://github.com/AADYA-YO/MiniDB.git
cd MiniDB
```

2. Run the interactive CLI:

```powershell
python minidb.py
```

## Supported SQL

### DDL (Data Definition)

```sql
CREATE TABLE employees (id INT, name VARCHAR(100), department VARCHAR(50), salary INT);
DROP TABLE employees;
TRUNCATE TABLE employees;
ALTER TABLE employees ADD bonus INT;
ALTER TABLE employees DROP COLUMN bonus;
ALTER TABLE employees MODIFY salary FLOAT;
ALTER TABLE employees RENAME COLUMN dept TO department;
ALTER TABLE employees RENAME TO staff;
```

### DML (Data Manipulation)

```sql
INSERT INTO employees VALUES (1, "Arjun", "HR", 30000);
INSERT INTO employees (id, name) VALUES (2, "Meera");
INSERT INTO employees VALUES (3, "Ravi", "Finance", 45000), (4, "Anita", "IT", 60000);

UPDATE employees SET salary = 50000 WHERE id = 1;
UPDATE employees SET department = "IT", salary = 55000 WHERE name = "Ravi";

DELETE FROM employees WHERE id = 3;
DELETE FROM employees;
```

### SELECT Queries

```sql
-- Basic
SELECT * FROM employees;
SELECT name, salary FROM employees;

-- WHERE filtering (=, !=, >, <, >=, <=, AND, OR)
SELECT * FROM employees WHERE salary > 40000;
SELECT * FROM employees WHERE department = "IT" AND salary > 50000;

-- ORDER BY (single or multi-column, ASC/DESC)
SELECT name, salary FROM employees ORDER BY salary DESC;
SELECT * FROM employees ORDER BY department ASC, salary DESC;

-- Aggregate functions (COUNT, SUM, AVG, MIN, MAX)
SELECT COUNT(*) FROM employees;
SELECT SUM(salary) FROM employees;
SELECT AVG(salary) FROM employees WHERE department = "IT";
```

### GROUP BY, HAVING & Aliases

```sql
-- GROUP BY with aggregates
SELECT department, COUNT(*) FROM employees GROUP BY department;
SELECT department, AVG(salary) FROM employees GROUP BY department;
SELECT department, SUM(salary), COUNT(*) FROM employees GROUP BY department;

-- WHERE + GROUP BY (WHERE runs before grouping)
SELECT department, COUNT(*) FROM employees WHERE salary > 40000 GROUP BY department;

-- HAVING (filters after aggregation)
SELECT department, COUNT(*) FROM employees GROUP BY department HAVING COUNT(*) > 1;

-- AS aliases
SELECT department, SUM(salary) AS total FROM employees GROUP BY department;

-- ORDER BY with aliases, aggregates, or multiple columns
SELECT department, SUM(salary) AS total FROM employees GROUP BY department ORDER BY total DESC;
SELECT department, SUM(salary) AS total FROM employees GROUP BY department ORDER BY total DESC, department ASC;
SELECT department, COUNT(*) FROM employees GROUP BY department ORDER BY COUNT(*) DESC;

-- Validation: non-grouped, non-aggregate column → error
SELECT department, salary FROM employees GROUP BY department;
-- ERROR: Column 'salary' must appear in GROUP BY or be aggregated.
```

### Execution Order
```
1. FROM        → load table
2. WHERE       → filter rows
3. GROUP BY    → group rows
4. Aggregates  → compute COUNT, SUM, AVG, MIN, MAX per group
5. HAVING      → filter groups
6. SELECT      → project columns / aliases
7. ORDER BY    → sort result
```

## Project layout
| File | Purpose |
|------|---------|
| `minidb.py` | Interactive CLI / main entrypoint |
| `tokenizer.py` | Lexical analysis — splits SQL into tokens |
| `parser.py` | Parses tokens into an AST dict |
| `executor.py` | Routes AST to the storage engine |
| `storage.py` | File-based storage engine (read/write `.tbl` files) |
| `visualizer.py` | Debug pipeline visualizer |
| `config.py` | Runtime mode config (NORMAL / DEBUG / VISUAL) |
| `data/` | Runtime table data files (`.tbl`, gitignored) |
| `metadata/` | Table schema files (`.meta`, gitignored) |

## Modes
MiniDB supports three runtime modes controlled via `config.py`:

- **NORMAL** — clean output only
- **DEBUG** — full educational trace showing tokenizer → parser → executor → storage → file system pipeline
- **VISUAL** — ASCII box diagram of the pipeline

## Development
- Follow the coding style already used in the repository.
- Run unit tests (if present) using your chosen test runner (e.g., `pytest`).

## Contributing
- Fork the repo, create a feature branch, add tests for new behavior, and open a pull request describing your changes.

## License
All rights reserved.


