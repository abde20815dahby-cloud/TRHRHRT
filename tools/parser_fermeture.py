import os
import re
import urllib.parse

from bs4 import BeautifulSoup, Tag


class TBCParserFermeture:
    @staticmethod
    def extract_fermeture_boucle(html_filepath: str):
        result = {"recap_info": [], "recap_table": [], "loops": []}
        try:
            with open(html_filepath, "r", encoding="utf-8", errors="ignore") as f:
                soup = BeautifulSoup(f, "html.parser")

            # Critical FIX: Windows path %20 decoding for TBC Frames
            frames = soup.find_all("frame")
            for frame in frames:
                src_val = frame.get("src")
                if src_val:
                    src_str = str(src_val)
                    src_decoded = urllib.parse.unquote(src_str)
                    real_path = os.path.normpath(os.path.join(os.path.dirname(html_filepath), src_decoded))

                    if os.path.exists(real_path):
                        with open(real_path, "r", encoding="utf-8", errors="ignore") as f2:
                            soup_temp = BeautifulSoup(f2, "html.parser")
                            if "boucle" in soup_temp.get_text().lower():
                                soup = soup_temp
                                break

            # --- 1. Récapitulatif ---
            summary_div = soup.find("div", id="LoopClosureSummary")
            if summary_div and isinstance(summary_div, Tag):
                tables = summary_div.find_all("table", recursive=False)
                if len(tables) >= 1:
                    for tr in tables[0].find_all("tr", recursive=False):
                        cols = [td.get_text(strip=True) for td in tr.find_all(["td", "th"], recursive=False)]
                        if any(cols):
                            result["recap_info"].append(cols)
                if len(tables) >= 2:
                    for tr in tables[1].find_all("tr", recursive=False):
                        cols = [
                            td.get_text(strip=True).replace("Δ", "d")
                            for td in tr.find_all(["td", "th"], recursive=False)
                        ]
                        if any(cols):
                            result["recap_table"].append(cols)

            # --- 2. Boucles ---
            passed_div = soup.find("div", id="PassedLoops")
            if passed_div and isinstance(passed_div, Tag):
                loop_tables = passed_div.find_all("table", border="1")
                for l_table in loop_tables:
                    loop_data = {"name": "INCONNUE", "vectors": [], "stats": []}
                    title_td = l_table.find("td")
                    if title_td:
                        m = re.search(r"Boucle\s*:\s*(.*)", title_td.get_text(), re.IGNORECASE)
                        if m:
                            loop_data["name"] = m.group(1).strip()

                    inner_table = l_table.find("table", border="0")
                    if inner_table and isinstance(inner_table, Tag):
                        for tr in inner_table.find_all("tr", recursive=False):
                            cols = [
                                td.get_text(strip=True).replace("Δ", "d")
                                for td in tr.find_all(["td", "th"], recursive=False)
                            ]
                            if not any(cols):
                                continue
                            txt_lower = " ".join(cols).lower()
                            if "id de vecteur" in txt_lower:
                                continue
                            elif "-->" in txt_lower or "->" in txt_lower:
                                loop_data["vectors"].append(cols)
                            elif any(x in txt_lower for x in ["longueur", "d3d", "ppm", "dhoriz"]):
                                loop_data["stats"].append(cols)
                    if loop_data["vectors"] or loop_data["stats"]:
                        result["loops"].append(loop_data)
            return result
        except Exception as e:
            print(f"Erreur d'extraction fermeture: {e}")
            return {"recap_info": [], "recap_table": [], "loops": []}
