import osmnx as ox
import networkx as nx
import geopandas as gpd
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import griddata
from shapely.geometry import Point, MultiPoint
from shapely.vectorized import contains
import traceback
import contextily as ctx

def get_isodistance_map():
    try:
        # 1. Configuration
        bbox_latlon = (121.48, 24.98, 121.60, 25.10) # W, S, E, N
        # Use UTM for calculations (accurate meters), then project to Web Mercator for map
        calc_crs = "EPSG:32651" # UTM 51N for Taipei
        plot_crs = "EPSG:3857" # Web Mercator for tiles
        
        print(f"DEBUG: Processing area {bbox_latlon}")
        
        # 2. Get Street Network
        print("DEBUG: Downloading road network...")
        G = ox.graph_from_bbox(bbox=bbox_latlon, network_type='drive', simplify=True)
        G_projected = ox.projection.project_graph(G, to_crs=calc_crs)
        print(f"DEBUG: Graph projected to {calc_crs}. Nodes: {len(G_projected.nodes)}")

        # 3. Get Fire and Police Stations
        print("DEBUG: Fetching stations...")
        tags = {'amenity': ['fire_station', 'police']}
        stations = ox.features.features_from_bbox(bbox=bbox_latlon, tags=tags)
        
        if stations.empty:
            stations = ox.features.features_from_bbox(bbox=(121.45, 24.95, 121.65, 25.15), tags=tags)

        stations = stations[stations.geometry.type.isin(['Point', 'Polygon', 'MultiPolygon'])].copy()
        stations = stations.to_crs(calc_crs)
        stations['centroid'] = stations.geometry.centroid
        stations_gdf = gpd.GeoDataFrame(stations, geometry='centroid', crs=calc_crs)
        
        # 4. Map stations to graph nodes
        station_nodes = ox.distance.nearest_nodes(G_projected, stations_gdf.geometry.x.values, stations_gdf.geometry.y.values)
        station_nodes = list(set(station_nodes))
        
        # 5. Calculate Road Distances
        print("DEBUG: Calculating Dijkstra distances...")
        distances = nx.multi_source_dijkstra_path_length(G_projected, station_nodes, weight='length')
        
        # 6. Generate Grid (100m in UTM)
        print("DEBUG: Generating 100m analysis grid...")
        nodes_df, _ = ox.graph_to_gdfs(G_projected)
        bounds_calc = nodes_df.total_bounds # minx, miny, maxx, maxy in UTM
        
        x_coords = np.arange(bounds_calc[0], bounds_calc[2], 100)
        y_coords = np.arange(bounds_calc[1], bounds_calc[3], 100)
        grid_x, grid_y = np.meshgrid(x_coords, y_coords)
        
        # 7. Interpolate
        print("DEBUG: Interpolating distances...")
        node_data = [{'x': G_projected.nodes[node]['x'], 'y': G_projected.nodes[node]['y'], 'dist': d} for node, d in distances.items()]
        df_plot = pd.DataFrame(node_data)
        grid_z = griddata((df_plot['x'], df_plot['y']), df_plot['dist'], (grid_x, grid_y), method='linear')
        
        # 8. Masking
        print("DEBUG: Applying urban mask...")
        hull = MultiPoint(list(zip(df_plot['x'], df_plot['y']))).convex_hull
        mask = contains(hull, grid_x, grid_y)
        grid_z_masked = np.where(mask, grid_z, np.nan)
        
        # 9. RE-PROJECT EVERYTHING TO WEB MERCATOR FOR PLOTTING
        print("DEBUG: Re-projecting layers for final visualization...")
        # Project the grid points back to points, then to 3857, then back to mesh for imshow
        # This is the most robust way to handle contextily integration
        grid_points = gpd.GeoDataFrame(geometry=[Point(x, y) for x, y in zip(grid_x.ravel(), grid_y.ravel())], crs=calc_crs)
        grid_points_3857 = grid_points.to_crs(plot_crs)
        
        # New bounds in 3857
        bounds_plot = grid_points_3857.total_bounds
        
        # Stations in 3857
        stations_3857 = stations_gdf.to_crs(plot_crs)
        
        # 10. Visualization
        print("DEBUG: Rendering final map...")
        fig, ax = plt.subplots(figsize=(16, 14))
        
        max_dist = 2000
        # Using a bright colormap for visibility
        cmap = plt.get_cmap('RdYlGn_r') # Green near, Red far
        
        # Plot Heatmap
        im = ax.imshow(grid_z_masked, extent=(bounds_plot[0], bounds_plot[2], bounds_plot[1], bounds_plot[3]), 
                       origin='lower', cmap=cmap, vmin=0, vmax=max_dist, alpha=0.45, zorder=2)
        
        # Add Lighter Basemap (Positron is very clear)
        ctx.add_basemap(ax, crs=plot_crs, source=ctx.providers.CartoDB.Positron, zorder=1)
        
        # Overlay labels
        ctx.add_basemap(ax, crs=plot_crs, source=ctx.providers.CartoDB.PositronOnlyLabels, zorder=4)
        
        # Stations
        stations_3857.plot(ax=ax, color='blue', markersize=60, alpha=0.9, 
                          label='Stations', marker='^', edgecolors='white', zorder=5)
        
        # Axis and Colorbar
        ax.set_xlim(bounds_plot[0], bounds_plot[2])
        ax.set_ylim(bounds_plot[1], bounds_plot[3])
        
        cbar = plt.colorbar(im, ax=ax, shrink=0.5, pad=0.03)
        cbar.set_label('Road Distance (m)', fontsize=12, labelpad=15)
        
        ax.set_title("Taipei Safety Accessibility Map\nFire & Police Station Proximity (Road Network)", 
                     fontsize=20, pad=30, fontweight='bold')
        ax.set_axis_off()
        
        output_file = "taipei_safety_map_final.png"
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"DEBUG: SUCCESS! Map saved as {output_file}")

    except Exception as e:
        traceback.print_exc()

if __name__ == "__main__":
    get_isodistance_map()
