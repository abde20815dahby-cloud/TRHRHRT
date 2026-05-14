import os

from fpdf import FPDF

from .pdf_fonts import setup_pdf_mono_font
from .utils import safe_txt


class ANCFCC_PDF(FPDF):
    def __init__(
        self,
        determination_type,
        sd_ref="",
        propriete="",
        nature="",
        requisition="",
        titre="",
        cadastre="",
        show_property_header=True,
    ):
        super().__init__()
        self.determination_type = determination_type
        self.sd_ref = sd_ref
        self.propriete = propriete
        self.nature = nature
        self.requisition = requisition
        self.titre = titre
        self.cadastre = cadastre
        self.show_property_header = show_property_header
        self._appendix_mode = False
        self.set_margins(left=11.5, top=20, right=11.5)
        self.set_auto_page_break(auto=True, margin=15)
        self.font_title = "times"
        setup_pdf_mono_font(self)

    def header(self):
        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        self.set_text_color(0, 0, 0)

        det_val = self.determination_type
        if "1ere" in det_val or "2eme" in det_val or "3eme" in det_val:
            parts = det_val.split(" ", 1)
            titre_det = (
                f"DE LA {parts[0]} {parts[1].upper().replace('É', 'E').replace('È', 'E')}"
                if len(parts) == 2
                else f"DE LA {det_val.upper().replace('É', 'E')}"
            )
        elif "définitives" in det_val.lower():
            titre_det = "DES COORDONNEES DEFINITIVES"
        else:
            titre_det = f"DE LA {det_val.upper().replace('É', 'E')}"

        def print_info(label, value, y_pos, x_label, x_val, w_val=0):
            self.set_xy(x_label, y_pos)
            self.set_font(self.font_title, "I", 10)
            self.cell(x_val - x_label, 4.4, safe_txt(label), align="L")
            self.set_xy(x_val, y_pos)
            self.set_font(self.font_title, "", 10)
            self.set_left_margin(x_val)
            self.multi_cell(w_val, 4.4, safe_txt(str(value)), align="L")
            self.set_left_margin(11.5)
            return self.get_y()

        if not self.show_property_header:
            self.set_xy(65, 14)
            self.set_font(self.font_title, "", 18)
            self.cell(80, 8, safe_txt("COORDONNEES ISSUES"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(65)
            self.cell(80, 8, safe_txt(titre_det), align="C", new_x="LMARGIN", new_y="NEXT")
            table_start_y = self.get_y() + 5
        else:
            self.set_font(self.font_title, "", 10)
            self.set_xy(170, 5)
            self.cell(30, 5, safe_txt(f"Page {self.page_no()}"), align="R")
            left_margin, line_h = 10, 4.4
            self.set_font(self.font_title, "", 10)
            self.set_xy(left_margin, 10)
            self.cell(40, line_h, safe_txt("Agence Nationale"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(left_margin)
            self.cell(40, line_h, safe_txt("de la Conservation"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(left_margin)
            self.cell(40, line_h, safe_txt("Foncière, du Cadastre"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(left_margin)
            self.cell(40, line_h, safe_txt("et de la Cartographie"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(left_margin)
            self.cell(40, line_h, "---------", align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(left_margin)
            self.cell(40, line_h, safe_txt("Service du Cadastre"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(left_margin)
            self.cell(40, line_h, safe_txt(self.cadastre), align="C", new_x="LMARGIN", new_y="NEXT")

            self.set_xy(65, 11)
            self.set_font(self.font_title, "", 18)
            self.cell(80, 8, safe_txt("COORDONNEES ISSUES"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(65)
            self.cell(80, 8, safe_txt(titre_det), align="C", new_x="LMARGIN", new_y="NEXT")

            circle_size, circle_x, circle_y = 13.5, 163.5, 12.0
            self.set_draw_color(255, 0, 0)
            self.set_line_width(0.25)
            self.ellipse(circle_x, circle_y, circle_size, circle_size)
            cx, cy = circle_x + (circle_size / 2), circle_y + (circle_size / 2)
            self.set_font("times", "", 12)
            self.set_text_color(255, 0, 0)
            sd_val = str(self.sd_ref).strip()
            top_text = f"SD{sd_val}" if sd_val else "SD"
            top_width = self.get_string_width(top_text)
            self.text(cx - (top_width / 2), cy - 0.5, safe_txt(top_text))
            line_w = max(7, top_width + 1)
            self.set_line_width(0.25)
            self.line(cx - (line_w / 2), cy + 1.5, cx + (line_w / 2), cy + 1.5)
            self.set_draw_color(0, 0, 0)
            self.set_text_color(0, 0, 0)

            current_y = 33
            current_y = print_info("Propriété dite :", self.propriete, current_y, 63, 94.5)
            current_y = print_info("Nature de l'affaire :", self.nature, current_y, 63, 94.5)
            req_start_y = current_y
            req_end_y = print_info("Réquisition :", self.requisition, req_start_y, 63, 94.5, 35.5)
            titre_end_y = print_info("Titre :", self.titre, req_start_y, 130, 142)
            table_start_y = max(54, max(req_end_y, titre_end_y) + 4)

        self.set_y(table_start_y)
        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        if not getattr(self, "_appendix_mode", False):
            self.set_font("times", "B", 11)
            self.set_x(11.5)
            self.set_fill_color(230, 230, 230)

            col_widths = [32, 35, 35, 35, 25, 25]
            sigma = "S"
            headers = ["Point Ancien", "Point Nouveau", "X (m)", "Y (m)", f"{sigma} X (m)", f"{sigma} Y (m)"]
            for i, header_txt in enumerate(headers):
                self.cell(col_widths[i], 8.1, safe_txt(header_txt), border=1, fill=True, align="C")
            self.ln(8.1)

    def create_table(self, data):
        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        self.set_font(self.font_mono, "", 11)
        col_widths = [32, 35, 35, 35, 25, 25]
        for row in data:
            self.set_x(11.5)
            for i, item in enumerate(row[:6]):
                display_item = str(item).strip()
                self.cell(col_widths[i], 8.1, safe_txt(display_item), border=1, align="C")
            self.ln(8.1)

    def _precision_fit_text(self, raw_text, max_width_mm, size_pt):
        """Shrink text to cell width so headers do not overlap adjacent columns (FPDF does not wrap)."""
        txt = safe_txt(str(raw_text))
        self.set_font(self.font_mono, "", size_pt)
        inner = max(1.0, float(max_width_mm) - 0.4)
        if self.get_string_width(txt) <= inner:
            return txt
        ell = "…"
        s = txt
        while len(s) > 0 and self.get_string_width(s + ell) > inner:
            s = s[:-1]
        return (s + ell) if s.strip() else ell

    def _precision_draw_table(
        self,
        rows,
        col_widths,
        font_size,
        row_h=5.0,
        *,
        header_font_size=None,
        header_row_h=None,
    ):
        """Draw a mono-font grid; first row uses header fill (230,230,230)."""
        if not rows:
            return
        n = len(col_widths)
        total_w = float(sum(col_widths))
        tw = 187.0
        if total_w > 0 and abs(total_w - tw) > 0.01:
            scale = tw / total_w
            col_widths = [w * scale for w in col_widths]
        hfs = header_font_size if header_font_size is not None else max(5, int(font_size) - 2)
        hrh = header_row_h if header_row_h is not None else max(float(row_h), 6.5)
        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        for ri, row in enumerate(rows):
            cells = list(row)
            while len(cells) < n:
                cells.append("")
            cells = cells[:n]
            self.set_x(11.5)
            is_hdr = ri == 0
            row_height = hrh if is_hdr else float(row_h)
            for ci, w in enumerate(col_widths):
                if is_hdr:
                    self.set_fill_color(230, 230, 230)
                    fs = int(hfs)
                    display = self._precision_fit_text(cells[ci], w, fs)
                    align = "C"
                else:
                    fs = int(font_size)
                    self.set_font(self.font_mono, "", fs)
                    display = safe_txt(str(cells[ci]))
                    if self.get_string_width(display) > w - 0.4:
                        display = self._precision_fit_text(cells[ci], w, fs)
                    align = "L" if ci == 0 else "R"
                self.set_font(self.font_mono, "", fs)
                self.cell(w, row_height, display, border=1, fill=is_hdr, align=align)
            self.ln(row_height)

    def add_precision_tables(self, grid_adjusted_data, comparisons_data, constraints_data):
        """
        Append one page (or more if needed) with TBC precision tables: grille ajustée,
        comparaisons de contrôle, contraintes de contrôle.
        """
        ga = grid_adjusted_data or []
        comp = comparisons_data or []
        const = constraints_data or []
        if not ga and not comp and not const:
            return
        self._appendix_mode = True
        try:
            self.add_page()
            self.set_line_width(0.2)
            self.set_draw_color(0, 0, 0)
            self.set_text_color(0, 0, 0)
            tw = 187.0
            x0 = 11.5

            if ga:
                # Seven columns only (no TBC "Contrainte"); fixed widths sum to 187.0 mm.
                ga = [(list(r[:7]) + [""] * 7)[:7] for r in ga]
                self.set_x(x0)
                self.set_font(self.font_title, "B", 12)
                self.cell(tw, 8, safe_txt("Coordonnées de grille ajustées"), border=0, align="C")
                self.ln(10)
                widths = [20.0, 29.0, 26.0, 29.0, 26.0, 29.0, 28.0]
                self._precision_draw_table(
                    ga,
                    widths,
                    font_size=8,
                    row_h=5.0,
                    header_font_size=8,
                    header_row_h=5.6,
                )

            if comp:
                self.ln(10)
                self.set_x(x0)
                self.set_font(self.font_title, "B", 12)
                self.cell(tw, 8, safe_txt("Comparaisons des coordonnées de contrôle"), border=0, align="C")
                self.ln(10)
                ncol = max((len(r) for r in comp), default=5)
                ncol = max(ncol, 1)
                if ncol == 5:
                    widths = [36.0, 37.75, 37.75, 37.75, 37.75]
                else:
                    widths = [tw / ncol] * ncol
                self._precision_draw_table(
                    comp,
                    widths,
                    font_size=8,
                    row_h=5.0,
                    header_font_size=8,
                    header_row_h=5.6,
                )

            if const:
                self.ln(10)
                self.set_x(x0)
                self.set_font(self.font_title, "B", 12)
                self.cell(tw, 8, safe_txt("Contraintes des points de contrôle"), border=0, align="C")
                self.ln(10)
                ncol = max((len(r) for r in const), default=6)
                ncol = max(ncol, 1)
                if ncol == 6:
                    widths = [28.0, 31.8, 31.8, 31.8, 31.8, 31.8]
                else:
                    widths = [tw / ncol] * ncol
                self._precision_draw_table(
                    const,
                    widths,
                    font_size=9,
                    row_h=5.2,
                    header_font_size=9,
                    header_row_h=5.8,
                )
        finally:
            self._appendix_mode = False
