# Tacares en comunidad

Mapa de servicios, mobiliario y recorridos en el centro de Tacares de Grecia. Proyecto de Sistemas de Información Geográfica, TEC, II semestre de 2026.

## Del registro de campo al mapa

El procesador recorre los GPX de `datos/`, conserva las coordenadas y fechas de captura y genera `site/datos.geojson`. Los registros históricos que carecen de enlaces a sus fotografías se relacionan con ellas mediante `config/fuentes.json`. La interfaz agrupa puntos cercanos, distingue recorridos por color y permite consultar observaciones por categoría y fecha.

Al incorporarse cambios a `main`, GitHub Actions ejecuta las pruebas, genera los datos y prepara el sitio para su publicación en GitHub Pages.

## Repositorio y publicación

- [Repositorio del equipo](https://github.com/BrunoBC06/Proyecto-3-BJY)
- [Ejecuciones de GitHub Actions](https://github.com/BrunoBC06/Proyecto-3-BJY/actions)
- [Dirección prevista del mapa](https://brunobc06.github.io/Proyecto-3-BJY/)

La dirección del mapa corresponde a GitHub Pages para este repositorio. La
publicación se comprueba mediante la ejecución del workflow y la carga del sitio.
Para configurar la fuente, usar Settings > Pages > Source > GitHub Actions.

## Material de revisión

- [Ejecución local](EMPEZAR_AQUI.txt) — comandos para reproducir el mapa y comprobar el filtro temporal.
- [Estado y validación](docs/ESTADO_Y_VALIDACION.txt) — inventario de campo y alcance de las pruebas.
- [Guía de mapeo](docs/GUIA_MAPEO.txt) — procedimiento para registrar y consultar una observación.

## Uso de inteligencia artificial

ChatGPT y Codex apoyaron el diseño, la programación y la redacción. Las observaciones y fotografías de campo proceden de las salidas del equipo.
