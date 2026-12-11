"""
NotaBene — Export Service (OLA 2)
==================================
Generates PDF (weasyprint) and Word (python-docx) scientific reports.
"""
from __future__ import annotations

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


# ─── Export options ──────────────────────────────────────────────────────────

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

    async def generate_pdf(self, exp_id: uuid.UUID, team_id: uuid.UUID, options: ExportOptions) -> tuple[bytes, str]:
        try:
            from weasyprint import HTML, CSS  # type: ignore
        except ImportError as exc:
            raise RuntimeError("weasyprint is not installed.") from exc

        data = await self._collect(exp_id, team_id, options)
        html_str = await self._render_html(data, options)
        pdf_bytes = HTML(string=html_str).write_pdf(stylesheets=[CSS(string=self._pdf_css())])
        return pdf_bytes, self._filename(data["title"], "pdf")

    async def generate_word(self, exp_id: uuid.UUID, team_id: uuid.UUID, options: ExportOptions) -> tuple[bytes, str]:
        try:
            from docx import Document  # type: ignore
        except ImportError as exc:
            raise RuntimeError("python-docx is not installed.") from exc

        data = await self._collect(exp_id, team_id, options)
        buf = await self._build_docx(data, options)
        return buf, self._filename(data["title"], "docx")

    # ── Data collection ───────────────────────────────────────────────────────

    async def _collect(self, exp_id: uuid.UUID, team_id: uuid.UUID, options: ExportOptions) -> dict:
        repo = ExperimentRepository(self.db)
        exp = await repo.get_full(exp_id)
        if exp is None or exp.team_id != team_id:
            raise ValueError("Experiment not found or access denied.")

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

        for s in sorted(exp.steps or [], key=lambda x: x.step_order):
            data["steps"].append({
                "step_order": s.step_order,
                "description": s.description,
                "completed": s.completed,
                "completed_by_name": s.completed_by_name or "",
            })

        for n in sorted(exp.notes or [], key=lambda x: x.created_at):
            data["notes"].append({
                "text": n.text,
                "note_type": n.note_type,
                "author_name": n.author_name,
                "created_at": n.created_at,
            })

        if self.minio:
            for fig in data["figures"]:
                for img in fig.get("images", []):
                    mk = img.get("minio_key", "")
                    if mk and not img.get("url"):
                        try:
                            # WeasyPrint runs inside the backend container → internal URL
                            img["url"] = await self.minio.get_internal_url(mk)
                        except Exception:
                            pass
        return data

    # ── HTML / PDF ────────────────────────────────────────────────────────────

    async def _render_html(self, data: dict, options: ExportOptions) -> str:
        parts: list[str] = ['<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>']
        parts.append(self._html_cover(data))

        sec = [0]  # mutable counter

        def next_sec(title: str) -> str:
            sec[0] += 1
            return self._html_section(sec[0], title)

        if options.include_toc:
            parts.append(self._html_toc(data, options))

        if options.include_protocol and (data["steps"] or data["protocol_text"]):
            parts.append(next_sec("Protocolo"))
            parts.append(self._html_protocol(data))
            parts.append("</div>")

        if options.include_results:
            result_notes = [n for n in data["notes"] if n["note_type"] == "resultat"]
            if result_notes:
                parts.append(next_sec("Resultados"))
                parts.append(self._html_notes_list(result_notes))
                parts.append("</div>")

        if options.include_figures and data["figures"]:
            figs_html = await self._html_figures(data["figures"], options)
            parts.append(next_sec("Figuras"))
            parts.append(figs_html)
            parts.append("</div>")

        if options.include_reagents:
            content = ""
            if data["products_used"]:
                content += self._html_reagents_table(data["products_used"])
            if data["antibodies"]:
                content += "<h3 class='sub-heading'>Anticuerpos</h3>" + self._html_antibodies_table(data["antibodies"])
            if content:
                parts.append(next_sec("Reactivos y Anticuerpos"))
                parts.append(content)
                parts.append("</div>")

        if options.include_animals and data["animals_used"]:
            parts.append(next_sec("Animales Utilizados"))
            parts.append(self._html_animals_table(data["animals_used"]))
            parts.append("</div>")

        if options.include_notes:
            other_notes = [n for n in data["notes"] if n["note_type"] != "resultat"]
            if other_notes:
                parts.append(next_sec("Notas Complementarias"))
                parts.append(self._html_notes_list(other_notes))
                parts.append("</div>")

        if options.include_history and data["history"]:
            parts.append(next_sec("Historial de Cambios"))
            parts.append(self._html_history(data["history"]))
            parts.append("</div>")

        if options.include_comments and data["comments"]:
            parts.append(next_sec("Comentarios del Equipo"))
            parts.append(self._html_comments(data["comments"]))
            parts.append("</div>")

        parts.append("</body></html>")
        return "\n".join(parts)

    # ── Cover ──────────────────────────────────────────────────────────────────

    def _html_cover(self, data: dict) -> str:
        export_date = data["export_date"].strftime("%d/%m/%Y")
        created = ""
        if data.get("created_at"):
            try:
                created = data["created_at"].strftime("%d/%m/%Y")
            except Exception:
                created = str(data["created_at"])[:10]

        meta_rows = ""
        for label, value in [
            ("Estado", data.get("status", "")),
            ("Proyecto", data.get("project_name", "")),
            ("Tipo", data.get("type", "")),
            ("Protocolo", data.get("linked_protocol_name", "")),
            ("Creado", created),
            ("Exportado", export_date),
        ]:
            if value:
                meta_rows += f"<tr><td class='meta-key'>{_e(label)}</td><td class='meta-val'>{_e(value)}</td></tr>"

        goal_blocks = ""
        for label, value in [
            ("Objetivo", data.get("goal", "")),
            ("Read-out", data.get("readout", "")),
            ("Descripcion", data.get("description", "")),
        ]:
            if value:
                goal_blocks += (
                    f'<div class="cover-goal-block">'
                    f'<div class="cover-goal-label">{_e(label)}</div>'
                    f'<div class="cover-goal-text">{_e(value)}</div>'
                    f'</div>'
                )

        tags_html = ""
        if data.get("tags"):
            tags_html = '<div class="cover-tags">' + "".join(
                f'<span class="tag">{_e(t)}</span>' for t in data["tags"]
            ) + "</div>"

        return (
            '<div class="cover">'
            '<div class="cover-header">'
            f'<div class="cover-brand">NotaBene</div>'
            f'<div class="cover-doc-type">Informe Experimental de Laboratorio</div>'
            '</div>'
            '<div class="cover-accent-line"></div>'
            '<div class="cover-body">'
            '<div class="cover-eyebrow">EXPERIMENTO</div>'
            f'<h1 class="cover-title">{_e(data["title"])}</h1>'
            '<div class="cover-rule"></div>'
            + (f'<table class="cover-meta">{meta_rows}</table>' if meta_rows else '')
            + goal_blocks
            + tags_html
            + '</div>'
            '<div class="cover-footer">'
            f'<div class="cf-left">NotaBene &middot; Informe Experimental</div>'
            f'<div class="cf-right">{_e(export_date)}</div>'
            '<div class="cf-clear"></div>'
            '</div>'
            '</div>'
            '<div class="page-break"></div>'
        )

    # ── Section wrapper ────────────────────────────────────────────────────────

    def _html_section(self, num: int, title: str) -> str:
        return f"""
<div class="section page-break-before">
  <div class="section-header">
    <span class="section-num">{num:02d}</span>
    <span class="section-title">{_e(title)}</span>
  </div>
"""

    def _html_toc(self, data: dict, options: ExportOptions) -> str:
        entries = []
        if options.include_protocol and (data["steps"] or data["protocol_text"]):
            entries.append("Protocolo")
        if options.include_results:
            entries.append("Resultados")
        if options.include_figures and data["figures"]:
            entries.append("Figuras")
        if options.include_reagents and (data["products_used"] or data["antibodies"]):
            entries.append("Reactivos y Anticuerpos")
        if options.include_animals and data["animals_used"]:
            entries.append("Animales Utilizados")
        if options.include_notes:
            entries.append("Notas Complementarias")
        if options.include_history and data["history"]:
            entries.append("Historial de Cambios")
        if options.include_comments and data["comments"]:
            entries.append("Comentarios del Equipo")

        rows = "\n".join(
            f'<div class="toc-row"><span class="toc-num">{i+1:02d}</span><span class="toc-label">{_e(e)}</span></div>'
            for i, e in enumerate(entries)
        )
        return f"""
<div class="section page-break-before">
  <div class="section-header">
    <span class="section-num">—</span>
    <span class="section-title">Índice</span>
  </div>
  <div class="toc-list">{rows}</div>
</div>"""

    # ── Protocol ──────────────────────────────────────────────────────────────

    def _html_protocol(self, data: dict) -> str:
        if data["steps"]:
            items = ""
            for s in data["steps"]:
                done_cls = " done" if s["completed"] else ""
                check = '<span class="step-check-icon">✓</span>' if s["completed"] else ""
                by = f'<span class="step-by">— {_e(s["completed_by_name"])}</span>' if s.get("completed_by_name") else ""
                items += f"""
<div class="step-item{done_cls}">
  <div class="step-num-badge">{s["step_order"]}</div>
  <div class="step-content">
    <span class="step-text">{_e(s["description"])}</span>
    {by}
  </div>
  {check}
</div>"""
            return f'<div class="steps-list">{items}</div>'
        elif data["protocol_text"]:
            return f'<div class="protocol-text">{_e(data["protocol_text"])}</div>'
        return '<p class="empty-msg">Sin protocolo definido.</p>'

    # ── Notes ─────────────────────────────────────────────────────────────────

    def _html_notes_list(self, notes: list[dict]) -> str:
        TYPE_LABELS = {
            "resultat": "Resultado",
            "observation": "Observación",
            "incident": "Incidente",
            "ecart": "Desviación",
            "essai_rate": "Intento fallido",
        }
        items = ""
        for n in notes:
            nt = n["note_type"]
            label = TYPE_LABELS.get(nt, nt)
            date_str = ""
            if n.get("created_at"):
                try:
                    date_str = n["created_at"].strftime("%d %b %Y, %H:%M")
                except Exception:
                    date_str = str(n["created_at"])[:16]
            author = _e(n.get("author_name", ""))
            sep = " · " if author and date_str else ""
            items += f"""
<div class="note-card {nt}">
  <div class="note-head">
    <span class="note-pill">{_e(label)}</span>
    <span class="note-meta">{author}{sep}{date_str}</span>
  </div>
  <div class="note-body">{_e(n["text"])}</div>
</div>"""
        return f'<div class="notes-list">{items}</div>'

    # ── Figures ───────────────────────────────────────────────────────────────

    async def _html_figures(self, figures: list[dict], options: ExportOptions) -> str:
        html = ""
        fig_num = 0
        for fig in figures:
            if "selected_for_export" in fig and not fig["selected_for_export"]:
                continue
            fig_num += 1
            layout = fig.get("layout", "single")
            title = fig.get("title", "")
            legend = fig.get("legend", "")
            interpretation = fig.get("interpretation", "")
            images = fig.get("images", [])

            cols = {"single": 1, "side-by-side": 2, "triple": 3, "grid-2x2": 2}.get(layout, 1)

            img_tags = []
            for img in images[:4]:
                url = img.get("url", "")
                sublabel = img.get("sublabel", "")
                caption = img.get("caption", "")
                data_url = await self._fetch_as_data_url(url) if url else ""
                sub_html = f'<div class="fig-sublabel">{_e(sublabel)}</div>' if sublabel else ""
                cap_html = f'<div class="fig-caption">{_e(caption)}</div>' if caption else ""
                if data_url:
                    img_tags.append(f'<div class="fig-cell">{sub_html}<img src="{data_url}" class="fig-img"/>{cap_html}</div>')
                else:
                    img_tags.append(f'<div class="fig-cell fig-missing"><span>Imagen no disponible</span></div>')

            # Split into rows for grid-2x2
            rows_html = ""
            if layout == "grid-2x2":
                rows_html = f'<div class="fig-row fig-cols-2">{"".join(img_tags[:2])}</div>'
                if len(img_tags) > 2:
                    rows_html += f'<div class="fig-row fig-cols-2">{"".join(img_tags[2:4])}</div>'
            else:
                rows_html = f'<div class="fig-row fig-cols-{cols}">{"".join(img_tags)}</div>'

            title_bar = f'<div class="fig-title-bar"><span class="fig-num">Fig. {fig_num}</span>{_e(title)}</div>' if title else f'<div class="fig-title-bar"><span class="fig-num">Figura {fig_num}</span></div>'
            legend_html = f'<div class="fig-legend"><strong>Figura {fig_num}.</strong> {_e(legend)}</div>' if legend else ""
            interp_html = f'<div class="fig-interp">{_e(interpretation)}</div>' if interpretation else ""

            html += f"""
<div class="figure-block no-break">
  {title_bar}
  <div class="fig-body">
    {rows_html}
    {legend_html}
    {interp_html}
  </div>
</div>"""

        return html or '<p class="empty-msg">Sin figuras seleccionadas para exportar.</p>'

    # ── Tables ────────────────────────────────────────────────────────────────

    def _html_reagents_table(self, products: list[dict]) -> str:
        rows = "".join(f"""<tr>
<td>{_e(p.get("name",""))}</td><td>{_e(p.get("reference",""))}</td>
<td>{_e(p.get("lot",""))}</td><td>{_e(p.get("supplier",""))}</td>
<td>{_e(str(p.get("qty","")))} {_e(p.get("unit",""))}</td>
<td>{_e(p.get("dilution",""))}</td><td>{_e(p.get("conditions",""))}</td>
<td>{_e(p.get("date_expiry","") or "")}</td>
</tr>""" for p in products)
        return f"""<h3 class="sub-heading">Reactivos</h3>
<table class="data-table">
<thead><tr><th>Nombre</th><th>Referencia</th><th>Lote</th><th>Proveedor</th><th>Cantidad</th><th>Dilución</th><th>Condiciones</th><th>Caducidad</th></tr></thead>
<tbody>{rows}</tbody></table>"""

    def _html_antibodies_table(self, antibodies: list[dict]) -> str:
        rows = "".join(f"""<tr>
<td>{_e(ab.get("type",""))}</td><td>{_e(ab.get("name",""))}</td>
<td>{_e(ab.get("supplier",""))}</td><td>{_e(ab.get("species",""))}</td>
<td>{_e(ab.get("dilution",""))}</td><td>{_e(ab.get("channel",""))}</td>
<td>{_e(ab.get("conditions",""))}</td>
</tr>""" for ab in antibodies)
        return f"""<table class="data-table">
<thead><tr><th>Tipo</th><th>Nombre</th><th>Proveedor</th><th>Especie</th><th>Dilución</th><th>Canal</th><th>Condiciones</th></tr></thead>
<tbody>{rows}</tbody></table>"""

    def _html_animals_table(self, animals: list[dict]) -> str:
        rows = "".join(f"""<tr>
<td>{_e(a.get("animal_id","") or "")}</td><td>{_e(a.get("sex","") or "")}</td>
<td>{_e(a.get("genotype","") or "")}</td><td>{_e(a.get("colony","") or "")}</td>
<td>{_e(a.get("cage","") or "")}</td><td>{_e(a.get("role",""))}</td>
<td>{_e(a.get("use_date",""))}</td><td>{_e(a.get("note",""))}</td>
</tr>""" for a in animals)
        return f"""<table class="data-table">
<thead><tr><th>ID</th><th>Sexo</th><th>Genotipo</th><th>Colonia</th><th>Jaula</th><th>Rol</th><th>Fecha</th><th>Nota</th></tr></thead>
<tbody>{rows}</tbody></table>"""

    def _html_history(self, history: list[dict]) -> str:
        items = ""
        for h in reversed(history):
            date = (h.get("date", "") or "")[:10]
            items += f"""
<div class="history-item">
  <div class="history-date">{_e(date)}</div>
  <div class="history-dot"><div class="history-dot-inner"></div></div>
  <div class="history-right">
    <div class="history-event">{_e(h.get("event",""))}</div>
    <div class="history-author">{_e(h.get("author",""))}</div>
  </div>
</div>"""
        return f'<div class="history-list">{items}</div>'

    def _html_comments(self, comments: list[dict]) -> str:
        html = ""
        for c in comments:
            date = (c.get("time", "") or "")[:16]
            html += f"""
<div class="comment-card">
  <div class="comment-head">
    <span class="comment-author">{_e(c.get("author",""))}</span>
    <span class="comment-date">{date}</span>
  </div>
  <div class="comment-text">{_e(c.get("text",""))}</div>
</div>"""
        return f'<div class="comment-thread">{html}</div>'

    # ── PDF CSS ───────────────────────────────────────────────────────────────

    def _pdf_css(self) -> str:
        return """
/* ═══ PAGE SETUP ══════════════════════════════════════════════════════════ */

/* Named page for cover — full bleed, no running headers */
@page cover-page {
  size: A4;
  margin: 0;
}

/* All content pages */
@page {
  size: A4;
  margin: 2.6cm 2cm 2.4cm 2cm;
  @top-left {
    content: "NotaBene";
    font-family: Arial, Helvetica, sans-serif;
    font-size: 7.5pt;
    font-weight: 900;
    color: #003366;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    border-bottom: 1.5px solid #003366;
    padding-bottom: 5pt;
    margin-bottom: 6pt;
  }
  @top-right {
    content: string(exp-title);
    font-family: Arial, Helvetica, sans-serif;
    font-size: 7.5pt;
    color: #666;
    border-bottom: 1px solid #ccd6e8;
    padding-bottom: 5pt;
    margin-bottom: 6pt;
  }
  @bottom-left {
    content: "Informe Experimental · NotaBene";
    font-family: Arial, sans-serif;
    font-size: 7pt;
    color: #aaa;
    border-top: 1px solid #dde4f0;
    padding-top: 4pt;
  }
  @bottom-right {
    content: "Pág. " counter(page) " / " counter(pages);
    font-family: Arial, Helvetica, sans-serif;
    font-size: 7.5pt;
    color: #666;
    border-top: 1px solid #dde4f0;
    padding-top: 4pt;
  }
}

/* ═══ RESET ════════════════════════════════════════════════════════════════ */
* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: "DejaVu Serif", Georgia, "Times New Roman", serif;
  font-size: 10.5pt;
  line-height: 1.65;
  color: #1a1a1a;
  background: #fff;
}

.page-break { page-break-after: always; }
.page-break-before { page-break-before: always; }
.no-break { page-break-inside: avoid; }
.empty-msg { color: #999; font-style: italic; font-size: 10pt; padding: 10pt 0; }

/* ═══ COVER — uses named page with margin:0 ════════════════════════════════ */
.cover {
  page: cover-page;
  width: 210mm;
}

/* Header band — block element, naturally 100% of parent (210mm) */
.cover-header {
  background: #002855;
  padding: 34pt 40pt 28pt;
  width: 100%;
}

.cover-brand {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 28pt;
  font-weight: 900;
  color: #ffffff;
  letter-spacing: 3px;
  text-transform: uppercase;
  margin-bottom: 7pt;
}

.cover-doc-type {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 9pt;
  color: #8aabcc;
  letter-spacing: 2.5px;
  text-transform: uppercase;
}

/* Accent line below header */
.cover-accent-line {
  height: 5pt;
  background: #0066cc;
  width: 100%;
}

/* Body section */
.cover-body {
  padding: 44pt 40pt 36pt;
  width: 100%;
}

.cover-eyebrow {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 7.5pt;
  font-weight: 700;
  color: #0066cc;
  letter-spacing: 2.5px;
  text-transform: uppercase;
  margin-bottom: 10pt;
}

.cover-title {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 26pt;
  font-weight: 700;
  color: #002855;
  line-height: 1.2;
  margin-bottom: 14pt;
  string-set: exp-title content();
}

.cover-rule {
  width: 48pt;
  height: 3.5pt;
  background: #0066cc;
  margin-bottom: 28pt;
}

/* Metadata table */
.cover-meta {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 24pt;
  font-family: Arial, Helvetica, sans-serif;
}

.cover-meta .meta-key {
  font-size: 8pt;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: #888;
  padding: 6pt 16pt 6pt 0;
  border-bottom: 1px solid #eef2f8;
  width: 65pt;
  vertical-align: top;
  white-space: nowrap;
}

.cover-meta .meta-val {
  font-size: 10pt;
  color: #1a1a1a;
  padding: 6pt 0;
  border-bottom: 1px solid #eef2f8;
}

/* Goal blocks */
.cover-goal-block {
  background: #f4f7fb;
  border-left: 4pt solid #0066cc;
  padding: 12pt 16pt;
  margin-bottom: 12pt;
  width: 100%;
}

.cover-goal-label {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 7.5pt;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.8px;
  color: #0066cc;
  margin-bottom: 5pt;
}

.cover-goal-text {
  font-size: 10.5pt;
  color: #333;
  line-height: 1.6;
}

/* Tags — inline-block works fine in WeasyPrint */
.cover-tags { margin-top: 8pt; }

.tag {
  display: inline-block;
  background: #e8eef8;
  border: 1px solid #c0cce0;
  border-radius: 3pt;
  padding: 2.5pt 8pt;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 8pt;
  color: #003366;
  margin-right: 4pt;
  margin-bottom: 4pt;
}

/* Cover footer — float layout instead of flex */
.cover-footer {
  padding: 12pt 40pt;
  background: #f4f7fb;
  border-top: 1px solid #d0dae8;
  width: 100%;
}

.cf-left {
  float: left;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 8pt;
  color: #888;
}

.cf-right {
  float: right;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 8pt;
  color: #888;
}

.cf-clear { clear: both; }

/* ═══ SECTIONS ════════════════════════════════════════════════════════════ */
.section { margin-bottom: 20pt; }

/* Section header — use inline-block for num+title (no flex) */
.section-header {
  background: #f0f5fb;
  border-left: 5pt solid #002855;
  padding: 9pt 16pt;
  margin-bottom: 18pt;
  width: 100%;
}

.section-num {
  display: inline-block;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 9pt;
  font-weight: 900;
  color: #0066cc;
  width: 24pt;
  vertical-align: middle;
}

.section-title {
  display: inline-block;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 13pt;
  font-weight: 700;
  color: #002855;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  vertical-align: middle;
}

.sub-heading {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 10.5pt;
  font-weight: 700;
  color: #003366;
  margin: 14pt 0 8pt;
  padding-bottom: 4pt;
  border-bottom: 1px solid #d0dae8;
}

/* ═══ TOC ═════════════════════════════════════════════════════════════════ */
.toc-row {
  padding: 7pt 10pt;
  border-bottom: 1px solid #eef2f8;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 10.5pt;
}

.toc-num {
  display: inline-block;
  font-weight: 800;
  color: #0066cc;
  width: 24pt;
  font-size: 9pt;
  vertical-align: middle;
}

.toc-label {
  display: inline-block;
  color: #1a1a1a;
  vertical-align: middle;
}

/* ═══ PROTOCOL STEPS — table layout ══════════════════════════════════════ */
.steps-list { width: 100%; }

.step-item {
  display: table;
  width: 100%;
  border: 1px solid #e0e8f0;
  border-radius: 5pt;
  background: #fff;
  margin-bottom: 7pt;
  page-break-inside: avoid;
}

.step-item.done {
  background: #f5fbf5;
  border-color: #b8ddb8;
}

.step-item > * { display: table-cell; vertical-align: middle; }

.step-num-badge {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 8pt;
  font-weight: 800;
  color: #fff;
  background: #002855;
  border-radius: 50%;
  width: 20pt;
  height: 20pt;
  text-align: center;
  line-height: 20pt;
  padding: 0 6pt 0 10pt;
}

.step-item.done .step-num-badge { background: #2e7d32; }

.step-content {
  padding: 9pt 8pt;
  width: 100%;
}

.step-text { font-size: 10pt; }

.step-by {
  display: block;
  font-family: Arial, sans-serif;
  font-size: 8pt;
  color: #888;
  margin-top: 3pt;
}

.step-check-icon {
  font-size: 12pt;
  color: #2e7d32;
  font-weight: 700;
  text-align: right;
  padding-right: 12pt;
  white-space: nowrap;
}

.protocol-text {
  background: #f8f8f9;
  border: 1px solid #dde0e8;
  border-radius: 4pt;
  padding: 14pt;
  font-size: 9.5pt;
  white-space: pre-wrap;
  line-height: 1.7;
}

/* ═══ NOTE CARDS ══════════════════════════════════════════════════════════ */
.notes-list { width: 100%; }

.note-card {
  border-radius: 4pt;
  border-left: 5pt solid #003366;
  background: #f8fafc;
  margin-bottom: 10pt;
  page-break-inside: avoid;
}

.note-card.resultat    { border-left-color: #1b5e20; background: #f3fbf3; }
.note-card.observation { border-left-color: #0d47a1; background: #f3f6ff; }
.note-card.incident    { border-left-color: #b71c1c; background: #fff4f4; }
.note-card.ecart       { border-left-color: #bf360c; background: #fff8f4; }
.note-card.essai_rate  { border-left-color: #4a148c; background: #fdf5ff; }

/* Note head — inline-block pill + meta, no flex */
.note-head {
  padding: 7pt 12pt;
  border-bottom: 1px solid rgba(0,0,0,0.07);
}

.note-pill {
  display: inline-block;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 7pt;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding: 2.5pt 8pt;
  border-radius: 20pt;
  color: #fff;
  background: #003366;
  vertical-align: middle;
  margin-right: 8pt;
}

.note-card.resultat    .note-pill { background: #1b5e20; }
.note-card.observation .note-pill { background: #0d47a1; }
.note-card.incident    .note-pill { background: #b71c1c; }
.note-card.ecart       .note-pill { background: #bf360c; }
.note-card.essai_rate  .note-pill { background: #4a148c; }

.note-meta {
  display: inline-block;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 8pt;
  color: #777;
  vertical-align: middle;
}

.note-body {
  padding: 10pt 14pt;
  font-size: 10pt;
  line-height: 1.65;
  white-space: pre-wrap;
}

/* ═══ FIGURES ════════════════════════════════════════════════════════════ */
.figure-block {
  margin-bottom: 18pt;
  border: 1px solid #d0dae8;
  border-radius: 5pt;
  overflow: hidden;
}

/* Figure title bar — inline-block fig-num + text, no flex */
.fig-title-bar {
  background: #002855;
  color: #fff;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 9pt;
  font-weight: 700;
  padding: 7pt 14pt;
}

.fig-num {
  display: inline-block;
  background: rgba(255,255,255,0.18);
  border-radius: 3pt;
  padding: 1pt 7pt;
  font-size: 7.5pt;
  font-weight: 800;
  margin-right: 8pt;
  vertical-align: middle;
}

.fig-body { padding: 14pt; }

/* Figure rows — inline-block cells with percentage widths */
.fig-row { width: 100%; font-size: 0; margin-bottom: 8pt; }

.fig-cell {
  display: inline-block;
  vertical-align: top;
  font-size: 10pt;
  text-align: center;
}

.fig-cols-1 .fig-cell { width: 100%; }
.fig-cols-2 .fig-cell { width: 49%; margin-right: 1%; }
.fig-cols-3 .fig-cell { width: 32%; margin-right: 1%; }

.fig-sublabel {
  display: block;
  font-family: Arial, sans-serif;
  font-size: 8pt;
  font-weight: 700;
  color: #003366;
  text-align: left;
  margin-bottom: 3pt;
}

.fig-img {
  width: 100%;
  max-height: 200pt;
  border: 1px solid #dde4f0;
  border-radius: 3pt;
}

.fig-missing {
  display: block;
  width: 100%;
  height: 70pt;
  border: 1px dashed #ccc;
  color: #bbb;
  font-family: Arial, sans-serif;
  font-size: 9pt;
  text-align: center;
  padding-top: 28pt;
  border-radius: 3pt;
}

.fig-caption {
  display: block;
  font-size: 8.5pt;
  color: #666;
  font-style: italic;
  text-align: center;
  margin-top: 3pt;
}

.fig-legend {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 9pt;
  color: #444;
  font-style: italic;
  border-top: 1px solid #e8eef6;
  padding-top: 8pt;
  margin-top: 4pt;
}

.fig-interp {
  font-size: 9.5pt;
  color: #444;
  margin-top: 8pt;
  padding: 9pt 11pt;
  background: #f8fafc;
  border-radius: 3pt;
  border-left: 3pt solid #0066cc;
}

/* ═══ DATA TABLES ════════════════════════════════════════════════════════ */
.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 9pt;
  margin-bottom: 14pt;
  font-family: Arial, Helvetica, sans-serif;
}

.data-table thead tr { background: #002855; }

.data-table th {
  padding: 7.5pt 10pt;
  text-align: left;
  font-size: 7.5pt;
  font-weight: 700;
  color: #fff;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}

.data-table td {
  padding: 6.5pt 10pt;
  border-bottom: 1px solid #e0e8f0;
  vertical-align: top;
  color: #222;
}

.data-table tbody tr:nth-child(even) td { background: #f4f7fc; }
.data-table tbody tr:last-child td { border-bottom: 2px solid #002855; }

/* ═══ HISTORY TIMELINE — table layout ══════════════════════════════════ */
.history-list { width: 100%; }

.history-item {
  display: table;
  width: 100%;
  padding: 8pt 0;
  border-bottom: 1px solid #eef2f8;
}

.history-item > * { display: table-cell; vertical-align: top; padding: 0 8pt 0 0; }

.history-date {
  font-family: Arial, Helvetica, sans-serif;
  font-size: 8.5pt;
  color: #666;
  width: 70pt;
  white-space: nowrap;
}

.history-dot {
  width: 10pt;
  padding-top: 3pt;
}

.history-dot-inner {
  display: inline-block;
  width: 8pt;
  height: 8pt;
  border-radius: 50%;
  background: #0066cc;
}

.history-right { width: 100%; }
.history-event { font-size: 10pt; }
.history-author {
  font-family: Arial, sans-serif;
  font-size: 8pt;
  color: #888;
  margin-top: 2pt;
}

/* ═══ COMMENTS ══════════════════════════════════════════════════════════ */
.comment-thread { width: 100%; }

.comment-card {
  border-left: 4pt solid #0066cc;
  padding: 9pt 14pt;
  background: #f4f7fc;
  border-radius: 0 5pt 5pt 0;
  margin-bottom: 9pt;
  page-break-inside: avoid;
}

.comment-head { margin-bottom: 5pt; }

.comment-author {
  display: inline-block;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 9pt;
  font-weight: 700;
  color: #002855;
  margin-right: 8pt;
  vertical-align: middle;
}

.comment-date {
  display: inline-block;
  font-family: Arial, sans-serif;
  font-size: 8pt;
  color: #888;
  vertical-align: middle;
}

.comment-text { font-size: 10pt; line-height: 1.6; }
"""

    # ── Word document ─────────────────────────────────────────────────────────

    async def _build_docx(self, data: dict, options: ExportOptions) -> bytes:
        from docx import Document  # type: ignore
        from docx.shared import Pt, Inches, RGBColor, Cm  # type: ignore
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore
        from docx.oxml.ns import qn  # type: ignore
        from docx.oxml import OxmlElement  # type: ignore

        doc = Document()

        # Page margins
        for section in doc.sections:
            section.top_margin = Cm(2.5)
            section.bottom_margin = Cm(2.5)
            section.left_margin = Cm(2.5)
            section.right_margin = Cm(2.2)

        # Default style
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(11)

        # ── COVER ─────────────────────────────────────────────────────────────
        if options.include_general:
            p = doc.add_paragraph()
            run = p.add_run("NotaBene")
            run.bold = True
            run.font.size = Pt(28)
            run.font.color.rgb = RGBColor(0x00, 0x28, 0x55)
            run.font.name = "Calibri"
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT

            p2 = doc.add_paragraph()
            run2 = p2.add_run("INFORME EXPERIMENTAL DE LABORATORIO")
            run2.font.size = Pt(9)
            run2.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
            run2.font.name = "Calibri"
            p2.alignment = WD_ALIGN_PARAGRAPH.LEFT

            doc.add_paragraph()

            h = doc.add_heading(data["title"], level=1)
            h.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x00, 0x28, 0x55)
                run.font.name = "Calibri"

            doc.add_paragraph()

            # Metadata table
            meta_pairs = [(k, v) for k, v in [
                ("Estado", data.get("status", "")),
                ("Proyecto", data.get("project_name", "")),
                ("Tipo", data.get("type", "")),
                ("Protocolo", data.get("linked_protocol_name", "")),
                ("Fecha de creación", data["created_at"].strftime("%d %B %Y") if data.get("created_at") else ""),
                ("Fecha de exportación", data["export_date"].strftime("%d %B %Y")),
            ] if v]

            if meta_pairs:
                tbl = doc.add_table(rows=len(meta_pairs), cols=2)
                tbl.style = "Table Grid"
                for i, (k, v) in enumerate(meta_pairs):
                    tbl.rows[i].cells[0].text = k
                    tbl.rows[i].cells[1].text = v
                    for run in tbl.rows[i].cells[0].paragraphs[0].runs:
                        run.bold = True
                        run.font.size = Pt(9)
                        run.font.name = "Calibri"
                    for run in tbl.rows[i].cells[1].paragraphs[0].runs:
                        run.font.size = Pt(10)
                        run.font.name = "Calibri"
                    # Style header cell
                    tc = tbl.rows[i].cells[0]._tc
                    tcPr = tc.get_or_add_tcPr()
                    shd = OxmlElement("w:shd")
                    shd.set(qn("w:fill"), "F0F5FB")
                    shd.set(qn("w:color"), "auto")
                    shd.set(qn("w:val"), "clear")
                    tcPr.append(shd)

            for label, value in [
                ("Objetivo", data.get("goal", "")),
                ("Read-out", data.get("readout", "")),
                ("Descripción", data.get("description", "")),
            ]:
                if value:
                    doc.add_paragraph()
                    p_lbl = doc.add_paragraph()
                    r = p_lbl.add_run(label.upper())
                    r.bold = True
                    r.font.size = Pt(8)
                    r.font.color.rgb = RGBColor(0x00, 0x66, 0xCC)
                    r.font.name = "Calibri"
                    p_val = doc.add_paragraph(value)
                    p_val.runs[0].font.size = Pt(10.5)

            if data.get("tags"):
                doc.add_paragraph()
                p_tags = doc.add_paragraph()
                p_tags.add_run("Etiquetas: ").bold = True
                p_tags.add_run(", ".join(data["tags"]))

            doc.add_page_break()

        sec_num = [0]

        def add_section(title: str):
            sec_num[0] += 1
            h2 = doc.add_heading(f"{sec_num[0]:02d}. {title.upper()}", level=2)
            for run in h2.runs:
                run.font.color.rgb = RGBColor(0x00, 0x28, 0x55)
                run.font.name = "Calibri"

        # ── PROTOCOL ──────────────────────────────────────────────────────────
        if options.include_protocol and (data["steps"] or data["protocol_text"]):
            add_section("Protocolo")
            if data["steps"]:
                tbl = doc.add_table(rows=1, cols=4)
                tbl.style = "Table Grid"
                hdr = tbl.rows[0].cells
                for i, h in enumerate(["#", "Completado", "Paso", "Realizado por"]):
                    hdr[i].text = h
                    for run in hdr[i].paragraphs[0].runs:
                        run.bold = True
                        run.font.size = Pt(9)
                        run.font.name = "Calibri"
                    tc = hdr[i]._tc
                    tcPr = tc.get_or_add_tcPr()
                    shd = OxmlElement("w:shd")
                    shd.set(qn("w:fill"), "002855")
                    shd.set(qn("w:color"), "auto")
                    shd.set(qn("w:val"), "clear")
                    tcPr.append(shd)
                    for run in hdr[i].paragraphs[0].runs:
                        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                for s in data["steps"]:
                    row = tbl.add_row().cells
                    row[0].text = str(s["step_order"])
                    row[1].text = "✓" if s["completed"] else "○"
                    row[2].text = s["description"]
                    row[3].text = s.get("completed_by_name", "")
                    for cell in row:
                        for run in cell.paragraphs[0].runs:
                            run.font.size = Pt(10)
                            run.font.name = "Calibri"
            elif data["protocol_text"]:
                doc.add_paragraph(data["protocol_text"])
            doc.add_paragraph()

        # ── RESULTS ───────────────────────────────────────────────────────────
        if options.include_results:
            result_notes = [n for n in data["notes"] if n["note_type"] == "resultat"]
            if result_notes:
                add_section("Resultados")
                self._docx_notes(doc, result_notes)

        # ── FIGURES ───────────────────────────────────────────────────────────
        if options.include_figures and data["figures"]:
            add_section("Figuras")
            fig_num = 0
            for fig in data["figures"]:
                if "selected_for_export" in fig and not fig["selected_for_export"]:
                    continue
                fig_num += 1
                title = fig.get("title", "")
                legend = fig.get("legend", "")
                layout = fig.get("layout", "single")
                images = fig.get("images", [])
                slot_count = {"single": 1, "side-by-side": 2, "triple": 3, "grid-2x2": 4}.get(layout, 1)
                cols = min(slot_count, 2) if layout != "triple" else 3

                if title:
                    doc.add_heading(f"Figura {fig_num}: {title}", level=3)
                else:
                    doc.add_heading(f"Figura {fig_num}", level=3)

                if images:
                    tbl = doc.add_table(rows=1, cols=cols)
                    tbl.style = "Table Grid"
                    cells = tbl.rows[0].cells
                    for ci, img_data in enumerate(images[:min(cols, slot_count)]):
                        url = img_data.get("url", "")
                        img_bytes = await self._fetch_bytes(url) if url else b""
                        if img_bytes:
                            p = cells[ci].paragraphs[0]
                            run = p.add_run()
                            try:
                                run.add_picture(io.BytesIO(img_bytes), width=Inches(2.8 / cols))
                            except Exception:
                                p.add_run("[Imagen]")
                        else:
                            cells[ci].paragraphs[0].add_run("[Imagen no disponible]")

                if legend:
                    p_leg = doc.add_paragraph()
                    p_leg.add_run(f"Figura {fig_num}. ").bold = True
                    p_leg.add_run(legend).italic = True
                doc.add_paragraph()

        # ── REAGENTS ──────────────────────────────────────────────────────────
        if options.include_reagents and (data["products_used"] or data["antibodies"]):
            add_section("Reactivos y Anticuerpos")
            if data["products_used"]:
                doc.add_heading("Reactivos", level=3)
                self._docx_table(doc, ["Nombre", "Referencia", "Lote", "Proveedor", "Cantidad", "Dilución", "Condiciones", "Caducidad"], [
                    [p.get("name",""), p.get("reference",""), p.get("lot",""), p.get("supplier",""),
                     f"{p.get('qty','')} {p.get('unit','')}".strip(), p.get("dilution",""), p.get("conditions",""), p.get("date_expiry","") or ""]
                    for p in data["products_used"]])
            if data["antibodies"]:
                doc.add_heading("Anticuerpos", level=3)
                self._docx_table(doc, ["Tipo", "Nombre", "Proveedor", "Especie", "Dilución", "Canal", "Condiciones"], [
                    [ab.get("type",""), ab.get("name",""), ab.get("supplier",""),
                     ab.get("species",""), ab.get("dilution",""), ab.get("channel",""), ab.get("conditions","")]
                    for ab in data["antibodies"]])

        # ── ANIMALS ───────────────────────────────────────────────────────────
        if options.include_animals and data["animals_used"]:
            add_section("Animales Utilizados")
            self._docx_table(doc, ["ID", "Sexo", "Genotipo", "Colonia", "Jaula", "Rol", "Fecha", "Nota"], [
                [a.get("animal_id","") or "", a.get("sex","") or "", a.get("genotype","") or "",
                 a.get("colony","") or "", a.get("cage","") or "", a.get("role",""), a.get("use_date",""), a.get("note","")]
                for a in data["animals_used"]])

        # ── COMPLEMENTARY NOTES ───────────────────────────────────────────────
        if options.include_notes:
            other_notes = [n for n in data["notes"] if n["note_type"] != "resultat"]
            if other_notes:
                add_section("Notas Complementarias")
                self._docx_notes(doc, other_notes)

        # ── HISTORY ───────────────────────────────────────────────────────────
        if options.include_history and data["history"]:
            add_section("Historial de Cambios")
            self._docx_table(doc, ["Fecha", "Autor", "Evento"], [
                [(h.get("date","") or "")[:10], h.get("author",""), h.get("event","")]
                for h in reversed(data["history"])])

        # ── COMMENTS ─────────────────────────────────────────────────────────
        if options.include_comments and data["comments"]:
            add_section("Comentarios del Equipo")
            for c in data["comments"]:
                date = (c.get("time","") or "")[:16]
                p = doc.add_paragraph()
                p.add_run(f"{c.get('author','')}").bold = True
                p.add_run(f"  ·  {date}  —  ")
                p.add_run(c.get("text",""))
                doc.add_paragraph()

        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        return buf.read()

    # ── DOCX helpers ─────────────────────────────────────────────────────────

    def _docx_table(self, doc: Any, headers: list[str], rows: list[list[str]]) -> None:
        from docx.shared import Pt, RGBColor  # type: ignore
        from docx.oxml.ns import qn  # type: ignore
        from docx.oxml import OxmlElement  # type: ignore

        table = doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        hdr_cells = table.rows[0].cells
        for i, h in enumerate(headers):
            hdr_cells[i].text = h
            for run in hdr_cells[i].paragraphs[0].runs:
                run.bold = True
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                run.font.name = "Calibri"
            tc = hdr_cells[i]._tc
            tcPr = tc.get_or_add_tcPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:fill"), "002855")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:val"), "clear")
            tcPr.append(shd)
        for ri, row_data in enumerate(rows):
            row_cells = table.add_row().cells
            for i, val in enumerate(row_data):
                row_cells[i].text = str(val) if val is not None else ""
                for run in row_cells[i].paragraphs[0].runs:
                    run.font.size = Pt(9.5)
                    run.font.name = "Calibri"
                if ri % 2 == 1:
                    tc = row_cells[i]._tc
                    tcPr = tc.get_or_add_tcPr()
                    shd = OxmlElement("w:shd")
                    shd.set(qn("w:fill"), "F4F7FC")
                    shd.set(qn("w:color"), "auto")
                    shd.set(qn("w:val"), "clear")
                    tcPr.append(shd)
        doc.add_paragraph()

    def _docx_notes(self, doc: Any, notes: list[dict]) -> None:
        from docx.shared import Pt, RGBColor  # type: ignore
        TYPE_LABELS = {
            "resultat": "RESULTADO", "observation": "OBSERVACIÓN",
            "incident": "INCIDENTE", "ecart": "DESVIACIÓN", "essai_rate": "INTENTO FALLIDO",
        }
        for n in notes:
            label = TYPE_LABELS.get(n["note_type"], n["note_type"].upper())
            date_str = ""
            if n.get("created_at"):
                try:
                    date_str = n["created_at"].strftime("%d %b %Y")
                except Exception:
                    date_str = str(n["created_at"])[:10]
            p = doc.add_paragraph()
            r_label = p.add_run(f"[{label}]  ")
            r_label.bold = True
            r_label.font.size = Pt(9)
            r_label.font.name = "Calibri"
            r_meta = p.add_run(f"{n.get('author_name','')}  ·  {date_str}")
            r_meta.italic = True
            r_meta.font.size = Pt(8.5)
            r_meta.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            r_meta.font.name = "Calibri"
            p_text = doc.add_paragraph(n.get("text", ""))
            p_text.runs[0].font.size = Pt(10.5)
            doc.add_paragraph()

    # ── Image helpers ─────────────────────────────────────────────────────────

    async def _fetch_as_data_url(self, url: str) -> str:
        if not url or not url.startswith("http"):
            return ""
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    ct = resp.headers.get("content-type", "image/jpeg").split(";")[0]
                    return f"data:{ct};base64,{base64.b64encode(resp.content).decode()}"
        except Exception:
            pass
        return ""

    async def _fetch_bytes(self, url: str) -> bytes:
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

    def _filename(self, title: str, ext: str) -> str:
        clean = re.sub(r'[/\\:*?"<>|]', "", title)
        clean = re.sub(r"\s+", "_", clean.strip())[:60]
        date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        return f"NotaBene_{clean}_{date_str}.{ext}"


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _e(text: str) -> str:
    if not text:
        return ""
    return (str(text).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#x27;"))
