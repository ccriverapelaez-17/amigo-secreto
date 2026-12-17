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

Diseño pensado primero para celular: todo en una sola columna, botones de
ancho completo y fáciles de tocar, tipografía grande y legible.
"""

import streamlit as st
from supabase import create_client

from sorteo import generar_asignaciones, verificar_asignaciones, generar_codigo
from datos_iniciales import GRUPOS, PARTICIPANTES, companeros_de_actividad

st.set_page_config(
    page_title="Amigo Secreto",
    page_icon="🎄",
    layout="centered",
    initial_sidebar_state="collapsed",
)

PRESUPUESTO_MAXIMO = "20.000"  # tope del regalo en pesos, para mostrar en pantalla

# URL pública de la app, ya desplegada en Streamlit Community Cloud. Se usa
# para armar los enlaces personales, así no hay que escribirla cada vez.
# Si algún día cambia (por ejemplo si se renombra la app), solo se actualiza
# esta línea.
URL_APP = "https://amigo-appo-a2ysrl9ybtaywo5d44casw.streamlit.app"


# ---------------------------------------------------------------------------
# Estilo navideño (CSS). Solo apariencia, no cambia ninguna lógica.
# ---------------------------------------------------------------------------
def inyectar_estilos():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Mountains+of+Christmas:wght@700&family=Poppins:wght@400;500;600;700&display=swap');

        html {
            font-size: 18px; /* letra base más grande en todo el sitio */
        }
        html, body, [class*="css"] {
            font-family: 'Poppins', sans-serif;
        }

        /* Fondo general: verde navideño oscuro con un leve degradado */
        .stApp {
            background: radial-gradient(circle at 20% 0%, #1f3d2b 0%, #0d1f14 55%, #091410 100%);
        }

        /* Oculta la barra superior vacía de Streamlit, que es lo que
           empujaba el título contra el borde y lo recortaba */
        header[data-testid="stHeader"] {
            background: transparent;
            height: 2.2rem;
        }

        /* Angosta el contenido y le da aire, pensado para pantalla de celular.
           El padding-top extra evita que el título quede pegado/recortado
           arriba de la pantalla. */
        .block-container {
            max-width: 560px;
            padding-top: 2.2rem;
            padding-bottom: 3rem;
        }

        /* Título festivo */
        .titulo-navidad {
            font-family: 'Mountains of Christmas', cursive;
            font-size: 3rem;
            line-height: 1.3;
            text-align: center;
            color: #f6d776;
            text-shadow: 0 0 14px rgba(246, 215, 118, 0.45);
            margin: 0 0 0.3rem 0;
            padding-top: 0.3rem;
        }

        .subtitulo-navidad {
            text-align: center;
            color: #f3f8f4;
            font-size: 1.15rem;
            opacity: 0.95;
            margin-bottom: 1.4rem;
        }

        /* Todo el texto normal (párrafos, títulos de sección, listas,
           etiquetas de campos) pasa a un tono claro, para que se lea bien
           sobre el fondo oscuro. Las cajas de éxito/info/aviso/error de
           Streamlit se ajustan aparte, más abajo, para que mantengan buen
           contraste con su propio color de fondo. */
        div[data-testid="stMarkdownContainer"],
        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] li,
        div[data-testid="stMarkdownContainer"] span,
        div[data-testid="stMarkdownContainer"] h1,
        div[data-testid="stMarkdownContainer"] h2,
        div[data-testid="stMarkdownContainer"] h3,
        div[data-testid="stMarkdownContainer"] h4,
        div[data-testid="stCaptionContainer"],
        label,
        .stTabs [data-baseweb="tab"] p {
            color: #f5f5f0 !important;
            font-size: 1.05rem;
        }

        /* Tarjetas genéricas */
        .tarjeta {
            background: rgba(255, 255, 255, 0.09);
            border: 1px solid rgba(246, 215, 118, 0.3);
            border-radius: 18px;
            padding: 1.4rem 1.3rem;
            margin-bottom: 1.1rem;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
            color: #fdfdfd;
            font-size: 1.05rem;
        }

        /* Tarjeta grande donde se revela el resultado */
        .tarjeta-regalo {
            background: linear-gradient(145deg, #a3171b 0%, #7a1114 100%);
            border: 2px solid #f6d776;
            border-radius: 22px;
            padding: 2rem 1.5rem;
            text-align: center;
            color: #fffaf0;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.4);
            margin: 1rem 0 1.3rem 0;
        }
        .tarjeta-regalo .etiqueta {
            text-transform: uppercase;
            letter-spacing: 0.12em;
            font-size: 0.8rem;
            opacity: 0.85;
            margin-bottom: 0.4rem;
        }
        .tarjeta-regalo .nombre-receptor {
            font-family: 'Mountains of Christmas', cursive;
            font-size: 2.6rem;
            line-height: 1.15;
            color: #ffe9b3;
            margin: 0.2rem 0 0.4rem 0;
        }

        /* Saludo con el nombre de quien abre su enlace */
        .saludo {
            text-align: center;
            font-size: 1.15rem;
            color: #f6f6f0;
            margin-bottom: 0.2rem;
        }

        /* Botones: ancho completo, grandes, fáciles de tocar en celular */
        .stButton > button, .stDownloadButton > button {
            width: 100%;
            border-radius: 14px;
            padding: 0.7rem 1rem;
            font-weight: 600;
            font-size: 1rem;
            background: linear-gradient(135deg, #b91c1c, #7a1114);
            color: #fffaf0;
            border: 1px solid #f6d776;
            box-shadow: 0 6px 16px rgba(0,0,0,0.25);
            transition: transform 0.05s ease-in-out;
        }
        .stButton > button:hover {
            border-color: #ffe9b3;
            color: #ffffff;
        }
        .stButton > button:active {
            transform: scale(0.98);
        }

        /* Campos de texto */
        .stTextInput > div > div > input {
            border-radius: 12px;
        }

        /* Separadores más discretos */
        hr {
            border-color: rgba(246, 215, 118, 0.25) !important;
        }

        /* Mensajes nativos de Streamlit (success/info/warning/error): estos
           traen su propio fondo CLARO de Streamlit (blanco, celeste, etc.),
           así que aquí el texto se deja OSCURO a propósito, para que
           contraste bien contra ese fondo claro (letra blanca sobre blanco
           era justo el problema que se estaba viendo). */
        div[data-testid="stAlert"] {
            border-radius: 14px;
            border: 1px solid rgba(0, 0, 0, 0.08);
        }
        div[data-testid="stAlert"] p,
        div[data-testid="stAlert"] span,
        div[data-testid="stAlert"] li,
        div[data-testid="stAlert"] div[data-testid="stMarkdownContainer"] {
            color: #1a2e22 !important;
            font-weight: 500;
        }

        /* Pie de página discreto */
        .pie-navidad {
            text-align: center;
            font-size: 0.85rem;
            color: #cfe3d6;
            opacity: 0.7;
            margin-top: 2rem;
        }

        /* Copitos de nieve decorativos cayendo arriba de la pantalla */
        .nieve {
            position: fixed;
            top: -10px;
            z-index: 0;
            color: #ffffff;
            opacity: 0.75;
            animation: caer linear infinite;
            pointer-events: none;
        }
        @keyframes caer {
            to { transform: translateY(105vh) rotate(360deg); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def copitos_de_nieve(cantidad: int = 18):
    """Pequeña decoración de nieve cayendo, solo visual."""
    import random

    copos_html = ""
    for _ in range(cantidad):
        izquierda = random.randint(0, 100)
        duracion = round(random.uniform(6, 14), 1)
        retraso = round(random.uniform(0, 10), 1)
        tam = round(random.uniform(0.8, 1.6), 2)
        copos_html += (
            f'<span class="nieve" style="left:{izquierda}vw; font-size:{tam}rem; '
            f'animation-duration:{duracion}s; animation-delay:-{retraso}s;">❄</span>'
        )
    st.markdown(copos_html, unsafe_allow_html=True)


def encabezado(titulo: str, subtitulo: str = ""):
    st.markdown(f'<div class="titulo-navidad">{titulo}</div>', unsafe_allow_html=True)
    if subtitulo:
        st.markdown(f'<div class="subtitulo-navidad">{subtitulo}</div>', unsafe_allow_html=True)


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
    copitos_de_nieve()
    encabezado("🎄 Tu Amigo Secreto 🎁")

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
    st.markdown(f'<div class="saludo">¡Hola, <b>{yo["nombre"]}</b>! 👋</div>', unsafe_allow_html=True)

    if not sorteo_ya_realizado(sb):
        st.markdown("<br>", unsafe_allow_html=True)
        st.info("🕯️ El sorteo todavía no se ha realizado. Te avisaremos cuando esté listo.")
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

    st.markdown(
        f"""
        <div class="tarjeta-regalo">
            <div class="etiqueta">Le vas a regalar a</div>
            <div class="nombre-receptor">🎁 {nombre_receptor} 🎁</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Este resultado quedó guardado desde que se hizo el sorteo y no cambia.")
    st.info(f"💰 El tope del regalo es de ${PRESUPUESTO_MAXIMO} pesos.")

    companeros = companeros_de_actividad(yo["nombre"])
    if companeros:
        st.warning(
            "🎉 Además, recuerda: te toca planear la actividad del 24 junto "
            f"con **{', '.join(companeros)}**."
        )

    st.snow()

    # Marca que esta persona ya vio su resultado (solo para que el
    # administrador vea avances, sin mostrarle a quién le tocó cada quien).
    if not yo.get("abierto_en"):
        sb.table("participantes").update({"abierto_en": "now()"}).eq("id", yo["id"]).execute()


def pantalla_resultado_demo():
    """
    Vista de EJEMPLO, con datos inventados, para que el administrador le
    pueda mostrar a alguien (por ejemplo a su mamá) exactamente cómo se va
    a ver la pantalla real, sin necesidad de haber hecho el sorteo todavía.
    Se accede siempre con el mismo enlace fijo (...?demo=1), no depende de
    ningún participante ni de la base de datos.
    """
    copitos_de_nieve()
    encabezado("🎄 Tu Amigo Secreto 🎁")

    st.info(
        "👀 Esta es una vista de EJEMPLO, con nombres inventados, solo para "
        "mostrar cómo se va a ver la pantalla real. No es un resultado de "
        "verdad."
    )

    st.markdown(
        '<div class="saludo">¡Hola, <b>Juan Pérez (ejemplo)</b>! 👋</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="tarjeta-regalo">
            <div class="etiqueta">Le vas a regalar a</div>
            <div class="nombre-receptor">🎁 María Ejemplo 🎁</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Este resultado quedó guardado desde que se hizo el sorteo y no cambia.")
    st.info(f"💰 El tope del regalo es de ${PRESUPUESTO_MAXIMO} pesos.")
    st.warning(
        "🎉 Además, recuerda: te toca planear la actividad del 24 junto "
        "con **Compañero Ejemplo 1, Compañero Ejemplo 2**."
    )
    st.snow()


# ---------------------------------------------------------------------------
# Panel de administración
# ---------------------------------------------------------------------------
def pantalla_login_admin(sb):
    """
    Pantalla de acceso del administrador. Se llega aquí abriendo el
    desplegable "Iniciar sesión como administrador" en la pantalla
    principal de la app.
    """
    st.markdown(
        """
        <div class="tarjeta" style="text-align:center;">
            <div style="font-size:2.4rem; margin-bottom:0.3rem;">🔐</div>
            <div style="font-size:1.3rem; font-weight:600; color:#fffaf0;">
                Acceso de administrador
            </div>
            <div style="opacity:0.8; margin-top:0.3rem;">
                Esta sección es solo para ti.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    clave = st.text_input("Clave de administrador", type="password", label_visibility="collapsed", placeholder="Escribe tu clave")
    if clave != st.secrets.get("ADMIN_PASSWORD", ""):
        if clave:
            st.error("Clave incorrecta.")
        return

    st.success("Acceso concedido. ✅")

    cantidad = len(sb.table("participantes").select("id").execute().data)
    st.caption(f"👪 {cantidad} participantes cargados automáticamente.")

    tab_prueba, tab_final, tab_enlaces, tab_verif = st.tabs(
        ["🔄 Prueba", "🎲 Sorteo final", "🔗 Enlaces", "✅ Verificar"]
    )

    with tab_prueba:
        st.markdown("**Sorteo de prueba**")
        st.caption(
            "No guarda nada en la base de datos. Se puede correr las veces "
            "que se quiera, por ejemplo para mostrarle al grupo cómo se vería."
        )
        if st.button("🔄 Hacer un sorteo de prueba"):
            mostrar_sorteo_prueba(sb)

        st.divider()
        st.markdown("**Enlace de EJEMPLO para mostrarle a cualquiera**")
        st.caption(
            "Este enlace es siempre el mismo y muestra la pantalla de "
            "resultado con nombres inventados. Sirve para enseñarle a "
            "alguien cómo se va a ver, sin necesidad de hacer el sorteo "
            "final todavía."
        )
        st.code(f"{URL_APP}/?demo=1", language=None)

    with tab_final:
        st.markdown("**Sorteo FINAL**")
        ya_hecho = sorteo_ya_realizado(sb)
        if ya_hecho:
            st.warning("El sorteo final YA se realizó. No se puede repetir. 🔒")
        else:
            st.caption(f"💰 El tope del regalo es de ${PRESUPUESTO_MAXIMO} pesos.")
            st.warning(
                "Esto se guarda de forma permanente y ya no se puede deshacer. "
                "Úsalo solo cuando ya estés seguro."
            )
            if st.button("🎲 Realizar el SORTEO FINAL (una sola vez)"):
                dialogo_confirmar_sorteo_final(sb)

    with tab_enlaces:
        st.markdown("**Enlaces para enviar por WhatsApp**")
        mostrar_enlaces(sb)

    with tab_verif:
        st.markdown("**Verificación** (sin ver el resultado de nadie)")
        mostrar_verificacion(sb)


def asegurar_participantes_cargados(sb):
    """
    Se ejecuta solo, cada vez que alguien abre la app. Si todavía no hay
    participantes en la base de datos (o faltan algunos de los definidos en
    datos_iniciales.py), los carga automáticamente, sin que el administrador
    tenga que entrar a darle clic a ningún botón.
    """
    existentes = {
        p["nombre"]
        for p in sb.table("participantes").select("nombre").execute().data
    }
    faltan = [p for p in PARTICIPANTES if p["nombre"] not in existentes]
    if faltan:
        cargar_participantes(sb)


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

    st.markdown("**Resultado de la prueba** (visible solo aquí, para mostrarle al grupo):")
    for dador_id, receptor_id in asignaciones.items():
        st.write(f"➡️ {nombre_de[dador_id]} le regalaría a **{nombre_de[receptor_id]}**")

    st.write("")
    st.markdown(
        "**Así se vería el enlace que le llegaría a cada quien por WhatsApp** "
        "(son códigos de prueba, no funcionan de verdad; solo es para que vean "
        "el formato antes del sorteo final):"
    )
    for d in datos:
        codigo_prueba = generar_codigo()
        link = f"{URL_APP}/?codigo={codigo_prueba}"
        st.markdown(f"**{d['nombre']}**")
        st.code(mensaje_whatsapp(d["nombre"], link), language=None)


@st.dialog("¿Estás seguro de realizar el sorteo final?")
def dialogo_confirmar_sorteo_final(sb):
    st.write(
        "Esto va a guardar el resultado de forma permanente. Después de "
        "esto, el sorteo queda bloqueado y ya no se puede repetir."
    )
    col_si, col_no = st.columns(2)
    with col_si:
        if st.button("✅ Sí, realizar sorteo", use_container_width=True):
            hacer_sorteo(sb)
            st.rerun()
    with col_no:
        if st.button("❌ Cancelar", use_container_width=True):
            st.rerun()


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

    st.success("¡Sorteo realizado y guardado! Ya no se puede repetir. 🔒")
    st.balloons()


# Distintos saludos navideños, para que los mensajes no se vean todos
# idénticos cuando se mandan uno tras otro por WhatsApp.
SALUDOS_NAVIDENOS = [
    "🎄✨ ¡Hola, {nombre}! ✨🎄",
    "🎅 ¡Ho, ho, ho, {nombre}! 🎅",
    "❄️ ¡Feliz Navidad, {nombre}! ❄️",
    "🔔 ¡Atención, {nombre}! 🔔",
]


def mensaje_whatsapp(nombre: str, link: str) -> str:
    primer_nombre = nombre.split()[0]
    indice = abs(hash(nombre)) % len(SALUDOS_NAVIDENOS)
    saludo = SALUDOS_NAVIDENOS[indice].format(nombre=primer_nombre)

    return (
        f"{saludo}\n\n"
        "Ya estás dentro del sorteo de Amigo Secreto de la familia 🎁\n"
        "Toca tu enlace personal para descubrir a quién le regalas este año:\n\n"
        f"{link}\n\n"
        "💰 Recuerda: el tope del regalo es de $20.000 pesos.\n"
        "🤫 Este enlace es solo tuyo, no lo compartas.\n\n"
        "¡Que la magia de la Navidad te acompañe! 🎅🌟"
    )


def mostrar_enlaces(sb):
    datos = sb.table("participantes").select("nombre, codigo, abierto_en").execute().data
    if not datos:
        st.caption("Todavía no hay participantes cargados.")
        return

    st.caption(
        "📋 Cada bloque de abajo es un mensaje completo, listo para copiar y "
        "pegar directo en el chat de WhatsApp de esa persona."
    )

    for d in datos:
        estado = "✅ ya lo abrió" if d.get("abierto_en") else "⏳ pendiente"
        link = f"{URL_APP}/?codigo={d['codigo']}"
        with st.container():
            st.markdown(f"**{d['nombre']}** &nbsp;·&nbsp; {estado}")
            st.code(mensaje_whatsapp(d["nombre"], link), language=None)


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
    inyectar_estilos()
    sb = get_client()
    asegurar_participantes_cargados(sb)
    codigo = st.query_params.get("codigo")

    if codigo:
        pantalla_resultado(sb, codigo)
        return

    if "demo" in st.query_params:
        pantalla_resultado_demo()
        return

    # Pantalla principal: la misma para todos, en el mismo enlace de la app.
    copitos_de_nieve()
    encabezado("🎄 Amigo Secreto 🎁", "Sorteo familiar de Navidad")

    st.markdown(
        """
        <div class="tarjeta" style="text-align:center;">
            📱 Si recibiste un enlace personal por WhatsApp, ábrelo directamente
            ahí para ver tu resultado.
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("🔐 Iniciar sesión como administrador"):
        pantalla_login_admin(sb)

    st.markdown('<div class="pie-navidad">🎅 ¡Feliz Navidad en familia! 🎄</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
