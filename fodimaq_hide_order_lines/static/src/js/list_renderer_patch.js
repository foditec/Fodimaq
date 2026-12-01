/** @odoo-module **/
import { patch } from "@web/core/utils/patch";
import { ListRenderer } from "@web/views/list/list_renderer";
import { useState } from "@odoo/owl";

patch(ListRenderer.prototype, {
    setup() {
        super.setup(...arguments);
        this.solHide = useState({ showHidden: false });
    },

    get solHideEnabled() {
        const list = this.props.list;
        return list?.resModel === "sale.order.line" && !!list.fields?.hidden_in_form;
    },

    get solHiddenCount() {
        if (!this.solHideEnabled) {
            return 0;
        }
        return this.props.list.records.filter((r) => r.data.hidden_in_form).length;
    },

    toggleSolShowHidden() {
        this.solHide.showHidden = !this.solHide.showHidden;
    },

    async solUnhideAll() {
        for (const record of this.props.list.records) {
            if (record.data.hidden_in_form) {
                await record.update({ hidden_in_form: false });
            }
        }
        this.solHide.showHidden = false;
    },

    getRowClass(record) {
        let classes = super.getRowClass(...arguments);
        if (this.solHideEnabled && record.data.hidden_in_form) {
            classes += this.solHide.showHidden ? " o_sol_hidden_shown" : " o_sol_hidden";
        }
        return classes;
    },
});
