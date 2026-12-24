"""Write results as JSON and CSV."""
import csv
import json
from pathlib import Path


def write_results(results: list, json_path: str) -> None:
    rows = [r.model_dump() for r in results]
    path = Path(json_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")

    columns = ["domain", "status", "company_name", "company_overview", "target_audience",
               "contact_emails", "leadership", "data_confidence_score", "estimated_cost_usd"]
    with path.with_suffix(".csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            flat = {k: row.get(k, "") for k in columns}
            flat["contact_emails"] = "; ".join(row["contact_emails"])
            flat["leadership"] = "; ".join(
                f"{p['name']} ({p['role']}) {p['linkedin_url'] or ''}".strip()
                for p in row["leadership"])
            flat["estimated_cost_usd"] = row["usage"]["estimated_cost_usd"]
            # Stop spreadsheet apps treating scraped text as a formula.
            writer.writerow({k: f"'{v}" if str(v).startswith(("=", "+", "-", "@")) else v
                             for k, v in flat.items()})
