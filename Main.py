import requests
import matplotlib.pyplot as plt

URL_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
URL_PREVISION = "https://api.open-meteo.com/v1/forecast"
CIUDADES_INICIALES = ["Santiago de Compostela", "Madrid", "Barcelona", "Sevilla", "Bilbao"]
DIAS_PREVISION = 7
MAX_CIUDADES = 8

DESCRIPCION_TIEMPO = {
    0: "Despejado",
    1: "Mayormente despejado",
    2: "Parcialmente nuboso",
    3: "Nublado",
    45: "Niebla",
    51: "Llovizna",
    61: "Lluvia débil",
    63: "Lluvia moderada",
    65: "Lluvia fuerte",
    80: "Chubascos",
    95: "Tormenta"
}

def normalizar_ciudades(texto):
    
    ciudadesInciales = texto.split(",")
    ciuadesFinales = []
    for c in ciudadesInciales:
        ciudad = c.strip().lower()
        if ciudad != "" and ciudad not in ciuadesFinales:
            ciuadesFinales.append(ciudad)
    
    return ciuadesFinales

def buscar_ciudad(nombre):
    params = {"name":nombre, "count":1,"language":"es"}
    try:
        response = requests.get(URL_GEOCODING,params=params,timeout=10)
        if response.status_code == 200:
            datos = response.json()
            if "results" in datos and datos["results"]:
                return datos["results"][0]
        
    except requests.exceptions.RequestException:
        pass
    return None

def descargar_prevision(latitud,longitud):
    params = {
        
        "latitude": latitud,
        "longitude": longitud,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto",
        "forecast_days": DIAS_PREVISION
    }
    try:
        response = requests.get(URL_PREVISION,params=params,timeout=10)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.RequestException:
        pass
    return None
    

def formatear_fecha(fecha_iso):
    partes = fecha_iso.split("-")
    if len(partes) == 3:
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return fecha_iso

def construir_ficha(ciudad, prevision):
    
    nombre = ciudad.get("name")
    pais = ciudad.get("pais", ciudad.get("country", "Desconocido"))
    region = ciudad.get("admin1", "")
    
    lat = round(ciudad.get("latitude", 0.0), 2)
    lon = round(ciudad.get("longitude", 0.0), 2)
    coordenadas = (lat, lon)
    
    daily = prevision.get("daily", {})
    tiempos_iso = daily.get("time", [])
    codigos_wmo = daily.get("weather_code", [])
    tmax_s = daily.get("temperature_2m_max", [])
    tmin_s = daily.get("temperature_2m_min", [])
    lluvia_s = daily.get("precipitation_sum", [])
    
    dias = []
    for i in range(len(tiempos_iso)):
        codigo = codigos_wmo[i] if i < len(codigos_wmo) else 0
        desc_tiempo = DESCRIPCION_TIEMPO.get(codigo, "Sin descripción")
        
        
        dia_dict = {
            "fecha": formatear_fecha(tiempos_iso[i]),
            "tmax": tmax_s[i] if i < len(tmax_s) else 0.0,
            "tmin": tmin_s[i] if i < len(tmin_s) else 0.0,
            "lluvia": lluvia_s[i] if i < len(lluvia_s) else 0.0,
            "tiempo": desc_tiempo
        }
        dias.append(dia_dict)
        
    return {
        "nombre": nombre,
        "pais": pais,
        "region": region,
        "coordenadas": coordenadas,
        "dias": dias
    }
    

def temperatura_media(ficha):
    
    suma = 0.0
    dias = ficha["dias"]
    for d in dias:
        media_dia = (d["tmax"] + d["tmin"]) / 2
        suma += media_dia
    return round(suma / len(dias), 1) if dias else 0.0
    
def extremos_semana(ficha):
    if not ficha["dias"]:
        return (0.0, 0.0)
    minima = ficha["dias"][0]["tmin"]
    maxima = ficha["dias"][0]["tmax"]
    for d in ficha["dias"]:
        if d["tmin"] < minima:
            minima = d["tmin"]
        if d["tmax"] > maxima:
            maxima = d["tmax"]
    return (minima, maxima)



def lluvia_total(ficha):
    total = 0.0
    for d in ficha["dias"]:
        total += d["lluvia"]
    return round(total, 1)

def dia_mas_lluvioso(ficha):
    if not ficha["dias"]:
        return ("", 0.0)
    max_lluvia = -1.0
    fecha_max = ""
    for d in ficha["dias"]:
        if d["lluvia"] > max_lluvia:
            max_lluvia = d["lluvia"]
            fecha_max = d["fecha"]
    return (fecha_max, max_lluvia)


def agrupar_por_tiempo(ficha):
    grupos = {}
    for dia in ficha["dias"]:
        estado = dia["tiempo"]
        fecha = dia["fecha"]
        if estado not in grupos:
            grupos[estado] = []
        grupos[estado].append(fecha)
    return grupos

def ranking(ciudades):
    return sorted(ciudades, key=temperatura_media, reverse=True)


def buscar_dias(ficha, texto):
    patron = texto.strip().lower()
    encontrados = []
    if patron:
        for dia in ficha["dias"]:
            if patron in dia["tiempo"].lower():
                encontrados.append(dia)
    return (len(encontrados) > 0, encontrados)


#PARA LOS GRAFICOS

def color_temperatura(temperatura):
    if temperatura >= 30:
        return "red"
    elif temperatura >= 20:
        return "orange"
    elif temperatura >= 10:
        return "green"
    else:
        return "deepskyblue"


def grafico_comparativo(ciudades):
    ordenadas = ranking(ciudades)
    nombres = []
    medias = []
    colores = []

    for ficha in ordenadas:
        media = temperatura_media(ficha)
        nombres.append(ficha["nombre"])
        medias.append(media)
        colores.append(color_temperatura(media))

    plt.figure(figsize=(9, 5))
    plt.bar(nombres, medias, color=colores)
    plt.title("Temperatura media de la semana por ciudad")
    plt.ylabel("Temperatura media (°C)")
    plt.xticks(rotation=15)
    plt.tight_layout()
    plt.savefig("comparativa.png")


def grafico_detalle(ficha):
    fechas_cortas = []
    maximas = []
    minimas = []
    lluvias = []

    for dia in ficha["dias"]:
        fechas_cortas.append(dia["fecha"][:5])
        maximas.append(dia["tmax"])
        minimas.append(dia["tmin"])
        lluvias.append(dia["lluvia"])

    latitud, longitud = ficha["coordenadas"]
    if ficha["region"]:
        ubicacion = ficha["region"] + ", " + ficha["pais"]
    else:
        ubicacion = ficha["pais"]
    titulo = f"{ficha['nombre']} ({ubicacion}) · {latitud}, {longitud}"

    fig, eje_temp = plt.subplots(figsize=(9, 5))
    eje_temp.plot(fechas_cortas, maximas, color="red", marker="o", label="Máxima")
    eje_temp.plot(fechas_cortas, minimas, color="blue", marker="o", label="Mínima")
    eje_temp.set_ylabel("Temperatura (°C)")
    eje_temp.set_title(titulo)
    eje_temp.legend(loc="center left")

    eje_lluvia = eje_temp.twinx()
    eje_lluvia.bar(fechas_cortas, lluvias, color="skyblue", alpha=0.4, width=0.4)
    eje_lluvia.set_ylabel("Lluvia (mm)")

    fig.tight_layout()
    nombre_fichero = "detalle_" + ficha["nombre"].lower().replace(" ", "_") + ".png"
    plt.savefig(nombre_fichero)



#Main 
def main():

    nombres_iniciales = [c.lower() for c in CIUDADES_INICIALES]
    entrada_usuario = input("¿Deseas añadir más ciudades separadas por comas? (Enter para omitir): ")
    nombres_extra = normalizar_ciudades(entrada_usuario)

    todos_nombres = list(nombres_iniciales)
    for n in nombres_extra:
        if n not in todos_nombres:
            todos_nombres.append(n)
    if len(todos_nombres) > MAX_CIUDADES:
        todos_nombres = todos_nombres[:MAX_CIUDADES]
    ciudades = []
    no_encontradas = []

    for nombre in todos_nombres:
        info_geo = buscar_ciudad(nombre)
        if info_geo is not None:
            lat = info_geo.get("latitude")
            lon = info_geo.get("longitude")
            prevision = descargar_prevision(lat, lon)
            if prevision is not None:
                ficha = construir_ficha(info_geo, prevision)
                ciudades.append(ficha)
            else:
                no_encontradas.append(nombre)
        else:
            no_encontradas.append(nombre)

    for fallida in no_encontradas:
        print(f"AVISO: no se ha podido obtener la previsión de '{fallida}'")

    if not ciudades:
        print("ERROR: no se ha podido obtener información de ninguna ciudad.")
        return

    ciudades_ranking = ranking(ciudades)

    print("\nRanking por temperatura media de la semana")
    for i in range(len(ciudades_ranking)):
        ficha = ciudades_ranking[i]
        media = temperatura_media(ficha)
        minima, maxima = extremos_semana(ficha)
        lluvia = lluvia_total(ficha)
        nombre_col = ficha["nombre"].ljust(24)
        print(
            f"{i + 1}. {nombre_col} media {media} °C | "
            f"mín {minima} | máx {maxima} | lluvia {lluvia} mm"
        )

    mas_calida = ciudades_ranking[0]
    mas_fria = ciudades_ranking[-1]

    texto_busqueda = input(f"\nBuscar días por tipo de tiempo en {mas_calida['nombre']}: ")
    hay_resultados, dias_encontrados = buscar_dias(mas_calida, texto_busqueda)

    if hay_resultados:
        print(
            f"Búsqueda «{texto_busqueda}» en {mas_calida['nombre']}: "
            f"{len(dias_encontrados)} día(s)"
        )
        fechas_encontradas = []
        for dia in dias_encontrados:
            fechas_encontradas.append(dia["fecha"])
        print("  " + ", ".join(fechas_encontradas))
    else:
        print(
            f"AVISO: no se encontraron días con «{texto_busqueda}» "
            f"en {mas_calida['nombre']}."
        )

    mas_lluviosa = ciudades_ranking[0]
    max_lluvia_semanal = lluvia_total(mas_lluviosa)
    for ficha in ciudades_ranking:
        lluvia_actual = lluvia_total(ficha)
        if lluvia_actual > max_lluvia_semanal:
            max_lluvia_semanal = lluvia_actual
            mas_lluviosa = ficha

    fecha_lluvia, cantidad_lluvia = dia_mas_lluvioso(mas_lluviosa)

    print(f"\nObtenidas: {len(ciudades)} | No encontradas: {no_encontradas}")
    print(
        f"Más cálida: {mas_calida['nombre']} ({temperatura_media(mas_calida)} °C) | "
        f"Más fría: {mas_fria['nombre']} ({temperatura_media(mas_fria)} °C)"
    )
    print(
        f"Más lluviosa: {mas_lluviosa['nombre']} ({max_lluvia_semanal} mm) | "
        f"Día más lluvioso: {fecha_lluvia} ({cantidad_lluvia} mm)"
    )

    print()
    grupos_tiempo = agrupar_por_tiempo(mas_calida)
    for descripcion in grupos_tiempo:
        fechas_str = ", ".join(grupos_tiempo[descripcion])
        print(f"{descripcion}: {fechas_str}")

    grafico_comparativo(ciudades)
    grafico_detalle(mas_calida)
    plt.show()
if __name__ == "__main__":
    main()