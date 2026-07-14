"""
Root conftest — pulls in the shared fixtures defined in fixtures/conftest.py
as a pytest plugin, so folder layout can separate "framework plumbing"
(fixtures/) from "test code" (tests/) without losing fixture discovery.
"""
pytest_plugins = ["fixtures.conftest"]
