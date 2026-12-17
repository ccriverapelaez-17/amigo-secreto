"""
Lista real de grupos y participantes para cargar en Supabase desde el panel
de administración. Edita esto si cambian nombres o se agregan personas, y
vuelve a darle clic a "Cargar participantes" (no duplica a quien ya exista).
"""

GRUPOS = [
    "G1 - Familia Rivera Peláez",
    "G2 - Cristian y Valentina",
    "G3 - Muñoz / Castrillón",
    "G4 - Muñoz Chamorro",
    "G5 - Norbey y familia",
    "G6 - Salcedo / Muñoz",
]

PARTICIPANTES = [
    {"nombre": "Ana Milena Peláez", "grupo": "G1 - Familia Rivera Peláez"},
    {"nombre": "Faiver Rivera", "grupo": "G1 - Familia Rivera Peláez"},
    {"nombre": "Sebastián Rivera", "grupo": "G1 - Familia Rivera Peláez"},
    {"nombre": "Diego Alejandro Rivera", "grupo": "G1 - Familia Rivera Peláez"},

    {"nombre": "Valentina Muñoz Salazar", "grupo": "G2 - Cristian y Valentina"},
    {"nombre": "Cristian Rivera", "grupo": "G2 - Cristian y Valentina"},

    {"nombre": "María Elena Muñoz", "grupo": "G3 - Muñoz / Castrillón"},
    {"nombre": "Juan Pablo Muñoz", "grupo": "G3 - Muñoz / Castrillón"},
    {"nombre": "Natalia Muñoz", "grupo": "G3 - Muñoz / Castrillón"},
    {"nombre": "Kevin Castrillón", "grupo": "G3 - Muñoz / Castrillón"},

    {"nombre": "James Muñoz", "grupo": "G4 - Muñoz Chamorro"},
    {"nombre": "Diana Chamorro", "grupo": "G4 - Muñoz Chamorro"},
    {"nombre": "Diafran", "grupo": "G4 - Muñoz Chamorro"},

    {"nombre": "Norbey Muñoz", "grupo": "G5 - Norbey y familia"},
    {"nombre": "Mariela Bernal", "grupo": "G5 - Norbey y familia"},
    {"nombre": "Ángel David", "grupo": "G5 - Norbey y familia"},
    {"nombre": "Juan Felipe", "grupo": "G5 - Norbey y familia"},

    {"nombre": "Daniela Salcedo", "grupo": "G6 - Salcedo / Muñoz"},
    {"nombre": "Luz Estela Salazar", "grupo": "G6 - Salcedo / Muñoz"},
    {"nombre": "Santiago Muñoz", "grupo": "G6 - Salcedo / Muñoz"},
]

# Equipos de a 2 (o 3, cuando no alcanza a cuadrar parejo) para la actividad
# de la noche del 24. Cada equipo organiza un juego o dinámica para todos.
# Esto se usa en la pantalla de resultado de cada persona, para recordarle
# con quién le toca planear la actividad, además de a quién le da el regalo.
EQUIPOS_ACTIVIDAD = [
    ["Ana Milena Peláez", "Faiver Rivera"],
    ["Sebastián Rivera", "Diego Alejandro Rivera"],
    ["Valentina Muñoz Salazar", "Cristian Rivera"],
    ["María Elena Muñoz", "Juan Pablo Muñoz"],
    ["Natalia Muñoz", "Kevin Castrillón"],
    ["James Muñoz", "Diana Chamorro"],
    ["Norbey Muñoz", "Mariela Bernal"],
    ["Ángel David", "Juan Felipe"],
    ["Daniela Salcedo", "Luz Estela Salazar"],
    ["Diafran", "Santiago Muñoz"],
]


def companeros_de_actividad(nombre: str):
    """Devuelve la lista de compañeros de equipo de esa persona (sin ella misma)."""
    for equipo in EQUIPOS_ACTIVIDAD:
        if nombre in equipo:
            return [n for n in equipo if n != nombre]
    return []
