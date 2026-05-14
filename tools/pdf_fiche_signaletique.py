import os

from fpdf import FPDF
from PIL import Image

from .map_engine import get_satellite_map
from .pdf_fonts import setup_pdf_mono_font
from .utils import get_exif_date, safe_txt, sanitize_filename


class FICHE_SIGNALETIQUE_PDF(FPDF):
    def __init__(
        self,
        determination_type="DEF_NOUVEAUX",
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
        self.is_drawing_table = True

        self.total_w = 187.0
        self._table_col_widths = [25, 39, 39, 44, 40]
        self._main_table_src_indices = [0, 1, 2, 3, 4]
        self.set_margins(left=11.5, top=20, right=11.5)
        self.set_auto_page_break(auto=True, margin=15)

        self.font_title = "times"
        setup_pdf_mono_font(self)

    def header(self):
        if not self.is_drawing_table:
            return

        self.set_line_width(0.2)
        self.set_draw_color(0, 0, 0)
        self.set_text_color(0, 0, 0)

        title_2 = "DES POINTS ANCIENS" if self.determination_type == "DEF_ANCIENS" else "DES POINTS NOUVEAUX"

        def print_info(label, value, y_pos, x_label, x_val, w_val=0):
            self.set_xy(x_label, y_pos)
            self.set_font(self.font_title, "I", 10)
            self.cell(x_val - x_label, 4.4, safe_txt(label), align="L", new_x="RIGHT", new_y="TOP")
            self.set_xy(x_val, y_pos)
            self.set_font(self.font_title, "", 10)
            self.set_left_margin(x_val)
            self.multi_cell(w_val, 4.4, safe_txt(str(value)), align="L", new_x="LMARGIN", new_y="NEXT")
            self.set_left_margin(11.5)
            return self.get_y()

        if not self.show_property_header:
            self.set_xy(65, 14)
            self.set_font(self.font_title, "", 18)
            self.cell(80, 8, safe_txt("LISTE DES COORDONNEES"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(65)
            self.cell(80, 8, safe_txt(title_2), align="C", new_x="LMARGIN", new_y="NEXT")
            table_start_y = self.get_y() + 4.0
        else:
            self.set_font(self.font_title, "", 10)
            self.set_xy(170, 5)
            self.cell(30, 5, safe_txt(f"Page {self.page_no()}"), align="R", new_x="LMARGIN", new_y="NEXT")

            left_margin, line_h = 10.0, 4.4
            self.set_font(self.font_title, "", 10)
            self.set_xy(left_margin, 10)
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
                self.set_x(left_margin)
                self.cell(40, line_h, safe_txt(label), align="C", new_x="LMARGIN", new_y="NEXT")

            self.set_xy(65, 11)
            self.set_font(self.font_title, "", 18)
            self.cell(80, 8, safe_txt("LISTE DES COORDONNEES"), align="C", new_x="LMARGIN", new_y="NEXT")
            self.set_x(65)
            self.cell(80, 8, safe_txt(title_2), align="C", new_x="LMARGIN", new_y="NEXT")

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
            line_w = max(7.0, top_width + 1.0)
            self.line(cx - (line_w / 2), cy + 1.5, cx + (line_w / 2), cy + 1.5)
            self.set_draw_color(0, 0, 0)
            self.set_text_color(0, 0, 0)
            self.set_line_width(0.2)

            current_y = 33.0
            current_y = print_info("Propriété dite :", self.propriete, current_y, 63, 94.5, 90)
            current_y = print_info("Nature de l'affaire :", self.nature, current_y, 63, 94.5, 90)
            req_start_y = current_y
            req_end_y = print_info("Réquisition :", self.requisition, req_start_y, 63, 94.5, 35.5)
            titre_end_y = print_info("Titre :", self.titre, req_start_y, 130, 142, 55)
            table_start_y = max(54.0, max(req_end_y, titre_end_y) + 4.0)

        self.set_y(table_start_y)

        if self.show_property_header:
            headers = ["ID", "X (m)", "Y (m)", "Référence", "Silhouette"]
            self._table_col_widths = [25, 39, 39, 44, 40]
            self._main_table_src_indices = [0, 1, 2, 3, 4]
        else:
            headers = ["ID", "X (m)", "Y (m)", "Silhouette"]
            self._table_col_widths = [30, 52, 52, 53]
            self._main_table_src_indices = [0, 1, 2, 4]

        self.set_font("times", "B", 11)
        self.set_x(11.5)
        self.set_fill_color(230, 230, 230)

        for i, h in enumerate(headers):
            if i == len(headers) - 1:
                self.cell(
                    self._table_col_widths[i],
                    10.0,
                    safe_txt(h),
                    border=1,
                    fill=True,
                    align="C",
                    new_x="LMARGIN",
                    new_y="NEXT",
                )
            else:
                self.cell(
                    self._table_col_widths[i],
                    10.0,
                    safe_txt(h),
                    border=1,
                    fill=True,
                    align="C",
                    new_x="RIGHT",
                    new_y="TOP",
                )

    def _fit_cell_text(self, value, max_width_mm):
        raw = safe_txt(str(value).strip())
        if not raw:
            return ""
        max_w = max(4.0, max_width_mm - 2.0)
        if self.get_string_width(raw) <= max_w:
            return raw
        t = raw
        while len(t) > 1 and self.get_string_width(t + "...") > max_w:
            t = t[:-1]
        return t + "..."

    def create_table_and_fiches(self, data):
        self.is_drawing_table = True

        self.set_font(self.font_mono, "", 10)
        self.set_draw_color(0, 0, 0)
        self.set_line_width(0.2)

        for row in data:
            self.set_x(11.5)
            ncol = len(self._table_col_widths)
            for col_i in range(ncol):
                src_i = self._main_table_src_indices[col_i]
                val = row[src_i] if src_i < len(row) else ""
                txt = self._fit_cell_text(val, self._table_col_widths[col_i])
                if col_i == ncol - 1:
                    self.cell(
                        self._table_col_widths[col_i],
                        10.0,
                        txt,
                        border=1,
                        align="C",
                        new_x="LMARGIN",
                        new_y="NEXT",
                    )
                else:
                    self.cell(
                        self._table_col_widths[col_i],
                        10.0,
                        txt,
                        border=1,
                        align="C",
                        new_x="RIGHT",
                        new_y="TOP",
                    )

        images_data = [row for row in data if len(row) > 5 and row[5] and os.path.exists(row[5])]

        if images_data:
            self.is_drawing_table = False
            is_ancien = "ANCIENS" in self.determination_type

            for row in images_data:
                self.add_page()
                pt_id = row[0]
                x_str = row[1]
                y_str = row[2]
                silh = row[4]
                img_path = row[5]
                date_occ = str(row[6]).strip() if len(row) > 6 and row[6] else ""

                self.set_font("times", "B", 18)
                self.cell(
                    self.total_w,
                    8,
                    safe_txt("FICHE SIGNALÉTIQUE DU POINT"),
                    align="C",
                    new_x="LMARGIN",
                    new_y="NEXT",
                )
                self.set_font("times", "I", 11)
                self.cell(
                    self.total_w,
                    6,
                    safe_txt("Dossier de Densification GNSS - Immatriculation Foncière"),
                    align="C",
                    new_x="LMARGIN",
                    new_y="NEXT",
                )
                self.ln(6)

                self.set_line_width(0.2)
                self.set_draw_color(0, 0, 0)

                self.set_fill_color(230, 230, 230)

                self.set_font(self.font_mono, "", 12)
                self.cell(
                    self.total_w,
                    10,
                    safe_txt(f" IDENTIFIANT DU POINT : {pt_id} "),
                    border=1,
                    fill=True,
                    align="C",
                    new_x="LMARGIN",
                    new_y="NEXT",
                )

                col_w = self.total_w / 3.0

                self.set_fill_color(230, 230, 230)
                self.set_font("times", "B", 11)
                self.cell(col_w, 8, "Coordonnée X (m)", border=1, fill=True, align="C", new_x="RIGHT", new_y="TOP")
                self.cell(col_w, 8, "Coordonnée Y (m)", border=1, fill=True, align="C", new_x="RIGHT", new_y="TOP")
                nature_lbl = "Matérialisation" if is_ancien else "Nature du Point"
                self.cell(col_w, 8, safe_txt(nature_lbl), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

                self.set_font(self.font_mono, "", 11)
                self.cell(col_w, 10, safe_txt(x_str), border=1, align="C", new_x="RIGHT", new_y="TOP")
                self.cell(col_w, 10, safe_txt(y_str), border=1, align="C", new_x="RIGHT", new_y="TOP")
                self.cell(col_w, 10, safe_txt(silh), border=1, align="C", new_x="LMARGIN", new_y="NEXT")
                self.ln(6)

                if is_ancien:
                    self.set_font("times", "B", 12)
                    self.set_fill_color(230, 230, 230)
                    self.cell(
                        self.total_w,
                        8,
                        safe_txt("Photographie sur le terrain"),
                        border=1,
                        fill=True,
                        align="C",
                        new_x="LMARGIN",
                        new_y="NEXT",
                    )

                    photo_y = self.get_y()
                    box_h = 265.0 - photo_y

                    try:
                        img_w = self.total_w - 0.4
                        img_h = box_h - 0.4
                        img_x = 11.5 + 0.2
                        img_y_centered = photo_y + 0.2

                        self.image(img_path, x=img_x, y=img_y_centered, w=img_w, h=img_h)
                        self.set_draw_color(0, 0, 0)
                        self.rect(11.5, photo_y, self.total_w, box_h)
                    except Exception:
                        self.rect(11.5, photo_y, self.total_w, box_h)

                    if date_occ:
                        self.set_xy(11.5, photo_y + box_h + 2)

                        self.set_font(self.font_mono, "", 9)
                        self.cell(self.total_w, 6, safe_txt(f"Date d'occupation : {date_occ}"), align="R")

                else:
                    self.set_font("times", "B", 12)
                    self.set_fill_color(230, 230, 230)
                    self.cell(
                        self.total_w,
                        8,
                        safe_txt("Photographie du point"),
                        border=1,
                        fill=True,
                        align="C",
                        new_x="LMARGIN",
                        new_y="NEXT",
                    )

                    photo_y = self.get_y()
                    max_allowed_h = 105.0

                    try:
                        img_w = self.total_w - 0.4
                        img_h = max_allowed_h - 0.4
                        img_x = 11.5 + 0.2
                        img_y_centered = photo_y + 0.2

                        self.image(img_path, x=img_x, y=img_y_centered, w=img_w, h=img_h)
                        self.set_draw_color(0, 0, 0)
                        self.rect(11.5, photo_y, self.total_w, max_allowed_h)
                    except Exception:
                        self.rect(11.5, photo_y, self.total_w, max_allowed_h)

                    self.set_y(photo_y + max_allowed_h + 2)

                    if date_occ:
                        self.set_font(self.font_mono, "", 9)
                        self.cell(
                            self.total_w,
                            5,
                            safe_txt(f"Date d'occupation : {date_occ}"),
                            align="R",
                            new_x="LMARGIN",
                            new_y="NEXT",
                        )
                        self.ln(1)
                    else:
                        self.ln(4)

                    self.set_font("times", "B", 12)
                    self.set_fill_color(230, 230, 230)
                    self.cell(
                        self.total_w,
                        8,
                        safe_txt("Situation Spatiale (Google Maps)"),
                        border=1,
                        fill=True,
                        align="C",
                        new_x="LMARGIN",
                        new_y="NEXT",
                    )

                    map_y = self.get_y()
                    map_w = self.total_w
                    map_h = 85.0
                    map_x = 11.5

                    try:
                        x_f = float(str(x_str).replace(",", "."))
                        y_f = float(str(y_str).replace(",", "."))
                        map_filename = f"map_temp_{sanitize_filename(pt_id)}.jpg"
                        sat_path = get_satellite_map(x_f, y_f, map_filename)

                        if sat_path and os.path.exists(sat_path):
                            img_w = map_w - 0.4
                            img_h = map_h - 0.4
                            img_x = map_x + 0.2
                            img_y = map_y + 0.2

                            self.image(sat_path, x=img_x, y=img_y, w=img_w, h=img_h)

                            self.set_draw_color(0, 0, 0)
                            self.rect(map_x, map_y, map_w, map_h)
                            os.remove(sat_path)
                        else:
                            self.set_xy(map_x, map_y + (map_h / 2) - 5)
                            self.set_font("times", "I", 10)
                            self.cell(map_w, 10, "(Image Satellite non disponible)", align="C")
                            self.rect(map_x, map_y, map_w, map_h)
                    except Exception:
                        self.rect(map_x, map_y, map_w, map_h)
