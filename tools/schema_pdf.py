"""Standalone « Schéma du réseau » PDF (A4) with optional white-margin trim for raster uploads."""

import logging
import os
import tempfile

from fpdf import FPDF
from PIL import Image, ImageChops

from .utils import safe_txt


def convert_pdf_to_temp_image(pdf_path, output_img_path):
    """
    Rasterize the first page of ``pdf_path`` to a PNG at 300 DPI (PyMuPDF).
    Returns ``output_img_path`` on success, else ``None``.
    """
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(pdf_path)
        try:
            page = doc.load_page(0)
            try:
                pix = page.get_pixmap(dpi=300, alpha=False)
            except TypeError:
                zoom = 300 / 72.0
                pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            pix.save(output_img_path)
        finally:
            doc.close()
        if os.path.isfile(output_img_path) and os.path.getsize(output_img_path) > 0:
            return output_img_path
    except Exception as e:
        logging.error("convert_pdf_to_temp_image: %s", e, exc_info=True)
    return None


def trim_white_margins(img_path, output_temp_path):
    """
    Crop to the tightest bounding box of non-white pixels (TBC exports, CAD screenshots).

    Uses ``ImageChops.difference`` against a pure white background so light gray
    anti-aliasing still differs from white and the crop is more aggressive than
    ``getbbox`` on an inverted image alone.
    """
    try:
        image = Image.open(img_path).convert("RGB")
        bg = Image.new("RGB", image.size, (255, 255, 255))
        diff = ImageChops.difference(image, bg)
        bbox = diff.getbbox()
        if bbox:
            cropped = image.crop(bbox)
            ext = os.path.splitext(output_temp_path)[1].lower()
            if ext in (".jpg", ".jpeg"):
                cropped.save(output_temp_path, quality=100, optimize=True)
            else:
                cropped.save(output_temp_path, format="PNG", compress_level=1)
            return output_temp_path
    except Exception as e:
        logging.error("trim_white_margins: %s", e, exc_info=True)
    return img_path


class SCHEMA_PDF(FPDF):
    """
    Standalone schema PDF: one thin outer CAD frame and a true minimalist cartouche
    (white field, hairline rules, classic type). With ``show_property_header``, titles
    sit left and the SD value appears in a thin red circle on the right; otherwise a
    single centered title and TBC line span the cartouche band.
    """

    CARTOUCHE_TOP_MM = 265.0

    def __init__(
        self,
        sd_val="",
        propriete="",
        nature="",
        requisition="",
        titre="",
        show_property_header=True,
    ):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.sd_val = safe_txt(str(sd_val).strip())
        self.propriete = safe_txt(str(propriete).strip())
        self.nature = safe_txt(str(nature).strip())
        self.requisition = safe_txt(str(requisition).strip())
        self.titre = safe_txt(str(titre).strip())
        self.show_property_header = bool(show_property_header)

        self.set_margins(10, 10, 10)
        self.set_auto_page_break(False)
        self.add_page()

        # ==========================================
        # 2. TRUE MINIMALIST CAD CARTOUCHE (incl. outer frame)
        # ==========================================
        cartouche_y = self.CARTOUCHE_TOP_MM

        self.set_line_width(0.3)
        self.set_draw_color(0, 0, 0)
        self.rect(10, 10, 190, 277)

        self.set_line_width(0.2)
        self.line(10, cartouche_y, 200, cartouche_y)

        if self.show_property_header:
            self.set_text_color(0, 0, 0)
            self.set_xy(15, cartouche_y + 6)
            self.set_font("helvetica", "B", 16)
            self.cell(140, 6, safe_txt("SCHÉMA DU RÉSEAU"), align="L")

            self.set_text_color(80, 80, 80)
            self.set_xy(15, cartouche_y + 13)
            self.set_font("helvetica", "I", 10)
            self.cell(
                140,
                5,
                safe_txt(
                    "Dossier de Densification GNSS - Immatriculation Foncière"
                ),
                align="L",
            )

            center_x = 175.0
            circle_y = cartouche_y + 11
            circle_r = 7.5
            self.set_draw_color(200, 20, 20)
            self.set_line_width(0.4)
            self.ellipse(center_x - circle_r, circle_y - circle_r, circle_r * 2, circle_r * 2)

            self.set_xy(155, circle_y - 3.5)
            self.set_font("helvetica", "B", 12)
            self.set_text_color(200, 20, 20)
            sd_text = safe_txt(f"SD {self.sd_val}") if self.sd_val else "SD"
            self.cell(40, 7, sd_text, align="C")

        else:
            self.set_text_color(0, 0, 0)
            self.set_xy(10, cartouche_y + 6)
            self.set_font("helvetica", "B", 18)
            self.cell(190, 6, safe_txt("SCHÉMA DU RÉSEAU"), align="C")

            self.set_text_color(80, 80, 80)
            self.set_xy(10, cartouche_y + 14)
            self.set_font("helvetica", "I", 11)
            self.cell(190, 5, safe_txt("Généré depuis Trimble Business Center"), align="C")

        self.set_text_color(0, 0, 0)
        self.set_draw_color(0, 0, 0)
        self.set_fill_color(255, 255, 255)
        self.set_line_width(0.15)

    def header(self):
        pass

    def footer(self):
        pass

    def embed_schema_image(self, img_path):
        """Drawing area inside the frame (12–198 mm x), strictly above the cartouche band."""
        avail_w = 186.0
        start_x = 12.0
        start_y = 12.0
        gap_above_cartouche = 3.0
        avail_h = self.CARTOUCHE_TOP_MM - start_y - gap_above_cartouche

        try:
            with Image.open(img_path) as img:
                w_px, h_px = img.size
            if w_px <= 0 or h_px <= 0:
                raise ValueError("Dimensions image invalides")
            ratio = w_px / float(h_px)

            if (avail_w / ratio) <= avail_h:
                final_w = avail_w
                final_h = avail_w / ratio
            else:
                final_h = avail_h
                final_w = avail_h * ratio

            x_pos = start_x + (avail_w - final_w) / 2.0
            y_pos = start_y + (avail_h - final_h) / 2.0

            self.image(img_path, x=x_pos, y=y_pos, w=final_w, h=final_h)
        except Exception as e:
            logging.error("embed_schema_image: %s", e, exc_info=True)
            self.set_font("helvetica", "I", 12)
            self.set_xy(10, 100)
            self.cell(190, 10, safe_txt(f"(Erreur de rendu du schéma : {e})"), align="C")


def build_standalone_schema_pdf(
    source_path,
    output_path,
    sd_val="",
    propriete="",
    nature="",
    requisition="",
    titre="",
    show_property_header=True,
):
    """
    Write ``Schéma_du_réseau.pdf`` to ``output_path``.

    Raster inputs (png/jpg/jpeg) and PDF schemas share the same pipeline: optional
    white-margin trim, then :class:`SCHEMA_PDF` layout (thin CAD frame, minimalist
    cartouche, centered drawing). PDFs are rasterized first (first page, 300 DPI) via PyMuPDF.

    The cartouche optionally shows the SD stamp when ``show_property_header`` is True;
    dossier string arguments are accepted for API compatibility.
    """
    if not source_path or not os.path.isfile(source_path):
        return False

    low = source_path.lower()
    tmp_pdf_raster = None
    raster_source = source_path

    if low.endswith(".pdf"):
        fd, tmp_pdf_raster = tempfile.mkstemp(suffix="_schema_pdf_page1.png")
        os.close(fd)
        conv = convert_pdf_to_temp_image(source_path, tmp_pdf_raster)
        if not conv:
            try:
                if tmp_pdf_raster and os.path.isfile(tmp_pdf_raster):
                    os.remove(tmp_pdf_raster)
            except OSError:
                pass
            return False
        raster_source = conv
    elif not low.endswith((".png", ".jpg", ".jpeg")):
        logging.warning("Schéma: format non pris en charge (%s)", source_path)
        return False

    trimmed_path = raster_source
    tmp_trim = None
    try:
        fd, tmp_trim = tempfile.mkstemp(suffix="_schema_trim.png")
        os.close(fd)
        trimmed_try = trim_white_margins(raster_source, tmp_trim)
        if (
            trimmed_try == tmp_trim
            and os.path.isfile(tmp_trim)
            and os.path.getsize(tmp_trim) > 0
        ):
            trimmed_path = tmp_trim
        else:
            try:
                if tmp_trim and os.path.isfile(tmp_trim):
                    os.remove(tmp_trim)
            except OSError:
                pass
            tmp_trim = None

        pdf = SCHEMA_PDF(
            sd_val=sd_val,
            propriete=propriete,
            nature=nature,
            requisition=requisition,
            titre=titre,
            show_property_header=show_property_header,
        )
        pdf.embed_schema_image(trimmed_path)
        pdf.output(output_path)
        return os.path.isfile(output_path)
    finally:
        for p in (tmp_trim, tmp_pdf_raster):
            if p and os.path.isfile(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
