import streamlit as st
import geopandas as gpd
from pyproj import Transformer

@st.cache_data
def load_station_data(filepath="./data/station/aws_stations_5179.gpkg"):
    """관측소 데이터를 로드하고 4326 좌표계로 변환하여 반환합니다."""
    gdf_5179 = gpd.read_file(filepath)
    gdf_4326 = gdf_5179.to_crs("EPSG:4326")
    return gdf_5179, gdf_4326

@st.cache_data
def load_drainpoint_data(filepath='./data/drainpipe/sensor_metadata_2022.gpkg'):
    gdf_5179 = gpd.read_file(filepath)
    gdf_4326 = gdf_5179.to_crs("EPSG:4326")
    return gdf_5179, gdf_4326

@st.cache_resource
def get_transformer():
    """WGS84(4326) -> UTM-K(5179) 좌표 변환기를 반환합니다."""
    return Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)