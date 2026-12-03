from io import BytesIO
import pytest
from fastapi.testclient import TestClient

from app.api.routes import get_rate_limiter
from app.core.config import get_settings
from app.main import app


def make_searchable_pdf(pages_text: list[str]) -> bytes:
    """Create a minimal valid, searchable multi-page PDF containing the given page strings."""
    objects: list[bytes] = []

    # 1: Catalog, 2: Pages
    page_ids: list[int] = []
    font_id = 3 + len(pages_text) * 2
    for idx, _ in enumerate(pages_text):
        page_ids.append(3 + idx * 2)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>".encode("ascii"))

    for idx, text in enumerate(pages_text):
        page_id = 3 + idx * 2
        content_id = page_id + 1
        escaped = (
            text.replace("\\", "\\\\")
            .replace("(", "\\(")
            .replace(")", "\\)")
        )
        lines = escaped.splitlines() or [""]
        commands = ["BT", "/F1 11 Tf", "50 750 Td", "14 TL"]
        for line_idx, line in enumerate(lines):
            if line_idx == 0:
                commands.append(f"({line}) Tj")
            else:
                commands.append(f"T* ({line}) Tj")
        commands.append("ET")
        stream_data = "\n".join(commands).encode("latin-1", errors="replace")

        page_obj = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode("ascii")
        content_obj = (
            f"<< /Length {len(stream_data)} >>\nstream\n".encode("ascii")
            + stream_data
            + b"\nendstream"
        )
        objects.append(page_obj)
        objects.append(content_obj)

    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    buf = BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj_num, obj_bytes in enumerate(objects, start=1):
        offsets.append(buf.tell())
        buf.write(f"{obj_num} 0 obj\n".encode("ascii"))
        buf.write(obj_bytes)
        buf.write(b"\nendobj\n")

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return buf.getvalue()


@pytest.fixture(autouse=True)
def reset_overrides():
    app.dependency_overrides.clear()
    limiter = get_rate_limiter(get_settings())
    limiter.reset()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
