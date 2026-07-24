import osmnx as ox

# 추출할 지역과 네트워크 유형(자동차 도로) 설정
place_name = "Seoul, South Korea"
# network_type: 'drive'(차량), 'walk'(보행자), 'bike'(자전거), 'all'(전체)
G = ox.graph_from_place(place_name, network_type='drive')

# NetworkX 그래프 객체를 노드와 링크(에지) GeoDataFrame으로 분리
nodes, edges = ox.graph_to_gdfs(G)

# 데이터 확인
print("Nodes shape:", nodes.shape)
print("Edges shape:", edges.shape)
print(edges[['osmid', 'name', 'length', 'geometry']].head())