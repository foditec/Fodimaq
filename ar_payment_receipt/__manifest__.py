{
    "name": "Recibos de cobro con múltiples medios de pago (Argentina)",
    "summary": "Agrupa varios pagos (transferencia, cheques/e-cheq, efectivo, "
    "retenciones) de un mismo cliente en un único recibo numerado e imprimible.",
    "version": "19.0.1.3.0",
    "category": "Accounting/Localizations",
    "license": "LGPL-3",
    "author": "A medida",
    "depends": ["account"],
    "data": [
        "security/ir.model.access.csv",
        "security/security.xml",
        "data/ir_sequence_data.xml",
        "data/ir_sequence_update.xml",
        "report/payment_receipt_report.xml",
        "report/payment_receipt_templates.xml",
        "views/account_payment_receipt_views.xml",
        "views/account_payment_views.xml",
        "views/account_move_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ar_payment_receipt/static/src/css/receipt.css",
        ],
    },
    "installable": True,
    "application": False,
}
