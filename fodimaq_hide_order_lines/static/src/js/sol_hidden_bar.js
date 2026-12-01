/** @odoo-module **/
import { Component, reactive, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

// Estado compartido entre la barra y la lista de líneas
export const solHideStore = reactive({ showHidden: false });

export class SolHiddenBar extends Component {
    static template = "fodimaq_hide_order_lines.SolHiddenBar";
    static props = { ...standardFieldProps };

    setup() {
        this.store = useState(solHideStore);
        solHideStore.showHidden = false;
    }

    get lines() {
        return this.props.record.data.order_line?.records || [];
    }

    get hiddenCount() {
        return this.lines.filter((r) => r.data.hidden_in_form).length;
    }

    toggle() {
        this.store.showHidden = !this.store.showHidden;
    }

    async unhideAll() {
        for (const record of this.lines) {
            if (record.data.hidden_in_form) {
                await record.update({ hidden_in_form: false });
            }
        }
        this.store.showHidden = false;
    }
}

registry.category("fields").add("sol_hidden_bar", {
    component: SolHiddenBar,
    supportedTypes: ["integer"],
});
