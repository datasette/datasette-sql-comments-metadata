# Formatting
lint *flags:
    uv run ruff check {{flags}}

format *flags:
    uv run ruff format {{flags}}

format-check *flags:
    uv run ruff format --check {{flags}}

# Testing
test *flags:
    uv run pytest tests/ {{flags}}

# Development server
dev *flags:
    uv run datasette {{flags}}
