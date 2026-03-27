import re


def parse_sql_comments(sql):
    """
    Parse sqlite-doc comments from a CREATE TABLE statement.

    Returns a dict with:
      - table_description: str or None
      - table_tags: dict of tag name -> list of values (e.g. @source, @details)
      - columns: dict of column_name -> {description, tags}
    """
    result = {
        "table_description": None,
        "table_tags": {},
        "columns": {},
    }

    lines = sql.split("\n")

    # Track whether we're inside the CREATE TABLE parens
    inside_parens = False
    table_description_lines = []
    table_tags = {}
    current_column_lines = []
    current_column_tags = {}

    for line in lines:
        stripped = line.strip()

        # Detect opening paren of CREATE TABLE
        if not inside_parens:
            if "(" in stripped:
                inside_parens = True
                # Check if there's content after the paren on this line
                after_paren = stripped[stripped.index("(") + 1 :].strip()
                if after_paren:
                    stripped = after_paren
                else:
                    continue
            else:
                continue

        # Table-level doc comment: --!
        if stripped.startswith("--!"):
            text = stripped[3:].strip()
            tag_match = re.match(r"^@(\w+)\s*(.*)", text)
            if tag_match:
                tag_name = tag_match.group(1)
                tag_value = tag_match.group(2).strip()
                table_tags.setdefault(tag_name, []).append(tag_value)
            else:
                table_description_lines.append(text)
            continue

        # Column-level doc comment: ---
        if stripped.startswith("---"):
            text = stripped[3:].strip()
            tag_match = re.match(r"^@(\w+)\s*(.*)", text)
            if tag_match:
                tag_name = tag_match.group(1)
                tag_value = tag_match.group(2).strip()
                current_column_tags.setdefault(tag_name, []).append(tag_value)
            else:
                current_column_lines.append(text)
            continue

        # Non-doc single-line comment (-- but not --! or ---)
        if stripped.startswith("--"):
            continue

        # Closing paren - end of CREATE TABLE
        if stripped == ");" or stripped == ")":
            break

        # Empty line
        if not stripped:
            continue

        # This should be a column definition line
        # Extract the column name
        col_name = _extract_column_name(stripped)
        if col_name and (current_column_lines or current_column_tags):
            col_info = {}
            if current_column_lines:
                col_info["description"] = " ".join(current_column_lines)
            if current_column_tags:
                col_info["tags"] = dict(current_column_tags)
            result["columns"][col_name] = col_info

        # Reset column accumulators
        current_column_lines = []
        current_column_tags = {}

    if table_description_lines:
        result["table_description"] = " ".join(table_description_lines)
    if table_tags:
        result["table_tags"] = table_tags

    return result


def _extract_column_name(line):
    """Extract the column name from a column definition line."""
    stripped = line.strip().rstrip(",")

    # Skip constraint lines like PRIMARY KEY, FOREIGN KEY, UNIQUE, CHECK, CONSTRAINT
    upper = stripped.upper()
    for keyword in ("PRIMARY KEY", "FOREIGN KEY", "UNIQUE(", "CHECK(", "CONSTRAINT "):
        if upper.startswith(keyword):
            return None

    # Handle quoted column names: [name], "name", `name`
    if stripped.startswith("["):
        end = stripped.index("]") if "]" in stripped else len(stripped)
        return stripped[1:end]
    if stripped.startswith('"'):
        end = stripped.index('"', 1) if '"' in stripped[1:] else len(stripped)
        return stripped[1:end]
    if stripped.startswith("`"):
        end = stripped.index("`", 1) if "`" in stripped[1:] else len(stripped)
        return stripped[1:end]

    # Unquoted: first word is the column name
    match = re.match(r"(\w+)", stripped)
    if match:
        return match.group(1)

    return None
