"""Minimal markdown-table reader for the notes files."""
import re


def sections(text):
    """Return {section number: list of tables}; a table is a list of dict rows."""
    out, cur, table, header = {}, None, None, None
    for line in text.splitlines() + [""]:
        m = re.match(r"^## (\d+)\.", line)
        if m:
            cur = int(m.group(1)); out.setdefault(cur, [])
            table = header = None
            continue
        if line.startswith("|") and cur is not None:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if header is None:
                header, table = cells, []
                out[cur].append(table)
            elif set("".join(cells)) <= set("-: "):
                continue
            elif len(cells) == len(header):
                table.append(dict(zip(header, cells)))
            else:
                raise ValueError(f"column mismatch in section {cur}: {line[:80]}")
        else:
            header = None
    return out


def clean(s):
    return re.sub(r"[*`]", "", s).strip()
