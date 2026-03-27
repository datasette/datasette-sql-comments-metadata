from datasette import hookimpl
from datasette_sql_comments_metadata.parser import parse_sql_comments


@hookimpl
def get_metadata(datasette, key, database, table):
    # Lazily build and cache the metadata
    if not hasattr(datasette, "_sql_comments_metadata"):
        datasette._sql_comments_metadata = {}
        datasette._sql_comments_metadata_done = set()
    return datasette._sql_comments_metadata


@hookimpl
async def startup(datasette):
    datasette._sql_comments_metadata = {}
    datasette._sql_comments_metadata_done = set()

    for db_name, db in datasette.databases.items():
        if db_name == "_internal":
            continue
        try:
            result = await db.execute(
                "select name, sql from sqlite_master where type='table' and sql is not null"
            )
        except Exception:
            continue

        for row in result.rows:
            table_name = row[0]
            sql = row[1]
            if not sql:
                continue

            parsed = parse_sql_comments(sql)
            if not parsed["table_description"] and not parsed["columns"]:
                continue

            databases = datasette._sql_comments_metadata.setdefault("databases", {})
            db_meta = databases.setdefault(db_name, {"tables": {}})
            tables = db_meta.setdefault("tables", {})

            table_meta = {}
            if parsed["table_description"]:
                table_meta["description"] = parsed["table_description"]

            columns_meta = {}
            for col_name, col_info in parsed["columns"].items():
                if col_info.get("description"):
                    columns_meta[col_name] = col_info["description"]

            if columns_meta:
                table_meta["columns"] = columns_meta

            if table_meta:
                tables[table_name] = table_meta
