#!/usr/bin/env python3
"""B2CC Import: Generate XML files and upload via WebDAV (stdlib only)"""
import json, os, sys, time, base64
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom.minidom import parseString
from urllib.request import Request, urlopen
from urllib.error import HTTPError

# Config — read from environment (see ../.env.example and ../SETUP.md).
# This is the v5 B2C Commerce experiment; not required for the core Agentforce demo.
SANDBOX = os.environ.get("B2CC_SANDBOX", "")            # e.g. YOUR-SANDBOX.dx.commercecloud.salesforce.com
BM_USER = os.environ.get("B2CC_BM_USER", "")            # Business Manager user (email)
WEBDAV_KEY = os.environ.get("B2CC_WEBDAV_KEY", "")      # WebDAV access key
CATALOG_JSON = os.environ.get("CATALOG_JSON", os.path.join(os.path.dirname(__file__), "..", "catalog.json"))
if not (SANDBOX and BM_USER and WEBDAV_KEY):
    sys.exit("Missing B2CC_SANDBOX / B2CC_BM_USER / B2CC_WEBDAV_KEY in environment. See SETUP.md (optional B2CC step).")
WEBDAV_BASE = f"https://{SANDBOX}/on/demandware.servlet/webdav/Sites/Impex/src/instance"
AUTH = base64.b64encode(f"{BM_USER}:{WEBDAV_KEY}".encode()).decode()

CAT_MAP = {
    "Womens Ready-to-Wear": "mb-womens-rtw",
    "Mens Ready-to-Wear": "mb-mens-rtw",
    "Bags": "mb-bags",
    "Womens Shoes": "mb-womens-shoes",
    "Mens Shoes": "mb-mens-shoes",
    "Accessories": "mb-accessories",
    "Home": "mb-home",
    "Fragrances": "mb-fragrances",
}

with open(CATALOG_JSON) as f:
    products = json.load(f)
print(f"Loaded {len(products)} products\n")

def pretty_xml(root):
    raw = tostring(root, encoding="unicode")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + '\n'.join(
        parseString(raw).toprettyxml(indent="  ").split('\n')[1:])

def upload(filename, content):
    data = content.encode("utf-8")
    req = Request(f"{WEBDAV_BASE}/{filename}", data=data, method="PUT",
        headers={"Authorization": f"Basic {AUTH}", "Content-Type": "application/xml"})
    try:
        resp = urlopen(req, timeout=30)
        print(f"  ✅ {filename}: HTTP {resp.status}")
        return True
    except HTTPError as e:
        print(f"  ❌ {filename}: HTTP {e.code} — {e.read().decode()[:100]}")
        return False

def delete(filename):
    req = Request(f"{WEBDAV_BASE}/{filename}", method="DELETE",
        headers={"Authorization": f"Basic {AUTH}"})
    try:
        urlopen(req, timeout=15)
    except:
        pass

# Cleanup old test upload
delete("catalog-storefront.xml")

# ============================================================
# FILE 1: catalog-storefront.xml
# ============================================================
print("=== Generating catalog XML ===")
NS = "http://www.demandware.com/xml/impex/catalog/2006-10-31"
root = Element("catalog", xmlns=NS)
root.set("catalog-id", "storefront-catalog-m")
for i, (cat_name, cat_id) in enumerate(sorted(CAT_MAP.items())):
    cat = SubElement(root, "category")
    cat.set("category-id", cat_id)
    dn = SubElement(cat, "display-name")
    dn.set("xml:lang", "x-default")
    dn.text = cat_name
    SubElement(cat, "online-flag").text = "true"
    SubElement(cat, "parent").text = "root"
    SubElement(cat, "position").text = str(i)
for p in products:
    pid = p["code"].lower()
    cat_id = CAT_MAP.get(p["category"], "mb-accessories")
    ca = SubElement(root, "category-assignment")
    ca.set("category-id", cat_id)
    ca.set("product-id", pid)
    SubElement(ca, "primary-flag").text = "true"
upload("catalog-storefront.xml", pretty_xml(root))

# ============================================================
# FILE 2: pricebook-mb.xml
# ============================================================
print("=== Generating price book XML ===")
NS_PB = "http://www.demandware.com/xml/impex/pricebook/2006-10-31"
pb_root = Element("pricebooks", xmlns=NS_PB)
pb = SubElement(pb_root, "pricebook")
hdr = SubElement(pb, "header")
hdr.set("pricebook-id", "maison-beaulieu-eur")
dn = SubElement(hdr, "display-name")
dn.set("xml:lang", "x-default")
dn.text = "Maison Beaulieu EUR"
SubElement(hdr, "currency").text = "EUR"
SubElement(hdr, "online-flag").text = "true"
pt = SubElement(pb, "price-tables")
for p in products:
    pte = SubElement(pt, "price-table")
    pte.set("product-id", p["code"].lower())
    amt = SubElement(pte, "amount")
    amt.set("quantity", "1")
    amt.text = str(float(p.get("price", 0)))
upload("pricebook-mb.xml", pretty_xml(pb_root))

# ============================================================
# FILE 3: product-images.xml
# ============================================================
print("=== Generating product images XML ===")
p_root = Element("catalog", xmlns=NS)
p_root.set("catalog-id", "apparel-m-catalog")
for p in products:
    pid = p["code"].lower()
    img = p.get("imageUrl", "")
    prod = SubElement(p_root, "product")
    prod.set("product-id", pid)
    imgs = SubElement(prod, "images")
    for vt in ["large", "medium", "small", "swatch"]:
        ig = SubElement(imgs, "image-group")
        ig.set("view-type", vt)
        im = SubElement(ig, "image", path=img)
        alt = SubElement(im, "alt")
        alt.set("xml:lang", "x-default")
        alt.text = p["name"]
    ca = SubElement(prod, "custom-attributes")
    a1 = SubElement(ca, "custom-attribute")
    a1.set("attribute-id", "imageUrl")
    a1.text = img
    a2 = SubElement(ca, "custom-attribute")
    a2.set("attribute-id", "category")
    a2.text = p["category"]
upload("product-images.xml", pretty_xml(p_root))

print("\n✅ All done! 3 XML files uploaded to B2CC WebDAV.")
print(f"   → {WEBDAV_BASE}/")
