"""Builds the Graber roller shades and Graber solar shades products.

Source: Graber Roller & Solar Shades US price guide (Designer list, November 2026), read with
pdftotext for the price grids and the color lists. The maximum size tables in that guide are
pictures, so their numbers are typed in below (FABRICS), checked by eye against the PDF pages.
Swatches come from swatch-index.csv and its pictures (graberblinds.com/free-swatches).

Usage: python3 graber-roller-solar-shades.py <price-list.pdf> <swatch folder> <photos folder>
  <photos folder> holds roller-shades/ and solar-shades/.
Writes scripts/graber_products/out/graber-roller-shades.json and graber-solar-shades.json
({"product": ..., "grids": ...}), swatches into src/assets/img/graber/roller/ and solar/,
and photos into src/assets/img/windows/.

Online scope (customers measure and install themselves):
  - Lift: UltraLite cordless lift ($137 list surcharge at every width), with its maximum height
    by width band for each fabric (guide pages 12 to 19, "No valance" row), or the continuous
    beaded chain loop (no charge), with its maximum width and height for each fabric (pages 20
    to 22, the smaller of the "No valance" and "4in fascia" columns, so a fascia always fits).
  - Top: no valance with standard or reverse roll (no charge), or a 4" aluminum fascia in one of
    Graber's five fascia colors ($133 to 48" wide, $199 to 84", $329 wider). The fascia is left
    off Flock BO and Flock LF, where the fascia's cordless limits are smaller than the shade's.
  - Up to 120" wide and 120" tall, and no wider than the fabric (so no seams or railroading).
Left out: UltraLite Dual, Cordless (non UltraLite), Smart Pull, motors, cassettes, contour and
flat valances, 3" fascia, scallops and trims, dual shades, seaming, railroading, side channels.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pdf, swdir, photodir = sys.argv[1:4]
MAX_W, MAX_H = 120, 120
def text(first, last):
    return subprocess.run(["pdftotext", "-layout", "-f", str(first), "-l", str(last), pdf, "-"], capture_output=True, text=True, check=True).stdout

# ---------------------------------------------------------------------------------------------
# Fabrics. Fields: label, price-list fabric name, price group, light level, usable fabric width,
# colors (None = every color the price list gives that fabric), UltraLite cordless bands
# "from-to:tallest", chain loop max "W x H", and fascia (False where it is not offered).
R = "roller"; S = "solar"
FABRICS = [
 # Roller, price group RA to RH (pages 12 to 16 cordless, 20 to 22 loop).
 (R, "aberdeen-bo", "Aberdeen blackout", "Aberdeen BO", "RG", "Blackout", 92, None, "13-15.875:52 16-25.875:128 26-75.875:140 76-91:113", "92x144"),
 (R, "aberdeen-lf", "Aberdeen light filtering", "Aberdeen LF", "RC", "Light Filtering", 92, None, "13-17.875:80 18-83.875:144 84-92.375:77", "92x144"),
 (R, "arboretum-bo", "Arboretum blackout", "Arboretum BO", "RE", "Blackout", 91.75, None, "13-17.875:37 18-28.875:88 29-45.875:99 46-63.875:110 64-79.875:106 80-91.75:117", "92x144"),
 (R, "arboretum-lf", "Arboretum light filtering", "Arboretum LF", "RC", "Light Filtering", 91.75, None, "14-20.875:53 21-29.875:143 30-37.875:111 38-65.875:134 66-79.875:110 80-91.75:123", "92x144"),
 (R, "barathea-bo", "Barathea blackout", "Barathea", "RE", "Blackout", 107, ["Perfect Black", "Riverbed Brown"], "12-15.875:40 16-23.875:112 24-59.875:124 60-89.875:96 90-105:80", "107x143"),
 (R, "barathea-lf", "Barathea light filtering", "Barathea", "RE", "Light Filtering", 107, ["Astral Fog", "Barnwood Beige", "Seaside"], "12-15.875:40 16-23.875:112 24-59.875:124 60-89.875:96 90-105:80", "107x143"),
 (R, "bravado-bo", "Bravado blackout", "Bravado BO", "RC", "Blackout", 108.25, None, "13-20.875:35 21-36.875:82 37-63.875:94 64-84.875:101 85-106.875:82 107-108.25:56", "108x144"),
 (R, "bravado-lf", "Bravado light filtering", "Bravado LF", "RC", "Light Filtering", 108.25, None, "14-19.875:56 20-29.875:144 30-32.875:129 33-50.875:143 51-58.875:121 59-67.875:128 68-81.875:111 82-95.875:125 96-108.25:114", "109x144"),
 (R, "canyon-ridge-bo", "Canyon Ridge blackout", "Canyon Ridge BO", "RD", "Blackout", 92, None, "13-15.875:52 16-25.875:128 26-75.875:140 76-91:113", "92x144"),
 (R, "canyon-ridge-lf", "Canyon Ridge light filtering", "Canyon Ridge LF", "RC", "Light Filtering", 92, None, "13-17.875:88 18-91.875:144", "92x144"),
 (R, "cloud-frost", "Cloud Frost", "Cloud Frost", "RE", "Light Filtering", 120, ["Creamy Mocha", "Fading Nimbus", "Shell"], "13-15.875:32 16-101.875:144 102-115.875:76 116-119:53", "119x144"),
 (R, "cloud-frost-ss", "Cloud Frost (Sea Stone)", "Cloud Frost", "RE", "Light Filtering", 120, ["Sea Stone"], "13-15.875:72 16-65.875:144 66-99.875:130 100-111.875:108 112-119:58", "119x144"),
 (R, "conservancy-bo", "Conservancy blackout", "Conservancy BO", "RG", "Blackout", 115, None, "13-25.875:33 26-45.875:92 46-67.875:102 68-91.875:80 92-101:40", "110x130"),
 (R, "conservancy-lf", "Conservancy light filtering", "Conservancy LF", "RF", "Light Filtering", 115, None, "14-19.875:56 20-31.875:142 32-37.875:118 38-63.875:119 64-89.875:109 90-99:100", "115x144"),
 (R, "consummate-silk", "Consummate Silk", "Consummate Silk", "RH", "Blackout", 77.25, None, "13-18.875:35 19-23.875:101 24-27.875:85 28-34.875:120 35-50.875:98 51-61.875:128 62-68.875:115 69-75.875:104 76-78.75:124", "79x144"),
 (R, "debonair", "Debonair", "Debonair", "RE", "Light Filtering", 106, ["Cracked Dirt", "River Bottom", "Spice Cake"], "12-17.875:68 18-67.875:144 68-73.875:132 74-99.875:144 100-105:104", "106x144"),
 (R, "debonair-nw", "Debonair (Natural White)", "Debonair", "RE", "Light Filtering", 106, ["Natural White"], "14-19.875:52 20-27.875:136 28-32.875:119 33-46.875:144 47-62.875:126 63-74.875:110 75-90.875:129 91-99.875:121 100-106:114", "106x144"),
 (R, "delphine-bo", "Delphine blackout", "Delphine BO", "RE", "Blackout", 108, None, "13-17.875:35 18-22.875:98 23-26.875:81 27-34.875:114 35-42.875:92 43-47.875:107 48-60.875:121 61-70.875:104 71-83.875:111 84-108.25:86", "109x144"),
 (R, "delphine-lf", "Delphine light filtering", "Delphine LF", "RD", "Light Filtering", 108, None, "14-20.875:58 21-32.875:144 33-37.875:122 38-55.875:143 56-62.875:125 63-71.875:134 72-76.875:124 77-89.875:110 90-108.25:125", "108x144"),
 (R, "destin-bo", "Destin blackout", "Destin BO", "RG", "Blackout", 114, None, "13-17.875:35 18-22.875:98 23-26.875:81 27-34.875:114 35-42.875:92 43-47.875:107 48-60.875:121 61-70.875:104 71-83.875:111 84-108.875:74 109-112.875:68", "113x144"),
 (R, "emerson", "Emerson", "Emerson", "RH", "Blackout", 118, None, "13-17.875:35 18-20.875:108 21-26.875:81 27-36.875:107 37-47.875:94 48-57.875:124 58-71.875:101 72-79.875:117 80-84.875:107 85-96.875:89 97-108.875:76 109-112.875:76 113-117.25:58", "117x126"),
 (R, "emporium", "Emporium", "Emporium", "RC", "Light Filtering", 95.125, None, "13-18.875:42 19-25.875:108 26-29.875:99 30-39.875:127 40-54.875:106 55-65.875:134 66-78.875:119 79-90.875:103 91-95.5:119", "96x144"),
 (R, "essential", "Essential", "Essential", "RA", "Blackout", 69.875, None, "13-18.875:31 19-27.875:73 28-36.875:91 37-45.875:75 46-60.875:98 61-67.875:97 68-69.875:85", "70x144"),
 (R, "flock-bo", "Flock blackout", "Flock BO", "RG", "Blackout", 110, None, "13-13.875:48 14-19.875:108 20-49.875:128 50-77.875:92 78-99.875:70 100-108:59", "106x131", False),
 (R, "flock-lf", "Flock light filtering", "Flock LF", "RE", "Light Filtering", 110, None, "13-13.875:68 14-43.875:138 44-61.875:128 62-81.875:100 82-103.875:76 104-108:56", "108x129", False),
 (R, "fresco-bo", "Fresco blackout", "Fresco BO", "RE", "Blackout", 116, None, "12-17.875:44 18-73.875:132 74-85.875:112 86-103.875:116 104-113.875:84 114-115:40", "116x144"),
 (R, "fresco-lf", "Fresco light filtering", "Fresco LF", "RD", "Light Filtering", 116, None, "14-19.875:76 20-81.875:144 82-95.875:128 96-115:100", "116x144"),
 (R, "harmony", "Harmony", "Harmony", "RD", "Light Filtering", 119.125, None, "14-20.875:55 21-31.875:142 32-38.875:113 39-64.875:136 65-85.875:106 86-116.875:119 117-119.25:72", "119x144"),
 (R, "inkblot", "Inkblot", "Inkblot", "RE", "Light Filtering", 120, None, "13-17.875:72 18-77.875:144 78-113.875:140 114-118:104", "119x144"),
 (R, "manifest-bo", "Manifest blackout", "Manifest BO", "RG", "Blackout", 92.5, None, "13-18.875:39 19-30.875:95 31-58.875:104 59-81.875:116 82-91.75:104", "92x144"),
 (R, "manifest-lf", "Manifest light filtering", "Manifest LF", "RF", "Light Filtering", 92.5, None, "15-20.875:69 21-22.875:96 23-42.875:144 43-43.875:141 44-88.875:144 89-91.75:131", "92x144"),
 (R, "maritime-bo", "Maritime blackout", "Maritime BO", "RE", "Blackout", 114.75, ["Alabaster", "Barnwood Beige", "Halogen", "Inkwell", "Patchwork Denim", "Turmoil"], "12-17.875:52 18-81.875:144 82-95.875:120 96-105.875:136 106-111.875:104 112-113.875:80", "115x144"),
 (R, "maritime-bo-ap", "Maritime blackout (Aubergine, Pistachio Frost)", "Maritime BO", "RE", "Blackout", 75.125, ["Aubergine", "Pistachio Frost"], "12-17.875:52 18-74.875:144", "75x144"),
 (R, "maritime-lf", "Maritime light filtering", "Maritime LF", "RC", "Light Filtering", 114.75, ["Alabaster", "Barnwood Beige", "Halogen", "Inkwell", "Patchwork Denim", "Turmoil"], "14-19.875:72 20-113.875:144", "115x144"),
 (R, "maritime-lf-ap", "Maritime light filtering (Aubergine, Pistachio Frost)", "Maritime LF", "RC", "Light Filtering", 75.125, ["Aubergine", "Pistachio Frost"], "14-19.875:72 20-74.875:144", "75x144"),
 (R, "masonry", "Masonry", "Masonry", "RE", "Light Filtering", 107.875, None, "12-15.875:44 16-23.875:116 24-57.875:128 58-87.875:100 88-97.875:84 98-106:72", "107x144"),
 (R, "mayfair", "Mayfair", "Mayfair", "RE", "Sheer", 107, None, "15-16.875:105 17-20.875:78 21-22.875:110 23-81.875:144 82-88.875:130 89-95.875:119 96-101.875:140 102-107:130", "107x144"),
 (R, "paving-stone", "Paving Stone", "Paving Stone", "RE", "Blackout", 117, None, "13-13.875:44 14-23.875:100 24-85.875:108 86-103.875:76 104-109.875:68", "115x144"),
 (R, "providence-bo", "Providence blackout", "Providence BO", "RG", "Blackout", 115, None, "13-25.875:32 26-44.875:88 45-65.875:98 66-81.875:99 82-103.875:28", "109x124"),
 (R, "providence-lf", "Providence light filtering", "Providence LF", "RF", "Light Filtering", 115, None, "14-19.875:46 20-22.875:115 23-28.875:132 29-33.875:109 34-48.875:132 49-52.875:120 53-61.875:101 62-75.875:106 76-83.875:94 84-108.875:32", "115x144"),
 (R, "regent", "Regent", "Regent", "RD", "Sheer", 114.75, None, "14-20.875:64 21-40.875:133 41-66.875:139 67-92.875:119 93-114.875:99", "115x144"),
 (R, "riverbend", "Riverbend", "Riverbend", "RD", "Light Filtering", 71.5, ["Planetary Blue", "Sediment", "Twill", "Wild Rabbit"], "12-17.875:32 18-69:144", "70x144"),
 (R, "riverbend-kn", "Riverbend (Khaki, Natural)", "Riverbend", "RD", "Light Filtering", 71.5, ["Khaki", "Natural"], "13-20.875:43 21-32.875:104 33-61.875:112 62-71.5:99", "70x144"),
 (R, "sahara-ridge", "Sahara Ridge", "Sahara Ridge", "RC", "Light Filtering", 106, None, "13-15.875:68 16-63.875:144 64-91.875:128 92-103.875:100 104-106:80", "106x144"),
 (R, "sheffield", "Sheffield", "Sheffield", "RD", "Light Filtering", 108, None, "14-19.875:54 20-30.875:137 31-37.875:114 38-59.875:124 60-83.875:111 84-107.5:114", "108x144"),
 (R, "spring-bloom", "Spring Bloom", "Spring Bloom", "RE", "Light Filtering", 92, None, "13-17.875:80 18-87.875:144", "92x144"),
 (R, "tattered-husk-bo", "Tattered Husk blackout", "Tattered Husk BO", "RF", "Blackout", 111, None, "13-13.875:48 14-87.875:112 88-109:74", "109x135"),
 (R, "tattered-husk-lf", "Tattered Husk light filtering", "Tattered Husk LF", "RE", "Light Filtering", 109, None, "13-15.875:40 16-75.875:144 76-91.875:128 92-107.875:112", "108x144"),
 (R, "terrain", "Terrain", "Terrain", "RC", "Light Filtering", 106, None, "13-15.875:72 16-67.875:144 68-97.875:140 98-106:108", "106x144"),
 (R, "thesis", "Thesis", "Thesis", "RG", "Blackout", 69.5, ["Bluebook White", "Dusky Titanium", "Macho Macchiato", "Oxford Blue"], "13-18.875:51 19-26.875:136 27-36.875:121 37-63.875:122 64-69.5:121", "70x144"),
 (R, "thesis-bcp", "Thesis (Birch Bark, Chocolate Java, Perfect Beige)", "Thesis", "RG", "Blackout", 69.5, ["Birch Bark", "Chocolate Java", "Perfect Beige"], "12-15.875:52 16-25.875:120 26-69:136", "70x144"),
 (R, "tuvalu", "Tuvalu", "Tuvalu", "RF", "Sheer", 106, None, "14-20.875:62 21-34.875:144 35-39.875:123 40-58.875:144 59-66.875:127 67-75.875:135 76-82.875:122 83-96.875:107 97-106:123", "106x144"),
 (R, "vancouver", "Vancouver", "Vancouver", "RG", "Light Filtering", 110.75, None, "14-22.875:50 23-33.875:121 34-64.875:130 65-94.875:108 95-113.875:106", "114x144"),
 (R, "velleity", "Velleity", "Velleity", "RG", "Blackout", 110.25, None, "12-15.875:48 16-25.875:120 26-67.875:132 68-93.875:112 94-107.875:100 108-114:56", "116x141"),
 (R, "wayfinder", "Wayfinder", "Wayfinder", "RE", "Light Filtering", 106, None, "14-19.875:76 20-105:144", "106x144"),
 (R, "whitcomb", "Whitcomb", "Whitcomb", "RC", "Light Filtering", 107.5, None, "12-17.875:24 18-101.875:144 102-105:104", "106x144"),
 (R, "whitehall", "Whitehall", "Whitehall", "RE", "Blackout", 120, None, "13-18.875:42 19-29.875:98 30-42.875:117 43-68.875:106 69-90.875:104 91-110.875:99 111-117.25:49", "117x144"),
 (R, "whittaker-bo", "Whittaker blackout", "Whittaker BO", "RH", "Blackout", 113.375, None, "13-17.875:34 18-26.875:79 27-46.875:93 47-87.875:100 88-103.875:83 104-112.875:53", "113x130"),
 # Solar, price group SA to SF (pages 17 to 19 cordless, 20 to 22 loop). Light level = openness.
 (S, "bradley", "Bradley", "Bradley", "SE", 8, 96, None, "17-36.875:68 37-51.875:83 52-68.875:84 69-81.875:88 82-96:71", "96x144"),
 (S, "broadcast", "Broadcast", "Broadcast", "SA", 1, 116, None, "17-30.875:53 31-39.875:61 40-58.875:70 59-83.875:71 84-95.875:55 96-115.875:31", "116x120"),  # 53: the fascia row (no valance allows 54)
 (S, "chronicles", "Chronicles", "Chronicles", "SC", 4, 96, None, "13-26.875:32 27-46.875:89 47-67.875:95 68-84.875:96 85-96:92", "96x144"),
 (S, "complex", "Complex", "Complex", "SB", 5, 96, None, "17-41.875:82 42-54.875:109 55-89.875:86 90-96:59", "96x144"),
 (S, "earth-synergy", "Earth Synergy", "Earth Synergy", "SF", 5, 116, None, "13-21.875:35 22-34.875:84 35-50.875:95 51-74.875:105 75-98.875:98 99-116:68", "116x144"),
 (S, "ecoencore", "EcoEncore", "EcoEncore", "SF", 5, 99.5, None, "14-15.875:54 16-19.875:62 20-21.875:86 22-85.875:125 86-99.625:108", "99x144"),
 (S, "ellington-1", "Ellington 1%", "Ellington 1%", "SB", 1, 124, None, "17-25.875:67 26-42.875:82 43-48.875:103 49-55.875:94 56-63.875:81 64-68.875:99 69-77.875:86 78-85.875:100 86-92.875:87 93-102.875:67 103-108.875:53 109-117.875:34 118-124:16", "124x144"),
 (S, "ellington-3", "Ellington 3%", "Ellington 3%", "SB", 3, 124, None, "13-22.875:33 23-34.875:76 35-61.875:89 62-74.875:98 75-102.875:82 103-120.875:28", "124x144"),
 (S, "ellington-5", "Ellington 5%", "Ellington 5%", "SB", 5, 124, None, "13-17.875:34 18-21.875:101 22-26.875:79 27-34.875:112 35-41.875:93 42-47.875:105 48-58.875:118 59-69.875:103 70-75.875:121 76-83.875:108 84-106.875:80 107-110.875:69 111-117.875:42", "124x144"),
 (S, "enviroinfusion", "EnviroINFUSION", "EnviroINFUSION", "SF", 5, 114.75, None, "14-20.875:56 21-33.875:144 34-39.875:120 40-57.875:144 58-69.875:141 70-78.875:126 79-91.875:107 92-98.875:134 99-114.875:125", "115x144"),
 (S, "exposition", "Exposition", "Exposition", "SC", 8, 96, None, "17-24.875:74 25-38.875:88 39-55.875:100 56-71.875:93 72-96:77", "96x144"),
 (S, "guildhall", "Guildhall", "Guildhall", "SD", 5, 96, None, "17-43.875:64 44-62.875:80 63-76.875:84 77-91:82", "96x144"),
 (S, "harmonics", "Harmonics", "Harmonics", "SF", 5, 114.75, None, "13-17.875:35 18-27.875:88 28-49.875:99 50-69.875:115 70-89.875:103 90-109.875:90 110-114.875:57", "115x144"),
 (S, "livewell", "LiveWell", "LiveWell", "SF", 2, 95.125, None, "17-39.875:69 40-53.875:94 54-70.875:84 71-89.875:87 90-95.25:75", "95x144"),
 (S, "merit", "Merit", "Merit", "SD", 4, 96, None, "13-17.875:32 18-21.875:89 22-26.875:73 27-35.875:100 36-46.875:89 47-55.875:109 56-67.875:94 68-73.875:112 74-96:91", "96x144"),
 (S, "monticello", "Monticello", "Monticello", "SB", 7, 96, None, "15-17.875:51 18-23.875:71 24-36.875:89 37-40.875:88 41-49.875:103 50-60.875:85 61-69.875:95 70-84.875:85 85-90.875:80 91-96:69", "96x144"),
 (S, "nantucket", "Nantucket", "Nantucket", "SD", 8, 96, None, "17-24.875:77 25-42.875:90 43-62.875:99 63-79.875:90 80-96:69", "96x144"),
 (S, "pannier", "Pannier", "Pannier", "SF", 10, 96, None, "13-13.875:40 14-21.875:100 22-53.875:124 54-79.875:96 80-96:76", "96x144"),
 (S, "planetsafe", "PlanetSafe", "PlanetSafe", "SF", 3, 103.125, None, "13-17.875:35 18-27.875:88 28-49.875:99 50-69.875:115 70-89.875:103 90-103.25:90", "103x144"),
 (S, "plexus-1", "Plexus 1%", "Plexus 1%", "SC", 1, 116, None, "16-29.875:59 30-44.875:85 45-56.875:78 57-72.875:64 73-86.875:46 87-102.875:28", "116x112"),
 (S, "plexus-3", "Plexus 3%", "Plexus 3%", "SC", 3, 116, None, "16-29.875:64 30-46.875:96 47-57.875:83 58-72.875:73 73-83.875:60 84-108.875:27", "98x133"),
 (S, "plexus-5", "Plexus 5%", "Plexus 5%", "SC", 5, 116, None, "17-32.875:51 33-38.875:57 39-60.875:67 61-78.875:68 79-91.875:51 92-106.875:33", "116x122"),
 (S, "porter", "Porter", "Porter", "SD", 11, 96, None, "17-19.875:102 20-24.875:79 25-32.875:108 33-38.875:92 39-43.875:105 44-54.875:117 55-60.875:107 61-67.875:91 68-78.875:100 79-96:83", "96x136"),
 (S, "quintessence", "Quintessence", "Quintessence", "SD", 7, 116, None, "13-17.875:36 18-26.875:83 27-48.875:95 49-72.875:103 73-86.875:110 87-108.875:80 109-116:49", "116x144"),
 (S, "scenic-view", "Scenic View", "Scenic View", "SC", 4, 116, None, "12-17.875:56 18-85.875:144 86-93.875:128 94-113.875:96 114-115.875:52", "116x144"),
 (S, "standard-weave-1", "Standard Weave 1%", "Standard Weave 1%", "SB", 1, 124, None, "13-25.875:28 26-43.875:81 44-64.875:83 65-79.875:87 80-98.875:74 99-111.875:51", "124x144"),
 (S, "standard-weave-3", "Standard Weave 3%", "Standard Weave 3%", "SB", 3, 124, None, "13-25.875:28 26-50.875:82 51-64.875:81 65-79.875:85 80-91.875:88 92-111.875:51", "124x144"),
 (S, "standard-weave-5", "Standard Weave 5%", "Standard Weave 5%", "SB", 5, 124, None, "13-17.875:31 18-26.875:74 27-36.875:94 37-45.875:86 46-58.875:104 59-67.875:89 68-75.875:104 76-82.875:94 83-98.875:82 99-105.875:71 106-110.875:65 111-120.875:42 121-124:28", "124x144"),
 (S, "standard-weave-10", "Standard Weave 10%", "Standard Weave 10%", "SB", 10, 116, None, "16-22.875:67 23-36.875:76 37-47.875:82 48-69.875:95 70-102.875:83 103-116:51", "116x144"),
 (S, "steel-house", "Steel House", "Steel House", "SD", 8, 96, None, "13-13.875:48 14-23.875:116 24-39.875:144 40-63.875:140 64-91.875:108 92-96:100", "96x144"),
 (S, "unison", "Unison", "Unison", "SD", 5, 114.75, None, "13-19.875:47 20-26.875:124 27-46.875:108 47-65.875:111 66-91.875:123 92-113.875:102", "115x144"),
 (S, "vanguard-1", "Vanguard 1%", "Vanguard 1%", "SB", 1, 124, None, "18-36.875:68 37-52.875:81 53-72.875:84 73-87.875:88 88-102.875:69 103-113.875:46", "124x144"),
 (S, "vanguard-3", "Vanguard 3%", "Vanguard 3%", "SB", 3, 124, None, "13-17.875:29 18-25.875:70 26-44.875:84 45-52.875:105 53-57.875:98 58-65.875:86 66-70.875:104 71-80.875:89 81-90.875:92 91-98.875:79 99-107.875:66 108-113.875:56 114-123.875:29", "124x144"),
 (S, "vanguard-5", "Vanguard 5%", "Vanguard 5%", "SB", 5, 124, None, "13-17.875:33 18-26.875:76 27-36.875:102 37-42.875:82 43-47.875:100 48-62.875:106 63-82.875:97 83-90.875:96 91-91.875:60 92-104.875:73 105-110.875:65 111-116.875:54 117-124:28", "124x144"),
]

# ---------------------------------------------------------------------------------------------
# Price grids: "Height up to" rows (36 ... 144) by "Width up to" columns (24 ... 144).
GW = [24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 96, 108, 120, 132, 144]
def parse_grids(txt, prefix):
    grids, group = {}, None
    for line in txt.splitlines():
        m = re.search(r"PRICE GROUP ([A-Z]{2}):", line)
        if m: group = m.group(1); continue
        m = re.match(r'\s+(\d+)"? \([\d.]+\)\s+([\d ]+)$', line)
        if group and m:
            nums = [int(x) for x in m.group(2).split()]
            g = grids.setdefault(prefix + group, {"w": [w for w in GW if w <= MAX_W], "h": [], "p": []})
            assert len(nums) == 16, line
            if int(m.group(1)) <= MAX_H:
                g["h"].append(int(m.group(1))); g["p"].append(nums[:len(g["w"])])
    for k, g in grids.items():
        assert g["h"] == [36, 48, 60, 72, 84, 96, 108, 120], (k, g["h"])
    return grids

roller_txt, solar_txt = text(75, 83), text(84, 89)
grids = {R: parse_grids(roller_txt[:roller_txt.index("Surcharge for Scallop")], "GRS-"),
         S: parse_grids(solar_txt[:solar_txt.rindex("Options Pricing - Lift Type")], "GSO-")}
assert sorted(grids[R]) == ["GRS-R" + c for c in "ACDEFGH"] and sorted(grids[S]) == ["GSO-S" + c for c in "ABCDEF"], (sorted(grids[R]), sorted(grids[S]))
# Lift and fascia charges, read from the same pages to be sure they have not changed.
for t in (roller_txt, solar_txt):
    assert re.search(r"UltraLite Cordless Lift(\s+137){16}", t) and re.search(r"Continuous Cord Loop Lift\s+No Charge", t)
    assert re.search(r"Price by Size Range\s+133\s+199\s+329", t)
CORDLESS = 137
FASCIA = {"rules": [[48, 999, 133], [84, 999, 199], [MAX_W, 999, 329]]}

# ---------------------------------------------------------------------------------------------
# Colors from the price list color pages, by price-list fabric name.
def parse_colors(txt, names):
    out, cur = {}, None
    for line in txt.splitlines():
        s = line.strip()
        if s in names: cur = s; out.setdefault(cur, []); continue
        if s.startswith(("PRICE GROUP", "Roller Shade Fabric", "Solar Shade Fabric", "Updated")): continue
        if cur:
            for name, num in re.findall(r"([A-Z][^\d]*?)\s+(\d{4,5})\b", s):
                out[cur].append(({"Pomd Sand": "Pond Sand"}.get(name.strip(), name.strip()), num))   # price list typo
    return out
names = {f[3] for f in FABRICS}
colors = {**parse_colors(roller_txt[roller_txt.rindex("PRICE GROUP RA:"):], names),
          **parse_colors(solar_txt[solar_txt.rindex("PRICE GROUP SA:"):], names)}
assert names == set(colors), names ^ set(colors)

# ---------------------------------------------------------------------------------------------
# Swatches: match the website's swatch index on fabric and color name (website numbers do not
# always match the price list). Collection names in the index vary a little, hence norm().
SWATCH_LINES = {"Roller Shades", "Solar Shades"}
index = [r for r in csv.DictReader(open(os.path.join(swdir, "swatch-index.csv"))) if r["line"] in SWATCH_LINES]
# The index gives Fresco BO Coffee Shell the Creamy Mocha picture (72943), so that row is not used.
index = [r for r in index if not (r["collection"] == "Fresco BO" and r["name"] == "Coffee Shell")]
TYPOS = {"palde adobe": "pale adobe", "barnhouse beige": "barnwood beige", "pomd sand": "pond sand"}
def norm(s): return re.sub(r"[^a-z0-9%]", "", TYPOS.get(s.lower(), s.lower()).replace("environ", "enviro"))
def coll(s):
    n = norm(s)
    return {"aberdeen": "aberdeenlf", "pavingstonebo": "pavingstone"}.get(n, n)
def base(n): return re.sub(r"(bo|lf)$", "", n)
def find_swatch(fabric, label, color):
    # Barathea is one fabric in the price list but two collections (BO and LF) on the website.
    want = coll(fabric) + ("bo" if fabric == "Barathea" and "blackout" in label else "lf" if fabric == "Barathea" else "")
    same = [r for r in index if coll(r["collection"]) == want and norm(r["name"]) == norm(color)]
    if same: return same[0], False
    other = [r for r in index if base(coll(r["collection"])) == base(want) and norm(r["name"]) == norm(color)]
    return (other[0], True) if other else (None, False)

def num(x): return int(x) if x == int(x) else x   # 91.0 -> 91
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("%", "pct")).strip("-")

# ---------------------------------------------------------------------------------------------
def build(kind):
    folder = "roller" if kind == R else "solar"
    out_sw = os.path.join(ROOT, "src/assets/img/graber", folder)
    os.makedirs(out_sw, exist_ok=True)
    materials, cordless, loops, missing, borrowed = [], {}, {}, [], []
    for f in [f for f in FABRICS if f[0] == kind]:
        _, mid, label, fabric, pg, level, width, subset, bands, loop = f[:10]
        fascia = f[10] if len(f) > 10 else True
        cols = [c for c, _ in colors[fabric] if subset is None or c in subset]
        assert subset is None or len(cols) == len(subset), (mid, cols, subset)
        swatches = {}
        for c in cols:
            r, other = find_swatch(fabric, label, c)
            if not r: missing.append(f"{label}: {c}"); continue
            if other: borrowed.append(f"{label}: {c} (picture from {r['collection']})")
            dest = f"{slug(label.split(' (')[0])}-{slug(c)}.jpg"
            path = os.path.join(out_sw, dest)
            if not os.path.exists(path):
                subprocess.run(["sips", "-Z", "160", "-s", "format", "jpeg", "-s", "formatOptions", "75",
                                os.path.join(swdir, r["image"]), "--out", path], capture_output=True, check=True)
            swatches[c] = f"/assets/img/graber/{folder}/{dest}"
        caps = []
        for b in bands.split():
            rng, h = b.split(":"); lo, hi = map(float, rng.split("-"))
            caps.append((lo, hi, int(h)))
        assert all(caps[i][1] < caps[i + 1][0] for i in range(len(caps) - 1)), mid
        lw, lh = map(int, loop.split("x"))
        max_w = num(min(MAX_W, width, max(caps[-1][1], lw)))
        max_h = min(MAX_H, max(max(c[2] for c in caps), lh))
        min_w = num(min(caps[0][0], 13))
        key = (caps[0][0], tuple((c[1], c[2]) for c in caps))
        cordless.setdefault(key, []).append(mid)
        loops.setdefault((lw, lh), []).append(mid)
        if kind == R: group = level
        else: group = "1% to 2% openness" if level <= 2 else "3% to 5% openness" if level <= 5 else "7% to 11% openness"
        m = {"id": mid, "label": label, "group": group, "grid": ("GRS-" if kind == R else "GSO-") + pg,
             "colors": cols, "swatches": swatches, "min_w": min_w, "max_w": max_w, "min_h": 13, "max_h": max_h}
        m["_fascia"] = fascia
        materials.append(m)
    order = ["Light Filtering", "Blackout", "Sheer", "1% to 2% openness", "3% to 5% openness", "7% to 11% openness"]
    materials.sort(key=lambda m: (order.index(m["group"]), m["label"].lower()))
    lift = []
    for n, (key, ids) in enumerate(sorted(cordless.items(), key=lambda kv: materials.index(next(m for m in materials if m["id"] == kv[1][0]))), 1):
        lift.append({"v": f"c{n}", "label": "Cordless lift", "name": "cordless lift", "add": CORDLESS,
                     "min_w": num(key[0]), "caps": [[num(hi), h] for hi, h in key[1]], "only": ids})
    for n, ((w, h), ids) in enumerate(sorted(loops.items()), 1):
        for side, word in (("r", "right"), ("l", "left")):
            lift.append({"v": f"l{side}{n}", "label": f"Beaded chain loop on the {word}", "name": f"chain loop on the {word}",
                         "add": 0, "min_w": 13, "limit": {"w": w, "h": h}, "only": ids})
    with_fascia = [m["id"] for m in materials if m["_fascia"]]
    top = [{"v": "std", "label": "No valance, standard roll (included)", "add": 0, "quiet": True},
           {"v": "rev", "label": "No valance, reverse roll (fabric rolls over the front)", "name": "reverse roll", "add": 0}]
    for v, color in (("fw", "white"), ("fv", "vanilla"), ("fs", "clear anodized (silver)"), ("fz", "bronze"), ("fb", "black")):
        top.append({"v": v, "label": f'4" fascia, {color}', "name": f'4" fascia, {color}', "add": FASCIA,
                    **({"only": with_fascia} if len(with_fascia) < len(materials) else {})})
    for m in materials: del m["_fascia"]
    s = "roller" if kind == R else "solar"
    product = {
        "slug": f"graber-{s}-shades", "name": "Roller Shades" if kind == R else "Solar Shades", "kind": "shade",
        "image": f"/assets/img/windows/graber-{s}-shades-1.jpg",
        "images": [f"/assets/img/windows/graber-{s}-shades-{k}.jpg" for k in range(1, 5)],
        "blurb": ("Clean, simple roller shades in sheer, light-filtering, and blackout fabrics. Made to your measurements, "
                  "with a cordless lift or a beaded chain loop, and an optional metal fascia to hide the roll.") if kind == R else
                 ("Solar screen shades cut glare and heat and block most UV rays while you keep your view outside. "
                  "Made to your measurements in 1% to 11% openness, with a cordless lift or a beaded chain loop. "
                  "A lower openness gives more privacy and glare control, a higher openness a clearer view."),
        "material_label": "Fabric",
        "min_w": min(m["min_w"] for m in materials), "min_h": 13, "max_w": MAX_W, "max_h": MAX_H,
        "depth": ("at least ¾ inch if the brackets go on the sides of the frame. With the brackets on top of the frame, "
                  "allow about 3 inches for the cordless lift, 4⅛ inches for the chain loop, or 3¾ inches with a fascia."),
        "height_rule": "longest",
        "materials": materials,
        "options": [{"key": "lift", "label": "Lift", "choices": lift}, {"key": "top", "label": "Top", "choices": top}],
    }
    return product, grids[kind], missing, borrowed

PHOTOS = {R: ("roller-shades", ["graber-4620-roller-shades-rs22-v2.jpeg", "graber-breegan-jane-15901-roller-shades-hallway-ed25-v22.jpeg",
                                "graber-10095-12212-dual-shades-rs20-v1.jpeg", "ROLLER_OPACITY_BLACKOUT_cropped.jpeg"]),
          S: ("solar-shades", ["graber-beginning-in-the-middle-48309-solar-shades-sunroom-ed25-v1.jpeg", "graber-48208-solar-shades-rs24-v1.jpeg",
                               "Graber-47706-Solar-Shades-RS17-V1.jpeg", "solar-shade-3pct-regular-roll-cordless-po17-v2CROP.jpeg"])}
os.makedirs(os.path.join(ROOT, "scripts/graber_products/out"), exist_ok=True)
for kind in (R, S):
    product, g, missing, borrowed = build(kind)
    sub, picks = PHOTOS[kind]
    for k, f in enumerate(picks, 1):
        subprocess.run(["sips", "-Z", "1400", "-s", "format", "jpeg", "-s", "formatOptions", "80", os.path.join(photodir, sub, f),
                        "--out", os.path.join(ROOT, f"src/assets/img/windows/{product['slug']}-{k}.jpg")], capture_output=True, check=True)
    json.dump({"product": product, "grids": g}, open(os.path.join(ROOT, f"scripts/graber_products/out/{product['slug']}.json"), "w"), indent=1, ensure_ascii=False)
    ms = product["materials"]
    print(product["slug"], len(ms), "fabrics,", sum(len(m["colors"]) for m in ms), "colors,", len(missing), "without a swatch picture,",
          len(product["options"][0]["choices"]), "lift choices")
    for x in missing: print("  no swatch:", x)
    for x in borrowed: print("  swatch from the other version:", x)
    for m in ms: print("  ", m["group"], "|", m["label"], "|", m["grid"], "|", len(m["colors"]), "colors |", f'{m["min_w"]}-{m["max_w"]} W, to {m["max_h"]} H')
