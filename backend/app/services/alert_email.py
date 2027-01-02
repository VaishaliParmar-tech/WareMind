"""What the low-stock email says. Email programs need tables and inline styles."""
from html import escape

CELL = "padding:12px 14px;border-bottom:1px solid #e3e8e7;"
HEAD = "padding:10px 14px;font-size:12px;color:#64748b;text-align:"


def _amounts(row) -> tuple[str, str, str]:
    available, reorder = float(row.available), float(row.reorder_point)
    return f"{available:g}", f"{reorder:g}", f"{max(reorder - available, 0):g}"


def text(rows) -> str:
    lines = [f"- {r.name} ({r.sku}): {_amounts(r)[0]} available, reorder at {_amounts(r)[1]}" for r in rows]
    return "These products need restocking:\n\n" + "\n".join(lines)


def _line(row) -> str:
    available, reorder, short = _amounts(row)
    return (f'<tr><td style="{CELL}"><b>{escape(row.name)}</b><br>'
            f'<span style="font-size:12px;color:#64748b">{escape(row.sku)}</span></td>'
            f'<td align="right" style="{CELL}color:#b42318;font-weight:bold">{available}</td>'
            f'<td align="right" style="{CELL}">{reorder}</td><td align="right" style="{CELL}">{short}</td></tr>')


def _button(url: str) -> str:
    if not url:
        return ""
    return (f'<p style="margin:24px 0 0"><a href="{escape(url)}/stock" style="background:#f5b800;color:#0b3f3d;'
            'padding:12px 22px;border-radius:8px;text-decoration:none;font-weight:bold">Open WareMind</a></p>')


def html(rows, url: str) -> str:
    count = f"{len(rows)} product{'s' if len(rows) != 1 else ''}"
    head = "".join(f'<th style="{HEAD}{side}">{name}</th>' for name, side in
                   (("Product", "left"), ("Available", "right"), ("Reorder at", "right"), ("Short by", "right")))
    return f"""<div style="background:#f5f7f6;padding:24px 12px;font-family:Arial,sans-serif;color:#1f2937">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:560px;margin:auto;background:#ffffff;border-radius:12px;overflow:hidden">
<tr><td style="background:#064e4a;padding:20px 24px;color:#ffffff;font-size:22px;font-weight:bold">Ware<span style="color:#f5b800">Mind</span></td></tr>
<tr><td style="padding:24px"><h1 style="margin:0 0 8px;font-size:20px;color:#0b3f3d">Low stock alert</h1>
<p style="margin:0 0 18px;line-height:1.5">{count} reached the reorder level. Please plan a purchase soon.</p>
<table width="100%" cellspacing="0" cellpadding="0" style="font-size:14px"><tr style="background:#f5f7f6">{head}</tr>
{"".join(_line(r) for r in rows)}</table>{_button(url)}</td></tr>
<tr><td style="padding:14px 24px;background:#f5f7f6;font-size:12px;color:#64748b">You get this because you are an Admin or Manager in WareMind.</td></tr>
</table></div>"""
