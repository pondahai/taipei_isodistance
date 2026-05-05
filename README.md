# Taipei Safety Accessibility (Isodistance) Map

這是一個基於 Python 的地理資訊分析工具，模仿「麥當勞等距圖」的方法，針對台北市內的 **消防局與警察局** 進行服務涵蓋範圍分析。透過 OpenStreetMap 的路網資料，計算出城市中每一點到最近站點的實際路徑距離（非直線距離）。

![Taipei Safety Map](taipei_safety_map_final.png)

## 核心功能

*   **路網分析 (Road Network Analysis)**：使用 `OSMnx` 抓取台北市真實路網，計算基於道路的最短路徑距離。
*   **多源點分析 (Multi-source Dijkstra)**：同時以近 200 個消防、警察站點為起點，計算全區域的服務觸及距離。
*   **高解析度網格**：以 100 公尺為單位生成分析網格，並進行線性插值 (Interpolation) 以呈現平滑的色階效果。
*   **專業地圖疊加**：
    *   底圖層：採用 CartoDB Positron 淺色地圖。
    *   數據層：可調透明度的等距熱點圖（綠色代表近，紅色代表遠）。
    *   標籤層：獨立疊加街道與地名標籤，確保地理位置清晰可辨。

## 初始安裝

本專案建議在 Python 3.10+ 環境下執行。

1.  **複製專案並進入目錄**：
    ```bash
    cd taipei_isodistance
    ```

2.  **建立並啟用虛擬環境**：
    ```bash
    python -m venv venv
    .\venv\Scripts\activate  # Windows
    source venv/bin/activate # Linux/macOS
    ```

3.  **安裝必要套件**：
    ```bash
    pip install osmnx networkx geopandas matplotlib pandas numpy scipy requests contextily shapely
    ```

## 如何執行

執行主程式腳本，它會自動下載最新的台北市路網與站點資料，並生成分析圖：

```bash
python isodistance_taipei.py
```

執行完成後，目錄下會生成 `taipei_safety_map_final.png`。

## 調整與自定義

你可以直接修改 `isodistance_taipei.py` 中的參數來調整分析結果：

*   **分析區域 (BBox)**：
    修改 `bbox_latlon` 變數 (西, 南, 東, 北) 來改變分析的城市範圍。
*   **分析解析度**：
    在 `STAGE 5` 調整 `np.arange(..., 100)` 中的 `100`。數值越小解析度越高，但計算時間會呈指數增長。
*   **服務閾值**：
    修改 `max_dist = 2000` (公尺)。這決定了色階中「最紅」的點代表的距離。
*   **視覺風格**：
    *   `cmap`: 可更換為 `YlOrRd_r` (紅橙黃) 或 `viridis` 等 Matplotlib 標準色階。
    *   `alpha`: 調整 `imshow` 中的透明度 (0.0 ~ 1.0) 以平衡數據與底圖的能見度。
    *   `ctx.providers`: 可更換底圖來源（如 `CartoDB.DarkMatter` 換成深色模式）。

## 技術棧

*   **OSMnx**: 處理 OpenStreetMap 數據與地理投影。
*   **NetworkX**: 執行路網最短路徑演算法。
*   **GeoPandas & Shapely**: 地理向量資料處理。
*   **Contextily**: 靜態地圖瓦片疊加。
*   **SciPy**: 網格插值運算。
