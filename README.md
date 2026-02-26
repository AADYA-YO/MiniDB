# MiniDB

MiniDB is a small, educational Python-based mini database engine designed to demonstrate parsing, storage, and query execution concepts. It's lightweight and intended for learning, experimentation, and small local datasets.

**Key features**
- Simple SQL-like parsing and execution pipeline
- Pluggable storage and tokenizer components
- Visualizer for inspecting internal structures
- Data and metadata stored in the `data/` and `metadata/` directories (ignored from Git)

## Requirements
- Python 3.8+
- No external dependencies required by default (check project files for additions)

## Quick start
1. Create and activate a virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1    # PowerShell
pip install --upgrade pip
```

2. Run the project (example):

```powershell
python minidb.py
```

If the project exposes programmatic APIs, you can import modules such as `minidb`, `executor`, or `storage` and call their functions from a script or REPL.

## Project layout
- `minidb.py` — main entrypoint / orchestration
- `parser.py` — query parsing logic
- `tokenizer.py` — lexical analysis/tokenization
- `storage.py` — table storage and IO
- `executor.py` — query planning and execution
- `visualizer.py` — helpers to inspect internal state
- `data/` — runtime table files (gitignored)
- `metadata/` — table metadata (gitignored)

See these files for implementation details and examples of usage.

## Data & metadata
Runtime data (the `data/` directory) and schema files (the `metadata/` directory) are intentionally excluded from version control to avoid committing sensitive or large binary data. Example files are present locally for development.

## Development
- Follow the coding style already used in the repository.
- Run unit tests (if present) using your chosen test runner (e.g., `pytest`).
- Consider adding a `requirements.txt` or `pyproject.toml` if external dependencies are introduced.

## Contributing
- Fork the repo, create a feature branch, add tests for new behavior, and open a pull request describing your changes.

## License
"All rights reserved" 


