from datasette.app import Datasette
from datasette_sql_comments_metadata.parser import parse_sql_comments
import pytest
import sqlite3


# --- Parser unit tests ---


class TestParseTableDescription:
    def test_basic_table_description(self):
        sql = """CREATE TABLE students(
  --! All students at Foo University.
  id TEXT PRIMARY KEY
);"""
        result = parse_sql_comments(sql)
        assert result["table_description"] == "All students at Foo University."

    def test_multiline_table_description(self):
        sql = """CREATE TABLE students(
  --! All students that attend Foo University. One row per enrolled
  --! student, active and historical.
  id TEXT PRIMARY KEY
);"""
        result = parse_sql_comments(sql)
        assert (
            result["table_description"]
            == "All students that attend Foo University. One row per enrolled student, active and historical."
        )

    def test_no_table_description(self):
        sql = """CREATE TABLE t(
  id TEXT PRIMARY KEY
);"""
        result = parse_sql_comments(sql)
        assert result["table_description"] is None

    def test_table_tags(self):
        sql = """CREATE TABLE legislators(
  --! All Members of Congress.
  --! @source https://github.com/unitedstates/congress-legislators
  --! @license CC0-1.0
  id TEXT PRIMARY KEY
);"""
        result = parse_sql_comments(sql)
        assert result["table_description"] == "All Members of Congress."
        assert result["table_tags"]["source"] == [
            "https://github.com/unitedstates/congress-legislators"
        ]
        assert result["table_tags"]["license"] == ["CC0-1.0"]


class TestParseColumnDescription:
    def test_single_column_description(self):
        sql = """CREATE TABLE students(
  --- ID assigned to the student at orientation.
  student_id text primary key
);"""
        result = parse_sql_comments(sql)
        assert result["columns"]["student_id"]["description"] == "ID assigned to the student at orientation."

    def test_multiline_column_description(self):
        sql = """CREATE TABLE students(
  --- Full name of the student,
  --- includes first and last name.
  name text
);"""
        result = parse_sql_comments(sql)
        assert (
            result["columns"]["name"]["description"]
            == "Full name of the student, includes first and last name."
        )

    def test_column_tags(self):
        sql = """CREATE TABLE students(
  --- ID assigned to the student.
  --- @details https://foo.edu/students/id-format.html
  --- @example 'S10483'
  student_id text primary key
);"""
        result = parse_sql_comments(sql)
        col = result["columns"]["student_id"]
        assert col["description"] == "ID assigned to the student."
        assert col["tags"]["details"] == ["https://foo.edu/students/id-format.html"]
        assert col["tags"]["example"] == ["'S10483'"]

    def test_multiple_columns(self):
        sql = """CREATE TABLE students(
  --- The student ID.
  student_id text primary key,

  --- Full name of the student.
  name text,

  --- Birthday in YYYY-MM-DD format.
  birthdate date
);"""
        result = parse_sql_comments(sql)
        assert result["columns"]["student_id"]["description"] == "The student ID."
        assert result["columns"]["name"]["description"] == "Full name of the student."
        assert result["columns"]["birthdate"]["description"] == "Birthday in YYYY-MM-DD format."

    def test_column_without_description(self):
        sql = """CREATE TABLE t(
  --- Documented column.
  a text,
  b text
);"""
        result = parse_sql_comments(sql)
        assert "a" in result["columns"]
        assert "b" not in result["columns"]


class TestParseEdgeCases:
    def test_non_doc_comments_ignored(self):
        sql = """CREATE TABLE t(
  --- Documented column with extra
  -- non-doc continuation line.
  -- @example 62.5
  a text
);"""
        result = parse_sql_comments(sql)
        # Non-doc comments (-- but not ---) should be ignored
        assert result["columns"]["a"]["description"] == "Documented column with extra"

    def test_quoted_column_name_brackets(self):
        sql = """CREATE TABLE t(
  --- An end type field.
  [end-type] TEXT
);"""
        result = parse_sql_comments(sql)
        assert result["columns"]["end-type"]["description"] == "An end type field."

    def test_empty_create_table(self):
        sql = """CREATE TABLE t(
  id INTEGER PRIMARY KEY
);"""
        result = parse_sql_comments(sql)
        assert result["table_description"] is None
        assert result["columns"] == {}

    def test_table_with_references(self):
        sql = """CREATE TABLE terms(
  --- The legislator.
  legislator_id TEXT REFERENCES legislators(id),
  --- The type.
  type TEXT
);"""
        result = parse_sql_comments(sql)
        assert result["columns"]["legislator_id"]["description"] == "The legislator."
        assert result["columns"]["type"]["description"] == "The type."

    def test_full_example(self):
        sql = """create table students(
  --! All students that attend Foo University. One row per enrolled
  --! student, active and historial.

  --- ID assigned to the student at orientation.
  --- @details https://foo.edu/students/id-format.html
  --- @example 'S10483'
  student_id text primary key,

  --- Full name of the student, includes first and last name.
  --- @example 'Alex Garcia'
  name text,

  --- Birthday of the student, in YYYY-MM-DD format.
  --- @example '1970-01-01'
  birthdate date,

  --- Number of course units the student has completed, since
  -- the last completed academic quarter.
  -- @example 62.5
  completed_units float
);"""
        result = parse_sql_comments(sql)
        assert (
            result["table_description"]
            == "All students that attend Foo University. One row per enrolled student, active and historial."
        )
        assert result["columns"]["student_id"]["description"] == "ID assigned to the student at orientation."
        assert result["columns"]["student_id"]["tags"]["details"] == [
            "https://foo.edu/students/id-format.html"
        ]
        assert result["columns"]["name"]["description"] == "Full name of the student, includes first and last name."
        assert result["columns"]["birthdate"]["description"] == "Birthday of the student, in YYYY-MM-DD format."
        # completed_units has --- doc comment but also non-doc -- lines
        assert (
            result["columns"]["completed_units"]["description"]
            == "Number of course units the student has completed, since"
        )


# --- Integration tests ---


def _create_db(tmp_path, name, sql_statements):
    """Create a SQLite database with the given CREATE TABLE statements."""
    db_path = tmp_path / name
    conn = sqlite3.connect(str(db_path))
    for sql in sql_statements:
        conn.execute(sql)
    conn.close()
    return str(db_path)


@pytest.mark.asyncio
async def test_plugin_is_installed():
    datasette = Datasette(memory=True)
    response = await datasette.client.get("/-/plugins.json")
    assert response.status_code == 200
    installed_plugins = {p["name"] for p in response.json()}
    assert "datasette-sql-comments-metadata" in installed_plugins


@pytest.mark.asyncio
async def test_table_description_from_sql_comments(tmp_path):
    db_path = _create_db(
        tmp_path,
        "test.db",
        [
            """CREATE TABLE students(
  --! All students at Foo University.
  --- The student ID.
  student_id text primary key,
  --- Full name.
  name text
)"""
        ],
    )
    datasette = Datasette([db_path])
    response = await datasette.client.get("/test/students")
    assert response.status_code == 200
    # Check metadata was loaded
    meta = datasette.metadata(database="test", table="students", fallback=False)
    assert meta["description"] == "All students at Foo University."
    assert meta["columns"]["student_id"] == "The student ID."
    assert meta["columns"]["name"] == "Full name."


@pytest.mark.asyncio
async def test_no_comments_no_metadata(tmp_path):
    db_path = _create_db(
        tmp_path,
        "plain.db",
        ["CREATE TABLE items(id integer primary key, name text)"],
    )
    datasette = Datasette([db_path])
    response = await datasette.client.get("/plain/items")
    assert response.status_code == 200
    meta = datasette.metadata(database="plain", table="items", fallback=False)
    # Should not have description
    assert meta.get("description") is None


@pytest.mark.asyncio
async def test_multiple_tables(tmp_path):
    db_path = _create_db(
        tmp_path,
        "multi.db",
        [
            """CREATE TABLE alpha(
  --! First table.
  --- The ID.
  id text primary key
)""",
            """CREATE TABLE beta(
  --! Second table.
  --- The key.
  key text primary key
)""",
        ],
    )
    datasette = Datasette([db_path])
    await datasette.client.get("/")
    meta_alpha = datasette.metadata(database="multi", table="alpha", fallback=False)
    meta_beta = datasette.metadata(database="multi", table="beta", fallback=False)
    assert meta_alpha["description"] == "First table."
    assert meta_beta["description"] == "Second table."


@pytest.mark.asyncio
async def test_multiple_databases(tmp_path):
    db1 = _create_db(
        tmp_path,
        "db1.db",
        [
            """CREATE TABLE t1(
  --! Table in db1.
  id text primary key
)"""
        ],
    )
    db2 = _create_db(
        tmp_path,
        "db2.db",
        [
            """CREATE TABLE t2(
  --! Table in db2.
  id text primary key
)"""
        ],
    )
    datasette = Datasette([db1, db2])
    await datasette.client.get("/")
    assert datasette.metadata(database="db1", table="t1", fallback=False)["description"] == "Table in db1."
    assert datasette.metadata(database="db2", table="t2", fallback=False)["description"] == "Table in db2."


@pytest.mark.asyncio
async def test_does_not_override_existing_metadata(tmp_path):
    db_path = _create_db(
        tmp_path,
        "existing.db",
        [
            """CREATE TABLE items(
  --! Description from SQL comment.
  id text primary key
)"""
        ],
    )
    datasette = Datasette(
        [db_path],
        metadata={
            "databases": {
                "existing": {
                    "tables": {
                        "items": {
                            "description": "Manually set description."
                        }
                    }
                }
            }
        },
    )
    await datasette.client.get("/")
    meta = datasette.metadata(database="existing", table="items", fallback=False)
    assert meta["description"] == "Manually set description."


@pytest.mark.asyncio
async def test_column_only_no_table_description(tmp_path):
    db_path = _create_db(
        tmp_path,
        "colonly.db",
        [
            """CREATE TABLE t(
  --- The primary key.
  id text primary key,
  --- A name field.
  name text
)"""
        ],
    )
    datasette = Datasette([db_path])
    await datasette.client.get("/")
    meta = datasette.metadata(database="colonly", table="t", fallback=False)
    assert meta.get("description") is None
    assert meta["columns"]["id"] == "The primary key."
    assert meta["columns"]["name"] == "A name field."
