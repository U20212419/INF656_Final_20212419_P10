# Asistente RAG Determinista sobre Grafo RDF — Viajes Kantu

Este proyecto implementa un asistente de preguntas y respuestas exactas y verificables sobre los paquetes turísticos y reseñas de viajeros de **Viajes Kantu**. Modela el dominio mediante una ontología RDF (excluyendo datos personales de los viajeros) y utiliza un flujo RAG determinista basado en plantillas SPARQL parametrizadas con `rdflib`, devolviendo siempre la consulta ejecutada como evidencia.

## Estructura del Proyecto

```text
/
├── data/
│   ├── paquetes.csv
│   └── resenas_viajeros.csv
├── build_graph.py
├── rag_kantu.py
├── kantu_kb.ttl          # Generado al ejecutar build_graph.py
├── environment.yml
├── requirements.txt
└── README.md
```

## Gestión de Entornos y Dependencias

Para garantizar la reproducibilidad del código, este proyecto incluye dos archivos para la gestión de dependencias.

### 1. `environment.yml` (Recomendado para Conda)

Contiene la configuración del entorno virtual para recrearlo con Conda (sin el parámetro `prefix` para asegurar compatibilidad entre sistemas operativos).

* **Para crear el entorno:** `conda env create -f environment.yml`
* **Para activarlo:** `conda activate INF656_Final`

### 2. `requirements.txt` (Estándar de pip)

Lista las librerías de Python necesarias con sus versiones fijadas, ideal para entornos virtuales estándar (`venv`) o `pip`.

* **Para instalar las librerías:** `pip install -r requirements.txt`

## Ejecución

Con el entorno activado, ejecuta los scripts en el siguiente orden:

1. **Construir y poblar el grafo RDF (`kantu_kb.ttl`):**
```bash
python build_graph.py
```


2. **Ejecutar el asistente RAG determinista y responder las consultas:**
```bash
python rag_kantu.py
```

El menú interactivo permite:
* **Opción 1:** Responder automáticamente las 3 preguntas por defecto del caso.
* **Opción 2:** Ingresar preguntas personalizadas compatibles con los 3 *intents* parametrizados (calificación promedio por destino, disponibilidad de cupos y paquetes por calificación y país de origen).
* **Opción 3:** Salir del asistente.