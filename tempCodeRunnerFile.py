import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from PIL import Image
from fpdf import FPDF

# ==========================================
# 1. دوال وهمية (Mocks) للتيست
# ==========================================
def safe_txt(txt):
    if txt is None: return ""
    return str(txt).encode('latin-1', 'replace').decode('latin-1')

def get_satellite_map(x, y, filename):
    return None 

def get_exif_date(path):
    return "01/01/2026"

def sanitize_filename(name):
    return str(name).replace(" ", "_")

# ==========================================
# 2. كلاس الـ PDF (الحل العبقري: تصويرة مسنطرة + خريطة عريضة)
# ==========================================
class FICHE_SIGNALETIQUE_PDF(FPDF):
    def __init__(self, determination_type="DEF_NOUVEAUX", sd_ref="1234", propriete="Test", nature="Lotissement", requisition="R-Test", titre="T-Test", cadastre="d'Oujda"):
        super().__init__()
        self.determination_type = determination_type
        self.sd_ref = sd_ref
        self.propriete = propriete
        self.nature = nature
        self.requisition = requisition
        self.titre = titre
        self.cadastre = cadastre 
        self.is_drawing_table = True 
        
        self.total_w = 187.0 
        self._table_col_widths = [25, 39, 39, 44, 40] 
        self.set_margins(left=11.5, top=20, right=11.5)
        self.set_auto_page_break(auto=True, margin=15)
        self.font_title = "times"
        self.font_mono = "courier"

    def header(self):
        if not self.is_drawing_table: return

        self.set_font(self.font_title, "", 10) 
        self.set_xy(170, 5) 
        self.cell(30, 5, safe_txt(f"Page {self.page_no()}"), align="R", new_x="LMARGIN", new_y="NEXT")
        
        left_margin, line_h = 10.0, 4.4 
        self.set_font(self.font_title, "", 10) 
        self.set_xy(left_margin, 10)
        labels = [
            "Agence Nationale", "de la Conservation", 
            "Foncière, du Cadastre", "et de la Cartographie", 
            "---------", "Service du Cadastre", self.cadastre
        ]
        for label in labels:
            self.set_x(left_margin)
            self.cell(40, line_h, safe_txt(label), align="C", new_x="LMARGIN", new_y="NEXT")

        self.set_xy(65, 11) 
        self.set_font(self.font_title, "", 18) 
        self.cell(80, 8, safe_txt("LISTE DES COORDONNEES"), align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_x(65)
        title_2 = "DES POINTS ANCIENS" if self.determination_type == "DEF_ANCIENS" else "DES POINTS NOUVEAUX"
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

        current_y = 33.0 
        current_y = print_info("Propriété dite :", self.propriete, current_y, 63, 94.5, 90)
        current_y = print_info("Nature de l'affaire :", self.nature, current_y, 63, 94.5, 90)
        req_start_y = current_y
        req_end_y = print_info("Réquisition :", self.requisition, req_start_y, 63, 94.5, 35.5)
        titre_end_y = print_info("Titre :", self.titre, req_start_y, 130, 142, 55)

        table_start_y = max(54.0, max(req_end_y, titre_end_y) + 4.0) 
        self.set_y(table_start_y)
        
        self.set_font("times", "B", 11) 
        self.set_x(11.5)
        self.set_fill_color(230, 230, 230) 
        headers = ["ID", "X (m)", "Y (m)", "Référence", "Silhouette"]
        for i, h in enumerate(headers):
            if i == 4:
                self.cell(self._table_col_widths[i], 10.0, safe_txt(h), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
            else:
                self.cell(self._table_col_widths[i], 10.0, safe_txt(h), border=1, fill=True, align="C", new_x="RIGHT", new_y="TOP")

    def _fit_cell_text(self, value, max_width_mm):
        raw = safe_txt(str(value).strip())
        if not raw: return ""
        max_w = max(4.0, max_width_mm - 2.0)
        if self.get_string_width(raw) <= max_w: return raw
        t = raw
        while len(t) > 1 and self.get_string_width(t + "...") > max_w: t = t[:-1]
        return t + "..."

    def create_table_and_fiches(self, data):
        self.is_drawing_table = True
        self.set_font(self.font_mono, "", 10)
        self.set_draw_color(0, 0, 0) 

        for row in data:
            self.set_x(11.5)
            for i in range(5):
                val = row[4] if i == 4 else row[i]
                txt = self._fit_cell_text(val, self._table_col_widths[i])
                if i == 4:
                    self.cell(self._table_col_widths[i], 10.0, txt, border=1, align="C", new_x="LMARGIN", new_y="NEXT")
                else:
                    self.cell(self._table_col_widths[i], 10.0, txt, border=1, align="C", new_x="RIGHT", new_y="TOP")

        images_data = [row for row in data if len(row) > 5 and row[5] and os.path.exists(row[5])]

        if images_data:
            self.is_drawing_table = False 
            is_ancien = "ANCIENS" in self.determination_type

            for row in images_data:
                self.add_page()
                pt_id, x_str, y_str, ref, silh, img_path = row[0], row[1], row[2], row[3], row[4], row[5]

                self.set_font("times", "B", 18)
                self.cell(self.total_w, 8, safe_txt("FICHE SIGNALÉTIQUE DU POINT"), align="C", new_x="LMARGIN", new_y="NEXT")
                self.set_font("times", "I", 11)
                self.cell(self.total_w, 6, safe_txt("Dossier de Densification GNSS - Immatriculation Foncière"), align="C", new_x="LMARGIN", new_y="NEXT")
                self.ln(4)

                self.set_fill_color(230, 230, 230)
                self.set_font("times", "B", 14)
                self.cell(self.total_w, 10, safe_txt(f" IDENTIFIANT DU POINT : {pt_id} "), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

                col_w = self.total_w / 3.0
                self.set_fill_color(245, 245, 245)
                self.set_font("times", "B", 11)
                self.cell(col_w, 8, "Coordonnée X (m)", border=1, fill=True, align="C", new_x="RIGHT", new_y="TOP")
                self.cell(col_w, 8, "Coordonnée Y (m)", border=1, fill=True, align="C", new_x="RIGHT", new_y="TOP")
                nature_lbl = "Matérialisation" if is_ancien else "Nature du Point"
                self.cell(col_w, 8, safe_txt(nature_lbl), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

                self.set_font("times", "B", 12)
                self.cell(col_w, 10, safe_txt(x_str), border=1, align="C", new_x="RIGHT", new_y="TOP")
                self.cell(col_w, 10, safe_txt(y_str), border=1, align="C", new_x="RIGHT", new_y="TOP")
                self.cell(col_w, 10, safe_txt(silh), border=1, align="C", new_x="LMARGIN", new_y="NEXT")
                self.ln(6)

                if is_ancien:
                    # ==========================================
                    # نقطة قديمة: صورة عمودية في المنتصف
                    # ==========================================
                    box_w = 120.0
                    box_h = 150.0
                    center_x = 11.5 + (self.total_w - box_w) / 2

                    self.set_font("times", "B", 12)
                    self.set_fill_color(230, 230, 230)
                    self.set_x(center_x)
                    self.cell(box_w, 8, safe_txt("Photographie sur le terrain"), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

                    photo_y = self.get_y()
                    self.rect(center_x, photo_y, box_w, box_h) 

                    try:
                        with Image.open(img_path) as img_temp: aspect = img_temp.height / max(img_temp.width, 1)
                        max_w, max_h = box_w - 4, box_h - 4
                        if aspect > (max_h / max_w): img_h, img_w = max_h, max_h / aspect
                        else: img_w, img_h = max_w, max_w * aspect

                        img_x = center_x + (box_w - img_w) / 2
                        img_y_centered = photo_y + (box_h - img_h) / 2
                        self.image(img_path, x=img_x, y=img_y_centered, w=img_w, h=img_h)

                        self.set_draw_color(180, 180, 180)
                        self.rect(img_x, img_y_centered, img_w, img_h)
                        self.set_draw_color(0, 0, 0)

                        date_str = get_exif_date(img_path)
                        self.set_xy(center_x, photo_y + box_h + 2)
                        self.set_font("times", "I", 10)
                        self.cell(box_w, 6, safe_txt(f"Date de prise de vue : {date_str}"), align="R")
                    except Exception: pass

                else:
                    # ==========================================
                    # نقطة جديدة: تصويرة مسنطرة الفوق + خريطة عريضة لتحت
                    # ==========================================
                    
                    # 1. إطار التصويرة (Portrait Mode Centered)
                    box_photo_w = 95.0  # عرض مثالي للصور العمودية
                    box_photo_h = 105.0 # ارتفاع باش يقد فصفحة وحدة مع الخريطة
                    center_x = 11.5 + (self.total_w - box_photo_w) / 2

                    self.set_font("times", "B", 12)
                    self.set_fill_color(230, 230, 230)
                    self.set_x(center_x)
                    self.cell(box_photo_w, 8, safe_txt("Photographie du point"), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
                    
                    photo_y = self.get_y()
                    self.rect(center_x, photo_y, box_photo_w, box_photo_h) 

                    try:
                        with Image.open(img_path) as img_temp: aspect = img_temp.height / max(img_temp.width, 1)
                        max_w, max_h = box_photo_w - 4, box_photo_h - 4
                        if aspect > (max_h / max_w): img_h, img_w = max_h, max_h / aspect
                        else: img_w, img_h = max_w, max_w * aspect

                        img_x = center_x + (box_photo_w - img_w) / 2
                        img_y_centered = photo_y + (box_photo_h - img_h) / 2
                        self.image(img_path, x=img_x, y=img_y_centered, w=img_w, h=img_h)

                        self.set_draw_color(180, 180, 180)
                        self.rect(img_x, img_y_centered, img_w, img_h)
                        self.set_draw_color(0, 0, 0)
                    except Exception: pass

                    self.set_y(photo_y + box_photo_h + 4) # النزول للمرحلة الثانية

                    # 2. إطار الخريطة (Landscape Mode Full Width)
                    self.set_font("times", "B", 12)
                    self.set_fill_color(230, 230, 230)
                    self.set_x(11.5)
                    self.cell(self.total_w, 8, safe_txt("Situation Spatiale (Google Maps)"), border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

                    map_y = self.get_y()
                    box_map_h = 70.0 # ارتفاع الخريطة
                    self.rect(11.5, map_y, self.total_w, box_map_h) 

                    sat_w, sat_h = self.total_w - 4, box_map_h - 4
                    sat_x = 11.5 + (self.total_w - sat_w) / 2
                    sat_y_centered = map_y + (box_map_h - sat_h) / 2

                    try:
                        x_f = float(str(x_str).replace(",", "."))
                        y_f = float(str(y_str).replace(",", "."))
                        map_filename = f"map_temp_{sanitize_filename(pt_id)}.jpg"
                        sat_path = get_satellite_map(x_f, y_f, map_filename)
                        if sat_path and os.path.exists(sat_path):
                            # حساب السنطراج الداخلي للخريطة
                            with Image.open(sat_path) as map_temp: aspect = map_temp.height / max(map_temp.width, 1)
                            if aspect > (sat_h / sat_w): img_h, img_w = sat_h, sat_h / aspect
                            else: img_w, img_h = sat_w, sat_w * aspect
                            
                            img_x = 11.5 + (self.total_w - img_w) / 2
                            img_y = map_y + (box_map_h - img_h) / 2

                            self.image(sat_path, x=img_x, y=img_y, w=img_w, h=img_h)
                            
                            self.set_draw_color(180, 180, 180)
                            self.rect(img_x, img_y, img_w, img_h)
                            self.set_draw_color(0, 0, 0)
                            os.remove(sat_path)
                        else:
                            self.set_xy(11.5, map_y + (box_map_h / 2) - 5)
                            self.set_font("times", "I", 10)
                            self.cell(self.total_w, 10, "(Image Satellite non disponible)", align="C")
                    except Exception: 
                        self.set_xy(11.5, map_y + (box_map_h / 2) - 5)
                        self.set_font("times", "I", 10)
                        self.cell(self.total_w, 10, "(Image Satellite non disponible)", align="C")

# ==========================================
# 3. الواجهة التجريبية الكاملة
# ==========================================
ctk.set_appearance_mode("Light")

class TestUIApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("GpsTBC - Sandbox Complet (PDF Final)")
        self.geometry("950x700")
        self.configure(fg_color="#EEF2F6")

        self.html_vars = { "1ere Détermination": ctk.StringVar(), "Coord. définitives": ctk.StringVar() }
        self.global_ref_var = ctk.StringVar(value="SD1234GPS")
        self.ref_entries = []
        self.silh_combos = {}
        
        self.img_folder = ""
        self.image_files = []
        self.image_to_point = {}
        self.current_img_idx = 0
        self.pts_test = ["GPS4", "ST1", "B28000"] 
        
        self.setup_ui()

    def setup_ui(self):
        self.header_frame = ctk.CTkFrame(self, height=60, fg_color="#0F2744", corner_radius=0)
        self.header_frame.pack(fill="x"); self.header_frame.pack_propagate(False)
        self.lbl_header = ctk.CTkLabel(self.header_frame, text="Étape", font=("Segoe UI", 20, "bold"), text_color="#FFFFFF")
        self.lbl_header.pack(side="left", padx=20, pady=15)

        self.container = ctk.CTkFrame(self, fg_color="#EEF2F6")
        self.container.pack(expand=True, fill="both", padx=16, pady=8)
        
        self.step_scroll = ctk.CTkScrollableFrame(self.container, fg_color="transparent")
        self.step_scroll.pack(expand=True, fill="both")

        self.footer_frame = ctk.CTkFrame(self, fg_color="#EEF2F6")
        self.footer_frame.pack(fill="x", padx=16, pady=(0, 12))
        
        foot_inner = ctk.CTkFrame(self.footer_frame, fg_color="#FFFFFF", corner_radius=14, border_width=1, border_color="#D8DEE6")
        foot_inner.pack(fill="x")

        btn_row = ctk.CTkFrame(foot_inner, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=12)
        btn_row.grid_columnconfigure(0, weight=1); btn_row.grid_columnconfigure(1, weight=1)

        self.btn_prev = ctk.CTkButton(btn_row, text="←  Précédent", command=self.prev_step, height=40, fg_color="#FFFFFF", text_color="#0F2744", border_width=1, border_color="#D8DEE6")
        self.btn_next = ctk.CTkButton(btn_row, text="Suivant  →", command=self.next_step, height=40, fg_color="#0F2744", text_color="#FFFFFF")
        self.btn_finish = ctk.CTkButton(btn_row, text="Générer le PDF Final", command=self.generate_test_pdf, height=40, fg_color="#047857", text_color="#FFFFFF")

        self.frames = { 2: self.create_step_2(), 3: self.create_step_3(), 4: self.create_step_4() }
        self.current_step = 2
        self.show_step(2)

    def show_step(self, step):
        for f in self.frames.values(): f.pack_forget()
        self.frames[step].pack(fill="x", expand=True, padx=4, pady=4)
        self.current_step = step

        if step == 2:
            self.lbl_header.configure(text="Étape 2 · Importation HTML")
            self.btn_prev.grid_remove(); self.btn_finish.grid_remove(); self.btn_next.grid(row=0, column=1, sticky="e")
        elif step == 3:
            self.lbl_header.configure(text="Étape 3 · Références")
            self.btn_prev.grid(row=0, column=0, sticky="w"); self.btn_finish.grid_remove(); self.btn_next.grid(row=0, column=1, sticky="e")
        elif step == 4:
            self.lbl_header.configure(text="Étape 4 · Galerie Images")
            self.btn_prev.grid(row=0, column=0, sticky="w"); self.btn_next.grid_remove(); self.btn_finish.grid(row=0, column=1, sticky="e")

    def next_step(self):
        if self.current_step < 4: self.show_step(self.current_step + 1)
    def prev_step(self):
        if self.current_step > 2: self.show_step(self.current_step - 1)

    def create_step_2(self):
        frame = ctk.CTkFrame(self.step_scroll, fg_color="transparent")
        card = ctk.CTkFrame(frame, fg_color="#FFFFFF", corner_radius=14)
        card.pack(fill="x", expand=True, pady=6)
        ctk.CTkLabel(card, text="Import HTML", font=("Segoe UI", 15, "bold")).pack(pady=10)
        for det, var in self.html_vars.items():
            row = ctk.CTkFrame(card, fg_color="#F4F7FA"); row.pack(fill="x", pady=8, padx=20)
            row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(row, text=det, width=160, anchor="w").grid(row=0, column=0, padx=10)
            ctk.CTkEntry(row, textvariable=var, height=38).grid(row=0, column=1, sticky="ew", padx=10, pady=10)
            ctk.CTkButton(row, text="Parcourir", command=lambda v=var: v.set(filedialog.askopenfilename()), width=100, fg_color="#0D7377").grid(row=0, column=2, padx=10)
        return frame

    def create_step_3(self):
        frame = ctk.CTkFrame(self.step_scroll, fg_color="transparent")
        card = ctk.CTkFrame(frame, fg_color="#FFFFFF", corner_radius=14); card.pack(fill="both", expand=True, pady=6)
        
        gf = ctk.CTkFrame(card, fg_color="#F0F9FF"); gf.pack(fill="x", padx=20, pady=10)
        gf.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(gf, text="Référence globale").grid(row=0, column=0, padx=10)
        ctk.CTkEntry(gf, textvariable=self.global_ref_var).grid(row=0, column=1, sticky="ew", padx=10)
        ctk.CTkButton(gf, text="Appliquer", fg_color="#0F2744", command=lambda: [e.delete(0, "end") or e.insert(0, self.global_ref_var.get()) for e in self.ref_entries]).grid(row=0, column=2, padx=10, pady=10)

        sa = ctk.CTkFrame(card, fg_color="#FAFBFC"); sa.pack(fill="both", expand=True, padx=20, pady=10)
        hdr = ctk.CTkFrame(sa, fg_color="#F4F7FA"); hdr.pack(fill="x", pady=5, padx=5)
        hdr.grid_columnconfigure(0, weight=1, minsize=100); hdr.grid_columnconfigure(1, weight=2, minsize=150); hdr.grid_columnconfigure(2, weight=2, minsize=150)
        ctk.CTkLabel(hdr, text="Point", font=("Segoe UI", 13, "bold")).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(hdr, text="Référence", font=("Segoe UI", 13, "bold")).grid(row=0, column=1, sticky="ew")
        ctk.CTkLabel(hdr, text="Silhouette", font=("Segoe UI", 13, "bold")).grid(row=0, column=2, sticky="ew")

        opts = ["", "BORN GPS", "P.F", "Borne"]
        for pt in self.pts_test:
            row = ctk.CTkFrame(sa, fg_color="transparent"); row.pack(fill="x", pady=2, padx=5)
            row.grid_columnconfigure(0, weight=1, minsize=100); row.grid_columnconfigure(1, weight=2, minsize=150); row.grid_columnconfigure(2, weight=2, minsize=150)
            ctk.CTkLabel(row, text=pt).grid(row=0, column=0, sticky="ew")
            ent = ctk.CTkEntry(row); ent.insert(0, "SD1234GPS"); ent.grid(row=0, column=1, sticky="ew", padx=10)
            self.ref_entries.append(ent)
            cmb = ctk.CTkComboBox(row, values=opts, button_color="#0D7377"); cmb.grid(row=0, column=2, sticky="ew", padx=10)
            self.silh_combos[pt] = cmb
        return frame

    def create_step_4(self):
        frame = ctk.CTkFrame(self.step_scroll, fg_color="transparent")
        
        top = ctk.CTkFrame(frame, fg_color="transparent")
        top.pack(fill="x", pady=5)
        ctk.CTkButton(top, text="📂 Sélectionner Dossier Images", fg_color="#0D7377", command=self.load_folder).pack(side="left", padx=10)
        self.lbl_folder = ctk.CTkLabel(top, text="Aucun dossier sélectionné")
        self.lbl_folder.pack(side="left", padx=10)
        
        self.lbl_img_name = ctk.CTkLabel(top, text="", font=("Segoe UI", 16, "bold"), text_color="#0D7377")
        self.lbl_img_name.pack(side="right", padx=20)

        self.gallery_frame = ctk.CTkFrame(frame, fg_color="#FFFFFF", height=300)
        self.gallery_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.lbl_preview = ctk.CTkLabel(self.gallery_frame, text="Veuillez sélectionner un dossier.")
        self.lbl_preview.pack(expand=True)

        controls = ctk.CTkFrame(frame, fg_color="transparent")
        controls.pack(fill="x", side="bottom", pady=10)
        center_dock = ctk.CTkFrame(controls, fg_color="transparent")
        center_dock.pack(expand=True)

        self.btn_prev_img = ctk.CTkButton(center_dock, text="< Précédent", fg_color="#0F2744", command=self.prev_image, state="disabled")
        self.btn_prev_img.pack(side="left", padx=15)
        
        self.cmb_point_assign = ctk.CTkComboBox(center_dock, values=[""], width=200, button_color="#0D7377", command=self.assign_point)
        self.cmb_point_assign.pack(side="left", padx=15)
        
        self.btn_next_img = ctk.CTkButton(center_dock, text="Suivant >", fg_color="#0F2744", command=self.next_image, state="disabled")
        self.btn_next_img.pack(side="right", padx=15)
        return frame

    def load_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.img_folder = folder
            self.lbl_folder.configure(text=os.path.basename(folder))
            self.image_files = [f for f in os.listdir(folder) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            if self.image_files:
                self.image_to_point = {img: "" for img in self.image_files}
                self.current_img_idx = 0
                self.show_image()

    def show_image(self):
        if not self.image_files: return
        img_name = self.image_files[self.current_img_idx]
        img_path = os.path.join(self.img_folder, img_name)
        self.lbl_img_name.configure(text=f"Image {self.current_img_idx + 1}/{len(self.image_files)}: {img_name}")
        
        try:
            img = Image.open(img_path)
            img.thumbnail((500, 300))
            ctk_img = ctk.CTkImage(light_image=img, size=img.size)
            self.lbl_preview.configure(image=ctk_img, text="")
        except:
            self.lbl_preview.configure(image="", text="Erreur d'affichage")

        opts = [""] + self.pts_test
        self.cmb_point_assign.configure(values=opts)
        self.cmb_point_assign.set(self.image_to_point.get(img_name, ""))
        
        self.btn_prev_img.configure(state="normal" if self.current_img_idx > 0 else "disabled")
        self.btn_next_img.configure(state="normal" if self.current_img_idx < len(self.image_files)-1 else "disabled")

    def assign_point(self, val):
        if self.image_files: self.image_to_point[self.image_files[self.current_img_idx]] = val
    def prev_image(self):
        self.current_img_idx -= 1; self.show_image()
    def next_image(self):
        self.current_img_idx += 1; self.show_image()

    def generate_test_pdf(self):
        if not self.image_files:
            messagebox.showerror("Erreur", "SVP, choisissez un dossier d'images!")
            return
            
        test_data = []
        for i, pt in enumerate(self.pts_test):
            ref = self.ref_entries[i].get()
            silh = self.silh_combos[pt].get()
            img_path = ""
            for img, assigned_pt in self.image_to_point.items():
                if assigned_pt == pt:
                    img_path = os.path.join(self.img_folder, img)
                    break
            test_data.append([pt, "12345.67", "98765.43", ref, silh, img_path])

        try:
            pdf = FICHE_SIGNALETIQUE_PDF(determination_type="DEF_NOUVEAUX")
            pdf.add_page()
            pdf.create_table_and_fiches(test_data)
            
            out_pdf = os.path.join(self.img_folder, "FICHE_OFFICIELLE_FINAL.pdf")
            pdf.output(out_pdf)
            os.startfile(out_pdf)
        except Exception as e:
            messagebox.showerror("Erreur PDF", str(e))

if __name__ == "__main__":
    app = TestUIApp()
    app.mainloop()