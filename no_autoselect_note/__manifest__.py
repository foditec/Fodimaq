{
    "name": "No autoseleccionar notas",
    "summary": "Evita que se seleccione todo el texto al editar notas en listas",
    "version": "19.0.1.0.0",
    "category": "Tools",
    "depends": ["web"],
    "assets": {
        "web.assets_backend": [
            "no_autoselect_note/static/src/list_renderer_patch.js",
        ],
    },
    "installable": True,
    "license": "LGPL-3",
}
