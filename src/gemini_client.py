import json
from typing import List, Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from google.genai.errors import APIError

# Definir la estructura Pydantic para forzar a Gemini a devolver JSON válido y tipado.
class HistoriaUsuario(BaseModel):
    titulo: str = Field(description="Título representativo de la historia de usuario (ej. Autenticación de usuarios)")
    prioridad: str = Field(description="Prioridad de la historia (Alta, Media, Baja)")
    como: str = Field(description="Rol del usuario que realiza la acción (ej. Como Administrador...)")
    quiero: str = Field(description="La funcionalidad que se desea (ej. Quiero poder visualizar el dashboard...)")
    para: str = Field(description="El beneficio o justificación de negocio (ej. Para tomar decisiones en tiempo real...)")

class PasoFlujo(BaseModel):
    paso: int = Field(description="Número correlativo de paso iniciando en 1")
    accion: str = Field(description="Descripción del paso que ejecuta el usuario o el sistema")

class HistoriaUsuarioCompleta(HistoriaUsuario):
    flujo_acciones: List[PasoFlujo] = Field(description="Flujo de pasos ordenados lógicamente exclusivos para esta historia de usuario")
    resultado_esperado: str = Field(description="Descripción clara, humana y concisa del resultado final que obtiene el usuario al completar este flujo con éxito", default="")

class RequerimientoEstructurado(BaseModel):
    codigo: str = Field(description="Código del requerimiento funcional auto-generado (ej. RF-001 o RF-XXX)")
    clasificacion: str = Field(description="Clasificación técnica o funcional (ej. Gestión de Usuarios, Reportes, Seguridad)")
    objetivo_general: str = Field(description="Objetivo general claro de lo que este requerimiento busca lograr")
    descripcion: str = Field(description="Descripción detallada y formal del requerimiento y su alcance")
    historias_usuario: List[HistoriaUsuarioCompleta] = Field(description="Lista de historias de usuario que detallan los casos de uso con su flujo y resultado esperado")

def generate_functional_requirement(user_idea: str, examples: List[dict], api_key: str, dependencia: str = "UNIDAD DE TRANSFORMACIÓN DIGITAL", document_text: str = None, is_strict_mode: bool = False) -> RequerimientoEstructurado:
    """
    Consume la API de Gemini para generar un requerimiento estructurado basado en la idea del usuario
    y ejemplos de referencia (si existen).
    
    Retorna una instancia de RequerimientoEstructurado.
    """
    if not api_key:
        raise ValueError("La API Key de Gemini es obligatoria.")

    # Inicializar el cliente oficial google-genai
    client = genai.Client(api_key=api_key)
    
    # Preparar el contexto de ejemplos si existen
    examples_context = ""
    if examples:
        examples_context = f"A continuación, se presentan ejemplos de requerimientos institucionales de la dependencia '{dependencia}' para que tomes como referencia en cuanto a estilo, nivel de detalle y formalidad:\n\n"
        for i, ex in enumerate(examples):
            examples_context += f"--- EJEMPLO DE REFERENCIA {i+1} (Archivo: {ex['filename']}) ---\n"
            examples_context += f"{ex['text']}\n"
            examples_context += "---------------------------------------------------------\n\n"
    else:
        examples_context = f"No se proporcionaron ejemplos previos. Genera el requerimiento para la dependencia '{dependencia}' con el más alto estándar formal, técnico e institucional.\n"

    # Prompt del sistema y del usuario
    system_instruction = (
        "Actúas como un Analista de Sistemas Senior y Arquitecto de Software Experto. "
        "Tu tarea es elaborar un requerimiento funcional de software institucional sumamente formal y detallado. "
        "Debes estructurar tu respuesta estrictamente bajo el formato JSON requerido.\n\n"
        "REGLAS INQUEBRANTABLES DE REDACCIÓN Y ESTILO:\n"
        "1. ELIMINA REDUNDANCIAS: Suprime repeticiones de ideas, frases o palabras que no aporten información nueva. Cada concepto debe expresarse una sola vez de forma concisa y directa.\n"
        "2. CERO PRIMERA PERSONA: Escribe estrictamente en tono impersonal o en tercera persona (ej: 'se realizó', 'el área requiere', 'el equipo llevó a cabo'). JAMÁS uses primera persona ('yo', 'nosotros', 'nuestro', 'mi', 'queremos').\n"
        "3. TONO FORMAL PERO ACCESIBLE: Sustituye jerga técnica y terminología hiper-especializada por un lenguaje formal, profesional y accesible para un público general. Mantén el estándar institucional sin sacrificar la comprensión.\n"
        "4. VIÑETAS OBLIGATORIAS EN EL CAMPO 'quiero' (Cero basura visual): Es OBLIGATORIO usar viñetas (formato Markdown con guiones '- ') para listar cada funcionalidad de forma separada y clara dentro del campo 'quiero' de las historias de usuario. ESTÁ ESTRICTAMENTE PROHIBIDO escribir bloques de texto corrido o párrafos largos en el campo 'quiero'. Hazlo legible y directo.\n"
        "5. PROHIBIDO LENGUAJE ROBÓTICO O DE RELLENO (Simplifica la descripción): Sé directo y al grano. ESTÁ ESTRICTAMENTE PROHIBIDO usar palabrería robótica o frases introductorias de relleno (ejemplo prohibido: 'optimizando la interacción exhaustiva', 'garantizando una experiencia integral', 'El presente documento detalla...'). Las descripciones deben ser súper claras, directas y humanas (ejemplo correcto: 'El módulo permitirá a los ciudadanos consultar...').\n"
        "6. PROHIBIDO INVENTAR APIs O JERGA TÉCNICA (Enfoque UI y pasos reales): En el flujo de acciones, enfócate EXCLUSIVAMENTE en pasos humanos, reales y en la interacción con la interfaz gráfica (lo que el usuario ve y hace en la pantalla, como botones, menús, clics). ESTÁ ESTRICTAMENTE PROHIBIDO inventar, asumir o mencionar rutas de API (endpoints como /api/v1/...), links, nombres de bases de datos, métodos HTTP (GET/POST) o cualquier jerga de backend en los pasos del flujo. Redacta acciones reales (ej: 'El ciudadano selecciona...', 'El sistema presenta...').\n"
        "7. ACTORES Y REDUCCIÓN DE PASOS: En el flujo, los actores van con mayúscula (Ej: 'El Ciudadano', 'El Sistema'). Simplifica la redacción y combina acciones desde la perspectiva del usuario (Ej: prefiere 'El Ciudadano visualiza el módulo' en lugar de 'El sistema presenta y el ciudadano ve').\n"
        "8. RESULTADOS OBLIGATORIOS: ESTÁ ESTRICTAMENTE PROHIBIDO dejar el campo 'resultado_esperado' vacío en las historias de usuario. Debes redactar un párrafo súper claro, empático y al grano resumiendo lo que el usuario logra tras completar el flujo (Ej: 'El ciudadano puede consultar el saldo...').\n\n"
        "ES MANDATORIO QUE IMITES EL NIVEL DE FORMALIDAD DE LOS EJEMPLOS PROVISTOS, PERO APLICANDO ESTRICTAMENTE LAS REGLAS ANTERIORES."
    )

    if is_strict_mode:
        system_instruction += "\n\n*** MODO ESTRICTO ACTIVADO ***\nERES UN TRADUCTOR TÉCNICO. Básate ESTRICTAMENTE en la Documentación Técnica Adjunta provista por el usuario. NO inventes flujos, pantallas ni funcionalidades que no estén explícitamente detalladas en el documento adjunto. Tu misión es extraer y formalizar lo que ya existe en el documento."
    else:
        system_instruction += "\n\n*** MODO CREATIVO ACTIVADO ***\nERES UN ARQUITECTO DE SOFTWARE PROACTIVO. Usa tu conocimiento avanzado en la industria para expandir la idea base, inventar flujos lógicos robustos, proponer mejores prácticas de UX/UI y detallar funcionalidades modernas que agreguen valor."

    prompt = f"""
{examples_context}

--- CONTEXTO INSTITUCIONAL ---
Dependencia Solicitante: "{dependencia}"
Usa este contexto para adaptar la redacción, las referencias a los usuarios y el objetivo.

--- IDEA DEL NUEVO REQUERIMIENTO DEL USUARIO ---
Idea base: "{user_idea}"
"""
    if document_text:
        prompt += f"\n--- DOCUMENTACIÓN TÉCNICA ADJUNTA ---\n{document_text}\n"

    prompt += """
--- INSTRUCCIONES DE ESTRUCTURA Y CONTENIDO ---
Por favor, genera un requerimiento funcional detallado a partir de la idea base anterior.
Debes obligatoriamente definir y rellenar las siguientes secciones bajo la estructura JSON solicitada:
1. 'codigo': Genera un código correlativo formal (ej. RF-101).
2. 'clasificacion': Define la clasificación del requerimiento según el contexto de la idea.
3. 'objetivo_general': Redacta un objetivo general en infinitivo (ej. Automatizar..., Implementar...).
4. 'descripcion': Escribe una descripción detallada que abarque la justificación y alcance técnico (sin floros mecánicos).
5. 'historias_usuario': Elabora historias de usuario completas. IMPORTANTE: Cada historia debe tener un 'flujo_acciones' y OBLIGATORIAMENTE un 'resultado_esperado' claro. Usa viñetas en el campo 'quiero' y redacta acciones reales de UI sin usar jerga técnica.

IMPORTANTE PARA LAS HISTORIAS DE USUARIO: 
- En el campo 'como', NO inicies con "Como ".
- En el campo 'quiero', NO inicies con "Quiero " ni "Quiero poder ". Empieza directamente con la funcionalidad (ej: "Visualizar el dashboard de control").
- En el campo 'para', NO inicies con "Para ". Empieza directamente con el beneficio (ej: "Tomar decisiones en tiempo real").
Esto es crítico porque la plantilla de Word ya tiene escritas esas palabras.

Genera la respuesta estrictamente en JSON que cumpla con el esquema requerido.
"""

    try:
        # Usar el modelo gemini-2.5-flash que es rápido, eficiente y soporta salida estructurada.
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=RequerimientoEstructurado,
                temperature=0.2, # Baja temperatura para resultados consistentes y formales
            )
        )
        
        # Validar la respuesta
        if not response.text:
            raise ValueError("Gemini no retornó contenido.")
            
        # Parsear a través de Pydantic para asegurar tipos e integridad del esquema
        data = json.loads(response.text)
        return RequerimientoEstructurado(**data)
        
    except APIError as e:
        # Error específico de la API (clave inválida, cuotas, etc.)
        raise RuntimeError(f"Error de la API de Gemini (Código {e.code}): {e.message}")
    except json.JSONDecodeError:
        raise RuntimeError("La respuesta de Gemini no fue un JSON válido.")
    except Exception as e:
        # Otros errores (red, timeout, etc.)
        raise RuntimeError(f"Error al conectar con Gemini: {str(e)}")
