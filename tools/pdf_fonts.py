"""Shared Lucida Console registration for FPDF-based reports."""

import os


def setup_pdf_mono_font(pdf):
    """
    Register Lucida Console for ``pdf.font_mono`` (tables / numbers).
    Uses the project-standard snippet first, then ``tools/lucon.ttf`` and Windows font dir.
    """
    pdf.font_mono = "helvetica"
    if os.path.exists("lucon.ttf"):
        try:
            pdf.add_font("lucida", "", "lucon.ttf", uni=True)
            pdf.font_mono = "lucida"
        except Exception:
            pass
    if getattr(pdf, "font_mono", "helvetica") == "helvetica":
        _here = os.path.dirname(os.path.abspath(__file__))
        for _p in (os.path.join(_here, "lucon.ttf"), r"C:\Windows\Fonts\lucon.ttf"):
            if not _p or not os.path.exists(_p):
                continue
            try:
                pdf.add_font("lucida", "", _p, uni=True)
                pdf.font_mono = "lucida"
                break
            except Exception:
                try:
                    pdf.add_font("lucida", "", _p)
                    pdf.font_mono = "lucida"
                    break
                except Exception:
                    pass
