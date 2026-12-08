import re
import unicodedata
from typing import Any, Dict, Tuple
from rdflib import Graph

PREFIX = "PREFIX kantu: <http://viajeskantu.pe/ontologia#>\n"

# Plantillas SPARQL parametrizadas para los 3 intents
TEMPLATES = {
    "destino_calificacion_extrema": PREFIX + """
        SELECT ?destino (AVG(xsd:decimal(?cal)) AS ?promedio) (COUNT(?resena) AS ?total_resenas)
        WHERE {{
            ?resena a kantu:Resena ;
                    kantu:calificacion ?cal ;
                    kantu:evaluaPaquete ?paquete .
            ?paquete kantu:tieneDestino ?destNode .
            ?destNode kantu:nombreDestino ?destino .
        }}
        GROUP BY ?destino
        ORDER BY {order_dir}(?promedio)
        LIMIT 1
        """.strip(),
    "paquetes_por_cupos": PREFIX + """
        SELECT ?codigo ?nombre ?cupos
        WHERE {{
            ?paquete a kantu:Paquete ;
                    kantu:codigo ?codigo ;
                    kantu:nombre ?nombre ;
                    kantu:cuposProximaSalida ?cupos .
            FILTER (?cupos {operator} {threshold})
        }}
        ORDER BY ?codigo
        """.strip(),
    "paquetes_por_calificacion_y_pais": PREFIX + """
        SELECT DISTINCT ?codigo ?nombre (COUNT(?resena) AS ?num_resenas)
        WHERE {{
            ?resena a kantu:Resena ;
                    kantu:calificacion ?cal ;
                    kantu:paisOrigen ?pais ;
                    kantu:evaluaPaquete ?paquete .
            ?paquete kantu:codigo ?codigo ;
                    kantu:nombre ?nombre .
            FILTER (LCASE(STR(?pais)) = LCASE("{pais}"))
            FILTER (?cal IN ({calificaciones}))
        }}
        GROUP BY ?codigo ?nombre
        ORDER BY ?codigo
        """.strip(),
}

def remove_accents(text: str) -> str:
    """Elimina tildes y diacríticos (ej. 'Perú' -> 'Peru', 'España' -> 'Espana')."""
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(c for c in normalized if not unicodedata.combining(c))

def detect_intent_and_params(question: str) -> Tuple[str, Dict[str, Any]]:
    """Clasifica la pregunta de forma determinista en un intent y extrae sus parámetros."""
    q = remove_accents(question.lower())

    # Intent 1: Destino con la calificación promedio más baja o más alta
    if "destino" in q and "promedio" in q:
        if any(w in q for w in ["alta", "mayor", "mejor"]):
            order_dir = "DESC"
        elif any(w in q for w in ["baja", "menor", "peor"]):
            order_dir = "ASC"
        else:
            raise ValueError("No se pudo determinar si buscas el promedio más alto o más bajo.")
        return "destino_calificacion_extrema", {"order_dir": order_dir}

    # Intent 2: Paquetes filtrados por cupos disponibles en la próxima salida
    if "cupos" in q:
        match = re.search(r"(\d+)", q)
        if not match:
            raise ValueError("No se especificó un número de cupos en la pregunta.")
        threshold = int(match.group(1))
        operator = ">" if "mas de" in q or "mayor" in q else "<"
        return "paquetes_por_cupos", {"operator": operator, "threshold": threshold}

    # Intent 3: Paquetes filtrados por calificación(es) y país de origen del viajero
    if "calificaci" in q and "viajeros de" in q:
        ratings = re.findall(r"\b([1-5])\b", q)
        pais_match = re.search(r"viajeros de ([a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+?)[\?\.\!]*$", question, re.IGNORECASE)
        if not ratings or not pais_match:
            raise ValueError("Faltan las calificaciones (1-5) o el país de origen en la pregunta.")
        pais_normalizado = remove_accents(pais_match.group(1).strip())
        return "paquetes_por_calificacion_y_pais", {
            "calificaciones": ", ".join(ratings),
            "pais": pais_normalizado,
        }

    raise ValueError(f"Intent no soportado para la pregunta: {question}")

def answer_question(graph: Graph, question: str) -> str:
    """Ejecuta la consulta SPARQL parametrizada y formatea la respuesta con evidencia."""
    intent, params = detect_intent_and_params(question)
    sparql_query = TEMPLATES[intent].format(**params)
    results = list(graph.query(sparql_query))

    if intent == "destino_calificacion_extrema":
        row = results[0]
        label = "más alta" if params["order_dir"] == "DESC" else "más baja"
        answer = (
            f"El destino con la calificación promedio {label} es **{row.destino}**, " # pyright: ignore[reportAttributeAccessIssue]
            f"con un promedio de **{float(row.promedio):.2f}** sobre **{int(row.total_resenas)} reseñas**." # pyright: ignore[reportAttributeAccessIssue]
        )
    elif intent == "paquetes_por_cupos":
        pkgs = [f"{r.codigo} ({r.nombre}: {int(r.cupos)} cupos)" for r in results] # pyright: ignore[reportAttributeAccessIssue]
        answer = (
            f"Hay **{len(results)} paquetes** que cumplen la condición (`cupos {params['operator']} {params['threshold']}`):\n- "
            + "\n- ".join(pkgs)
        )
    elif intent == "paquetes_por_calificacion_y_pais":
        pkgs = [f"{r.codigo} — {r.nombre} ({int(r.num_resenas)} reseña(s))" for r in results] # pyright: ignore[reportAttributeAccessIssue]
        answer = (
            f"Se encontraron **{len(results)} paquetes** con calificación ({params['calificaciones']}) "
            f"de viajeros de **{params['pais']}**:\n- "
            + "\n- ".join(pkgs)
        )

    return f"### Pregunta: {question}\n{answer}\n\n**Evidencia SPARQL:**\n```sparql\n{sparql_query}\n```\n"

if __name__ == "__main__":
    g = Graph()
    g.parse("kantu_kb.ttl", format="turtle")

    default_questions = [
        "¿Qué destino tiene la calificación promedio más baja en las reseñas?",
        "¿Cuántos paquetes tienen menos de 5 cupos en la próxima salida?",
        "¿Qué paquetes recibieron reseñas con calificación 1 o 2 de viajeros de Chile?",
    ]

    while True:
        print("\n=== Asistente RAG Determinista — Viajes Kantu ===")
        print("1. Responder las 3 preguntas por defecto")
        print("2. Ingresar una pregunta personalizada")
        print("3. Salir")

        option = input("\nElige una opción (1-3): ").strip()

        if option == "1":
            print()
            for q in default_questions:
                print(answer_question(g, q))
        elif option == "2":
            user_q = input("\nEscribe tu pregunta: ").strip()
            if not user_q:
                continue
            try:
                print("\n" + answer_question(g, user_q))
            except ValueError as e:
                print(f"\n[Error] {e}")
                print("Ejemplos soportados:")
                print(" - ¿Qué destino tiene la calificación promedio más alta en las reseñas?")
                print(" - ¿Cuántos paquetes tienen más de 10 cupos en la próxima salida?")
                print(" - ¿Qué paquetes recibieron reseñas con calificación 5 de viajeros de Perú?")
        elif option == "3":
            print("Saliendo del asistente.")
            break
        else:
            print("Opción no válida. Elige 1, 2 o 3.")