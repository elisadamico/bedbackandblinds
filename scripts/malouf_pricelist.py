"""Parse the Malouf MAP price list (pdftotext -layout output) into SKU rows."""
import re

SKU = re.compile(r'(?<![A-Za-z0-9_])([A-Z0-9_]{6,})(?![A-Za-z0-9_])')
PRICE = re.compile(r'(?<![\d.])(\d{1,2},?\d{3}\.\d\d|\d{1,3}\.\d\d)(?![\d.])')

PREFIXES = ('MA', 'ZZ', 'SL', 'ST', 'MM', 'IS')

def is_sku(tok):
    return tok[:2] in PREFIXES and re.search(r'[A-Z]', tok)

def label_before(line, start):
    seg = line[:start].rstrip()
    parts = re.split(r'\s{2,}', seg.strip())
    return parts[-1].strip() if parts and parts[-1].strip() else ''

def parse(text):
    lines = text.split('\n')
    rows = []
    for i, line in enumerate(lines):
        for m in SKU.finditer(line):
            tok = m.group(1)
            if not is_sku(tok):
                continue
            size = label_before(line, m.start())
            after = PRICE.findall(line[m.end():])
            price = after[0] if after else None
            if price is None or not size:
                # wrapped row: size and price sit on a neighbouring line
                for j in (i - 1, i + 1, i - 2):
                    if 0 <= j < len(lines) and not SKU.search(lines[j]):
                        pm = PRICE.search(lines[j])
                        if pm:
                            if price is None:
                                price = pm.group(1)
                            if not size:
                                size = label_before(lines[j], pm.start())
                            break
            if price is None:
                continue
            rows.append({'line': i + 1, 'size': size, 'sku': tok, 'price': float(price.replace(',', ''))})
    return rows
