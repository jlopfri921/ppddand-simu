import re
from decimal import Decimal
def parse_number(value):
    value=value.strip()
    if not re.fullmatch(r"[+-]?(?:[0-9]{1,18}(?:[.,][0-9]{1,12})?|[.,][0-9]{1,12})",value):
        raise ValueError("Introduzca un número decimal sin separador de miles")
    return Decimal(value.replace(",","."))
