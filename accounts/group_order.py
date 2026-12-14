"""Stable natural keys shared by all group querysets."""
import re
import unicodedata


def natural_group_name(name):
    value=unicodedata.normalize('NFKC',name).casefold().strip()
    value=re.sub(r'^(?:groep|klas)\s*(?=[0-9])','',value)
    def number(match):
        digits=match[0].lstrip('0') or '0'
        return f'{len(digits):03d}{digits}'
    return re.sub(r'[0-9]+',number,value)[:400]
