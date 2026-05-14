import os
import re
from datetime import datetime

from bs4 import BeautifulSoup

from .utils import clean_string, robust_float

_DATE_OCC_RE = re.compile(
    r"\b(\d{1,2}/\d{1,2}/\d{4}\s+\d{1,2}:\d{1,2}:\d{1,2}|\d{1,2}/\d{1,2}/\d{4})\b"
)


def _extract_date_occupation_from_tbc_row(cols_text):
    """Première date/heure lisible dans la ligne HTML (pour fiches PDF)."""
    joined = " ".join(cols_text)
    m = _DATE_OCC_RE.search(joined)
    return m.group(1).strip() if m else ""


def _filter_exclude_rtk_without_ppk(cols_text):
    """
    Logique métier PPK : exclure les lignes dont le contexte indique exclusivement du RTK
    temps réel, sans indicateur de post-traitement (PPK / post-process / RINEX).
    Les lignes sans mention explicite de RTK sont conservées.
    """
    u = " ".join(cols_text).upper()
    compact = u.replace(" ", "").replace("-", "")
    if "PPK" in u or "POSTPROCESS" in compact or "RINEX" in u:
        return False
    if re.search(r"\bRTK\b", u):
        return True
    return False


# ==========================================
# 3. قارئ TBC (المعلومات الثابتة كما طلبت)
# ==========================================
def parse_observation_text(raw_text):
    parsed = []
    lines = raw_text.strip().split('\n')
    patt = r"^(.*?)\s*(\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}|\d{2}:\d{2}:\d{2})\s*(\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}|\d{2}:\d{2}:\d{2})\s*(Statique|Cin[eé]matique|RTK|FastStatic)\s*(.*?)\s*(\d+[.,]\d+)\s*(.*?)\s*(Inconnu|Leica|Trimble|Topcon|Spectra|Unknown|.*?)\s*(.*)$"
    
    for line in lines:
        line = line.strip()
        if not line or line.lower().startswith('id') or line.lower().startswith('royaume'): continue
        
        row = []
        if '\t' in line:
            row = [c.strip() for c in line.split('\t') if c.strip()]
        else:
            m = re.search(patt, line, re.IGNORECASE)
            if m: row = list(m.groups())
            
        if row:
            while len(row) < 9: row.append("")
            
            # --- فرض المعلومات ديالك أوتوماتيكيا ---
            row[6] = "Bottom of antenna mount"
            row[7] = "KOLIDA"
            row[8] = "K7-B"
            
            parsed.append(row[:9])
            
    return parsed


_OBS_LINE_START = re.compile(
    r"^(?P<pt>.+?)\s+(?P<d1>\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}|\d{2}:\d{2}:\d{2})\s+(?P<d2>\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}|\d{2}:\d{2}:\d{2})\s+",
    re.IGNORECASE,
)

_DT_FORMATS = (
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%m/%d/%Y %H:%M:%S",
    "%m/%d/%Y %H:%M",
)


def _try_parse_obs_datetime(s):
    s = (s or "").strip()
    if not s:
        return None
    for fmt in _DT_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    if re.fullmatch(r"\d{1,2}:\d{1,2}:\d{1,2}", s):
        try:
            return datetime.strptime(f"01/01/2000 {s}", "%d/%m/%Y %H:%M:%S")
        except ValueError:
            return None
    return None


def _minutes_from_begin_end(debut, fin):
    """Duration in minutes from Début/Fin cells, or from a single duration token."""
    a = _try_parse_obs_datetime(debut)
    b = _try_parse_obs_datetime(fin)
    if a and b:
        delta = (b - a).total_seconds() / 60.0
        if delta >= 0:
            return delta
    d = _duration_text_to_minutes(debut)
    if d is not None:
        return d
    return _duration_text_to_minutes(fin)


_TBC_PASTE_DT = "%d/%m/%Y %H:%M:%S"
_TBC_PASTE_DT_SHORT = "%d/%m/%Y %H:%M"


def _parse_tbc_paste_datetime(s):
    s = (s or "").strip()
    if not s:
        return None
    for fmt in (_TBC_PASTE_DT, _TBC_PASTE_DT_SHORT):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _hms_token_total_minutes(s):
    """Pure HH:MM:SS (no date) → total minutes."""
    s = (s or "").strip()
    m = re.fullmatch(r"(\d{1,2}):(\d{1,2}):(\d{1,2})", s)
    if not m:
        return None
    h, mi, sec = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return h * 60 + mi + sec / 60.0


def parse_tbc_observation_paste_tab(raw_text):
    """
    Tab-separated grid copied from TBC (Table d'occupation / observations).

    Column 0: Point ID. Column 1: Début (also used as Date d'occupation for PDFs).

    If a later column is ``HH:MM:SS`` without a date, it is treated as a **duration** (example 1).
    Otherwise ``Fin`` is column 2 and duration = Fin − Début in minutes (example 2).

    Returns ``dict[point_id, {"minutes": float, "date_occupation": str}]``.
    """
    out = {}
    if not raw_text or not str(raw_text).strip():
        return out
    for raw_line in raw_text.splitlines():
        line = raw_line.rstrip("\r\n")
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("\t")]
        if len(parts) < 3:
            continue
        pt = clean_string(parts[0])
        if not pt:
            continue
        low0 = pt.lower()
        if low0 in ("point", "id", "station", "sommet") or low0.startswith("point "):
            continue
        debut_str = parts[1].strip()
        if not debut_str:
            continue
        debut_dt = _parse_tbc_paste_datetime(debut_str)
        fin_dt = _parse_tbc_paste_datetime(parts[2].strip()) if len(parts) > 2 else None
        minutes = None
        for j in range(3, min(len(parts), 12)):
            tok = parts[j].strip()
            if not tok or "/" in tok:
                continue
            hm = _hms_token_total_minutes(tok)
            if hm is not None:
                minutes = hm
                break
        if minutes is None and debut_dt and fin_dt:
            minutes = max(0.0, (fin_dt - debut_dt).total_seconds() / 60.0)
        if minutes is None:
            continue
        out[pt] = {"minutes": float(minutes), "date_occupation": debut_str}
    return out


def observation_point_minutes_map(raw_text):
    """
    Build point name -> duration (minutes) from a Rapport d'observations export.
    Uses tabular Début/Fin columns or the same loose line pattern as ``parse_observation_text``.
    """
    out = {}
    if not raw_text or not str(raw_text).strip():
        return out
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or line.lower().startswith("id") or line.lower().startswith("royaume"):
            continue
        if "\t" in line:
            parts = [c.strip() for c in line.split("\t") if c.strip()]
            if len(parts) < 2:
                continue
            pt = clean_string(parts[0])
            if not pt or pt.lower() in ("point", "id", "station"):
                continue
            mins = None
            if len(parts) >= 3:
                mins = _minutes_from_begin_end(parts[1], parts[2])
            if mins is None:
                for extra in parts[1:]:
                    mins = _duration_text_to_minutes(extra)
                    if mins is not None:
                        break
            if mins is not None:
                out[pt] = mins
            continue
        m = _OBS_LINE_START.match(line)
        if m:
            pt = clean_string(m.group("pt").strip())
            if pt:
                mins = _minutes_from_begin_end(m.group("d1"), m.group("d2"))
                if mins is not None:
                    out[pt] = mins
            continue
        if re.search(r"\d{1,2}:\d{1,2}:\d{1,2}", line):
            parts = re.split(r"\s{2,}|\t", line)
            parts = [p.strip() for p in parts if p.strip()]
            if len(parts) >= 2:
                pt = clean_string(parts[0])
                if pt and not pt.lower().startswith("point"):
                    mins = None
                    if len(parts) >= 3:
                        mins = _minutes_from_begin_end(parts[1], parts[2])
                    if mins is None:
                        for extra in parts[1:]:
                            mins = _duration_text_to_minutes(extra)
                            if mins is not None:
                                break
                    if mins is not None:
                        out[pt] = mins
    return out


def _duration_text_to_minutes(text):
    """Convert a TBC-style duration cell to minutes (float), or None if unknown."""
    if text is None:
        return None
    s = str(text).strip()
    if not s or s in ("-", "—", "n/a", "na"):
        return None
    low = s.lower().replace(",", ".")

    m = re.search(
        r"(?P<h>\d+)\s*:\s*(?P<m>\d+)\s*:\s*(?P<sec>\d+(?:\.\d+)?)",
        low,
    )
    if m:
        return int(m.group("h")) * 60 + int(m.group("m")) + float(m.group("sec")) / 60.0

    m = re.search(r"(\d+)\s*h\s*(\d+)\s*m", low)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))

    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:min|minutes)\b", low)
    if m:
        return float(m.group(1))

    m = re.search(r"(\d+)\s*'\s*(\d+)\s*''", low)
    if m:
        return int(m.group(1)) + int(m.group(2)) / 60.0

    if re.fullmatch(r"\d+(?:\.\d+)?", low):
        val = float(low)
        if val <= 48:
            return val
        return None

    return None


class TBCParser:
    @staticmethod
    def _load_tbc_soup(html_filepath):
        with open(html_filepath, "r", encoding="utf-8", errors="ignore") as file:
            soup = BeautifulSoup(file, "html.parser")
        frames = soup.find_all("frame")
        if frames:
            for frame in frames:
                src = frame.get("src")
                if src and ("Body" in frame.get("name", "") or "html" in src):
                    base_dir = os.path.dirname(html_filepath)
                    real_html_path = os.path.normpath(os.path.join(base_dir, src))
                    if os.path.exists(real_html_path):
                        with open(real_html_path, "r", encoding="utf-8", errors="ignore") as real_file:
                            soup = BeautifulSoup(real_file, "html.parser")
        return soup

    _RE_GRID_AJUST = re.compile(r"Coordonnées\s+de\s+grille\s+ajustées", re.I)
    _RE_COMP_CTRL = re.compile(r"Comparaisons\s+des\s+coordonnées\s+de\s+contrôle", re.I)
    _RE_CTRL_CONSTRAINTS = re.compile(r"Contraintes\s+des\s+points\s+de\s+contrôle", re.I)

    @staticmethod
    def _table_rows_from_element(table):
        """Return list of rows (list of cell strings) from a BeautifulSoup ``<table>``."""
        if table is None:
            return []
        out = []
        for tr in table.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            if cells and any(c.strip() for c in cells):
                out.append(cells)
        return out

    @staticmethod
    def _first_table_after_label_regex(soup, label_re):
        """
        Find ``label_re`` in serialized HTML, then parse the first ``<table>`` that follows.
        TBC exports often wrap headings in nested tags; slicing the HTML is more reliable than sibling walks.
        """
        if soup is None or label_re is None:
            return []
        try:
            html = str(soup)
        except Exception:
            return []
        m = label_re.search(html)
        if not m:
            return []
        sub = html[m.end() : m.end() + 900000]
        lp = sub.lower().find("<table")
        if lp < 0:
            return []
        frag = sub[lp:]
        try:
            inner = BeautifulSoup(frag, "html.parser")
        except Exception:
            return []
        table = inner.find("table")
        if not table:
            return []
        return TBCParser._table_rows_from_element(table)

    @staticmethod
    def _trim_grille_ajustee_rows(rows):
        """
        Keep only the first 7 columns (ID de point, Abscisse, Abscisse Erreur, Nord,
        Nord Erreur, Altitude, Altitude Erreur). Drops the trailing ``Contrainte`` column
        from TBC \"Coordonnées de grille ajustées\" exports (usually the 8th column).
        """
        if not rows:
            return []
        return [list(r[:7]) for r in rows]

    @staticmethod
    def extract_precision_tables(html_filepath):
        """
        Extract optional precision / error tables from a TBC HTML report.

        Returns a dict with keys ``grille_ajustee``, ``comparaisons``, ``contraintes``
        (each a list of rows; each row is a list of cell strings). Empty lists if not found.

        ``grille_ajustee`` rows are trimmed to **7** columns (``Contrainte`` is omitted).
        """
        empty = {"grille_ajustee": [], "comparaisons": [], "contraintes": []}
        if not html_filepath or not os.path.exists(html_filepath):
            return dict(empty)
        try:
            soup = TBCParser._load_tbc_soup(html_filepath)
        except (OSError, ValueError, TypeError):
            return dict(empty)
        raw_grid = TBCParser._first_table_after_label_regex(soup, TBCParser._RE_GRID_AJUST)
        return {
            "grille_ajustee": TBCParser._trim_grille_ajustee_rows(raw_grid),
            "comparaisons": TBCParser._first_table_after_label_regex(soup, TBCParser._RE_COMP_CTRL),
            "contraintes": TBCParser._first_table_after_label_regex(soup, TBCParser._RE_CTRL_CONSTRAINTS),
        }

    @staticmethod
    def parse_occupation_minutes_by_point(html_filepath):
        """
        Parse a \"Table d'occupation\" / occupation-style table: point id -> duration in minutes.
        Used to exclude nouveau points with occupation < 10 minutes from fiches / nouveau column.
        """
        out = {}
        if not html_filepath or not os.path.exists(html_filepath):
            return out
        try:
            soup = TBCParser._load_tbc_soup(html_filepath)
        except (OSError, ValueError):
            return out

        for table in soup.find_all("table"):
            rows = table.find_all("tr")
            if len(rows) < 2:
                continue
            heads = [c.get_text(strip=True).lower() for c in rows[0].find_all(["td", "th"])]
            if not heads:
                continue
            joined = " ".join(heads)
            if "occup" not in joined and "dur" not in joined and "duration" not in joined:
                continue

            pt_i, dur_i = None, None
            for i, h in enumerate(heads):
                if dur_i is None and any(
                    k in h for k in ("durée", "duree", "duration", "occupation", "temps", "time")
                ):
                    dur_i = i
                if pt_i is None and any(
                    k in h for k in ("point", "sommet", "station", "id", "name", "nom")
                ):
                    pt_i = i
            if dur_i is None:
                dur_i = len(heads) - 1
            if pt_i is None:
                pt_i = 0

            for row in rows[1:]:
                cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
                if len(cells) <= max(pt_i, dur_i):
                    continue
                pt = clean_string(cells[pt_i])
                if not pt or pt.lower().startswith("point"):
                    continue
                mins = _duration_text_to_minutes(cells[dur_i])
                if mins is not None:
                    out[pt] = mins
        return out

    @staticmethod
    def extract_coordinates(html_filepath):
        extracted_points = []
        try:
            soup = TBCParser._load_tbc_soup(html_filepath)
            tables = soup.find_all('table')
            seen_points = set()
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cols = row.find_all(['td', 'th'])
                    cols_text = [col.get_text(strip=True) for col in cols]
                    if len(cols_text) >= 4: 
                        pt_name = clean_string(cols_text[0])
                        if not pt_name or "Point" in pt_name: continue
                        try:
                            col1, col2, col3 = cols_text[1], cols_text[2], cols_text[3]
                            x_float = robust_float(col1)
                            try: val2 = robust_float(col2)
                            except: val2 = None 
                            if val2 is not None and val2 > 100000:
                                y_float = val2
                                sx_str = cols_text[3] if len(cols_text) > 3 else "0.01"
                                sy_str = cols_text[4] if len(cols_text) > 4 else "0.01"
                            else:
                                sx_str = col2
                                y_float = robust_float(col3) 
                                sy_str = cols_text[4] if len(cols_text) > 4 else "0.01"
                            if 100000 <= x_float <= 999999 and 100000 <= y_float <= 999999:
                                x_val = f"{x_float:.2f}".replace('.', ',')
                                y_val = f"{y_float:.2f}".replace('.', ',')
                                def parse_error(val_str):
                                    if '?' in val_str or 'FIX' in val_str.upper(): return "0,00", True
                                    try: return f"{robust_float(val_str):.2f}".replace('.', ','), False
                                    except: return "0,01", False
                                sx_val, is_fixed_x = parse_error(sx_str)
                                sy_val, is_fixed_y = parse_error(sy_str)
                                if is_fixed_x or is_fixed_y:
                                    p_ancien, p_nouveau, sx_val, sy_val = pt_name, "", "0,00", "0,00"
                                else:
                                    p_ancien, p_nouveau = "", pt_name
                                if _filter_exclude_rtk_without_ppk(cols_text):
                                    continue
                                if pt_name not in seen_points:
                                    seen_points.add(pt_name)
                                    date_occ = _extract_date_occupation_from_tbc_row(cols_text)
                                    extracted_points.append(
                                        (
                                            clean_string(p_ancien),
                                            clean_string(p_nouveau),
                                            clean_string(x_val),
                                            clean_string(y_val),
                                            clean_string(sx_val),
                                            clean_string(sy_val),
                                            clean_string(date_occ),
                                        )
                                    )
                        except ValueError:
                            continue
            extracted_points.sort(key=lambda x: (x[0] == "", x[0] or x[1]))
            
            text_lower = soup.get_text().lower()
            has_nouveaux = any(p[1] != "" for p in extracted_points)
            if re.search(r'2[eè]me|deuxi[eè]me', text_lower): det_type = "2eme Détermination"
            elif re.search(r'3[eè]me|troisi[eè]me', text_lower): det_type = "3eme Détermination"
            elif re.search(r'd[eé]finitives?', text_lower) and not has_nouveaux: det_type = "Coord. définitives"
            else: det_type = "1ere Détermination" if has_nouveaux else "Coord. définitives"

            return extracted_points, det_type
        except Exception:
            return [], "1ere Détermination"
