from __future__ import annotations


def escape_latex(value: object) -> str:
    text = str(value)
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in text)


def booktabs_table(headers: list[str], rows: list[list[object]]) -> str:
    column_spec = "l" * len(headers)
    lines = [
        f"\\begin{{tabular}}{{{column_spec}}}",
        "\\toprule",
        " & ".join(escape_latex(header) for header in headers) + r" \\",
        "\\midrule",
    ]
    for row in rows:
        lines.append(" & ".join(escape_latex(value) for value in row) + r" \\")
    lines.extend(["\\bottomrule", "\\end{tabular}", ""])
    return "\n".join(lines)

