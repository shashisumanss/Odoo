import { BuilderAction } from "@html_builder/core/builder_action";
import { Plugin } from "@html_editor/plugin";
import { BaseOptionComponent } from "@html_builder/core/utils";
import { registry } from "@web/core/registry";
import { withSequence } from "@html_editor/utils/resource";
import { BEGIN } from "@html_builder/utils/option_sequence";
import { _t } from "@web/core/l10n/translation";
import { markup } from "@odoo/owl";
import { setElementContent } from "@web/core/utils/html";
import { fixInvalidHTML } from "@html_editor/utils/sanitize";

export class DynamicRecordPlugin extends Plugin {
    static id = "dynamicRecordOption";
    static shared = ["createFragment"];

    resources = {
        builder_options: [withSequence(BEGIN, DynamicRecordOption)],
        builder_actions: {
            SelectRecordAction,
        },
    };

    async createFragment(model, id, fragmentTemplate) {
        const fragmentContent = await this.services.orm.call(
            "mailing.mailing",
            "render_dynamic_template",
            [fragmentTemplate, model, id]
        );
        const newEl = this.document.createElement("div");
        const contentHTML = markup(fragmentContent);
        setElementContent(newEl, fixInvalidHTML(contentHTML));
        newEl.dataset.model = model;
        newEl.dataset.id = id;
        return newEl;
    }
}

export class DynamicRecordOption extends BaseOptionComponent {
    static template = "mass_mailing.dynamicRecordOption";
    static selector = ".s_dynamic_record";

    getElementDataModel() {
        return this.env.getEditingElement().dataset.model;
    }

    getModelDisplayName() {
        return this.env.getEditingElement().dataset.modelDisplayName || _t("Record");
    }

    getElementFragmentTemplate() {
        return this.env.getEditingElement().dataset.fragmentTemplate;
    }
}

class SelectRecordAction extends BuilderAction {
    static dependencies = ["dynamicRecordOption"];
    static id = "selectRecordAction";
    setup() {
        this.utils = this.dependencies.dynamicRecordOption;
    }

    getValue({ editingElement: el }) {
        if (el.dataset.id) {
            return JSON.stringify({
                id: parseInt(el.dataset.id),
                display_name: el.dataset.displayName,
                name: el.dataset.name,
            });
        }
        return;
    }

    async apply({ editingElement: el, value, params }) {
        value = JSON.parse(value);
        const newEl = await this.utils.createFragment(
            params.model,
            value.id,
            params.fragmentTemplate
        );
        newEl.dataset.name = value.name;
        newEl.dataset.displayName = value.display_name;

        // Carry over class list, style and template name from old element
        newEl.classList.add(...el.classList);
        newEl.dataset.fragmentTemplate = params.fragmentTemplate;
        newEl.style.cssText = el.style.cssText;

        // Replace element all-at-once to avoid triggering too many DOM mutations
        el.replaceWith(newEl);
    }
}

registry.category("mass_mailing-plugins").add(DynamicRecordPlugin.id, DynamicRecordPlugin);
