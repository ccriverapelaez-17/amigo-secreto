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
from datos_iniciales import GRUPOS, PARTICIPANTES

st.set_page_config(page_title="Amigo Secreto", page_icon="🎁")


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
        st.subheader("2. Hacer el sorteo")
        ya_hecho = sorteo_ya_realizado(sb)
        if ya_hecho:
            st.warning("El sorteo YA se realizó. No se puede repetir.")
        else:
            if st.button("🎲 Realizar el sorteo (una sola vez)"):
                hacer_sorteo(sb)

    st.divider()
    st.subheader("3. Enlaces para enviar por WhatsApp")
    mostrar_enlaces(sb)

    st.divider()
    st.subheader("4. Verificación (sin ver el resultado de nadie)")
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
