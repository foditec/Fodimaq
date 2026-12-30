import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { useOwnedDialogs } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { Many2XAutocomplete } from "@web/views/fields/relational_utils";

import { onMounted } from "@odoo/owl";

// Modelos que piden confirmación. Para sumar otro, agregar una línea:
//   "modelo.tecnico": "texto que se muestra en el cartel",
const MODELOS = {
    "res.partner": "el contacto",
    "product.product": "el producto",
    "product.template": "el producto",
};

// Clases con las que Odoo marca las opciones "Crear" y "Crear y editar..."
const OPCIONES_CREAR = ["o_m2o_dropdown_option_create", "o_m2o_dropdown_option_create_edit"];

// El foco arranca en "No, volver": un Enter de más no crea el registro.
class ConfirmarCreacionDialog extends ConfirmationDialog {
    setup() {
        super.setup();
        onMounted(() => {
            this.modalRef.el?.querySelector(".modal-footer .btn-secondary")?.focus();
        });
    }
}

patch(Many2XAutocomplete.prototype, {
    setup() {
        super.setup(...arguments);
        this.abrirConfirmacion = useOwnedDialogs();
    },

    async suggest(request, lock) {
        const opciones = await super.suggest(request, lock);
        const descripcion = MODELOS[this.props.resModel];
        if (!descripcion) {
            return opciones;
        }
        return opciones.map((opcion) => {
            const clases = (opcion.cssClass || "").split(" ");
            if (!opcion.onSelect || !OPCIONES_CREAR.some((c) => clases.includes(c))) {
                return opcion;
            }
            return {
                ...opcion,
                onSelect: async () => {
                    if (await this.confirmarCreacion(descripcion, request)) {
                        return opcion.onSelect();
                    }
                    this.restaurarTexto();
                },
            };
        });
    },

    confirmarCreacion(descripcion, nombre) {
        return new Promise((resolve) => {
            this.abrirConfirmacion(ConfirmarCreacionDialog, {
                title: "Confirmar creación",
                body: nombre
                    ? `¿Está seguro de crear ${descripcion} "${nombre}"?`
                    : `¿Está seguro de crear ${descripcion}?`,
                confirmLabel: "Sí, crear",
                cancelLabel: "No, volver",
                confirm: () => resolve(true),
                cancel: () => resolve(false),
            });
        });
    },

    // Al cancelar, el campo vuelve al valor que tenía antes de escribir.
    restaurarTexto() {
        const input = this.autoCompleteContainer.el?.querySelector("input");
        if (input) {
            input.value = this.props.value || "";
            input.focus();
        }
        this.props.setInputFloats(false);
    },
});
