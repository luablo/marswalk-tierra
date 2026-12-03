# ¿Qué código justifica cada algoritmo? (Producto III)

Busca `[JUSTIFICA]` en VS Code (Ctrl+Shift+F) para saltar a cada parte explicada.

| Algoritmo / requisito | Archivo | Qué mostrar |
|---|---|---|
| Preparación supervisada (X, y) | `producto3-ia/01_preparar_datos.py` | `etiqueta()` usa la pendiente real; división por bloques |
| **Aprendizaje automático** (Random Forest) | `producto3-ia/02_random_forest.py` | `caracteristicas()` (37 rasgos hechos a mano) y `RandomForestClassifier` |
| **Aprendizaje profundo** (red densa MLP) | `producto3-ia/03_mlp.py` | `MLPClassifier(hidden_layer_sizes=(256, 128, 64))` y el aplanado de la imagen |
| **Red neuronal convolucional** | `producto3-ia/cnn_numpy.py` | `im2col` (convolución), `pool_f` (max pooling), `forward`, `backward` (retropropagación), `adam` |
| Entrenamiento de la CNN | `producto3-ia/04_cnn.py` | ciclo de épocas, aumento de datos y parada temprana |
| Métricas del informe | `producto3-ia/comun.py` | `metricas()`: exactitud, F1, recall, matriz de confusión |
| IA + búsqueda A* | `producto3-ia/05_integracion.py` | el mapa de la CNN se vuelve costo del A* |
| **Búsqueda A*** (app, Producto II) | `Frontend/martianmap/lib/routing/astar-core.ts` | `astarGrid()`: heurística, costo por pendiente, 8 vecinos |
| Zonas bloqueadas (deslave / NO PISAR) | `Frontend/martianmap/lib/routing/astar.ts` | `blockedMask()`: pendiente > máximo del modo o dentro del polígono |
| Pendiente en la Tierra | `Frontend/martianmap/lib/data/terrarium.ts` | elevación → pendiente por diferencias centrales |

Resultados (conjunto de prueba): CNN 59.5 % · Random Forest 58.4 % · MLP 54.7 % (azar = 33 %).
