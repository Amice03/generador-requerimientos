Carpeta de Ejemplos de Requerimientos Funcionales
==================================================

Coloque en esta carpeta cualquier documento Word (.docx) formal de requerimientos funcionales que su institución ya haya utilizado y aprobado previamente.

¿Cómo funciona?
---------------
1. Al ingresar su idea de requerimiento en la aplicación, el sistema analizará el texto de todos los archivos .docx guardados en esta carpeta.
2. Utilizando la técnica TF-IDF (similitud semántica local), seleccionará los tres ejemplos de requerimientos más parecidos a la idea que ingresó.
3. El contenido y estilo de estos tres requerimientos seleccionados serán enviados a Gemini como ejemplos de contexto (Few-Shot Prompting).
4. Gemini tomará estos ejemplos para estructurar el nuevo requerimiento con el mismo tono técnico, estilo de redacción, formalidad y vocabulario institucional de sus requerimientos anteriores.

Instrucciones para agregar nuevos ejemplos:
------------------------------------------
* Guarde los archivos con extensión `.docx` o `.pdf` (los archivos .doc heredados no son directamente legibles).
* Asegúrese de que el documento contenga texto legible (en caso de PDFs, que no sean imágenes de texto escaneado sin reconocimiento de caracteres OCR).
* Se recomienda que los ejemplos tengan una estructura formal limpia, idealmente con secciones similares a las deseadas (información general, historias de usuario, flujos, firmas, etc.).
* La aplicación ignorará automáticamente los archivos temporales creados por Word (archivos que empiezan con `~$`).
