"""
Módulo del sorteo de Amigo Secreto.

Reglas:
- Nadie se saca a sí mismo.
- Nadie se saca a alguien de su propio "grupo familiar" (incluye parejas).
- Cada persona da un regalo y recibe exactamente un regalo (es una permutación).
- El sorteo se hace una sola vez: el resultado se calcula aquí y luego se
  guarda tal cual en la base de datos (Supabase). Nadie vuelve a recalcularlo.
"""

import random
import secrets


def generar_asignaciones(participantes, max_intentos=20000, seed=None):
    """
    participantes: lista de dicts, cada uno con al menos:
        - "id": identificador único (str o int)
        - "grupo": identificador del grupo familiar/pareja (str o int)

    Devuelve: dict { id_dador: id_receptor }

    Estrategia: baraja aleatoriamente la lista de ids y la usa como la lista
    de "receptores" en el mismo orden que la lista de "dadores". Como es una
    permutación, siempre queda garantizado que todos dan exactamente uno y
    reciben exactamente uno. Se reintenta hasta que ninguna posición quede
    con alguien que se saque a sí mismo o a alguien de su propio grupo.
    """
    if seed is not None:
        random.seed(seed)

    ids = [p["id"] for p in participantes]
    grupo_de = {p["id"]: p["grupo"] for p in participantes}

    if len(ids) < 2:
        raise ValueError("Se necesitan al menos 2 participantes.")

    for _ in range(max_intentos):
        receptores = ids[:]
        random.shuffle(receptores)

        valido = True
        for dador, receptor in zip(ids, receptores):
            if dador == receptor or grupo_de[dador] == grupo_de[receptor]:
                valido = False
                break

        if valido:
            return dict(zip(ids, receptores))

    raise RuntimeError(
        "No se encontró una asignación válida tras muchos intentos. "
        "Es posible que algún grupo familiar sea demasiado grande "
        "en relación con el total de participantes."
    )


def verificar_asignaciones(participantes, asignaciones):
    """
    Revisa que el resultado cumpla todas las reglas. Devuelve una lista de
    problemas encontrados (vacía si todo está bien). Sirve como el chequeo
    que ve el administrador sin necesidad de ver quién le tocó a quién.
    """
    grupo_de = {p["id"]: p["grupo"] for p in participantes}
    ids = set(grupo_de.keys())
    problemas = []

    # Todos dan exactamente uno
    if set(asignaciones.keys()) != ids:
        problemas.append("No todos los participantes tienen asignado a quién regalarle.")

    # Todos reciben exactamente uno (es permutación => debe ser biyectiva)
    receptores = list(asignaciones.values())
    if set(receptores) != ids or len(receptores) != len(set(receptores)):
        problemas.append("No todos los participantes reciben exactamente un regalo.")

    # Nadie se saca a sí mismo
    autos = [d for d, r in asignaciones.items() if d == r]
    if autos:
        problemas.append(f"{len(autos)} persona(s) se sacaron a sí mismas.")

    # Nadie se saca a alguien de su propio grupo
    mismo_grupo = [
        (d, r) for d, r in asignaciones.items()
        if grupo_de.get(d) == grupo_de.get(r)
    ]
    if mismo_grupo:
        problemas.append(f"{len(mismo_grupo)} pareja(s) quedaron dentro del mismo grupo familiar.")

    return problemas


def generar_codigo():
    """Código largo y aleatorio para el enlace personal de cada participante."""
    return secrets.token_urlsafe(16)  # ~22 caracteres, imposible de adivinar
