/** @odoo-module **/
import { patch } from "@web/core/utils/patch";
import { ListRenderer } from "@web/views/list/list_renderer";
import { useState } from "@odoo/owl";
import { solHideStore } from "./sol_hidden_bar";

patch(ListRenderer.prototype, {
    setup() {
        super.setup(...arguments);
        this.solHide = useState(solHideStore);
    },

    get solHideEnabled() {
        const list = this.props.list;
        return list?.resModel === "sale.order.line" && !!list.fields?.hidden_in_form;
    },

    getRowClass(record) {
        let classes = super.getRowClass(...arguments);
        if (this.solHideEnabled && record.data.hidden_in_form) {
            classes += this.solHide.showHidden ? " o_sol_hidden_shown" : " o_sol_hidden";
        }
        return classes;
    },
});
