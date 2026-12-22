/** @odoo-module **/
import { patch } from "@web/core/utils/patch";
import { ListRenderer } from "@web/views/list/list_renderer";

patch(ListRenderer.prototype, {
    focus(el) {
        if (el?.type !== "textarea") {
            return super.focus(el);
        }
        if (document.activeElement !== el) {
            el.focus();
            // Cursor al final, sin seleccionar
            el.setSelectionRange(el.value.length, el.value.length);
        }
    },
});
