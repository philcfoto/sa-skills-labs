"""Lightweight checks that keep the diagrams honest (full rendering happens on GitHub / Structurizr Lite)."""
import re
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
KNOWN = ("C4Context", "C4Container", "sequenceDiagram", "flowchart", "stateDiagram-v2", "erDiagram", "classDiagram")


def test_every_mermaid_block_declares_a_known_diagram_type():
    blocks = re.findall(r"```mermaid\n(.*?)```", (LAB / "mermaid/diagrams.md").read_text(), re.S)
    assert len(blocks) >= 5
    for b in blocks:
        assert b.strip().split()[0] in KNOWN, b[:40]


def test_structurizr_braces_balance_and_views_exist():
    dsl = re.sub(r"/\*.*?\*/", "", (LAB / "structurizr/workspace.dsl").read_text(), flags=re.S)
    dsl = re.sub(r'"[^"]*"', '""', dsl)
    assert dsl.count("{") == dsl.count("}")
    for view in ("systemContext", "container", "dynamic"):
        assert view in dsl


def test_every_relationship_references_a_declared_element():
    dsl = (LAB / "structurizr/workspace.dsl").read_text()
    model = dsl.split("views {")[0]
    declared = set(re.findall(r"^\s*(\w+)\s*=\s*(?:person|softwareSystem|container)", model, re.M))
    for src, dst in re.findall(r"^\s*([\w.]+)\s*->\s*([\w.]+)", model, re.M):
        for ref in (src, dst):
            assert ref.split(".")[-1] in declared, ref
