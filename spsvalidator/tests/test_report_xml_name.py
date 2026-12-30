"""O relatório HTML mostra o XML de origem de cada ocorrência."""
from __future__ import annotations

import io
import re
import zipfile

import pytest

from spsvalidator.app import create_app
from test_packtools_validations import _article

XML_NAMES = ("artigo-01.xml", "artigo-02.xml")


@pytest.fixture
def client(tmp_path):
    app = create_app(str(tmp_path))
    app.testing = True
    return app.test_client()


def _validate(client, xml_names=XML_NAMES) -> str:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        for name in xml_names:
            zf.writestr(name, _article(include_permissions=False))
    buffer.seek(0)
    response = client.post(
        "/validate",
        data={"package_zip": (buffer, "lote.zip")},
        content_type="multipart/form-data",
    )
    history_id = re.search(r"history_id=([^&]+)", response.headers["Location"]).group(1)
    return f"/validation/{history_id}/report.html"


def _html(client, url, **kwargs) -> str:
    return client.get(url, **kwargs).get_data(as_text=True)


def _xml_names(html: str) -> list[str]:
    return re.findall(r'<p class="xml-name">.*?</span> (.*?)</p>', html)


@pytest.mark.parametrize(
    "accept_language, label",
    [("pt-BR", "Arquivo XML"), ("en", "XML file"), ("es", "Archivo XML")],
)
def test_report_shows_xml_name_in_every_occurrence(client, accept_language, label):
    url = _validate(client)

    html = _html(client, url, headers={"Accept-Language": accept_language})

    names = _xml_names(html)
    assert set(names) == set(XML_NAMES)
    assert len(names) == len(re.findall(r'class="occurrence"', html))
    assert f'<span class="field-label">{label}:</span> artigo-01.xml' in html
