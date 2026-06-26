"""
NotaBene — Export Service (OLA 2)
==================================
Generates PDF (weasyprint) and Word (python-docx) scientific reports
for experiments.

Sections supported:
  - Cover / general info
  - Protocol (steps or free text)
  - Results (notes of type 'resultat')
  - Figures (with multi-image layouts)
  - Reagents & antibodies used
  - Animals used
  - Complementary notes (observation / incident / ecart / essai_rate)
  - Change history (optional)
  - Team comments (optional)
"""
from __future__ import annotations

import asyncio
import base64
import io
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.experiment_repo import ExperimentRepository


# ─── Export options ─────────────────────────────────────────────────────────

@dataclass
class ExportOptions:
    include_general: bool = True
    include_protocol: bool = True
    include_results: bool = True
    include_figures: bool = True
    include_reagents: bool = True
    include_animals: bool = True
    include_notes: bool = True
    include_history: bool = False
    include_comments: bool = False
    high_quality: bool = True
    include_toc: bool = False


# ─── Service ─────────────────────────────────────────────────────────────────

class ExportService:
    def __init__(self, db: AsyncSession, minio_service: Any = None) -> None:
        self.db = db
        self.minio = minio_service
        self.repo = ExperimentRepository(db)

    # ── Public API ───────────────────────────────────────────────────────────

    async def generate_pdf(
        self,
        exp_id: uuid.UUID,
        team_id: uuid.UUID,
        options: ExportOptions,
    ) -> tuple[bytes, str]:
        """Return (pdf_bytes, filename)."""
        try:
            from weasyprint import HTML, CSS  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "weasyprint is not installed. Run: pip install weasyprint"
            ) from exc

        data = await self._collect(exp_id, team_id, options)
        html_str = await self._render_html(data, options)
        css_str = self._pdf_css()

        pdf_bytes = HTML(string=html_str).write_pdf(
            stylesheets=[CSS(string=css_str)]
        )
        filename = self._filename(data["title"], "pdf")
        return pdf_bytes, filename

    async def generate_word(
        self,
        exp_id: uuid.UUID,
        team_id: uuid.UUID,
        options: ExportOptions,
    ) -> tuple[bytes, str]:
        """Return (docx_bytes, filename)."""
        try:
            from docx import Document  # type: ignore
            from docx.shared import Pt, Inches, RGBColor  # type: ignore
            from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore
            from docx.oxml.ns import qn  # type: ignore
            from docx.oxml import OxmlElement  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "python-docx is not installed. Run: pip install python-docx"
            ) from exc

        data = await self._collect(exp_id, team_id, options)
        buf = await self._build_docx(data, options)
        filename = self._filename(data["title"], "docx")
        return buf, filename

    # ── Data collection ───────────────────────────────────────────────────────

    async def _collect(
        self, exp_id: uuid.UUID, team_id: uuid.UUID, options: ExportOptions
    ) -> dict:
        from app.repositories.experiment_repo import ExperimentRepository
        repo = ExperimentRepository(self.db)
        exp = await repo.get_full(exp_id)
        if exp is None or exp.team_id != team_id:
            raise ValueError("Experiment not found or access denied.")

        # Basic fields
        data: dict = {
            "title": exp.title or "Untitled",
            "type": exp.type or "",
            "goal": exp.goal or "",
            "readout": exp.readout or "",
            "description": exp.description or "",
            "protocol_text": exp.protocol_text or "",
            "status": exp.status or "",
            "tags": list(exp.tags or []),
            "antibodies": list(exp.antibodies or []),
            "products_used": list(exp.products_used or []),
            "animals_used": list(exp.animals_used or []),
            "figures": list(exp.figures or []),
            "comments": list(exp.comments or []),
            "history": list(exp.history or []),
            "project_name": exp.project_name or "",
            "linked_protocol_name": exp.linked_protocol_name or "",
            "created_at": exp.created_at,
            "export_date": datetime.now(timezone.utc),
            "steps": [],
            "notes": [],
        }

        # Steps from loaded relationship
        for s in sorted(exp.steps or [], key=lambda x: x.step_order):
            data["steps"].append({
                "step_order": s.step_order,
                "description": s.description,
                "completed": s.completed,
                "completed_by_name": s.completed_by_name or "",
            })

        # Notes from loaded relationship
        for n in sorted(exp.notes or [], key=lambda x: x.created_at):
            data["notes"].append({
                "text": n.text,
                "note_type": n.note_type,
                "author_name": n.author_name,
                "created_at": n.created_at,
            })

        # Refresh figure image URLs from MinIO if possible
        if self.minio:
            for fig in data["figures"]:
                for img in fig.get("images", []):
                    mk = img.get("minio_key", "")
                    if mk and not img.get("url"):
                        try:
                            img["url"] = await self.minio.get_presigned_url(mk)
                        except Exception:
                            pass

        return data

    # ── HTML / PDF ────────────────────────────────────────────────────────────

    async def _render_html(self, data: dict, options: ExportOptions) -> str:
        """Render full HTML document for PDF generation."""
        parts: list[str] = []
        parts.append("<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>")

        # Cover
        if options.include_general:
            parts.append(self._html_cover(data))

        # Table of contents (simple, weasyprint handles leaders via CSS)
        if options.include_toc:
            parts.append(self._html_toc(data, options))

        # Protocol
        if options.include_protocol and (data["steps"] or data["protocol_text"]):
            parts.append(self._html_section("Protocol", self._html_protocol(data)))

        # Results
        if options.include_results:
            result_notes = [n for n in data["notes"] if n["note_type"] == "resultat"]
            if result_notes:
                parts.append(self._html_section("Results", self._html_notes_list(result_notes)))

        # Figures
        if options.include_figures and data["figures"]:
            figs_html = await self._html_figures(data["figures"], options)
            parts.append(self._html_section("Figures", figs_html))

        # Reagents & antibodies
        if options.include_reagents:
            content = ""
            if data["products_used"]:
                content += self._html_reagents_table(data["products_used"])
            if data["antibodies"]:
                content += "<h3>Antibodies</h3>" + self._html_antibodies_table(data["antibodies"])
            if content:
                parts.append(self._html_section("Reagents & Antibodies", content))

        # Animals
        if options.include_animals and data["animals_used"]:
            parts.append(self._html_section("Animals Used", self._html_animals_table(data["animals_used"])))

        # Complementary notes
        if options.include_notes:
            other_notes = [n for n in data["notes"] if n["note_type"] != "resultat"]
            if other_notes:
                parts.append(self._html_section("Complementary Notes", self._html_notes_list(other_notes)))

        # History
        if options.include_history and data["history"]:
            parts.append(self._html_section("Change History", self._html_history(data["history"])))

        # Comments
        if options.include_comments and data["comments"]:
            parts.append(self._html_section("Team Comments", self._html_comments(data["comments"])))

        parts.append("</body></html>")
        return "\n".join(parts)

    def _html_cover(self, data: dict) -> str:
        export_date = data["export_date"].strftime("%Y-%m-%d")
        created = ""
        if data.get("created_at"):
            try:
                created = data["created_at"].strftime("%Y-%m-%d")
            except Exception:
                created = str(data["created_at"])[:10]

        tags_html = ""
        if data["tags"]:
            tags_html = " ".join(
                f'<span class="tag">{_escape(t)}</span>' for t in data["tags"]
            )

        return f"""
<div class="cover page-break-after">
  <div class="cover-brand">NotaBene</div>
  <h1 class="cover-title">{_escape(data["title"])}</h1>
  <div class="cover-meta">
    {"<div><strong>Project:</strong> " + _escape(data["project_name"]) + "</div>" if data["project_name"] else ""}
    {"<div><strong>Type:</strong> " + _escape(data["type"]) + "</div>" if data["type"] else ""}
    {"<div><strong>Status:</strong> " + _escape(data["status"]) + "</div>" if data["status"] else ""}
    {"<div><strong>Protocol:</strong> " + _escape(data["linked_protocol_name"]) + "</div>" if data["linked_protocol_name"] else ""}
    {"<div><strong>Created:</strong> " + created + "</div>" if created else ""}
    <div><strong>Export date:</strong> {export_date}</div>
  </div>
  {"<div class='cover-goal'><strong>Objective:</strong> " + _escape(data["goal"]) + "</div>" if data["goal"] else ""}
  {"<div class='cover-goal'><strong>Read-out:</strong> " + _escape(data["readout"]) + "</div>" if data["readout"] else ""}
  {"<div class='cover-goal'><strong>Description:</strong> " + _escape(data["description"]) + "</div>" if data["description"] else ""}
  {"<div class='cover-tags'>" + tags_html + "</div>" if tags_html else ""}
</div>
"""

    def _html_toc(self, data: dict, options: ExportOptions) -> str:
        items = []
        if options.include_protocol:
            items.append("Protocol")
        if options.include_results:
            items.append("Results")
        if options.include_figures:
            items.append("Figures")
        if options.include_reagents:
            items.append("Reagents & Antibodies")
        if options.include_animals:
            items.append("Animals Used")
        if options.include_notes:
            items.append("Complementary Notes")
        if options.include_history:
            items.append("Change History")
        if options.include_comments:
            items.append("Team Comments")

        li = "\n".join(f"<li>{_escape(i)}</li>" for i in items)
        return f"""
<div class="section page-break-after">
  <h2>Table of Contents</h2>
  <ol class="toc-list">{li}</ol>
</div>
"""

    def _html_section(self, title: str, content: str) -> str:
        return f"""
<div class="section page-break-before">
  <h2>{_escape(title)}</h2>
  {content}
</div>
"""

    def _html_protocol(self, data: dict) -> str:
        if data["steps"]:
            rows = ""
            for s in data["steps"]:
                check = "✓" if s["completed"] else "○"
                by = f" <span class='step-by'>({_escape(s['completed_by_name'])})</span>" if s.get("completed_by_name") else ""
                rows += f"<tr><td class='step-num'>{s['step_order']}</td><td class='step-check'>{check}{by}</td><td>{_escape(s['description'])}</td></tr>"
            return f"<table class='protocol-table'><thead><tr><th>#</th><th>Done</th><th>Step</th></tr></thead><tbody>{rows}</tbody></table>"
        elif data["protocol_text"]:
            return f"<div class='protocol-text'><pre>{_escape(data['protocol_text'])}</pre></div>"
        return "<p><em>No protocol defined.</em></p>"

    def _html_notes_list(self, notes: list[dict]) -> str:
        items = ""
        NOTE_TYPE_LABELS = {
            "resultat": "Result",
            "observation": "Observation",
            "incident": "Incident",
            "ecart": "Deviation",
            "essai_rate": "Failed attempt",
        }
        for n in notes:
            label = NOTE_TYPE_LABELS.get(n["note_type"], n["note_type"])
            date = ""
            if n.get("created_at"):
                try:
                    date = n["created_at"].strftime("%Y-%m-%d %H:%M")
                except Exception:
                    date = str(n["created_at"])[:16]
            items += f"""
<div class='note-item'>
  <div class='note-header'>
    <span class='note-type-badge'>{_escape(label)}</span>
    <span class='note-meta'>{_escape(n.get("author_name", ""))} — {date}</span>
  </div>
  <div class='note-text'>{_escape(n["text"])}</div>
</div>"""
        return items

    async def _html_figures(self, figures: list[dict], options: ExportOptions) -> str:
        """Build figures HTML, downloading images as data URLs."""
        html = ""
        fig_num = 0

        for fig in figures:
            # Only include figures selected for export (if field is present)
            if "selected_for_export" in fig and not fig["selected_for_export"]:
                continue
            fig_num += 1
            layout = fig.get("layout", "single")
            title = fig.get("title", "")
            legend = fig.get("legend", "")
            interpretation = fig.get("interpretation", "")
            images = fig.get("images", [])

            # Fetch images as data URLs
            img_tags = []
            for img in images[:4]:
                url = img.get("url", "")
                sublabel = img.get("sublabel", "")
                caption = img.get("caption", "")
                data_url = await self._fetch_as_data_url(url) if url else ""
                if data_url:
                    sublabel_html = f"<div class='fig-img-sublabel'>{_escape(sublabel)}</div>" if sublabel else ""
                    caption_html = f"<div class='fig-img-caption'><em>{_escape(caption)}</em></div>" if caption else ""
                    img_tags.append(
                        f"<div class='fig-img-wrap'>"
                        f"{sublabel_html}"
                        f"<img src='{data_url}' class='fig-img' />"
                        f"{caption_html}"
                        f"</div>"
                    )
                else:
                    img_tags.append(f"<div class='fig-img-wrap fig-img-missing'><p>Image not available</p></div>")

            grid_class = {
                "single": "fig-grid-1",
                "side-by-side": "fig-grid-2",
                "triple": "fig-grid-3",
                "grid-2x2": "fig-grid-4",
            }.get(layout, "fig-grid-1")

            imgs_html = "\n".join(img_tags)
            legend_html = f"<p class='fig-legend'><strong>Figure {fig_num}.</strong> {_escape(legend)}</p>" if legend else ""
            interp_html = f"<div class='fig-interp'>{_escape(interpretation)}</div>" if interpretation else ""
            title_html = f"<p class='fig-title-inner'><strong>{_escape(title)}</strong></p>" if title else ""

            html += f"""
<div class='figure-block'>
  {title_html}
  <div class='fig-grid {grid_class}'>{imgs_html}</div>
  {legend_html}
  {interp_html}
</div>
"""
        if not html:
            return "<p><em>No figures selected for export.</em></p>"
        return html

    def _html_reagents_table(self, products: list[dict]) -> str:
        rows = ""
        for p in products:
            rows += f"""<tr>
<td>{_escape(p.get('name', ''))}</td>
<td>{_escape(p.get('reference', ''))}</td>
<td>{_escape(p.get('lot', ''))}</td>
<td>{_escape(p.get('supplier', ''))}</td>
<td>{_escape(str(p.get('qty', '')))} {_escape(p.get('unit', ''))}</td>
<td>{_escape(p.get('dilution', ''))}</td>
<td>{_escape(p.get('conditions', ''))}</td>
<td>{_escape(p.get('date_expiry', '') or '')}</td>
</tr>"""
        return f"""
<h3>Reagents</h3>
<table class='data-table'>
<thead><tr>
<th>Name</th><th>Reference</th><th>Lot</th><th>Supplier</th>
<th>Qty</th><th>Dilution</th><th>Conditions</th><th>Expiry</th>
</tr></thead>
<tbody>{rows}</tbody>
</table>"""

    def _html_antibodies_table(self, antibodies: list[dict]) -> str:
        rows = ""
        for ab in antibodies:
            rows += f"""<tr>
<td>{_escape(ab.get('type', ''))}</td>
<td>{_escape(ab.get('name', ''))}</td>
<td>{_escape(ab.get('supplier', ''))}</td>
<td>{_escape(ab.get('species', ''))}</td>
<td>{_escape(ab.get('dilution', ''))}</td>
<td>{_escape(ab.get('channel', ''))}</td>
<td>{_escape(ab.get('conditions', ''))}</td>
</tr>"""
        return f"""
<table class='data-table'>
<thead><tr>
<th>Type</th><th>Name</th><th>Supplier</th>
<th>Species</th><th>Dilution</th><th>Channel</th><th>Conditions</th>
</tr></thead>
<tbody>{rows}</tbody>
</table>"""

    def _html_animals_table(self, animals: list[dict]) -> str:
        rows = ""
        for a in animals:
            rows += f"""<tr>
<td>{_escape(a.get('animal_id', '') or '')}</td>
<td>{_escape(a.get('sex', '') or '')}</td>
<td>{_escape(a.get('genotype', '') or '')}</td>
<td>{_escape(a.get('colony', '') or '')}</td>
<td>{_escape(a.get('cage', '') or '')}</td>
<td>{_escape(a.get('role', ''))}</td>
<td>{_escape(a.get('use_date', ''))}</td>
<td>{_escape(a.get('note', ''))}</td>
</tr>"""
        return f"""
<table class='data-table'>
<thead><tr>
<th>ID</th><th>Sex</th><th>Genotype</th>
<th>Colony</th><th>Cage</th><th>Role</th><th>Date</th><th>Note</th>
</tr></thead>
<tbody>{rows}</tbody>
</table>"""

    def _html_history(self, history: list[dict]) -> str:
        rows = ""
        for h in reversed(history):
            rows += f"""<tr>
<td>{_escape(h.get('date', '')[:10] if h.get('date') else '')}</td>
<td>{_escape(h.get('author', ''))}</td>
<td>{_escape(h.get('event', ''))}</td>
</tr>"""
        return f"""
<table class='data-table'>
<thead><tr><th>Date</th><th>Author</th><th>Event</th></tr></thead>
<tbody>{rows}</tbody>
</table>"""

    def _html_comments(self, comments: list[dict]) -> str:
        html = ""
        for c in comments:
            date = c.get("time", "")[:16] if c.get("time") else ""
            html += f"""
<div class='comment-item'>
  <div class='comment-header'><strong>{_escape(c.get('author', ''))}</strong> — {date}</div>
  <div class='comment-text'>{_escape(c.get('text', ''))}</div>
</div>"""
        return html

    # ── CSS for PDF ───────────────────────────────────────────────────────────

    def _pdf_css(self) -> str:
        return """
@page {
  size: A4;
  margin: 2.2cm 2cm 2.5cm 2cm;
  @bottom-center {
    content: "Page " counter(page) " / " counter(pages);
    font-size: 9pt;
    color: #888;
    font-family: Arial, sans-serif;
  }
}

* { box-sizing: border-box; }

body {
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 10.5pt;
  line-height: 1.6;
  color: #1a1a1a;
  background: #fff;
}

h1, h2, h3, h4 {
  font-family: Arial, Helvetica, sans-serif;
  color: #1a1a1a;
  margin-top: 0;
}

h2 {
  font-size: 14pt;
  border-bottom: 2px solid #1a1a1a;
  padding-bottom: 4px;
  margin-bottom: 14px;
}

h3 { font-size: 11pt; margin-bottom: 8px; }

/* Page break utilities */
.page-break-before { page-break-before: always; }
.page-break-after  { page-break-after: always; }

/* Cover page */
.cover {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 40px 0;
  min-height: 240px;
}
.cover-brand {
  font-family: Arial, sans-serif;
  font-size: 22pt;
  font-weight: 900;
  letter-spacing: 2px;
  color: #003366;
  margin-bottom: 24px;
}
.cover-title {
  font-size: 20pt;
  font-weight: 700;
  color: #1a1a1a;
  margin-bottom: 20px;
  line-height: 1.3;
}
.cover-meta {
  font-size: 10pt;
  line-height: 2;
  color: #444;
}
.cover-goal {
  margin-top: 16px;
  font-size: 10pt;
  color: #333;
  text-align: left;
  max-width: 480px;
}
.cover-tags { margin-top: 14px; }
.tag {
  display: inline-block;
  background: #e8f4f8;
  border: 1px solid #aac;
  border-radius: 3px;
  padding: 2px 8px;
  font-size: 9pt;
  margin: 2px;
  font-family: Arial, sans-serif;
  color: #336;
}

/* Section */
.section { margin-bottom: 20px; }

/* TOC */
.toc-list { font-family: Arial, sans-serif; font-size: 11pt; line-height: 2; }

/* Protocol */
.protocol-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 10pt;
}
.protocol-table th, .protocol-table td {
  border: 1px solid #ccc;
  padding: 5px 8px;
  vertical-align: top;
}
.protocol-table th { background: #f0f0f0; font-family: Arial, sans-serif; font-size: 9pt; }
.step-num { width: 30px; text-align: center; }
.step-check { width: 60px; color: #2e7d32; font-weight: bold; }
.step-by { font-size: 8pt; color: #666; font-weight: normal; }
.protocol-text pre { font-family: Georgia, serif; white-space: pre-wrap; }

/* Notes */
.note-item {
  border-left: 3px solid #003366;
  padding: 8px 12px;
  margin-bottom: 12px;
  background: #f9f9f9;
}
.note-header {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 5px;
}
.note-type-badge {
  font-family: Arial, sans-serif;
  font-size: 8pt;
  font-weight: 700;
  background: #003366;
  color: #fff;
  padding: 1px 6px;
  border-radius: 3px;
  text-transform: uppercase;
}
.note-meta { font-size: 8pt; color: #666; font-family: Arial, sans-serif; }
.note-text { font-size: 10pt; }

/* Figures */
.figure-block {
  margin-bottom: 24px;
  page-break-inside: avoid;
}
.fig-title-inner { font-size: 11pt; margin-bottom: 6px; }
.fig-grid {
  display: grid;
  gap: 6px;
  margin-bottom: 8px;
}
.fig-grid-1 { grid-template-columns: 1fr; }
.fig-grid-2 { grid-template-columns: 1fr 1fr; }
.fig-grid-3 { grid-template-columns: 1fr 1fr 1fr; }
.fig-grid-4 { grid-template-columns: 1fr 1fr; }

.fig-img-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
}
.fig-img-sublabel {
  font-family: Arial, sans-serif;
  font-size: 9pt;
  font-weight: 700;
  color: #003366;
  align-self: flex-start;
}
.fig-img {
  width: 100%;
  max-height: 220px;
  object-fit: contain;
  border: 1px solid #e0e0e0;
}
.fig-img-caption { font-size: 8.5pt; color: #555; font-style: italic; }
.fig-img-missing {
  border: 1px dashed #ccc;
  padding: 20px;
  text-align: center;
  color: #aaa;
  font-size: 9pt;
}
.fig-legend {
  font-size: 9.5pt;
  color: #333;
  font-style: italic;
}
.fig-interp {
  font-size: 10pt;
  color: #444;
  margin-top: 6px;
  border-left: 2px solid #ccc;
  padding-left: 10px;
}

/* Data tables */
.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 9pt;
  margin-bottom: 12px;
}
.data-table th, .data-table td {
  border: 1px solid #ccc;
  padding: 4px 7px;
  vertical-align: top;
}
.data-table th {
  background: #f0f0f0;
  font-family: Arial, sans-serif;
  font-weight: 700;
}

/* History */
/* Comments */
.comment-item {
  border-bottom: 1px solid #eee;
  padding: 8px 0;
}
.comment-header {
  font-family: Arial, sans-serif;
  font-size: 9pt;
  color: #666;
  margin-bottom: 4px;
}
.comment-text { font-size: 10pt; }
"""

    # ── Word document ─────────────────────────────────────────────────────────

    async def _build_docx(self, data: dict, options: ExportOptions) -> bytes:
        from docx import Document  # type: ignore
        from docx.shared import Pt, Inches, RGBColor  # type: ignore
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore

        doc = Document()

        # Set up default styles
        style = doc.styles["Normal"]
        style.font.name = "Georgia"
        style.font.size = Pt(11)

        # ── Cover ────────────────────────────────────────────────────────────
        if options.include_general:
            p = doc.add_paragraph()
            run = p.add_run("NotaBene")
            run.bold = True
            run.font.size = Pt(24)
            run.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

            h = doc.add_heading(data["title"], level=1)
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER

            for key, label in [
                ("project_name", "Project"),
                ("type", "Type"),
                ("status", "Status"),
                ("linked_protocol_name", "Protocol"),
            ]:
                val = data.get(key, "")
                if val:
                    p2 = doc.add_paragraph()
                    p2.add_run(f"{label}: ").bold = True
                    p2.add_run(val)

            export_date = data["export_date"].strftime("%Y-%m-%d")
            p3 = doc.add_paragraph()
            p3.add_run("Export date: ").bold = True
            p3.add_run(export_date)

            if data.get("goal"):
                p4 = doc.add_paragraph()
                p4.add_run("Objective: ").bold = True
                p4.add_run(data["goal"])
            if data.get("readout"):
                p5 = doc.add_paragraph()
                p5.add_run("Read-out: ").bold = True
                p5.add_run(data["readout"])
            if data.get("tags"):
                p6 = doc.add_paragraph()
                p6.add_run("Tags: ").bold = True
                p6.add_run(", ".join(data["tags"]))

            doc.add_page_break()

        # ── Protocol ─────────────────────────────────────────────────────────
        if options.include_protocol and (data["steps"] or data["protocol_text"]):
            doc.add_heading("Protocol", level=2)
            if data["steps"]:
                table = doc.add_table(rows=1, cols=3)
                table.style = "Table Grid"
                hdr = table.rows[0].cells
                hdr[0].text = "#"
                hdr[1].text = "Done"
                hdr[2].text = "Step"
                for hcell in hdr:
                    for run in hcell.paragraphs[0].runs:
                        run.bold = True
                for s in data["steps"]:
                    row = table.add_row().cells
                    row[0].text = str(s["step_order"])
                    row[1].text = "✓" if s["completed"] else "○"
                    row[2].text = s["description"]
            elif data["protocol_text"]:
                doc.add_paragraph(data["protocol_text"])
            doc.add_page_break()

        # ── Results ───────────────────────────────────────────────────────────
        if options.include_results:
            result_notes = [n for n in data["notes"] if n["note_type"] == "resultat"]
            if result_notes:
                doc.add_heading("Results", level=2)
                self._docx_notes(doc, result_notes)
                doc.add_page_break()

        # ── Figures ───────────────────────────────────────────────────────────
        if options.include_figures and data["figures"]:
            doc.add_heading("Figures", level=2)
            fig_num = 0
            for fig in data["figures"]:
                if "selected_for_export" in fig and not fig["selected_for_export"]:
                    continue
                fig_num += 1
                title = fig.get("title", "")
                legend = fig.get("legend", "")
                interpretation = fig.get("interpretation", "")
                images = fig.get("images", [])
                layout = fig.get("layout", "single")

                if title:
                    doc.add_heading(title, level=3)

                # Images (inline, side by side via table)
                slot_count = min(len(images), {
                    "single": 1, "side-by-side": 2, "triple": 3, "grid-2x2": 4
                }.get(layout, 1))

                if images:
                    cols = min(slot_count, 2) if layout != "triple" else 3
                    tbl = doc.add_table(rows=1, cols=cols)
                    tbl.style = "Table Grid"
                    cells = tbl.rows[0].cells
                    for ci, img_data in enumerate(images[:slot_count]):
                        if ci >= cols:
                            break
                        url = img_data.get("url", "")
                        sublabel = img_data.get("sublabel", "")
                        caption = img_data.get("caption", "")
                        img_bytes = await self._fetch_bytes(url) if url else b""
                        if img_bytes:
                            p = cells[ci].paragraphs[0]
                            if sublabel:
                                run = p.add_run(f"{sublabel}  ")
                                run.bold = True
                            run = p.add_run()
                            buf = io.BytesIO(img_bytes)
                            try:
                                run.add_picture(buf, width=Inches(2.8 / cols))
                            except Exception:
                                p.add_run("[Image]")
                            if caption:
                                p2 = cells[ci].add_paragraph()
                                run2 = p2.add_run(caption)
                                run2.italic = True
                        else:
                            cells[ci].paragraphs[0].add_run("[Image unavailable]")

                # Handle grid-2x2 second row
                if layout == "grid-2x2" and len(images) > 2:
                    tbl2 = doc.add_table(rows=1, cols=2)
                    tbl2.style = "Table Grid"
                    cells2 = tbl2.rows[0].cells
                    for ci, img_data in enumerate(images[2:4]):
                        url = img_data.get("url", "")
                        sublabel = img_data.get("sublabel", "")
                        caption = img_data.get("caption", "")
                        img_bytes = await self._fetch_bytes(url) if url else b""
                        if img_bytes:
                            p = cells2[ci].paragraphs[0]
                            if sublabel:
                                run = p.add_run(f"{sublabel}  ")
                                run.bold = True
                            run = p.add_run()
                            buf = io.BytesIO(img_bytes)
                            try:
                                run.add_picture(buf, width=Inches(1.4))
                            except Exception:
                                p.add_run("[Image]")
                            if caption:
                                p2 = cells2[ci].add_paragraph()
                                p2.add_run(caption).italic = True
                        else:
                            cells2[ci].paragraphs[0].add_run("[Image unavailable]")

                if legend:
                    p_leg = doc.add_paragraph()
                    p_leg.add_run(f"Figure {fig_num}. ").bold = True
                    p_leg.add_run(legend).italic = True
                    try:
                        p_leg.style = doc.styles["Caption"]
                    except Exception:
                        pass
                if interpretation:
                    p_int = doc.add_paragraph(interpretation)
                    p_int.style = doc.styles["Normal"]

                doc.add_paragraph()  # spacer

            doc.add_page_break()

        # ── Reagents ─────────────────────────────────────────────────────────
        if options.include_reagents:
            has_content = data["products_used"] or data["antibodies"]
            if has_content:
                doc.add_heading("Reagents & Antibodies", level=2)
                if data["products_used"]:
                    doc.add_heading("Reagents", level=3)
                    headers = ["Name", "Reference", "Lot", "Supplier", "Qty", "Dilution", "Conditions", "Expiry"]
                    self._docx_table(
                        doc, headers,
                        [[
                            p.get("name", ""), p.get("reference", ""), p.get("lot", ""),
                            p.get("supplier", ""), f"{p.get('qty', '')} {p.get('unit', '')}".strip(),
                            p.get("dilution", ""), p.get("conditions", ""),
                            p.get("date_expiry", "") or "",
                        ] for p in data["products_used"]]
                    )
                if data["antibodies"]:
                    doc.add_heading("Antibodies", level=3)
                    headers = ["Type", "Name", "Supplier", "Species", "Dilution", "Channel", "Conditions"]
                    self._docx_table(
                        doc, headers,
                        [[
                            ab.get("type", ""), ab.get("name", ""), ab.get("supplier", ""),
                            ab.get("species", ""), ab.get("dilution", ""),
                            ab.get("channel", ""), ab.get("conditions", ""),
                        ] for ab in data["antibodies"]]
                    )
                doc.add_page_break()

        # ── Animals ───────────────────────────────────────────────────────────
        if options.include_animals and data["animals_used"]:
            doc.add_heading("Animals Used", level=2)
            headers = ["ID", "Sex", "Genotype", "Colony", "Cage", "Role", "Date", "Note"]
            self._docx_table(
                doc, headers,
                [[
                    a.get("animal_id", "") or "", a.get("sex", "") or "",
                    a.get("genotype", "") or "", a.get("colony", "") or "",
                    a.get("cage", "") or "", a.get("role", ""),
                    a.get("use_date", ""), a.get("note", ""),
                ] for a in data["animals_used"]]
            )
            doc.add_page_break()

        # ── Complementary notes ───────────────────────────────────────────────
        if options.include_notes:
            other_notes = [n for n in data["notes"] if n["note_type"] != "resultat"]
            if other_notes:
                doc.add_heading("Complementary Notes", level=2)
                self._docx_notes(doc, other_notes)
                doc.add_page_break()

        # ── History ───────────────────────────────────────────────────────────
        if options.include_history and data["history"]:
            doc.add_heading("Change History", level=2)
            headers = ["Date", "Author", "Event"]
            self._docx_table(
                doc, headers,
                [[
                    h.get("date", "")[:10],
                    h.get("author", ""),
                    h.get("event", ""),
                ] for h in reversed(data["history"])]
            )
            doc.add_page_break()

        # ── Comments ──────────────────────────────────────────────────────────
        if options.include_comments and data["comments"]:
            doc.add_heading("Team Comments", level=2)
            for c in data["comments"]:
                date = c.get("time", "")[:16] if c.get("time") else ""
                p = doc.add_paragraph()
                p.add_run(f"{c.get('author', '')} — {date}: ").bold = True
                p.add_run(c.get("text", ""))

        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        return buf.read()

    # ── DOCX helpers ─────────────────────────────────────────────────────────

    def _docx_table(self, doc: Any, headers: list[str], rows: list[list[str]]) -> None:
        from docx.shared import Pt  # type: ignore
        table = doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        hdr_cells = table.rows[0].cells
        for i, h in enumerate(headers):
            hdr_cells[i].text = h
            for run in hdr_cells[i].paragraphs[0].runs:
                run.bold = True
        for row_data in rows:
            row_cells = table.add_row().cells
            for i, val in enumerate(row_data):
                row_cells[i].text = str(val) if val is not None else ""

    def _docx_notes(self, doc: Any, notes: list[dict]) -> None:
        from docx.shared import Pt  # type: ignore
        NOTE_LABELS = {
            "resultat": "Result",
            "observation": "Observation",
            "incident": "Incident",
            "ecart": "Deviation",
            "essai_rate": "Failed attempt",
        }
        for n in notes:
            label = NOTE_LABELS.get(n["note_type"], n["note_type"])
            date = ""
            if n.get("created_at"):
                try:
                    date = n["created_at"].strftime("%Y-%m-%d")
                except Exception:
                    date = str(n["created_at"])[:10]
            p = doc.add_paragraph()
            p.add_run(f"[{label}] ").bold = True
            p.add_run(f"{n.get('author_name', '')} — {date}: ").italic = True
            p.add_run(n.get("text", ""))

    # ── Image helpers ─────────────────────────────────────────────────────────

    async def _fetch_as_data_url(self, url: str) -> str:
        """Download image URL and return as base64 data URL."""
        if not url or not url.startswith("http"):
            return ""
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    content_type = resp.headers.get("content-type", "image/jpeg").split(";")[0]
                    b64 = base64.b64encode(resp.content).decode()
                    return f"data:{content_type};base64,{b64}"
        except Exception:
            pass
        return ""

    async def _fetch_bytes(self, url: str) -> bytes:
        """Download image URL and return raw bytes."""
        if not url or not url.startswith("http"):
            return b""
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    return resp.content
        except Exception:
            pass
        return b""

    # ── Filename helpers ──────────────────────────────────────────────────────

    def _filename(self, title: str, ext: str) -> str:
        clean = re.sub(r'[/\\:*?"<>|]', "", title)
        clean = re.sub(r"\s+", "_", clean.strip())
        clean = clean[:60] if len(clean) > 60 else clean
        date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        return f"NotaBene_{clean}_{date_str}.{ext}"


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _escape(text: str) -> str:
    """HTML-escape a string."""
    if not text:
        return ""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#x27;")
    )
