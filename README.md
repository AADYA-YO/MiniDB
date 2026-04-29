# 🚀 MiniDB — Educational Relational Database System

MiniDB is a **file-based relational database management system built from scratch** to demonstrate how a DBMS works internally.
It supports SQL-like queries along with advanced concepts like **hybrid indexing, schema analysis, normalization checks, and anomaly detection**.

---

# 🎯 Objective

Traditional lightweight databases support only basic CRUD operations and hide internal mechanisms.

MiniDB aims to:

* Demonstrate **internal DBMS workflow**
* Provide **SQL-like functionality**
* Analyze **schema design using Functional Dependencies**
* Detect **normalization issues and anomalies**
* Implement **basic query optimization using indexing**

---

# ⚙️ How to Run

## 🔧 Requirements

* Python 3.x

## ▶️ Start MiniDB

```bash
python minidb.py
```

You will see:

```
minidb>
```

---

## 🔁 Execution Modes

```sql
SET MODE NORMAL;
SET MODE DEBUG;
SET MODE VISUAL;
```

| Mode   | Description                     |
| ------ | ------------------------------- |
| NORMAL | Standard DB output              |
| DEBUG  | Step-by-step internal execution |
| VISUAL | Pipeline visualization          |

---

# 🏗️ System Architecture

```
USER QUERY
   ↓
TOKENIZER → PARSER → EXECUTOR → STORAGE ENGINE → FILE SYSTEM
```

---

# 📂 Project Structure

```
MiniDB/
│
├── minidb.py
├── config.py
├── tokenizer.py
├── parser.py
├── executor.py
├── storage.py
├── index_manager.py
│
├── normalization/
│   └── analyzer.py
│
├── data/
├── metadata/
├── index/
```

---

# 🧩 Supported SQL Commands

---

## 🟢 1. CREATE TABLE

```sql
CREATE TABLE employees (
    id INT,
    name VARCHAR(50),
    department VARCHAR(30),
    salary FLOAT
);
```

---

## 🟢 2. INSERT

### Single Row

```sql
INSERT INTO employees VALUES (1, "Arjun", "HR", 30000);
```

### Multi-row

```sql
INSERT INTO employees VALUES
(2, "Meera", "IT", 50000),
(3, "Ravi", "Finance", 45000);
```

### Column-based

```sql
INSERT INTO employees (id, name, salary, department) VALUES
(4, "Anita", 60000, "IT");
```

---

## 🟢 3. SELECT

```sql
SELECT * FROM employees;
SELECT name, salary FROM employees;
```

---

## 🟢 4. WHERE Conditions

```sql
SELECT * FROM employees WHERE salary > 40000;
SELECT * FROM employees WHERE department = "IT" AND salary > 30000;
SELECT * FROM employees WHERE department = "HR" OR salary > 50000;
```

---

## 🟢 5. ORDER BY

```sql
SELECT * FROM employees ORDER BY salary DESC;
SELECT * FROM employees ORDER BY department ASC, salary DESC;
```

### Using Alias

```sql
SELECT department, SUM(salary) AS total
FROM employees
GROUP BY department
ORDER BY total DESC;
```

---

## 🟢 6. UPDATE

```sql
UPDATE employees
SET salary = 70000
WHERE id = 2;

UPDATE employees
SET department = "Management", salary = 80000
WHERE id = 3;
```

---

## 🟢 7. DELETE

```sql
DELETE FROM employees WHERE id = 2;
DELETE FROM employees WHERE salary < 30000;
```

---

## 🟢 8. TRUNCATE

```sql
TRUNCATE TABLE employees;
```

---

## 🟢 9. DROP TABLE

```sql
DROP TABLE employees;
```

---

## 🟢 10. ALTER TABLE

```sql
ALTER TABLE employees ADD age INT;

ALTER TABLE employees DROP COLUMN age;

ALTER TABLE employees MODIFY salary BIGINT;

ALTER TABLE employees RENAME COLUMN department TO dept;

ALTER TABLE employees RENAME TO staff;

ALTER TABLE employees
ADD phone VARCHAR(15),
ADD city VARCHAR(50);
```

---

## 🟢 11. AGGREGATE FUNCTIONS

```sql
SELECT COUNT(*) FROM employees;
SELECT SUM(salary) FROM employees;
SELECT AVG(salary) FROM employees;
SELECT MIN(salary) FROM employees;
SELECT MAX(salary) FROM employees;
```

---

## 🟢 12. GROUP BY + HAVING

```sql
SELECT department, COUNT(*)
FROM employees
GROUP BY department;

SELECT department, SUM(salary)
FROM employees
GROUP BY department
HAVING SUM(salary) > 50000;
```

---

## 🟢 13. INDEXING (Hybrid Indexing ⚡)

```sql
CREATE INDEX ON employees (salary);
```

### Index Selection Logic

| Query Type      | Index Used   |
| --------------- | ------------ |
| `=`             | Hash Index   |
| `<, >, BETWEEN` | Sorted Index |
| Others          | Full Scan    |

---

## 🟢 14. ANALYZE (Normalization + Anomaly Detection)

```sql
ANALYZE employees
FD id -> name, department
FD department -> manager;
```

---

# 🧠 Normalization Analyzer

MiniDB includes a **Schema Analysis Module** that evaluates database design using **Functional Dependencies (FDs)**.

---

## ⚙️ How It Works

### 1️⃣ Reads Schema

From metadata file:

```
[id, name, department, manager]
```

---

### 2️⃣ Processes Functional Dependencies

```
id → name, department  
department → manager
```

---

### 3️⃣ Finds Candidate Keys

Using closure algorithm:

```
{id}+ = all attributes
```

👉 Candidate Key = `id`

---

### 4️⃣ Checks 2NF

Detects partial dependencies:

```
(part of key) → non-key
```

---

### 5️⃣ Checks 3NF

Detects transitive dependencies:

```
non-key → non-key
```

---

### ⚡ Optimization

If 2NF is violated:

```
3NF is automatically marked as violated
```

---

### 6️⃣ Detects Anomalies

* Insertion Anomaly
* Update Anomaly
* Deletion Anomaly

---

## 📊 Example Output

```
Candidate Key(s): id

2NF: OK

3NF: Violated
Reason: 2NF is violated

Anomalies:
- Insertion Anomaly
- Update Anomaly
- Deletion Anomaly
```

---

## 🧠 Key Characteristics

* Schema-level analysis (no data scanning)
* Based on Functional Dependencies
* Detects structural design flaws
* Helps improve database design

---

# ⚡ Hybrid Indexing

MiniDB uses:

* **Hash Index** → Fast equality search
* **Sorted Index** → Efficient range queries

👉 Automatically selects best index at runtime.

---

# 🧠 Features

* SQL-like query engine
* Multi-row INSERT
* Column-based INSERT
* WHERE with AND/OR
* ORDER BY (multi + alias)
* GROUP BY + HAVING
* Aggregate functions
* ALTER TABLE support
* NULL handling
* Primary key enforcement
* Hybrid indexing
* Schema analysis & anomaly detection
* Debug & visualization modes

---

# ⚠️ Limitations

* No JOIN support
* No transactions
* No concurrency control
* No foreign keys
* Single-table queries only

---

# 🚀 Future Enhancements

* JOIN implementation
* BCNF normalization
* Query optimizer
* B+ Tree indexing
* Transaction support
* Visualization UI

---

# 🎓 Learning Outcome

MiniDB demonstrates:

* Query parsing & execution
* Indexing strategies
* Functional dependency analysis
* Normalization concepts
* Internal DBMS workflow

---

# 👩‍💻 Author

Developed as a DBMS mini project to bridge theory and practical implementation.

---

# ⭐ Final Note

> MiniDB is not just a database —
> it is a **learning system that exposes how a real DBMS works internally**.
