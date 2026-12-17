"""
Amigo Secreto - app principal en Streamlit.

Tres partes, controladas por la URL:
  - Sin parámetros y sin iniciar sesión de administrador: pantalla de bienvenida.
  - ?codigo=xxxx : pantalla de resultado personal (lo que recibe cada invitado
    por WhatsApp). Solo muestra el resultado de ESE código.
  - Botón "Soy el administrador" + contraseña: panel de administración.

La base de datos es Supabase. El sorteo se calcula una sola vez y se guarda
en la tabla "asignaciones"; después de eso el botón de sortear queda
bloqueado y nadie puede volver a calcularlo.
"""

import streamlit as st
from supabase import create_client

from sorteo import generar_asignaciones, verificar_asignaciones, generar_codigo
from datos_iniciales import GRUPOS, PARTICIPANTES, companeros_de_actividad

st.set_page_config(page_title="Amigo Secreto", page_icon="🎁")

PRESUPUESTO_MAXIMO = "20.000"  # tope del regalo en pesos, para mostrar en pantalla


# ---------------------------------------------------------------------------
# Conexión a Supabase (las llaves van en .streamlit/secrets.toml, nunca en
# el código, y en Streamlit Community Cloud se configuran en "Secrets").
# ---------------------------------------------------------------------------
@st.cache_resource
def get_client():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


def sorteo_ya_realizado(sb) -> bool:
    res = sb.table("sorteo_estado").select("realizado").eq("id", 1).execute()
    return bool(res.data and res.data[0]["realizado"])


def marcar_sorteo_realizado(sb):
    sb.table("sorteo_estado").update(
        {"realizado": True, "fecha": "now()"}
    ).eq("id", 1).execute()


# ---------------------------------------------------------------------------
# Pantalla de resultado personal: ?codigo=xxxx
# ---------------------------------------------------------------------------
def pantalla_resultado(sb, codigo: str):
    st.title("🎁 Tu Amigo Secreto")

    participante = (
        sb.table("participantes")
        .select("id, nombre")
        .eq("codigo", codigo)
        .execute()
    )
    if not participante.data:
        st.error("Este enlace no es válido. Pide al administrador que te lo vuelva a enviar.")
        return

    yo = participante.data[0]
    st.write(f"Hola, **{yo['nombre']}** 👋")

    if not sorteo_ya_realizado(sb):
        st.info("El sorteo todavía no se ha realizado. Te avisaremos cuando esté listo.")
        return

    asignacion = (
        sb.table("asignaciones")
        .select("receptor_id")
        .eq("dador_id", yo["id"])
        .execute()
    )
    if not asignacion.data:
        st.warning("No encontramos tu asignación. Avísale al administrador.")
        return

    receptor_id = asignacion.data[0]["receptor_id"]
    receptor = (
        sb.table("participantes").select("nombre").eq("id", receptor_id).execute()
    )
    nombre_receptor = receptor.data[0]["nombre"]

    st.success(f"Le vas a regalar a: **{nombre_receptor}** 🎉")
    st.caption("Este resultado quedó guardado desde que se hizo el sorteo y no cambia.")
    st.info(f"🎁 El tope del regalo es de ${PRESUPUESTO_MAXIMO} pesos.")

    companeros = companeros_de_actividad(yo["nombre"])
    if companeros:
        st.warning(
            "🎉 Además, recuerda: te toca planear la actividad del 24 junto "
            f"con **{', '.join(companeros)}**."
        )

    # Marca que esta persona ya vio su resultado (solo para que el
    # administrador vea avances, sin mostrarle a quién le tocó cada quien).
    if not yo.get("abierto_en"):
        sb.table("participantes").update({"abierto_en": "now()"}).eq("id", yo["id"]).execute()


# ---------------------------------------------------------------------------
# Panel de administración
# ---------------------------------------------------------------------------
def panel_admin(sb):
    st.title("🛠️ Panel de administración")

    clave = st.text_input("Clave de administrador", type="password")
    if clave != st.secrets.get("ADMIN_PASSWORD", ""):
        if clave:
            st.error("Clave incorrecta.")
        return

    st.success("Acceso concedido.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("1. Cargar participantes")
        st.caption(
            "Esto crea los grupos y los participantes definidos en "
            "datos_iniciales.py, con un código único y seguro para cada uno. "
            "Solo hazlo una vez."
        )
        if st.button("Cargar participantes"):
            cargar_participantes(sb)
            st.success("Participantes cargados.")

    with col2:
        st.subheader("2. Sorteo de prueba")
        st.caption(
            "No guarda nada en la base de datos. Lo puedes correr las veces "
            "que quieras, por ejemplo para mostrarle al grupo cómo se vería."
        )
        if st.button("🔄 Hacer un sorteo de prueba"):
            mostrar_sorteo_prueba(sb)

    st.divider()
    st.subheader("3. Sorteo FINAL")
    ya_hecho = sorteo_ya_realizado(sb)
    if ya_hecho:
        st.warning("El sorteo final YA se realizó. No se puede repetir.")
    else:
        st.caption(f"🎁 El tope del regalo es de ${PRESUPUESTO_MAXIMO} pesos.")
        st.warning(
            "Esto se guarda de forma permanente y ya no se puede deshacer. "
            "Úsalo solo cuando ya estés seguro."
        )
        confirmacion = st.text_input(
            "Escribe la palabra confirmar para habilitar el botón del sorteo final",
            key="confirmacion_sorteo_final",
        )
        if confirmacion.strip().lower() == "confirmar":
            if st.button("🎲 Realizar el SORTEO FINAL (una sola vez)"):
                hacer_sorteo(sb)
        else:
            st.caption("El botón se habilita al escribir «confirmar» arriba.")

    st.divider()
    st.subheader("4. Enlaces para enviar por WhatsApp")
    mostrar_enlaces(sb)

    st.divider()
    st.subheader("5. Verificación (sin ver el resultado de nadie)")
    mostrar_verificacion(sb)


def cargar_participantes(sb):
    # Grupos
    grupo_id_por_nombre = {}
    for nombre_grupo in GRUPOS:
        existente = sb.table("grupos").select("id").eq("nombre", nombre_grupo).execute()
        if existente.data:
            grupo_id_por_nombre[nombre_grupo] = existente.data[0]["id"]
        else:
            nuevo = sb.table("grupos").insert({"nombre": nombre_grupo}).execute()
            grupo_id_por_nombre[nombre_grupo] = nuevo.data[0]["id"]

    # Participantes (evita duplicar si ya existen por nombre)
    for p in PARTICIPANTES:
        existente = sb.table("participantes").select("id").eq("nombre", p["nombre"]).execute()
        if existente.data:
            continue
        sb.table("participantes").insert(
            {
                "nombre": p["nombre"],
                "grupo_id": grupo_id_por_nombre[p["grupo"]],
                "codigo": generar_codigo(),
            }
        ).execute()


def mostrar_sorteo_prueba(sb):
    """
    Corre el algoritmo del sorteo EN MEMORIA, solo para mostrarlo en
    pantalla (por ejemplo, para enseñarle al grupo cómo se vería).
    No guarda nada en la base de datos y se puede repetir las veces que
    se quiera, sin afectar el sorteo final.
    """
    datos = sb.table("participantes").select("id, nombre, grupo_id").execute().data
    if len(datos) < 2:
        st.error("Carga primero a los participantes.")
        return

    participantes_para_sorteo = [{"id": d["id"], "grupo": d["grupo_id"]} for d in datos]
    nombre_de = {d["id"]: d["nombre"] for d in datos}

    try:
        asignaciones = generar_asignaciones(participantes_para_sorteo)
    except RuntimeError as e:
        st.error(str(e))
        return

    problemas = verificar_asignaciones(participantes_para_sorteo, asignaciones)

    st.info(
        "🔄 Esto es SOLO UNA PRUEBA: no se guardó nada. Puedes volver a darle "
        "clic para ver otra combinación distinta."
    )

    if problemas:
        st.error("Se encontraron problemas en esta prueba:")
        for pr in problemas:
            st.write(f"- {pr}")
        return

    st.success(
        f"Prueba válida: {len(asignaciones)} personas, todos dan y reciben "
        "uno, nadie se sacó a sí mismo ni a alguien de su grupo familiar."
    )

    st.write("**Resultado de la prueba (visible solo aquí, para mostrarle al grupo):**")
    for dador_id, receptor_id in asignaciones.items():
        st.write(f"➡️ {nombre_de[dador_id]} le regalaría a **{nombre_de[receptor_id]}**")

    st.write("")
    st.write(
        "**Así se vería el enlace que le llegaría a cada quien por WhatsApp** "
        "(son códigos de prueba, no funcionan de verdad; solo es para que vean "
        "el formato antes del sorteo final):"
    )
    base_url_prueba = st.text_input(
        "URL de tu app (para armar el ejemplo de enlace)",
        key="url_prueba",
        placeholder="https://tu-app.streamlit.app",
    )
    for d in datos:
        codigo_prueba = generar_codigo()
        link = (
            f"{base_url_prueba}/?codigo={codigo_prueba}"
            if base_url_prueba
            else f"?codigo={codigo_prueba}"
        )
        st.code(f"{d['nombre']}: {link}", language=None)


def hacer_sorteo(sb):
    if sorteo_ya_realizado(sb):
        st.warning("El sorteo ya se había realizado.")
        return

    datos = sb.table("participantes").select("id, grupo_id").execute().data
    if len(datos) < 2:
        st.error("Carga primero a los participantes.")
        return

    participantes_para_sorteo = [{"id": d["id"], "grupo": d["grupo_id"]} for d in datos]

    try:
        asignaciones = generar_asignaciones(participantes_para_sorteo)
    except RuntimeError as e:
        st.error(str(e))
        return

    problemas = verificar_asignaciones(participantes_para_sorteo, asignaciones)
    if problemas:
        st.error("El sorteo no pasó la verificación, no se guardó nada:")
        for pr in problemas:
            st.write(f"- {pr}")
        return

    filas = [{"dador_id": d, "receptor_id": r} for d, r in asignaciones.items()]
    sb.table("asignaciones").insert(filas).execute()
    marcar_sorteo_realizado(sb)

    st.success("¡Sorteo realizado y guardado! Ya no se puede repetir.")
    st.balloons()


def mostrar_enlaces(sb):
    base_url = st.text_input(
        "URL pública de tu app (la que te da Streamlit Community Cloud)",
        placeholder="https://tu-app.streamlit.app",
    )
    datos = sb.table("participantes").select("nombre, codigo, abierto_en").execute().data
    if not datos:
        st.caption("Todavía no hay participantes cargados.")
        return

    for d in datos:
        estado = "✅ ya lo abrió" if d.get("abierto_en") else "⏳ pendiente"
        link = f"{base_url}/?codigo={d['codigo']}" if base_url else f"?codigo={d['codigo']}"
        st.code(f"{d['nombre']}: {link}", language=None)
        st.caption(estado)


def mostrar_verificacion(sb):
    # Importante: esto NO muestra a quién le tocó cada quien, solo si todo
    # cuadra, para que el administrador pueda confiar sin tener que mirar
    # el resultado de nadie.
    asignaciones = sb.table("asignaciones").select("dador_id, receptor_id").execute().data
    participantes = sb.table("participantes").select("id, grupo_id").execute().data

    if not asignaciones:
        st.caption("Todavía no se ha hecho el sorteo.")
        return

    mapa = {p["id"]: {"id": p["id"], "grupo": p["grupo_id"]} for p in participantes}
    asign_dict = {a["dador_id"]: a["receptor_id"] for a in asignaciones}

    problemas = verificar_asignaciones(list(mapa.values()), asign_dict)
    if problemas:
        st.error("Se encontraron problemas:")
        for pr in problemas:
            st.write(f"- {pr}")
    else:
        st.success(
            f"Todo correcto: {len(asign_dict)} personas, cada una da y recibe "
            "exactamente un regalo, nadie se sacó a sí mismo ni a alguien de "
            "su propio grupo familiar."
        )


# ---------------------------------------------------------------------------
# Enrutamiento principal
# ---------------------------------------------------------------------------
def main():
    sb = get_client()
    codigo = st.query_params.get("codigo")

    if codigo:
        pantalla_resultado(sb, codigo)
        return

    st.title("🎁 Amigo Secreto")
    st.write(
        "Si recibiste un enlace personal por WhatsApp, ábrelo directamente "
        "ahí para ver tu resultado."
    )
    with st.expander("Soy el administrador"):
        panel_admin(sb)


if __name__ == "__main__":
    main()
