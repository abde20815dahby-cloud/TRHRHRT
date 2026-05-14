import os

from fpdf import FPDF

from .pdf_fonts import setup_pdf_mono_font
from .utils import safe_txt


class OBSERVATION_PDF(FPDF):
    def __init__(
        self,
        sd_ref="",
        propriete="",
        nature="",
        requisition="",
        titre="",
        cadastre="",
        show_property_header=True,
    ):
        super().__init__(orientation="L")
        self.sd_ref = sd_ref
        self.propriete = propriete
        self.nature = nature
        self.requisition = requisition
        self.titre = titre
        self.cadastre = cadastre
        self.show_property_header = show_property_header
        self.set_margins(left=10, top=10, right=10)
        self.set_auto_page_break(auto=True, margin=15)

        self.font_title = "times"
        setup_pdf_mono_font(self)

    def header(self):
        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        self.set_text_color(0, 0, 0)

        def print_info(label, value, y_pos, x_label, x_val, w_val=0):
            self.set_xy(x_label, y_pos)
            self.set_font(self.font_title, "I", 10)
            self.cell(x_val - x_label, 4.4, safe_txt(label), align="L")
            self.set_xy(x_val, y_pos)
            self.set_font(self.font_title, "", 10)
            self.set_left_margin(x_val)
            self.multi_cell(w_val, 4.4, safe_txt(str(value)), align="L")
            self.set_left_margin(10)
            return self.get_y()

        if not self.show_property_header:
            self.set_xy(108, 14)
            self.set_font(self.font_title, "BU", 18)
            self.cell(80, 8, safe_txt("RAPPORT D'OBSERVATIONS"), align="C", new_x="LMARGIN", new_y="NEXT")
            table_start_y = self.get_y() + 6
        else:
            self.set_font(self.font_title, "", 10)
            self.set_xy(250, 5)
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

            self.set_xy(108, 15)
            self.set_font(self.font_title, "BU", 18)
            self.cell(80, 8, safe_txt("RAPPORT D'OBSERVATIONS"), align="C", new_x="LMARGIN", new_y="NEXT")

            circle_size, circle_x, circle_y = 13.5, 250.5, 12.0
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

            current_y = 35
            current_y = print_info("Propriété dite :", self.propriete, current_y, 80, 110)
            current_y = print_info("Nature de l'affaire :", self.nature, current_y, 80, 110)
            req_start_y = current_y
            req_end_y = print_info("Réquisition :", self.requisition, req_start_y, 80, 110, 45)
            titre_end_y = print_info("Titre :", self.titre, req_start_y, 180, 195)
            table_start_y = max(55, max(req_end_y, titre_end_y) + 8)

        self.set_y(table_start_y)

        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        self.set_fill_color(230, 230, 230)
        self.set_font("times", "B", 10)
        self.set_x(10)

        # Total width 277 mm (paysage A4, marges 10). Colonne Méthode élargie pour « Arrêt et marche ».
        col_widths = [16, 38, 38, 38, 40, 14, 40, 24, 29]
        headers = [
            "Point",
            "Début",
            "Fin",
            "Méthode",
            "Fichier",
            "H.Ant",
            "Méthode Ant.",
            "Fabricant ant.",
            "Type Ant.",
        ]

        for i, header_txt in enumerate(headers):
            self.cell(col_widths[i], 9, safe_txt(header_txt), border=1, fill=True, align="C")

        self.ln(9)

    def create_table(self, data):
        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        self.set_font(self.font_mono, "", 9)
        col_widths = [16, 38, 38, 38, 40, 14, 40, 24, 29]
        row_height = 9

        for row in data:
            self.set_x(10)
            row = list(row)
            while len(row) < 9:
                row.append("")

            for i, item in enumerate(row[:9]):
                text_val = str(item).strip()

                if i == 0 and len(text_val) > 8:
                    text_val = text_val[:7] + "."
                elif i == 4 and len(text_val) > 22:
                    text_val = text_val[:20] + ".."
                elif i == 5 and len(text_val) > 8:
                    text_val = text_val[:7] + "."
                elif i == 6 and len(text_val) > 22:
                    text_val = text_val[:20] + ".."

                align = "C"

                self.cell(col_widths[i], row_height, safe_txt(text_val), border=1, align=align)

            self.ln(row_height)
