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
    {"nombre": "Melanie", "grupo": "G5 - Norbey y familia"},

    {"nombre": "Daniela Salcedo", "grupo": "G6 - Salcedo / Muñoz"},
    {"nombre": "Luz Estela Salazar", "grupo": "G6 - Salcedo / Muñoz"},
    {"nombre": "Santiago Muñoz", "grupo": "G6 - Salcedo / Muñoz"},
]
