{
    "name": "Ocultar líneas de orden (estilo planilla)",
    "summary": "Permite ocultar y volver a mostrar líneas en Ventas, Suscripciones y Alquiler",
    "version": "19.0.1.1.0",
    "category": "Sales",
    "author": "FODIMAQ S.R.L.",
    "license": "LGPL-3",
    "depends": ["sale"],
    "data": ["views/sale_order_views.xml"],
    "assets": {
        "web.assets_backend": [
            "fodimaq_hide_order_lines/static/src/js/sol_hidden_bar.js",
            "fodimaq_hide_order_lines/static/src/xml/sol_hidden_bar.xml",
            "fodimaq_hide_order_lines/static/src/js/list_renderer_patch.js",
            "fodimaq_hide_order_lines/static/src/scss/hide_order_lines.scss",
        ],
    },
    "installable": True,
}
