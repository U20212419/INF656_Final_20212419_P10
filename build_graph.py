import re
import unicodedata
import pandas as pd
from rdflib import Graph, Literal, Namespace, RDF, RDFS, XSD

KANTU = Namespace("http://viajeskantu.pe/ontologia#")

def slugify(text: str) -> str:
    """Genera un identificador ASCII limpio para usarlo en URIs."""
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-zA-Z0-9]+", "_", normalized).strip("_")

def build_ontology_and_populate(
    paquetes_csv: str = "data/paquetes.csv",
    resenas_csv: str = "data/resenas_viajeros.csv",
    output_ttl: str = "kantu_kb.ttl",
) -> Graph:
    g = Graph()
    g.bind("kantu", KANTU)
    g.bind("rdfs", RDFS)
    g.bind("xsd", XSD)

    # Definir las clases de la ontología
    for cls_name in ["Paquete", "Destino", "Resena"]:
        g.add((KANTU[cls_name], RDF.type, RDFS.Class))

    # Definir las propiedades de objeto (relaciones entre clases)
    object_props = [
        ("tieneDestino", "Paquete", "Destino"),
        ("evaluaPaquete", "Resena", "Paquete"),
    ]
    for prop, domain, rng in object_props:
        g.add((KANTU[prop], RDF.type, RDF.Property))
        g.add((KANTU[prop], RDFS.domain, KANTU[domain]))
        g.add((KANTU[prop], RDFS.range, KANTU[rng]))

    # Definir las propiedades de datos (atributos literales)
    datatype_props = [
        ("codigo", "Paquete", XSD.string),
        ("nombre", "Paquete", XSD.string),
        ("tipo", "Paquete", XSD.string),
        ("dias", "Paquete", XSD.integer),
        ("precioPEN", "Paquete", XSD.integer),
        ("cuposProximaSalida", "Paquete", XSD.integer),
        ("nombreDestino", "Destino", XSD.string),
        ("resenaId", "Resena", XSD.integer),
        ("calificacion", "Resena", XSD.integer),
        ("fecha", "Resena", XSD.date),
        ("texto", "Resena", XSD.string),
        ("paisOrigen", "Resena", XSD.string),
    ]
    for prop, domain, rng in datatype_props:
        g.add((KANTU[prop], RDF.type, RDF.Property))
        g.add((KANTU[prop], RDFS.domain, KANTU[domain]))
        g.add((KANTU[prop], RDFS.range, rng))

    # Poblar paquetes y destinos
    df_paquetes = pd.read_csv(paquetes_csv)
    for _, row in df_paquetes.iterrows():
        pkg_uri = KANTU[f"paquete_{row['codigo']}"]
        dest_uri = KANTU[f"destino_{slugify(row['destino'])}"]

        # Agregar nodo de Destino
        g.add((dest_uri, RDF.type, KANTU.Destino))
        g.add((dest_uri, KANTU.nombreDestino, Literal(str(row["destino"]), datatype=XSD.string)))

        # Agregar nodo de Paquete
        g.add((pkg_uri, RDF.type, KANTU.Paquete))
        g.add((pkg_uri, KANTU.codigo, Literal(str(row["codigo"]), datatype=XSD.string)))
        g.add((pkg_uri, KANTU.nombre, Literal(str(row["nombre"]), datatype=XSD.string)))
        g.add((pkg_uri, KANTU.tipo, Literal(str(row["tipo"]), datatype=XSD.string)))
        g.add((pkg_uri, KANTU.dias, Literal(int(row["dias"]), datatype=XSD.integer)))
        g.add((pkg_uri, KANTU.precioPEN, Literal(int(row["precio_por_persona_PEN"]), datatype=XSD.integer)))
        g.add((pkg_uri, KANTU.cuposProximaSalida, Literal(int(row["cupos_proxima_salida"]), datatype=XSD.integer)))
        g.add((pkg_uri, KANTU.tieneDestino, dest_uri))

    # Poblar reseñas (excluyendo información sensible)
    df_resenas = pd.read_csv(resenas_csv)
    for _, row in df_resenas.iterrows():
        rev_uri = KANTU[f"resena_{int(row['id'])}"]
        pkg_uri = KANTU[f"paquete_{row['paquete_codigo']}"]

        g.add((rev_uri, RDF.type, KANTU.Resena))
        g.add((rev_uri, KANTU.resenaId, Literal(int(row["id"]), datatype=XSD.integer)))
        g.add((rev_uri, KANTU.calificacion, Literal(int(row["calificacion"]), datatype=XSD.integer)))
        g.add((rev_uri, KANTU.fecha, Literal(str(row["fecha"]), datatype=XSD.date)))
        g.add((rev_uri, KANTU.texto, Literal(str(row["texto"]), datatype=XSD.string)))
        g.add((rev_uri, KANTU.paisOrigen, Literal(str(row["cliente_pais"]), datatype=XSD.string)))
        g.add((rev_uri, KANTU.evaluaPaquete, pkg_uri))

    g.serialize(destination=output_ttl, format="turtle")
    print(f"Grafo RDF guardado en '{output_ttl}' con {len(g)} tripletas.")
    return g

if __name__ == "__main__":
    build_ontology_and_populate()