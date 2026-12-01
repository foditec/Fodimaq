{
    "name": "Encabezado fijo en líneas de orden",
    "summary": "Mantiene visibles los títulos de columna de las líneas de pedido/suscripción/alquiler al hacer scroll",
    "version": "19.0.1.0.0",
    "category": "Hidden",
    "author": "FODIMAQ S.R.L.",
    "license": "LGPL-3",
    "depends": ["web", "sale"],
    "assets": {
        "web.assets_backend": [
            "fodimaq_sticky_order_lines/static/src/scss/sticky_order_lines.scss",
        ],
    },
    "installable": True,
    "application": False,
}
