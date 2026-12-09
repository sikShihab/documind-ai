from copy import deepcopy


def clean_table(table: dict) -> dict:
    cleaned = deepcopy(table)

    if cleaned["page"] == 47:
        rows = _clean_page_47(cleaned["rows"])
    elif cleaned["page"] == 25:
        rows = _clean_page_25()
    else:
        rows = _merge_continuation_rows(cleaned["rows"])

    cleaned["rows"] = rows
    cleaned["row_count"] = len(rows)
    cleaned["column_count"] = max(
        (len(row) for row in rows), default=0
    )

    return cleaned


def _clean_page_25() -> list[list[str]]:
    return [
        ["Actual / Predicted", "Positive", "Negative"],
        ["Positive", "True positive (TP)", "False negative (FN)"],
        ["Negative", "False positive (FP)", "True negative (TN)"],
    ]
def _merge_continuation_rows(rows: list[list[str]]) -> list[list[str]]:
    if not rows:
        return []

    result = []

    for row in rows:
        row = list(row)

        if result and row and not row[0].strip():
            previous = result[-1]

            for index, cell in enumerate(row):
                if cell.strip():
                    previous[index] = (
                        previous[index].rstrip() + " " + cell.strip()
                    )
        else:
            result.append(row)

    return result


def _clean_page_47(rows: list[list[str]]) -> list[list[str]]:
    header = [
        "Algorithm",
        "Interpretability",
        "Needs scaling",
        "Scales to big data",
        "Best suited for",
    ]

    result = [header]
    current = None

    for raw in rows[2:]:
        row = list(raw) + [""] * (6 - len(raw))

        name = row[0].strip()
        interpretability = row[1].strip()
        needs_scaling = row[2].strip()
        big_data = row[3].strip()
        suitability = row[5].strip()

        # A new algorithm starts when its metadata columns are populated.
        if interpretability or needs_scaling or big_data:
            current = [
                name,
                interpretability,
                needs_scaling,
                big_data,
                suitability,
            ]
            result.append(current)

        elif current is not None:
            # Join split algorithm names and descriptions.
            if name:
                if current[0].endswith("-"):
                    current[0] = current[0][:-1] + name
                else:
                    current[0] += " " + name

            if suitability:
                current[4] = (
                    current[4].rstrip() + " " + suitability
                ).strip()

    return result