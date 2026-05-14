import math
from io import BytesIO

# ==========================================
# مكتبات الصور والأنترنيت والتحويل الجغرافي
# ==========================================
try:
    from PIL import Image, ImageDraw
    import requests
    from pyproj import Transformer
    MERCHICH_TO_WGS84 = Transformer.from_crs("epsg:26191", "epsg:4326", always_xy=True)
    MODULES_OK = True
except ImportError:
    MODULES_OK = False

# ==========================================
# 2. محرك سحب الخرائط من GOOGLE MAPS
# ==========================================
def get_satellite_map(x_merchich, y_merchich, output_path="map_temp.jpg"):
    if not MODULES_OK: return None
    try:
        lon, lat = MERCHICH_TO_WGS84.transform(x_merchich, y_merchich)
        zoom = 19
        width, height = 450, 300 
        
        def deg2num(lat_deg, lon_deg, zoom):
            lat_rad = math.radians(lat_deg)
            n = 2.0 ** zoom
            xtile = int((lon_deg + 180.0) / 360.0 * n)
            ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
            return (xtile, ytile)

        cx, cy = deg2num(lat, lon, zoom)
        tile_size = 256
        stitched = Image.new('RGB', (tile_size*3, tile_size*3))

        headers = {"User-Agent": "Mozilla/5.0"}
        for i, dx in enumerate([-1, 0, 1]):
            for j, dy in enumerate([-1, 0, 1]):
                tx, ty = cx + dx, cy + dy
                url = f"https://mt1.google.com/vt/lyrs=s&x={tx}&y={ty}&z={zoom}"
                try:
                    r = requests.get(url, headers=headers, timeout=5)
                    if r.status_code == 200:
                        tile = Image.open(BytesIO(r.content))
                        stitched.paste(tile, (i*tile_size, j*tile_size))
                except: pass

        n = 2.0 ** zoom
        x_exact = (lon + 180.0) / 360.0 * n
        y_exact = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
        pixel_x = int((x_exact - (cx - 1)) * tile_size)
        pixel_y = int((y_exact - (cy - 1)) * tile_size)

        left = pixel_x - width//2
        top = pixel_y - height//2
        map_img = stitched.crop((left, top, left+width, top+height))

        draw = ImageDraw.Draw(map_img)
        r = 8
        cx_img, cy_img = width//2, height//2
        draw.ellipse((cx_img-r, cy_img-r, cx_img+r, cy_img+r), fill="#00e5ff", outline="white", width=2)
        draw.ellipse((cx_img-2, cy_img-2, cx_img+2, cy_img+2), fill="white")

        map_img.save(output_path)
        return output_path
    except Exception:
        return None
