"""Generate samples/sample_invoice.pdf — a small, valid, dependency-free PDF
used to test the app. Run:  python scripts/make_sample_pdf.py
"""

from pathlib import Path

LINES = [
    ("INVOICE", 20),
    ("", 12),
    ("Acme Steel Supply Co.", 12),
    ("123 Industrial Way, Tacoma, WA 98401", 12),
    ("", 12),
    ("Invoice #: 4471            Date: 2026-07-01", 12),
    ("Bill to: Urban Accessories, Accounts Payable", 12),
    ("", 12),
    ("Qty   Description                     Amount", 12),
    ("---------------------------------------------", 12),
    (" 12   Cast iron tree grate, 36in      $4,140.00", 12),
    ("  4   Trench grate, 24in x 48in       $2,360.00", 12),
    ("      Freight                           $385.00", 12),
    ("---------------------------------------------", 12),
    ("      TOTAL DUE                       $6,885.00", 12),
    ("", 12),
    ("Terms: Net 30. Thank you for your business!", 12),
]


def _escape(text: str) -> str:
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def build_pdf() -> bytes:
    content_lines = ["BT", "72 730 Td"]
    for text, size in LINES:
        content_lines.append(f"/F1 {size} Tf")
        content_lines.append(f"({_escape(text)}) Tj")
        content_lines.append("0 -20 Td")
    content_lines.append("ET")
    stream = "\n".join(content_lines).encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode()
    return bytes(out)


if __name__ == "__main__":
    target = Path(__file__).resolve().parent.parent / "samples" / "sample_invoice.pdf"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(build_pdf())
    print(f"Wrote {target} ({target.stat().st_size} bytes)")
