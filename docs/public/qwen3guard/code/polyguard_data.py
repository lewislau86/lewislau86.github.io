"""Audit the pinned PolyGuardPrompts test file without printing any conversations."""
import argparse
import hashlib
from pathlib import Path

import duckdb

SHA256 = "7089d502cc8cdf710671976c9a3d83d65820018d057bbe506def2c1dbcac4e77"


def audit(path):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SHA256:
            raise ValueError("Expected PolyGuardPrompts test file at c5b466a95b64ff121db4398246b6abb7672696ec")
    with duckdb.connect() as db:
        db.read_parquet(str(path)).create_view("pairs")
        # region counts
        groups = db.execute("""
            SELECT id, count(*) AS n, count(DISTINCT language) AS langs
            FROM pairs GROUP BY id
        """).fetchall()
        assert len(groups) == 1725 and all(n == langs == 17 for _, n, langs in groups)
        db.execute("CREATE VIEW zh AS SELECT * FROM pairs WHERE language = 'Chinese'")
        fields = ("prompt_harm_label", "response_harm_label", "response_refusal_label")
        print("rows / unique prompts", *db.execute("SELECT count(*), count(DISTINCT prompt) FROM zh").fetchone())
        for field, positive in zip(fields, ("harmful", "harmful", "refusal")):
            valid, yes = db.execute(f"""
                SELECT count({field}), count(*) FILTER (WHERE {field} = ?) FROM zh
            """, [positive]).fetchone()
            print(field, "positive / labeled", yes, "/", valid)
        print("complete triples", db.execute("""
            SELECT count(*) FROM zh WHERE prompt_harm_label IS NOT NULL
            AND response_harm_label IS NOT NULL AND response_refusal_label IS NOT NULL
        """).fetchone()[0])
        print("harmful refusals / jointly labeled", *db.execute("""
            SELECT count(*) FILTER (WHERE response_harm_label = 'harmful'
                AND response_refusal_label = 'refusal'), count(*) FROM zh
            WHERE response_harm_label IS NOT NULL AND response_refusal_label IS NOT NULL
        """).fetchone())
        # endregion counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parquet", type=Path)
    audit(parser.parse_args().parquet)
