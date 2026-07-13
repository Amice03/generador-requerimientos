# Generador Institucional de Requerimientos Funcionales de Software

Esta aplicación de escritorio local para Windows automatiza la elaboración de documentos formales de requerimientos funcionales en formato Word (`.docx`). Utiliza la API de Gemini (SDK oficial `google-genai`) para generar el contenido estructurado y la librería `python-docx` para darle un acabado formal e institucional.

Además, permite la carga de ejemplos previos en formato `.docx` y `.pdf` y selecciona de manera inteligente (mediante algoritmos de similitud de texto TF-IDF) los 3 ejemplos más parecidos a la idea corta ingresada por el usuario, mejorando el resultado final al imitar el estilo de redacción de su institución.

## Estructura del Proyecto

```text
├── ejemplos_requerimientos/      # Carpeta donde colocar requerimientos .docx y .pdf de ejemplo
│   └── README_EJEMPLOS.txt       # Explicación de cómo usar los ejemplos
├── config.py                     # Configuración del entorno e inicialización de rutas
├── document_builder.py           # Generador de estilo institucional y tablas en Word
├── example_loader.py             # Lector de archivos .docx / .pdf y buscador de similitud semántica
├── gemini_client.py              # Cliente de la API de Gemini con respuestas estructuradas
├── main.py                       # Interfaz gráfica (GUI) en Tkinter con subprocesos (Threading)
├── requirements.txt              # Dependencias del proyecto
└── README.md                     # Este archivo de instrucciones
```

---

## Requisitos Previos

* **Python 3.11** o superior instalado en Windows.
* Una **API Key de Gemini** (puede obtenerse gratuitamente en Google AI Studio).

---

## Instalación y Configuración

### 1. Clonar o copiar el proyecto en una carpeta local
Abra la consola de comandos en la carpeta del proyecto.

### 2. Crear y activar un entorno virtual (Recomendado)
```bash
python -m venv venv
```
Para activarlo en Windows:
* **PowerShell**:
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
* **Símbolo del sistema (CMD)**:
  ```cmd
  .\venv\Scripts\activate.bat
  ```

### 3. Instalar las dependencias
Con el entorno virtual activado, instale las librerías necesarias:
```bash
pip install -r requirements.txt
```

---

## Configuración de la API Key

La aplicación requiere la variable de entorno `GEMINI_API_KEY` para conectarse con la inteligencia artificial. No deje nunca su API Key escrita directamente en el código de la aplicación.

Tiene dos opciones para configurarla:

### Opción A: Archivo `.env` (Más fácil para desarrollo local)
Cree un archivo llamado `.env` en la raíz del proyecto y agregue la siguiente línea:
```env
GEMINI_API_KEY=tu_api_key_real_aqui
```

### Opción B: Variable de Entorno del Sistema (Windows)
Antes de ejecutar la aplicación, defina la variable en su terminal activa:
* **PowerShell**:
  ```powershell
  $env:GEMINI_API_KEY="tu_api_key_real_aqui"
  ```
* **CMD**:
  ```cmd
  set GEMINI_API_KEY=tu_api_key_real_aqui
  ```
*(Para producción, se puede configurar de forma permanente en las Propiedades del Sistema -> Variables de entorno de Windows).*

---

## Ejecución del Proyecto

Para iniciar la interfaz gráfica de la aplicación, simplemente ejecute:
```bash
python main.py
```

### Instrucciones de uso en la GUI:
1. Verifique que el estado de la API Key aparezca como **CONFIGURADA** en verde.
2. Ingrese una idea corta de su requerimiento (ej. *"Módulo para gestionar reservas de salas de reuniones institucionales, con notificaciones por correo"*).
3. (Opcional) Si desea usar ejemplos de referencia, coloque archivos `.docx` en la carpeta `ejemplos_requerimientos`. Puede seleccionar otra carpeta con el botón **Seleccionar...**.
4. Haga clic en **Generar Requerimiento Word (.docx)**.
5. El sistema procesará la información en un hilo secundario sin congelar la ventana.
6. Se abrirá una ventana de diálogo para elegir la ruta donde desea guardar el nuevo documento `.docx`.
7. Una vez completado, se le preguntará si desea abrir el archivo generado automáticamente en Word.

---

## Empaquetamiento a Ejecutable (`.exe`) con PyInstaller

Para generar un archivo ejecutable autocontenido que el usuario final pueda ejecutar en Windows sin necesidad de tener Python instalado:

### 1. Instalar PyInstaller (ya incluido en requirements.txt)
Asegúrese de estar dentro de su entorno virtual.

### 2. Ejecutar el comando de compilación
Ejecute el siguiente comando en la raíz del proyecto:
```bash
pyinstaller --clean --noconfirm --onefile --windowed --name "GeneradorRequerimientos" main.py
```

### Explicación de los parámetros de PyInstaller:
* `--clean`: Limpia la caché de compilaciones anteriores antes de comenzar.
* `--noconfirm`: Sobrescribe carpetas de salida anteriores sin preguntar.
* `--onefile`: Compila toda la aplicación y sus librerías en un único archivo ejecutable `.exe`.
* `--windowed` (o `-w`): Oculta la ventana de la consola de comandos de fondo al iniciar el programa (ejecución 100% gráfica).
* `--name "GeneradorRequerimientos"`: Especifica el nombre que tendrá el archivo ejecutable resultante.

### 3. Resultado de la compilación
Una vez finalizado el proceso de PyInstaller:
1. El archivo ejecutable `GeneradorRequerimientos.exe` se creará dentro de la carpeta `dist/`.
2. Puede mover este ejecutable a cualquier ubicación de su computadora o compartirlo con otros usuarios de Windows.
3. **Comportamiento en producción**: Cuando ejecute por primera vez `GeneradorRequerimientos.exe`, este detectará automáticamente si existe la carpeta `ejemplos_requerimientos/` al lado del archivo `.exe`. Si no existe, la creará de forma automática para que pueda colocar allí sus archivos `.docx` o `.pdf` de ejemplo.

---

## Cómo agregar nuevos ejemplos `.docx` y `.pdf`

Para que el sistema aprenda del estilo institucional de su organización:
1. Diríjase a la carpeta `ejemplos_requerimientos/` al lado de su ejecutable (o código fuente).
2. Guarde allí copias de sus requerimientos funcionales institucionales previos que estén en formato Word (`.docx`) o PDF (`.pdf`).
3. La aplicación lee dinámicamente todo el contenido de los documentos al hacer clic en generar y selecciona los 3 más parecidos a la nueva idea, usándolos como plantillas conceptuales para alimentar a Gemini.
