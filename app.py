import os
import io
import zipfile
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from docx import Document

# Cargar variables de entorno locales (.env)
load_dotenv()

st.set_page_config(page_title="Corrector de Entregables IA", page_icon="📝", layout="wide")

# --- CONFIGURACIÓN DE SEGURIDAD Y LÍMITES ---
CARPETAS_IGNORADAS = {".git", ".idea", ".gradle", "build", "target", "node_modules", "__pycache__", ".venv", "venv"}
EXTENSIONES_VALIDAS = {".pdf", ".docx", ".txt", ".md", ".java", ".kt", ".py", ".xml", ".sql", ".json", ".c", ".cpp", ".html", ".css", ".js"}
MAX_TAMANO_BYTES = 2 * 1024 * 1024  # 2 MB por archivo individual
MAX_ARCHIVOS_ZIP = 25               # Máximo de archivos a analizar dentro de un ZIP

# --- BARRA LATERAL (CONFIGURACIÓN MULTI-USUARIO) ---
with st.sidebar:
    st.header("⚙️ Configuración")
    clave_entorno = os.getenv("GEMINI_API_KEY", "")
    
    if clave_entorno:
        st.success("✅ API Key cargada desde entorno local.")
        api_key_usuario = st.text_input("Usar otra API Key (opcional):", type="password")
        api_key_final = api_key_usuario.strip() if api_key_usuario.strip() else clave_entorno
    else:
        api_key_final = st.text_input(
            "Introduce tu Gemini API Key:",
            type="password",
            help="Consíguela gratis en aistudio.google.com"
        ).strip()
        if api_key_final:
            st.success("✅ API Key cargada correctamente.")
        else:
            st.link_button("🔑 Conseguir API Key gratis en Google AI Studio", "https://aistudio.google.com/apikey")

    st.divider()
    st.markdown("**Límites de seguridad activos:**")
    st.caption(f"• Máx. {MAX_ARCHIVOS_ZIP} archivos por proyecto ZIP\n• Máx. 2 MB por archivo individual\n• Exclusión automática de carpetas `build/`, `.git/`, `.idea/`")

# --- FUNCIONES DE PROCESAMIENTO ---
def procesar_bytes(nombre_archivo, datos_bytes):
    nombre = nombre_archivo.lower()
    
    if nombre.endswith(".pdf"):
        return [
            f"\n--- ARCHIVO PDF: {nombre_archivo} ---\n",
            types.Part.from_bytes(data=datos_bytes, mime_type="application/pdf")
        ]
        
    elif nombre.endswith(".docx"):
        doc = Document(io.BytesIO(datos_bytes))
        partes_texto = [p.text for p in doc.paragraphs if p.text.strip()]
        for tabla in doc.tables:
            for fila in tabla.rows:
                partes_texto.append(" | ".join([celda.text.strip() for celda in fila.cells]))
        return [f"\n--- ARCHIVO WORD: {nombre_archivo} ---\n" + "\n".join(partes_texto) + "\n"]
        
    else:
        contenido = datos_bytes.decode("utf-8", errors="ignore")
        return [f"\n--- ARCHIVO DE CÓDIGO: {nombre_archivo} ---\n{contenido}\n"]

def preparar_contenido(archivo):
    nombre = archivo.name.lower()
    datos = archivo.getvalue()
    archivos_procesados = []
    avisos = []

    if nombre.endswith(".zip"):
        resultado = [f"\n=== CONTENIDO DEL PROYECTO ZIP: {archivo.name} ===\n"]
        with zipfile.ZipFile(io.BytesIO(datos), "r") as z:
            for info in z.infolist():
                ruta = info.filename
                if ruta.endswith("/"):
                    continue
                
                partes_ruta = set(ruta.split("/"))
                if partes_ruta.intersection(CARPETAS_IGNORADAS):
                    continue
                
                _, ext = os.path.splitext(ruta.lower())
                if ext not in EXTENSIONES_VALIDAS:
                    continue

                if info.file_size > MAX_TAMANO_BYTES:
                    avisos.append(f"Omitido por tamaño (>2 MB): `{ruta}`")
                    continue

                if len(archivos_procesados) >= MAX_ARCHIVOS_ZIP:
                    avisos.append(f"Límite de {MAX_ARCHIVOS_ZIP} archivos alcanzado. Se omitió el resto del ZIP.")
                    break

                resultado.extend(procesar_bytes(ruta, z.read(ruta)))
                archivos_procesados.append(ruta)

        return resultado, archivos_procesados, avisos
    else:
        if len(datos) > MAX_TAMANO_BYTES:
            return [], [], [f"El archivo `{archivo.name}` supera el límite de 2 MB."]
        return procesar_bytes(archivo.name, datos), [archivo.name], []

# --- INTERFAZ PRINCIPAL ---
st.title("📝 Corrector Inteligente de Entregables")
st.caption("Auditoría técnica multimodal con IA: evalúa proyectos completos (.zip), código fuente, memorias y capturas de pantalla.")

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Enunciado / Rúbrica")
    archivo_enunciado = st.file_uploader(
        "Sube el PDF o DOCX con lo que pide el profesor",
        type=["pdf", "docx", "txt", "md"],
        key="enunciado"
    )
    texto_enunciado_manual = st.text_area(
        "O pega aquí el enunciado directamente (opcional):",
        height=120
    )

with col2:
    st.subheader("2. Tu Entregable")
    archivos_entrega = st.file_uploader(
        "Sube tu proyecto en .ZIP, tu memoria en PDF (con capturas) o archivos sueltos",
        type=["zip", "pdf", "docx", "txt", "md", "java", "kt", "py", "xml", "sql", "json", "c", "cpp"],
        accept_multiple_files=True,
        key="entrega"
    )

# --- EJECUCIÓN ---
if st.button("🔍 Corregir Entregable con IA", type="primary", use_container_width=True):
    if not api_key_final:
        st.error("🔑 Falta la API Key. Introdúcela en la barra lateral izquierda para continuar.")
        st.stop()

    client = genai.Client(api_key=api_key_final)
    contenidos_envio = []
    lista_auditada = []
    todos_avisos = []

    # 1. Procesar enunciado
    if archivo_enunciado:
        contenidos_envio.append("=== ENUNCIADO DE LA PRÁCTICA ===")
        partes, _, avisos = preparar_contenido(archivo_enunciado)
        contenidos_envio.extend(partes)
        todos_avisos.extend(avisos)
    elif texto_enunciado_manual.strip():
        contenidos_envio.append(f"=== ENUNCIADO DE LA PRÁCTICA ===\n{texto_enunciado_manual.strip()}")
    else:
        st.warning("⚠️ Por favor, sube un archivo con el enunciado o pégalo en el cuadro de texto.")
        st.stop()

    # 2. Procesar entrega
    if not archivos_entrega:
        st.warning("⚠️ Por favor, sube al menos un archivo de tu entregable.")
        st.stop()

    contenidos_envio.append("\n=== ENTREGABLE DEL ALUMNO ===")
    for archivo in archivos_entrega:
        partes, procesados, avisos = preparar_contenido(archivo)
        contenidos_envio.extend(partes)
        lista_auditada.extend(procesados)
        todos_avisos.extend(avisos)

    if not lista_auditada:
        st.error("❌ No se encontraron archivos válidos para analizar dentro de la entrega.")
        st.stop()

    instruccion_sistema = """
    Eres un profesor técnico senior de ciclos formativos de informática (DAM/DAW/ASIR) y auditor de calidad de software.
    Evalúa el entregable del alumno comparándolo estrictamente con el enunciado proporcionado.
    Revisa tanto el código fuente (incluyendo estructura de paquetes y ficheros extraídos de ZIP) como las capturas de pantalla adjuntas en los documentos PDF.
    
    Estructura tu respuesta obligatoriamente en estas 4 secciones claras en Markdown:
    1. **Nota Estimada (0 a 10):** Justifica brevemente la calificación según los requisitos cumplidos.
    2. **Requisitos Cumplidos:** Lista de puntos que están bien resueltos (incluyendo evidencias visuales si las hay).
    3. **Errores Detectados y Requisitos Faltantes:** Qué falla, qué falta respecto al enunciado o qué malas prácticas hay.
    4. **Plan de Mejora Rápida:** Pasos concretos para subir la nota antes de entregarlo definitivamente.
    
    Sé directo, constructivo y técnico.
    """

    with st.spinner("Analizando arquitectura, código fuente y evidencias visuales..."):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=contenidos_envio,
                config=types.GenerateContentConfig(
                    system_instruction=instruccion_sistema,
                    temperature=0.2
                )
            )

            # Mostrar resumen de archivos auditados y avisos si los hubo
            with st.expander(f"📂 Archivos analizados ({len(lista_auditada)})", expanded=False):
                for item in lista_auditada:
                    st.text(f"• {item}")
                for aviso in todos_avisos:
                    st.warning(aviso)

            st.divider()
            st.subheader("📊 Informe de Corrección")
            st.markdown(response.text)

            # Botón para descargar el informe
            st.download_button(
                label="⬇️ Descargar Informe de Corrección (.md)",
                data=response.text,
                file_name="informe_correccion_ia.md",
                mime="text/markdown"
            )

            # Métricas de consumo
            tokens_in = response.usage_metadata.prompt_token_count
            tokens_out = response.usage_metadata.candidates_token_count
            tokens_total = response.usage_metadata.total_token_count

            st.divider()
            st.subheader("⚡ Control de Consumo y Rendimiento (Métricas API)")
            m1, m2, m3 = st.columns(3)
            m1.metric("Tokens de Entrada (Contexto + Archivos)", f"{tokens_in:,}")
            m2.metric("Tokens de Salida (Informe)", f"{tokens_out:,}")
            m3.metric("Total Tokens Consumidos", f"{tokens_total:,}")

        except Exception as e:
            st.error(f"Error al procesar la solicitud con la API: {e}")