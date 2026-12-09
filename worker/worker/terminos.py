"""Términos de búsqueda y la categoría del contrato que asignan a lo que encuentran.

La búsqueda de VTEX compara contra el nombre del producto: los términos van en la forma en
que la tienda nombra sus productos ("crema dental", no "pasta dental"). Definen qué puede
cotizar el usuario: coordinar cambios con el carril de Backend.
"""

ABARROTES = "abarrotes"
LIMPIEZA = "limpieza"
CUIDADO_PERSONAL = "cuidado_personal"

TERMINOS: list[tuple[str, str]] = [
    # abarrotes
    ("leche", ABARROTES),
    ("arroz", ABARROTES),
    ("frijol", ABARROTES),
    ("azúcar", ABARROTES),
    ("aceite", ABARROTES),
    ("huevos", ABARROTES),
    ("café", ABARROTES),
    ("harina", ABARROTES),
    ("pasta", ABARROTES),
    ("atún", ABARROTES),
    ("sal", ABARROTES),
    ("avena", ABARROTES),
    ("galletas", ABARROTES),
    ("mantequilla", ABARROTES),
    ("margarina", ABARROTES),
    ("queso", ABARROTES),
    ("pan", ABARROTES),
    ("salsa de tomate", ABARROTES),
    ("mayonesa", ABARROTES),
    ("consomé", ABARROTES),
    ("cereal", ABARROTES),
    ("incaparina", ABARROTES),
    ("tortillas", ABARROTES),
    ("sopa", ABARROTES),
    ("yogurt", ABARROTES),
    ("crema", ABARROTES),
    ("sardina", ABARROTES),
    ("maíz", ABARROTES),
    ("mosh", ABARROTES),
    ("chocolate", ABARROTES),
    # limpieza
    ("detergente", LIMPIEZA),
    ("cloro", LIMPIEZA),
    ("suavizante", LIMPIEZA),
    ("lavaplatos", LIMPIEZA),
    ("desinfectante", LIMPIEZA),
    ("jabón para ropa", LIMPIEZA),
    ("esponja", LIMPIEZA),
    ("bolsas", LIMPIEZA),
    ("limpiador", LIMPIEZA),
    ("insecticida", LIMPIEZA),
    ("aromatizante", LIMPIEZA),
    ("servilleta", LIMPIEZA),
    # cuidado personal
    ("papel higiénico", CUIDADO_PERSONAL),
    ("crema dental", CUIDADO_PERSONAL),
    ("cepillo dental", CUIDADO_PERSONAL),
    ("enjuague bucal", CUIDADO_PERSONAL),
    ("shampoo", CUIDADO_PERSONAL),
    ("acondicionador", CUIDADO_PERSONAL),
    ("jabón líquido", CUIDADO_PERSONAL),
    ("jabón", CUIDADO_PERSONAL),
    ("desodorante", CUIDADO_PERSONAL),
    ("toalla femenina", CUIDADO_PERSONAL),
    ("pañal", CUIDADO_PERSONAL),
    ("toallitas", CUIDADO_PERSONAL),
    ("crema corporal", CUIDADO_PERSONAL),
    ("rasuradora", CUIDADO_PERSONAL),
    ("protector solar", CUIDADO_PERSONAL),
    ("talco", CUIDADO_PERSONAL),
    ("hisopos", CUIDADO_PERSONAL),
]
