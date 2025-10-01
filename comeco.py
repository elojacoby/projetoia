import networkx as nx  # biblioteca para manipular grafos
import random  # usada para escolhas aleatórias
import pandas as pd
import folium
from math import radians, cos, sqrt

df = pd.read_csv("cidades_parana.csv")

# dicionario de coordenadas
coordenadas = {}
for i, row in df.iterrows():
    coordenadas[row['cidade']] = (row['latitude'], row['longitude'])
# lista de cidades
nomes = df['cidade'].tolist()

# inicializa os feromônios de cada aresta com valor 0.1 (estado inicial)
feromonios = {(a, b): 0.1 for a in nomes for b in nomes if a != b}
# configurações da colônia de formigas
peso_feromonio = 1.0       # peso da influência do feromônio
peso_visibilidade = 2.0    # peso da visibilidade (baseado na distância)
qtd_formigas = 30          # número de formigas por iteração
qtd_iteracoes = 100        # número de ciclos (iterações) da colônia
taxa_evaporacao = 0.3      # taxa de evaporação dos feromônios

def distancia_km(a, b):
    lat1, lon1 = coordenadas[a]
    lat2, lon2 = coordenadas[b]
    #(lon2 - lon1) diferença em graus de longitude e 
    #* 111.32 Converte graus para quilômetros
    #Calcula a latitude média e converte para radianos
    dx = (lon2 - lon1) * 111.32 * cos(radians((lat1 + lat2)/2))
    dy = (lat2 - lat1) * 111.32
    #soma dos quadrados de dx e dy e depois faz raiz quadrada
    return sqrt(dx**2 + dy**2) 

# função que escolhe a próxima cidade que a formiga vai visitar
def escolher_proxima(caminho, atual):
    # pega todos os vizinhos da cidade atual que ainda não foram visitados
    vizinhos = [v for v in nomes if v not in caminho and v != atual]
    if not vizinhos:
        return None

    # Às vezes escolhe aleatoriamente para explorar mais (20% de chance)
    if random.random() < 0.2:
        return random.choice(vizinhos)

    probabilidades = []  # guarda as chances de ir para cada vizinho
    total = 0  # soma total para normalizar depois

    # calcula a atratividade (chance) de cada vizinho
    for viz in vizinhos:
        fer = feromonios[(atual, viz)] ** peso_feromonio
        vis = (1 / (distancia_km(atual, viz) + 0.0001)) ** peso_visibilidade
        chance = fer * vis
        probabilidades.append((viz, chance))
        total += chance

    if total == 0:
        return random.choice(vizinhos)
    
    # Extrair destinos
    destinos = []
    for tupla in probabilidades:
        cidade = tupla[0]  # pega a cidade
        destinos.append(cidade)

    # Calcular chances normalizadas  
    chances_normalizadas = []
    for tupla in probabilidades:
        chance_bruta = tupla[1]  # pega a chance
        chance_normalizada = chance_bruta / total
        chances_normalizadas.append(chance_normalizada)

    # Sorteio
    sorteio = random.choices(destinos, weights=chances_normalizadas, k=1)
    return sorteio[0]
    

# função que constrói o caminho de uma formiga do ponto de origem até o destino
def construir_caminho(origem, destino):
    caminho = [origem]  # inicia o caminho com a cidade de origem
    atual = origem
    while atual != destino:
        proximo = escolher_proxima(caminho, atual)  # escolhe próxima cidade
        if proximo is None:
            return None  # não foi possível continuar o caminho
        caminho.append(proximo)
        atual = proximo  # atualiza a posição atual
    return caminho  # retorna o caminho completo até o destino

# função para calcular a distância total de um caminho completo
def calcular_distancia_total(caminho):
    if caminho is None:
        return float('inf')  # se o caminho for inválido, retorna infinito
    return sum(distancia_km(caminho[i], caminho[i + 1]) for i in range(len(caminho) - 1))

# função que atualiza os feromônios nas rotas que foram percorridas
def atualizar_feromonio(caminhos, distancias):
    for i in range(len(caminhos)):
        caminho = caminhos[i]
        dist = distancias[i]
        for j in range(len(caminho) - 1):
            a, b = caminho[j], caminho[j + 1]
            # reforça o feromônio nos dois sentidos do caminho
            feromonios[(a, b)] += 1 / dist
            feromonios[(b, a)] += 1 / dist

# função para evaporar feromônios
def evaporar_feromonios():
    for chave in feromonios:
        feromonios[chave] *= (1 - taxa_evaporacao)

origem = 'Curitiba'
destino = 'Foz do Iguaçu'
# guarda a melhor rota e sua distância
melhor_caminho = []
melhor_distancia = float('inf')

# executa o algoritmo de colônia de formigas
for iteracao in range(qtd_iteracoes):
    caminhos = []     # armazena os caminhos criados nesta iteração
    distancias = []   # armazena as distâncias de cada caminho

    for formiga in range(qtd_formigas):
        # cada formiga constrói um caminho da origem ao destino
        caminho = construir_caminho(origem, destino)
        if caminho is None:
            continue  # ignora caminhos impossíveis
        dist = calcular_distancia_total(caminho)  # calcula distância da rota
        caminhos.append(caminho)
        distancias.append(dist)
        if dist < melhor_distancia:
            # se for o menor até agora, atualiza a melhor solução
            melhor_distancia = dist
            melhor_caminho = caminho

    # atualiza os feromônios com base nos caminhos encontrados
    atualizar_feromonio(caminhos, distancias)
    evaporar_feromonios()

# Cria o mapa
if melhor_caminho and len(melhor_caminho) >= 2:
    # Calcule o centro da rota
    lats = [coordenadas[cidade][0] for cidade in melhor_caminho]
    lons = [coordenadas[cidade][1] for cidade in melhor_caminho]
    centro_lat = sum(lats) / len(lats)
    centro_lon = sum(lons) / len(lons)
    getCenter = [centro_lat, centro_lon]
    
    m = folium.Map(location=getCenter, zoom_start=7)
    
    # Adicione marcadores
    for cidade in melhor_caminho:
        lat, lon = coordenadas[cidade]
        folium.Marker(
            location=[lat, lon],
            popup=cidade,
            icon=folium.Icon(color='red', icon='info-sign')
        ).add_to(m)
    
    # Adicione a linha
    rota = [[coordenadas[c][0], coordenadas[c][1]] for c in melhor_caminho]
    folium.PolyLine(
        rota,
        color="blue",
        weight=4,
        opacity=0.8,
        tooltip="Melhor rota"
    ).add_to(m)
    
    
    m.save("melhor_rota.html")

print("MELHOR ROTA ENCONTRADA:")

distancia_total = 0
for i in range(len(melhor_caminho)-1):
    origem_etapa = melhor_caminho[i]
    destino_etapa = melhor_caminho[i+1]
    dist_etapa = distancia_km(origem_etapa, destino_etapa)
    distancia_total += dist_etapa

print(f"DISTÂNCIA TOTAL: {distancia_total:.2f} km")
