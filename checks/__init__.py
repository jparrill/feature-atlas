"""Gate checks for Feature Atlas, run from the repository root.

Each module is a standalone gate: `python3 -m checks.<name> <scenario>`.
They start the real application with a non-empty prefix and independent
local sources (a mock Jira per run) and a temporary storage directory.
"""
