import re

from PIL import Image, ExifTags


def natural_sort_key(s):
    return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', s)]

def robust_float(text):
    if not text or text.isspace() or '?' in text or 'FIX' in text.upper(): return 0.0
    clean = re.sub(r'[^\d.,-]', '', text)
    if not clean: return 0.0
    if ',' in clean and '.' in clean:
        if clean.rfind(',') > clean.rfind('.'): clean = clean.replace('.', '').replace(',', '.')
        else: clean = clean.replace(',', '')
    else:
        clean = clean.replace(',', '.')
    return float(clean)

def clean_string(text):
    if not text: return ""
    return re.sub(r'[\r\n\t]+', ' ', str(text)).strip()

def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()

def get_exif_date(img_path):
    try:
        img = Image.open(img_path)
        exif = img._getexif()
        if exif:
            for tag, value in exif.items():
                decoded = ExifTags.TAGS.get(tag, tag)
                if decoded == "DateTimeOriginal":
                    d = value.split()[0].split(':')
                    return f"{d[2]}-{d[1]}-{d[0]}"
    except: pass
    return "............."

# دالة حماية النصوص
def safe_txt(txt):
    if txt is None: return ""
    t = str(txt).replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    t = t.replace('Δ', 'd')  # Fix for TBC Delta symbols showing as ?
    return t.encode('latin-1', 'replace').decode('latin-1')
