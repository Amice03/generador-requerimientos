import os
import re
from docxtpl import DocxTemplate

def sanitize_xml(text):
    if not isinstance(text, str):
        return text
    # Eliminar caracteres de control no válidos en XML 1.0 (ej. \x0c form feed, \b backspace, etc.)
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)

def build_docx_report(requirement_data, output_path, template_path, dependencia="UNIDAD DE TRANSFORMACIÓN DIGITAL"):
    """
    Toma un objeto de tipo RequerimientoEstructurado y renderiza un documento
    Word usando una plantilla preexistente con etiquetas docxtpl (Jinja2).
    """
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"No se encontró la plantilla en:\n{template_path}\n\nPor favor, asegúrese de que el archivo 'plantilla.docx' existe.")
        
    doc = DocxTemplate(template_path)
    
    # Manejar posible variación de nombre de la propiedad en el objeto
    flujo = getattr(requirement_data, 'flujo_acciones', None)
    if flujo is None:
         flujo = getattr(requirement_data, 'flujo_actions', [])

    # Construir el diccionario de contexto para Jinja2
    context = {
        "dependencia": dependencia,
        "codigo": requirement_data.codigo,
        "clasificacion": requirement_data.clasificacion,
        "objetivo_general": requirement_data.objetivo_general,
        "descripcion": requirement_data.descripcion,
        
        "historias_usuario": [
            {
                "titulo": h.titulo,
                "prioridad": h.prioridad,
                "como": h.como,
                "quiero": h.quiero,
                "para": h.para,
                "resultado_esperado": getattr(h, 'resultado_esperado', ''),
                "flujo_acciones": [
                    {
                        "paso": f.paso,
                        "accion": f.accion
                    } for f in h.flujo_acciones
                ] if hasattr(h, 'flujo_acciones') else []
            } for h in requirement_data.historias_usuario
        ],
    }
    
    # Aplicar sanitize_xml a la raíz del contexto también
    context["codigo"] = sanitize_xml(context["codigo"])
    context["clasificacion"] = sanitize_xml(context["clasificacion"])
    context["objetivo_general"] = sanitize_xml(context["objetivo_general"])
    context["descripcion"] = sanitize_xml(context["descripcion"])
    context["dependencia"] = sanitize_xml(context["dependencia"])
    
    for h in context["historias_usuario"]:
        h["titulo"] = sanitize_xml(h["titulo"])
        h["prioridad"] = sanitize_xml(h["prioridad"])
        h["como"] = sanitize_xml(h["como"])
        h["quiero"] = sanitize_xml(h["quiero"])
        h["para"] = sanitize_xml(h["para"])
        h["resultado_esperado"] = sanitize_xml(h.get("resultado_esperado", ""))
        for paso in h["flujo_acciones"]:
            paso["accion"] = sanitize_xml(paso["accion"])
    
    # Renderizar y guardar
    doc.render(context, autoescape=True)
    doc.save(output_path)

    return output_path
