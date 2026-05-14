import os

from fpdf import FPDF

from .pdf_fonts import setup_pdf_mono_font
from .utils import safe_txt


class FERMETURE_PDF(FPDF):
    def __init__(
        self,
        sd_ref="1234",
        propriete="Test",
        nature="Lotissement",
        requisition="R-Test",
        titre="T-Test",
        cadastre="d'Oujda",
        show_property_header=True,
    ):
        super().__init__(orientation="L")
        self.sd_ref, self.propriete, self.nature = sd_ref, propriete, nature
        self.requisition, self.titre, self.cadastre = requisition, titre, cadastre
        self.show_property_header = show_property_header
        self.set_margins(10, 15, 10)
        self.set_auto_page_break(True, 15)
        setup_pdf_mono_font(self)

    def header(self):
        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        self.set_text_color(0, 0, 0)

        if not self.show_property_header:
            self.set_xy(108, 12)
            self.set_font("times", "BU", 18)
            self.cell(
                80,
                10,
                safe_txt("RÉSULTATS DE FERMETURE DE BOUCLE GNSS"),
                align="C",
                new_x="LMARGIN",
                new_y="NEXT",
            )
            self.set_y(self.get_y() + 4)
        else:
            self.set_font("times", "", 10)
            self.set_xy(250, 5)
            self.cell(30, 5, safe_txt(f"Page {self.page_no()}"), align="R")

            self.set_xy(10, 10)
            labels = [
                "Agence Nationale",
                "de la Conservation",
                "Foncière, du Cadastre",
                "et de la Cartographie",
                "---------",
                "Service du Cadastre",
                self.cadastre,
            ]
            for label in labels:
                self.cell(40, 4.4, safe_txt(label), align="C", new_x="LMARGIN", new_y="NEXT")

            self.set_xy(108, 15)
            self.set_font("times", "BU", 18)
            self.cell(80, 8, safe_txt("RÉSULTATS DE FERMETURE DE BOUCLE GNSS"), align="C")

            self.set_draw_color(255, 0, 0)
            self.ellipse(250.5, 12.0, 13.5, 13.5)
            self.set_xy(250.5, 16)
            self.set_font("times", "", 12)
            self.set_text_color(255, 0, 0)
            self.cell(13.5, 5, safe_txt(f"SD{self.sd_ref}"), align="C")
            self.set_text_color(0, 0, 0)
            self.set_draw_color(0, 0, 0)

            self.set_font("times", "I", 10)
            y = 35
            self.set_xy(80, y)
            self.cell(30, 4.4, safe_txt("Propriété dite :"))
            self.set_font("times", "", 10)
            self.cell(0, 4.4, safe_txt(self.propriete), ln=1)
            self.set_x(80)
            self.set_font("times", "I", 10)
            self.cell(30, 4.4, safe_txt("Nature :"))
            self.set_font("times", "", 10)
            self.cell(0, 4.4, safe_txt(self.nature), ln=1)
            self.set_x(80)
            self.set_font("times", "I", 10)
            self.cell(30, 4.4, safe_txt("Réquisition :"))
            self.set_font("times", "", 10)
            self.cell(45, 4.4, safe_txt(self.requisition))
            self.set_font("times", "I", 10)
            self.cell(15, 4.4, safe_txt("Titre :"))
            self.set_font("times", "", 10)
            self.cell(0, 4.4, safe_txt(self.titre), ln=1)
            self.set_y(self.get_y() + 5)

    def create_table(self, data):
        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)

        if data.get("recap_info") or data.get("recap_table"):
            self.set_font("times", "B", 16)
            self.cell(0, 10, safe_txt("Récapitulatif"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_font("times", "", 10)
            for row in data.get("recap_info", []):
                if len(row) >= 2:
                    self.set_x(80)
                    self.cell(50, 5, safe_txt(row[0]))
                    self.cell(50, 5, safe_txt(row[1]), align="R", new_x="LMARGIN", new_y="NEXT")
            self.ln(5)

            w_recap = [50, 45, 45, 45, 45, 45]
            for row in data.get("recap_table", []):
                row = list(row)
                while len(row) < 6:
                    row.append("")
                is_header = "longueur" in str(row[1]).lower() or "d3d" in str(row[2]).lower()
                self.set_x(10)
                self.set_fill_color(230, 230, 230)
                if is_header:
                    self.set_font("times", "B", 10)
                else:
                    self.set_font(self.font_mono, "", 10)
                for j in range(6):
                    self.cell(
                        w_recap[j],
                        6,
                        safe_txt(row[j]),
                        border=1,
                        fill=is_header,
                        align="L" if j == 0 else "C",
                    )
                self.ln(6)

            self.ln(2)
            self.set_draw_color(180, 180, 180)
            self.line(10, self.get_y(), 287, self.get_y())
            self.set_draw_color(0, 0, 0)
            self.ln(5)

        if data.get("loops"):
            self.set_font("times", "B", 16)
            self.cell(0, 10, safe_txt("Boucles ayant réussi"), align="C", new_x="LMARGIN", new_y="NEXT")
            for loop in data["loops"]:
                if self.get_y() > 150:
                    self.add_page()
                self.set_fill_color(230, 230, 230)
                self.set_font("times", "B", 11)
                self.cell(0, 8, safe_txt(f" Boucle: {loop['name'].upper()}"), border=1, fill=True, new_x="LMARGIN", new_y="NEXT")

                self.set_line_width(0.2)
                self.set_draw_color(0, 0, 0)
                self.set_fill_color(230, 230, 230)
                self.set_font("times", "B", 10)
                w = [70, 45, 45, 117]
                headers = ["ID de vecteur", "De", "A", "Temps de début"]
                for i, h in enumerate(headers):
                    self.cell(w[i], 7, safe_txt(h), border=1, fill=True, align="L" if i < 3 else "C")
                self.ln(7)
                self.set_font(self.font_mono, "", 9)
                for vec in loop["vectors"]:
                    for i in range(min(4, len(vec))):
                        self.cell(w[i], 6, safe_txt(vec[i]), border=1, align="L" if i < 3 else "C")
                    self.ln(6)

                self.set_line_width(0.2)
                self.set_draw_color(0, 0, 0)
                ws = [60, 53, 53, 53, 58]
                for si, stat in enumerate(loop["stats"]):
                    joined = " ".join(str(x) for x in stat).lower()
                    is_stat_header = si == 0 and any(
                        x in joined for x in ("longueur", "ppm", "d3d", "dhoriz", "vecteur")
                    )
                    self.set_fill_color(230, 230, 230)
                    if is_stat_header:
                        self.set_font("times", "B", 9)
                    else:
                        self.set_font(self.font_mono, "", 9)
                    for i in range(min(5, len(stat))):
                        self.cell(
                            ws[i],
                            5,
                            safe_txt(stat[i]),
                            border=1,
                            fill=is_stat_header,
                            align="L" if i == 0 else "C",
                        )
                    self.ln(5)
                self.ln(8)
