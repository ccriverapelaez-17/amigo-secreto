"""
Módulo de PRUEBAS del sorteo de Amigo Secreto.

Esto simula todo el flujo con los 21 participantes y 6 grupos familiares
que ya tenemos definidos, sin necesitar Supabase ni Streamlit todavía.
Sirve para comprobar que el algoritmo respeta las restricciones antes de
conectarlo a la base de datos real.

Ejecutar con: python3 demo_sorteo.py
"""

from sorteo import generar_asignaciones, verificar_asignaciones, generar_codigo

# --- Los 21 participantes, organizados en los 6 grupos familiares ---
PARTICIPANTES = [
    # Grupo 1: familia de origen de Cristian
    {"nombre": "Ana Milena Peláez", "grupo": "G1 - Familia Rivera Peláez"},
    {"nombre": "Faiver Rivera", "grupo": "G1 - Familia Rivera Peláez"},
    {"nombre": "Sebastián Rivera", "grupo": "G1 - Familia Rivera Peláez"},
    {"nombre": "Diego Alejandro Rivera", "grupo": "G1 - Familia Rivera Peláez"},

    # Grupo 2: Cristian y Valentina
    {"nombre": "Valentina Muñoz Salazar", "grupo": "G2 - Cristian y Valentina"},
    {"nombre": "Cristian Rivera", "grupo": "G2 - Cristian y Valentina"},

    # Grupo 3: María Elena, Juan Pablo, Natalia y Kevin
    {"nombre": "María Elena Muñoz", "grupo": "G3 - Muñoz / Castrillón"},
    {"nombre": "Juan Pablo Muñoz", "grupo": "G3 - Muñoz / Castrillón"},
    {"nombre": "Natalia Muñoz", "grupo": "G3 - Muñoz / Castrillón"},
    {"nombre": "Kevin Castrillón", "grupo": "G3 - Muñoz / Castrillón"},

    # Grupo 4: Muñoz Chamorro
    {"nombre": "James Muñoz", "grupo": "G4 - Muñoz Chamorro"},
    {"nombre": "Diana Chamorro", "grupo": "G4 - Muñoz Chamorro"},
    {"nombre": "Diafran", "grupo": "G4 - Muñoz Chamorro"},

    # Grupo 5: Norbey y familia
    {"nombre": "Norbey Muñoz", "grupo": "G5 - Norbey y familia"},
    {"nombre": "Mariela Bernal", "grupo": "G5 - Norbey y familia"},
    {"nombre": "Ángel David", "grupo": "G5 - Norbey y familia"},
    {"nombre": "Juan Felipe", "grupo": "G5 - Norbey y familia"},
    {"nombre": "Melanie", "grupo": "G5 - Norbey y familia"},

    # Grupo 6: Daniela, Luz Estela y Santiago
    {"nombre": "Daniela Salcedo", "grupo": "G6 - Salcedo / Muñoz"},
    {"nombre": "Luz Estela Salazar", "grupo": "G6 - Salcedo / Muñoz"},
    {"nombre": "Santiago Muñoz", "grupo": "G6 - Salcedo / Muñoz"},
]

# Les asignamos un id simple (en la app real esto lo genera Supabase)
for i, p in enumerate(PARTICIPANTES, start=1):
    p["id"] = i


def main():
    print(f"Total de participantes: {len(PARTICIPANTES)}")
    grupos = {}
    for p in PARTICIPANTES:
        grupos.setdefault(p["grupo"], []).append(p["nombre"])
    print(f"Total de grupos: {len(grupos)}\n")
    for g, nombres in grupos.items():
        print(f"  {g}: {len(nombres)} persona(s) -> {', '.join(nombres)}")

    print("\n--- Ejecutando el sorteo ---")
    asignaciones = generar_asignaciones(PARTICIPANTES)

    print("\n--- Verificación automática (lo que vería el administrador) ---")
    problemas = verificar_asignaciones(PARTICIPANTES, asignaciones)
    if problemas:
        print("Se encontraron problemas:")
        for pr in problemas:
            print(f"  - {pr}")
    else:
        print("OK: todos dan uno, todos reciben uno, nadie se sacó a sí mismo")
        print("    y nadie quedó con alguien de su propio grupo familiar.")

    nombre_de = {p["id"]: p["nombre"] for p in PARTICIPANTES}

    print("\n--- Resultado del sorteo (vista de depuración, SOLO para esta prueba) ---")
    for dador_id, receptor_id in asignaciones.items():
        print(f"  {nombre_de[dador_id]:28s} -> le regala a -> {nombre_de[receptor_id]}")

    print("\n--- Enlaces personales que se enviarían por WhatsApp ---")
    print("(cada código es único, aleatorio e imposible de adivinar)\n")
    for p in PARTICIPANTES:
        codigo = generar_codigo()
        link = f"https://amigo-secreto.streamlit.app/?codigo={codigo}"
        print(f"  {p['nombre']:28s} {link}")


if __name__ == "__main__":
    main()
