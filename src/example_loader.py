import os
from pathlib import Path
import docx

# Intentar importar pypdf para lectura de PDFs
try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

# Intentar importar scikit-learn para búsqueda semántica local por TF-IDF.
# Si no está disponible, se usará un fallback simple basado en intersección de palabras.
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

def extract_text_from_docx(file_path):
    """
    Lee un archivo .docx y extrae todo su texto en un solo string,
    incluyendo tablas y párrafos.
    """
    try:
        doc = docx.Document(file_path)
        full_text = []
        
        # Extraer texto de los párrafos normales
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text.strip())
                
        # Extraer texto de las tablas si existen
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    full_text.append(" | ".join(row_text))
                    
        return "\n".join(full_text)
    except Exception as e:
        print(f"Error al leer el archivo {file_path}: {e}")
        return ""

def extract_text_from_pdf(file_path):
    """
    Lee un archivo .pdf y extrae todo su texto en un solo string,
    página por página.
    """
    if not HAS_PYPDF:
        print(f"pypdf no está instalado. No se puede extraer el texto de {file_path}")
        return ""
    try:
        reader = pypdf.PdfReader(file_path)
        full_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                full_text.append(text)
        return "\n".join(full_text)
    except Exception as e:
        print(f"Error al leer el archivo PDF {file_path}: {e}")
        return ""

def load_examples_from_folder(folder_path):
    """
    Recorre la carpeta indicada buscando archivos .docx y .pdf, extrae su texto
    y retorna una lista de diccionarios: [{'filename': ..., 'text': ...}]
    """
    examples = []
    path = Path(folder_path)
    if not path.exists() or not path.is_dir():
        return examples
        
    # Cargar archivos Word .docx
    for file in path.glob("*.docx"):
        # Ignorar archivos temporales creados por Word (ej. ~$archivo.docx)
        if file.name.startswith("~$"):
            continue
        text = extract_text_from_docx(file)
        if text.strip():
            examples.append({
                'filename': file.name,
                'path': str(file),
                'text': text
            })
            
    # Cargar archivos PDF .pdf
    for file in path.glob("*.pdf"):
        text = extract_text_from_pdf(file)
        if text.strip():
            examples.append({
                'filename': file.name,
                'path': str(file),
                'text': text
            })
            
    return examples

def get_fallback_similarity(query, documents):
    """
    Calcula similitud basada en la intersección de palabras únicas (Jaccard)
    entre la consulta y cada documento. Se usa si scikit-learn no está instalado.
    """
    query_words = set(query.lower().split())
    if not query_words:
        return [0.0] * len(documents)
        
    scores = []
    for doc in documents:
        doc_words = set(doc['text'].lower().split())
        if not doc_words:
            scores.append(0.0)
            continue
        intersection = query_words.intersection(doc_words)
        # Jaccard index: intersección sobre unión
        score = len(intersection) / len(query_words.union(doc_words))
        scores.append(score)
    return scores

def select_relevant_examples(user_idea, folder_path, top_n=3):
    """
    Carga todos los ejemplos de la carpeta indicada y selecciona los 'top_n'
    más relevantes para la 'user_idea' del usuario usando TF-IDF o fallback.
    """
    examples = load_examples_from_folder(folder_path)
    if not examples:
        return []
        
    # Si hay menos o igual cantidad de ejemplos que top_n, retornarlos todos
    if len(examples) <= top_n:
        return examples

    if HAS_SKLEARN:
        try:
            texts = [doc['text'] for doc in examples]
            # En español es mejor no usar stopwords en inglés, se usa None
            # y dejamos que la frecuencia de términos haga el trabajo principal.
            vectorizer = TfidfVectorizer(stop_words=None)
            
            tfidf_matrix = vectorizer.fit_transform(texts)
            query_vector = vectorizer.transform([user_idea])
            
            cosine_similarities = cosine_similarity(query_vector, tfidf_matrix).flatten()
            
            # Asociar el score a cada ejemplo
            for idx, score in enumerate(cosine_similarities):
                examples[idx]['score'] = float(score)
                
            # Ordenar descendente por similitud y tomar los top_n
            examples.sort(key=lambda x: x.get('score', 0), reverse=True)
            return examples[:top_n]
        except Exception as e:
            print(f"Error en cálculo TF-IDF: {e}. Usando fallback...")
            
    # Usar fallback (intersección básica de palabras)
    scores = get_fallback_similarity(user_idea, examples)
    for idx, score in enumerate(scores):
        examples[idx]['score'] = score
    examples.sort(key=lambda x: x.get('score', 0), reverse=True)
    return examples[:top_n]
