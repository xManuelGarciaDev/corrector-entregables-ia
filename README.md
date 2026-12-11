# 📝 Corrector Inteligente de Entregables con IA

Aplicación web desarrollada en **Python** y **Streamlit** que automatiza la revisión técnica de prácticas académicas y proyectos de software mediante la API de **Google Gemini (`gemini-3.5-flash-lite`)**.

Compara los requisitos de un enunciado o rúbrica contra el entregable del alumno (proyectos completos en `.zip`, código fuente, memorias en `.docx` o documentos `.pdf` con capturas de pantalla) y genera un informe estructurado con nota estimada, requisitos cumplidos, errores detectados y plan de mejora.

## Características técnicas
* **Análisis Multimodal Real:** Procesamiento nativo de documentos PDF mediante bytes (`types.Part.from_bytes`) para evaluar tanto el texto como las capturas de pantalla de ejecución.
* **Descompresión Inteligente de Proyectos (`.zip`):** Filtrado automático de directorios de compilación y control de versiones (`build/`, `target/`, `.git/`, `.idea/`, `node_modules/`) y control de tamaño máximo por archivo para optimizar el consumo de contexto.
* **Control de Consumo (FinOps / Observabilidad):** Monitorización en tiempo real de tokens de entrada, salida y total consumido por cada auditoría.
* **Gestión Segura de Credenciales:** Soporte híbrido mediante variables de entorno locales (`.env`) y entrada dinámica por sesión para despliegues públicos sin exposición de claves.

## Instalación y uso en local

1. Clona el repositorio:
```bash
git clone https://github.com/TU_USUARIO/corrector-entregables-ia.git
cd corrector-entregables-ia
```

2. Crea y activa un entorno virtual:
```bash
python -m venv .venv
# En Windows:
.venv\Scripts\activate
# En Linux/macOS:
source .venv/bin/activate
```

3. Instala las dependencias:
```bash
pip install -r requirements.txt
```

4. Configura tu clave de API creando un archivo `.env` en la raíz:
```env
GEMINI_API_KEY=tu_clave_de_google_ai_studio
```

5. Ejecuta la aplicación:
```bash
streamlit run app.py
```