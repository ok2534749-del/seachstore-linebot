import os

COUNTIES = [
    "臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市",
    "基隆市", "新竹市", "嘉義市",
    "新竹縣", "苗栗縣", "彰化縣", "南投縣", "雲林縣", "嘉義縣",
    "屏東縣", "宜蘭縣", "花蓮縣", "臺東縣", "澎湖縣", "金門縣", "連江縣",
]

_DATA_PATH = os.path.join(os.path.dirname(__file__), "RefData", "CountyCityDistrict.txt")


def _load_regions(path):
    regions = {}
    zipcodes = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            zipcode, city_field, district_field = line.split(",")
            if district_field:
                city, district = city_field, district_field
            else:
                city = next(c for c in COUNTIES if city_field.startswith(c))
                district = city_field[len(city):]
            regions.setdefault(city, set()).add(district)
            zipcodes[(city, district)] = zipcode
    return regions, zipcodes


REGIONS, ZIPCODES = _load_regions(_DATA_PATH)
ALL_DISTRICTS = sorted(
    (d for districts in REGIONS.values() for d in districts), key=len, reverse=True
)
ALL_CITIES = sorted(REGIONS, key=len, reverse=True)


def match_region(text):
    city = next((c for c in ALL_CITIES if c in text or c.replace("臺", "台") in text), None)
    district = next((d for d in ALL_DISTRICTS if d in text), None)

    if district and not city:
        city = next(c for c, districts in REGIONS.items() if district in districts)

    zipcode = ZIPCODES.get((city, district)) if city and district else None
    return city, district, zipcode
