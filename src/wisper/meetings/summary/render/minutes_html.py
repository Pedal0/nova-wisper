from __future__ import annotations

import html

from wisper.meetings.summary.constants import FRENCH_LABELS


def minutes_html(text: str, labels: dict | None = None) -> str:
    labels = labels or FRENCH_LABELS
    headings = {labels[key] for key in ("date_summary", "participants", "context", "decisions", "actions")}
    headings.add(labels.get("key_points") or FRENCH_LABELS["key_points"])
    rows, table = [], False
    for line in text.splitlines():
        if line.count("|") == 2:
            if not table:
                rows.append('<table style="border-collapse:collapse;width:100%">')
                table = True
            rows.append("<tr>" + "".join('<td style="border:1px solid #cccccc;padding:8px">' + html.escape(cell.strip()) + "</td>" for cell in line.split("|")) + "</tr>")
            continue
        if table:
            rows.append("</table>")
            table = False
        if line in headings:
            rows.append('<h2 style="font-size:14pt;margin:18px 0 8px">' + html.escape(line) + "</h2>")
        elif line.strip():
            rows.append('<p style="margin:0 0 8px;white-space:pre-wrap">' + html.escape(line) + "</p>")
    if table:
        rows.append("</table>")
    return '<div style="font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#202020">' + "\n".join(rows) + "</div>"
