import requests
import matplotlib.pyplot as plt

URL_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
URL_PREVISION = "https://api.open-meteo.com/v1/forecast"
CIUDADES_INICIALES = ["Santiago de Compostela", "Madrid", "Barcelona", "Sevilla", "Bilbao"]
DIAS_PREVISION = 7
MAX_CIUDADES = 8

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