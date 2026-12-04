"""Feature modules for the NBA Salary vs. Performance Analyzer.

Each teammate's feature lives in its own module and follows the same pattern:

- ``router``: a FastAPI ``APIRouter`` holding the feature's endpoint(s).
- ``setup_feature(storage, cache)``: registers the endpoint(s) on ``router``
  using the shared SQLite storage and cache. Called from ``main.py``.
- a ``show_...(api_url)`` function: draws the Streamlit page by calling the
  endpoint. Called from ``app.py``.

Modules:

- ``saahir``: Salary vs. Performance  (``/analysis/salary-performance``)
- ``ian``:    Best Value Index        (``/analysis/value-index``)
- ``ryan``:   Team Payroll Efficiency (``/analysis/team-payroll``)

Feature modules are imported directly (``from features.ryan import ...``)
rather than re-exported here, because every module names its router
``router`` and the names would clash.
"""
