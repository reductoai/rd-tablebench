import re

import numpy as np
import numpy.typing as npt
from lxml import etree

_BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)


def _parse_span(value: str | None) -> int:
    try:
        parsed = int(value or "1")
    except ValueError:
        return 1
    return parsed if parsed >= 1 else 1


def html_to_numpy(html_string: str) -> npt.NDArray[np.str_]:
    if not html_string or not html_string.strip():
        return np.empty((0, 0), dtype=str)

    normalized_html = _BR_RE.sub(" ", html_string)
    dom_tree = etree.HTML(normalized_html, parser=etree.HTMLParser())
    if dom_tree is None:
        return np.empty((0, 0), dtype=str)

    table_rows: list[list[str]] = []
    span_info: dict[int, tuple[str, int]] = {}

    for table_row in dom_tree.xpath("//tr"):
        current_row: list[str] = []
        column_index = 0

        while span_info.get(column_index, (None, 0))[1] > 0:
            current_row.append(span_info[column_index][0])
            span_info[column_index] = (
                span_info[column_index][0],
                span_info[column_index][1] - 1,
            )
            if span_info[column_index][1] == 0:
                del span_info[column_index]
            column_index += 1

        for table_cell in table_row.xpath("td|th"):
            while span_info.get(column_index, (None, 0))[1] > 0:
                current_row.append(span_info[column_index][0])
                span_info[column_index] = (
                    span_info[column_index][0],
                    span_info[column_index][1] - 1,
                )
                if span_info[column_index][1] == 0:
                    del span_info[column_index]
                column_index += 1

            row_span = _parse_span(table_cell.get("rowspan"))
            col_span = _parse_span(table_cell.get("colspan"))
            cell_text = " ".join("".join(table_cell.itertext()).split())

            if row_span > 1:
                for i in range(col_span):
                    span_info[column_index + i] = (cell_text, row_span - 1)

            for _ in range(col_span):
                current_row.append(cell_text)
            column_index += col_span

        while span_info.get(column_index, (None, 0))[1] > 0:
            current_row.append(span_info[column_index][0])
            span_info[column_index] = (
                span_info[column_index][0],
                span_info[column_index][1] - 1,
            )
            if span_info[column_index][1] == 0:
                del span_info[column_index]
            column_index += 1

        table_rows.append(current_row)

    if not table_rows:
        return np.empty((0, 0), dtype=str)

    max_columns = max(map(len, table_rows))
    for row in table_rows:
        row.extend([""] * (max_columns - len(row)))

    return np.array(table_rows)
