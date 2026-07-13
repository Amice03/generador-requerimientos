import os
import sys
import threading
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.dialogs import Messagebox
from tkinter import filedialog
from pathlib import Path
import pypdf
import docx

from . import config
from . import example_loader
from . import gemini_client
from . import document_builder

class RequirementsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Generador Institucional de Requerimientos Funcionales")
        self.root.geometry("1150x850")
        self.root.minsize(950, 750)
        
        # Intentar cargar el icono si existe en assets
        icon_path = Path(config.ASSETS_DIR) / "icon.png"
        if icon_path.exists():
            try:
                icon_img = tb.PhotoImage(file=str(icon_path))
                self.root.iconphoto(False, icon_img)
            except Exception:
                pass

        # Variables
        self.dependencia_var = tb.StringVar(value="UNIDAD DE TRANSFORMACIÓN DIGITAL")
        self.dir_utd = tb.StringVar(value=str(config.DEFAULT_EXAMPLES_UTD_DIR))
        self.dir_ugdci = tb.StringVar(value=str(config.DEFAULT_EXAMPLES_UGDCI_DIR))
        
        self.generation_mode = tb.StringVar(value="creativo")
        self.attached_doc_path = tb.StringVar(value="")
        
        # Crear carpetas si no existen
        for path in [config.DEFAULT_EXAMPLES_UTD_DIR, config.DEFAULT_EXAMPLES_UGDCI_DIR]:
            if not path.exists():
                path.mkdir(parents=True, exist_ok=True)
            
        self.create_widgets()
        self.check_api_key_status()

    def create_widgets(self):
        # Contenedor Base con padding
        base_frame = tb.Frame(self.root, padding=25)
        base_frame.pack(fill=BOTH, expand=True)
        
        # --- ENCABEZADO ---
        header_frame = tb.Frame(base_frame)
        header_frame.pack(fill=X, pady=(0, 20))
        
        title_container = tb.Frame(header_frame)
        title_container.pack(side=LEFT, fill=X, expand=True)
        
        title_label = tb.Label(
            title_container, 
            text="Generador de Requerimientos Funcionales de Software", 
            font=("Segoe UI", 22, "bold"), 
            bootstyle=PRIMARY
        )
        title_label.pack(anchor=W)
        
        subtitle_label = tb.Label(
            title_container, 
            text="Automatización institucional - IA Generativa", 
            font=("Segoe UI", 12, "italic"), 
            bootstyle=INFO
        )
        subtitle_label.pack(anchor=W)
        
        btn_settings = tb.Button(
            header_frame,
            text="⚙ Configuración",
            bootstyle="secondary",
            command=self.open_settings_window
        )
        btn_settings.pack(side=RIGHT, anchor=N)

        # --- NOTEBOOK (PESTAÑAS) ---
        style = tb.Style()
        style.configure('TNotebook.Tab', padding=(20, 8), font=('Segoe UI', 11, 'bold'))
        style.map('TNotebook.Tab', 
                  background=[('selected', style.colors.primary), ('!selected', style.colors.dark)],
                  foreground=[('selected', 'white'), ('!selected', style.colors.light)])
                  
        self.notebook = tb.Notebook(base_frame)
        self.notebook.pack(fill=BOTH, expand=True)
        
        self.tab_utd = tb.Frame(self.notebook)
        self.notebook.add(self.tab_utd, text="Transformación Digital")
        
        self.tab_ugdci = tb.Frame(self.notebook)
        self.notebook.add(self.tab_ugdci, text="Gobierno de Datos")
        
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        
        self.main_content = tb.Frame(self.notebook)
        self.main_content.pack(in_=self.tab_utd, fill=BOTH, expand=True, padx=15, pady=15)
        
        # --- MODO DE GENERACIÓN Y ENTRADA ---
        input_container = tb.Frame(self.main_content)
        input_container.pack(fill=BOTH, expand=True, pady=(0, 15))
        
        # Selector de Modo
        mode_frame = tb.Labelframe(input_container, text=" Modo de Generación ", padding=15, bootstyle=SUCCESS)
        mode_frame.pack(fill=X, pady=(0, 10))
        
        tb.Radiobutton(mode_frame, text="Descripción manual del requerimiento", variable=self.generation_mode, value="creativo", command=self.toggle_input_mode, bootstyle=SUCCESS).pack(side=LEFT, padx=(10, 30))
        tb.Radiobutton(mode_frame, text="Utilizar alguna documentación previa", variable=self.generation_mode, value="estricto", command=self.toggle_input_mode, bootstyle=WARNING).pack(side=LEFT)
        
        # Área de Texto (Modo Creativo)
        self.text_frame = tb.Frame(input_container)
        self.text_frame.pack(fill=BOTH, expand=True)
        
        tb.Label(self.text_frame, text="Escriba la idea base del requerimiento:", font=("Segoe UI", 10, "bold")).pack(anchor=W, pady=(0, 5))
        self.text_idea = tb.Text(self.text_frame, wrap=WORD, font=("Segoe UI", 11), height=7)
        self.text_idea.pack(fill=BOTH, expand=True, side=LEFT)
        
        scrollbar = tb.Scrollbar(self.text_frame, command=self.text_idea.yview, bootstyle=ROUND)
        scrollbar.pack(side=RIGHT, fill=Y, padx=(5, 0))
        self.text_idea.config(yscrollcommand=scrollbar.set)
        
        # Área de Adjuntos (Modo Estricto)
        self.doc_frame = tb.Frame(input_container)
        
        tb.Label(self.doc_frame, text="Adjunte la documentación técnica base (PDF, DOCX, TXT):", font=("Segoe UI", 10, "bold")).pack(anchor=W, pady=(0, 10))
        
        attach_container = tb.Frame(self.doc_frame)
        attach_container.pack(fill=X)
        
        self.btn_attach = tb.Button(attach_container, text="📄 Examinar Archivo", command=self.attach_document, bootstyle=WARNING)
        self.btn_attach.pack(side=LEFT, padx=(0, 15))
        
        self.lbl_attached_file = tb.Label(attach_container, text="Ningún archivo seleccionado", font=("Segoe UI", 10, "italic"), bootstyle=LIGHT)
        self.lbl_attached_file.pack(side=LEFT, fill=X, expand=True)
        
        # --- BOTÓN DE GENERACIÓN ---
        btn_frame = tb.Frame(self.main_content)
        btn_frame.pack(fill=X, pady=15)
        
        self.btn_generate = tb.Button(
            btn_frame, 
            text="⚙ Generar Requerimiento Oficial (.docx)", 
            command=self.start_generation_thread,
            bootstyle=PRIMARY,
            width=35
        )
        self.btn_generate.pack(side=RIGHT, ipady=8)
        
        # Ocultar frame de documento por defecto
        self.toggle_input_mode()
        
        # --- PIE DE PÁGINA Y BARRA DE ESTADO ---
        footer_frame = tb.Frame(base_frame)
        footer_frame.pack(fill=X, side=BOTTOM, pady=(10, 0))
        
        self.status_bar = tb.Label(footer_frame, text="Listo.", bootstyle=INFO, padding=8)
        self.status_bar.pack(side=LEFT, fill=X, expand=True)
        
        author_label = tb.Label(
            footer_frame, 
            text=" Creado por Kenneth Pantoja ", 
            font=("Segoe UI", 9, "bold"), 
            bootstyle=PRIMARY
        )
        author_label.pack(side=RIGHT, padx=(10, 0))
        
    def on_tab_changed(self, event):
        selected_tab_id = self.notebook.select()
        selected_tab_name = self.notebook.tab(selected_tab_id, "text")
        
        if selected_tab_name == "Transformación Digital":
            self.dependencia_var.set("UNIDAD DE TRANSFORMACIÓN DIGITAL")
            self.main_content.pack_forget()
            self.main_content.pack(in_=self.tab_utd, fill=BOTH, expand=True, padx=15, pady=15)
        elif selected_tab_name == "Gobierno de Datos":
            self.dependencia_var.set("UNIDAD DE GOBIERNO DE DATOS Y CIUDAD INTELIGENTE")
            self.main_content.pack_forget()
            self.main_content.pack(in_=self.tab_ugdci, fill=BOTH, expand=True, padx=15, pady=15)

    def open_settings_window(self):
        settings_win = tb.Toplevel(self.root)
        settings_win.title("Configuración")
        settings_win.geometry("650x450")
        settings_win.minsize(550, 400)
        
        settings_win.transient(self.root)
        settings_win.grab_set()
        
        container = tb.Frame(settings_win, padding=20)
        container.pack(fill=BOTH, expand=True)
        
        title = tb.Label(container, text="Configuración y Entorno", font=("Segoe UI", 16, "bold"), bootstyle=PRIMARY)
        title.pack(anchor=W, pady=(0, 20))
        
        # Estado de API Key
        api_frame = tb.Frame(container)
        api_frame.pack(fill=X, pady=(0, 15))
        
        key_status_label = tb.Label(api_frame, text="Estado de GEMINI_API_KEY:", font=("Segoe UI", 10, "bold"))
        key_status_label.pack(side=LEFT, padx=(0, 10))
        
        self.api_status_val = tb.Label(api_frame, text="Verificando...", font=("Segoe UI", 10))
        self.api_status_val.pack(side=LEFT, padx=(0, 10))
        
        btn_key_config = tb.Button(api_frame, text="Configurar Clave", command=self.configure_api_key, bootstyle="info-outline")
        btn_key_config.pack(side=LEFT)
        
        self.check_api_key_status()
        
        # Dependencia
        dep_frame = tb.Frame(container)
        dep_frame.pack(fill=X, pady=(0, 20))
        
        dep_label = tb.Label(dep_frame, text="Dependencia Solicitante:", font=("Segoe UI", 10, "bold"))
        dep_label.pack(side=LEFT, padx=(0, 10))
        
        tb.Radiobutton(dep_frame, text="Transformación Digital", variable=self.dependencia_var, value="UNIDAD DE TRANSFORMACIÓN DIGITAL", bootstyle=INFO).pack(side=LEFT, padx=(0, 15))
        tb.Radiobutton(dep_frame, text="Gobierno de Datos", variable=self.dependencia_var, value="UNIDAD DE GOBIERNO DE DATOS Y CIUDAD INTELIGENTE", bootstyle=INFO).pack(side=LEFT)
        
        # Cuadro 1: Rutas: Transformación Digital
        frame_utd = tb.Labelframe(container, text=" Rutas: Transformación Digital ", padding=15, bootstyle=PRIMARY)
        frame_utd.pack(fill=X, pady=(0, 15))
        
        tb.Entry(frame_utd, textvariable=self.dir_utd).pack(side=LEFT, fill=X, expand=True, padx=(0, 10))
        tb.Button(frame_utd, text="Examinar", command=lambda: self.browse_examples_folder(self.dir_utd), bootstyle=PRIMARY).pack(side=RIGHT)
        
        # Cuadro 2: Rutas: Gobierno de Datos
        frame_ugdci = tb.Labelframe(container, text=" Rutas: Gobierno de Datos ", padding=15, bootstyle=WARNING)
        frame_ugdci.pack(fill=X, pady=(0, 20))
        
        tb.Entry(frame_ugdci, textvariable=self.dir_ugdci).pack(side=LEFT, fill=X, expand=True, padx=(0, 10))
        tb.Button(frame_ugdci, text="Examinar", command=lambda: self.browse_examples_folder(self.dir_ugdci), bootstyle=WARNING).pack(side=RIGHT)
        
        # Botón Cerrar
        btn_close = tb.Button(container, text="Cerrar", command=settings_win.destroy, bootstyle=LIGHT)
        btn_close.pack(side=RIGHT)

    def toggle_input_mode(self):
        mode = self.generation_mode.get()
        if mode == "creativo":
            self.doc_frame.pack_forget()
            self.text_frame.pack(fill=BOTH, expand=True)
            self.btn_generate.configure(bootstyle=PRIMARY)
        else:
            self.text_frame.pack_forget()
            self.doc_frame.pack(fill=BOTH, expand=True)
            self.btn_generate.configure(bootstyle=WARNING)

    def attach_document(self):
        file_path = filedialog.askopenfilename(
            title="Seleccionar Documentación Técnica",
            filetypes=[("Documentos", "*.pdf *.docx *.txt"), ("PDF", "*.pdf"), ("Word", "*.docx"), ("Texto", "*.txt")]
        )
        if file_path:
            self.attached_doc_path.set(file_path)
            self.lbl_attached_file.config(text=os.path.basename(file_path), bootstyle=SUCCESS)

    def read_document_text(self, filepath):
        ext = Path(filepath).suffix.lower()
        text = ""
        try:
            if ext == ".pdf":
                with open(filepath, "rb") as f:
                    reader = pypdf.PdfReader(f)
                    for page in reader.pages:
                        extracted = page.extract_text()
                        if extracted:
                            text += extracted + "\n"
            elif ext == ".docx":
                doc = docx.Document(filepath)
                for para in doc.paragraphs:
                    text += para.text + "\n"
            elif ext == ".txt":
                with open(filepath, "r", encoding="utf-8") as f:
                    text = f.read()
        except Exception as e:
            raise RuntimeError(f"No se pudo extraer el texto del archivo: {e}")
        return text.strip()

    def check_api_key_status(self):
        """Verifica si la variable de entorno GEMINI_API_KEY está configurada."""
        is_valid, _ = config.validate_config()
        if hasattr(self, 'api_status_val') and self.api_status_val.winfo_exists():
            if is_valid:
                self.api_status_val.config(text="CONFIGURADA", bootstyle=SUCCESS)
            else:
                self.api_status_val.config(text="NO CONFIGURADA (FALTA GEMINI_API_KEY)", bootstyle=DANGER)

    def configure_api_key(self):
        """Abre un cuadro de diálogo para ingresar la API Key y la guarda en .env."""
        from tkinter import simpledialog
        key = simpledialog.askstring("Configurar API Key", "Ingrese su GEMINI_API_KEY:", parent=self.root)
        if key:
            key = key.strip()
            # Guardar en BASE_DIR / ".env"
            env_file = Path(config.BASE_DIR) / ".env"
            try:
                with open(env_file, "w", encoding="utf-8") as f:
                    f.write(f"GEMINI_API_KEY={key}\n")
                
                # Recargar configuración
                config.reload_config()
                self.check_api_key_status()
                Messagebox.show_info(f"La API Key se ha guardado exitosamente en:\n{env_file}", "Configuración Guardada")
            except Exception as e:
                Messagebox.show_error(f"No se pudo escribir el archivo de configuración .env:\n{e}", "Error al guardar")

    def browse_examples_folder(self, string_var):
        """Abre un diálogo para seleccionar la carpeta de ejemplos."""
        selected = filedialog.askdirectory(initialdir=string_var.get())
        if selected:
            string_var.set(selected)

    def update_status(self, text):
        """Actualiza el texto de la barra de estado de manera segura para hilos."""
        self.root.after(0, lambda: self.status_bar.config(text=text))

    def set_gui_state(self, enabled=True):
        """Habilita o deshabilita los controles de la interfaz durante el procesamiento."""
        state = NORMAL if enabled else DISABLED
        self.root.after(0, lambda: self.btn_generate.config(state=state))
        self.root.after(0, lambda: self.text_idea.config(state=state))
        self.root.after(0, lambda: self.btn_attach.config(state=state))

    def start_generation_thread(self):
        """Inicia el hilo de generación para evitar congelar la interfaz."""
        mode = self.generation_mode.get()
        user_idea = ""
        doc_text = None
        
        if mode == "creativo":
            user_idea = self.text_idea.get("1.0", END).strip()
            if not user_idea:
                Messagebox.show_warning("Por favor, ingrese una idea o descripción del requerimiento.", "Entrada Vacía")
                return
        else:
            filepath = self.attached_doc_path.get()
            if not filepath or not os.path.exists(filepath):
                Messagebox.show_warning("Por favor, adjunte un documento técnico válido.", "Documento Faltante")
                return
            user_idea = "Generar requerimiento formal basado en la documentación técnica adjunta."
            
        dependencia_actual = self.dependencia_var.get()
        
        # Validar configuración
        is_valid, err_msg = config.validate_config()
        if not is_valid:
            Messagebox.show_error(err_msg, "Error de Configuración")
            return
            
        # Seleccionar la carpeta basada en la dependencia
        if dependencia_actual == "UNIDAD DE TRANSFORMACIÓN DIGITAL":
            folder_path = self.dir_utd.get()
        else:
            folder_path = self.dir_ugdci.get()
            
        # Iniciar hilo de procesamiento
        self.set_gui_state(False)
        thread = threading.Thread(
            target=self.generate_requirement_process, 
            args=(user_idea, doc_text, mode, folder_path, dependencia_actual),
            daemon=True
        )
        thread.start()

    def generate_requirement_process(self, user_idea, doc_text, mode, folder_path, dependencia_actual):
        try:
            # 0. Extraer texto si es modo estricto
            is_strict = (mode == "estricto")
            if is_strict:
                self.update_status("Extrayendo texto del documento adjunto...")
                filepath = self.attached_doc_path.get()
                doc_text = self.read_document_text(filepath)
                if not doc_text:
                    raise ValueError("El documento parece estar vacío o no se pudo extraer su texto.")

            # 1. Cargar y seleccionar ejemplos
            self.update_status("Buscando ejemplos relevantes en .docx...")
            relevant_examples = []
            if os.path.exists(folder_path):
                # Usar el documento técnico para buscar ejemplos relevantes (primeros 500 chars)
                search_query = user_idea if mode == "creativo" else doc_text[:500]
                relevant_examples = example_loader.select_relevant_examples(search_query, folder_path, top_n=3)
                if relevant_examples:
                    filenames = ", ".join([ex['filename'] for ex in relevant_examples])
                    self.update_status(f"Ejemplos relevantes encontrados: {filenames}")
                else:
                    self.update_status("No se encontraron ejemplos .docx válidos en la carpeta.")
            else:
                self.update_status("La carpeta de ejemplos no existe. Continuando sin ejemplos.")

            # 2. Generar con Gemini
            self.update_status("Enviando prompt a Gemini API (generando JSON estructurado)...")
            api_key = config.GEMINI_API_KEY
            
            requirement_structured = gemini_client.generate_functional_requirement(
                user_idea=user_idea,
                examples=relevant_examples,
                api_key=api_key,
                dependencia=dependencia_actual,
                document_text=doc_text,
                is_strict_mode=is_strict
            )

            # 3. Preguntar dónde guardar el archivo
            self.update_status("Esperando selección de ruta de guardado...")
            import re
            import unicodedata
            
            # Limpiar acentos y extraer palabras clave para un nombre formal y conciso
            texto_base = unicodedata.normalize('NFKD', requirement_structured.objetivo_general).encode('ASCII', 'ignore').decode('utf-8')
            palabras = [p.capitalize() for p in re.findall(r'[a-zA-Z0-9]+', texto_base) if len(p) > 2]
            
            # Tomar máximo 4 o 5 palabras clave
            sufijo = "_".join(palabras[:5])
            if not sufijo:
                sufijo = "Requerimiento_Funcional"
                
            default_filename = f"{requirement_structured.codigo}_{sufijo}.docx"
            
            # Lanzar el diálogo de guardado en el hilo principal
            output_file = filedialog.asksaveasfilename(
                title="Guardar Requerimiento Funcional",
                defaultextension=".docx",
                filetypes=[("Documento Word", "*.docx")],
                initialfile=default_filename
            )
            
            if not output_file:
                self.update_status("Guardado cancelado por el usuario.")
                self.set_gui_state(True)
                return

            # 4. Construir Documento Word
            self.update_status("Rellenando plantilla Word...")
            template_path = Path(config.ASSETS_DIR) / "plantilla.docx"
            document_builder.build_docx_report(requirement_structured, output_file, str(template_path), dependencia_actual)
            
            self.update_status(f"¡Requerimiento creado con éxito! Guardado en: {os.path.basename(output_file)}")
            self.set_gui_state(True)
            
            # Preguntar si desea abrir el archivo
            self.root.after(0, lambda: self.prompt_open_file(output_file))
            
        except Exception as e:
            import traceback
            err_msg = traceback.format_exc()
            self.update_status("Error durante el proceso.")
            self.set_gui_state(True)
            # Mostrar error en cuadro de diálogo
            self.root.after(0, lambda: Messagebox.show_error(f"Se produjo un error:\n\n{str(e)}", "Error de Generación"))

    def prompt_open_file(self, file_path):
        """Pregunta al usuario si desea abrir el documento recién generado."""
        resp = Messagebox.show_question(
            "El requerimiento se ha generado e institucionalizado con éxito.\n\n¿Desea abrir el documento de Word?",
            "Generación Exitosa"
        )
        if str(resp).strip().lower() in ["yes", "sí", "si", "ok", "true", "aceptar"]:
            try:
                os.startfile(file_path)
            except Exception as e:
                Messagebox.show_error(f"No se pudo abrir el archivo de forma automática:\n{e}", "Error al abrir")

def main():
    # Soporte para DPI alto en Windows
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
        
    # Inicializar con ttkbootstrap, tema superhero (oscuro elegante)
    app_window = tb.Window(themename="superhero")
    app = RequirementsApp(app_window)
    app_window.mainloop()
